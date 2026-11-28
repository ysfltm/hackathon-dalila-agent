"""Pytest suite for AFI Dalila OWL 2 ontology, OWL-RL consistency, and SPARQL 1.1 queries."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from rdflib import Graph

from main import app
from ontology.build_ontology import SUPPORTED_LANGS, build_ontology
from ontology.sparql_engine import (
    get_service_details,
    infer_sector_requirements,
    resolve_concepts,
    validate_owl_consistency,
)

TTL_PATH = Path(__file__).resolve().parent.parent / "ontology" / "afi_dalila.ttl"

CONCEPT_FAMILIES = [
    "Lieu",
    "Lot",
    "SecteurActivite",
    "CommoditeProximite",
    "Demarche",
    "Incitation",
    "Organisme",
    "Projet",
    "ServiceAFI",
]

EIGHT_AFI_SERVICES = [
    "ServiceAcquisitionLot",
    "ServiceVenteEncheres",
    "ServiceAttestationSituationFonciere",
    "ServiceAttestationInsertionHypotheque",
    "ServiceAttestationMainlevee",
    "ServiceActePrecision",
    "ServiceAutorisationVente",
    "ServiceCopieConforme",
]


@pytest.fixture(scope="module")
def ontology_graph() -> Graph:
    """Ensure afi_dalila.ttl is freshly built and parsed."""
    build_ontology(TTL_PATH)
    g = Graph()
    g.parse(str(TTL_PATH), format="turtle")
    return g


def test_ontology_loads_cleanly(ontology_graph: Graph) -> None:
    """Verify afi_dalila.ttl exists and contains triples."""
    assert TTL_PATH.exists()
    assert len(ontology_graph) > 200


def test_owlrl_consistency_and_closure() -> None:
    """Run owlrl OWL 2 RL closure and assert zero contradictions."""
    is_consistent, base_count, inferred_count = validate_owl_consistency(TTL_PATH)
    assert is_consistent is True
    assert inferred_count >= base_count


@pytest.mark.parametrize("concept_family", CONCEPT_FAMILIES)
def test_nine_concept_families_sparql(ontology_graph: Graph, concept_family: str) -> None:
    """Run 9 SPARQL 1.1 queries (one per concept family) checking class, 8 langs, and instances."""
    query = f"""
    PREFIX afi: <http://afi.nat.tn/ontology/dalila#>
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

    SELECT ?instance (LANG(?clsLabel) AS ?lang)
    WHERE {{
        afi:{concept_family} rdf:type owl:Class ;
            rdfs:label ?clsLabel .
        ?instance rdf:type afi:{concept_family} .
    }}
    """
    rows = list(ontology_graph.query(query))
    assert len(rows) > 0, f"No instances or labels found for concept family {concept_family}"
    langs_found = {str(r.lang) for r in rows if r.lang}
    for expected_lang in SUPPORTED_LANGS:
        assert expected_lang in langs_found, f"Missing @{expected_lang} label on {concept_family}"


@pytest.mark.parametrize(
    ("text", "lang", "expected_local"),
    [
        ("terrain", "fr", "Lot"),
        ("plot", "en", "Lot"),
        ("أرض", "ar", "Lot"),
        ("9at3a", "tn", "Lot"),
        ("ardh", "ar-TN", "Lot"),
        ("zone industrielle", "fr", "Lieu"),
        ("subvention", "fr", "Incitation"),
        ("min7a", "tn", "Incitation"),
    ],
)
def test_multilingual_and_arabizi_resolve_concepts(
    ontology_graph: Graph, text: str, lang: str, expected_local: str
) -> None:
    """Verify resolve_concepts handles 8 languages and Tunisian Arabizi."""
    matches = resolve_concepts(text, lang=lang, graph=ontology_graph)
    assert len(matches) > 0
    local_names = [m["local_name"] for m in matches]
    assert any(expected_local in name for name in local_names)


@pytest.mark.parametrize("service_name", EIGHT_AFI_SERVICES)
def test_all_eight_afi_services(ontology_graph: Graph, service_name: str) -> None:
    """Verify all 8 AFI services have required BF22-BF24 properties."""
    details = get_service_details(service_name, graph=ontology_graph)
    assert details is not None
    assert details["requiredDocuments"]
    assert details["conditions"]
    assert details["fees"]
    assert details["depositLocation"]
    assert details["sourceUrl"] and details["sourceUrl"].startswith("https://")


def test_infer_sector_requirements(ontology_graph: Graph) -> None:
    """Verify BF20 domain reasoning links for Peche and Agroalimentaire."""
    peche = infer_sector_requirements("Peche", graph=ontology_graph)
    assert peche is not None
    org_names = {o["local_name"] for o in peche["requiredOrganismes"]}
    comm_names = {c["local_name"] for c in peche["requiredCommodites"]}
    assert "APIA" in org_names
    assert {"Port", "Assainissement"}.issubset(comm_names)

    agro = infer_sector_requirements("Agroalimentaire", graph=ontology_graph)
    assert agro is not None
    agro_orgs = {o["local_name"] for o in agro["requiredOrganismes"]}
    assert {"APIA", "APII", "ONAS"}.issubset(agro_orgs)


def test_fastapi_health_and_routers() -> None:
    """Verify FastAPI /health and all 5 /v1/* router mounts."""
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    for prefix in ("chat", "voice", "sources", "learn"):
        r = client.get(f"/v1/{prefix}/status")
        assert r.status_code == 200

    r_resolve = client.get("/v1/sparql/resolve", params={"text": "9at3a", "lang": "tn"})
    assert r_resolve.status_code == 200
    assert len(r_resolve.json()["matches"]) > 0

    r_svc = client.get("/v1/sparql/service", params={"uri": "ServiceAcquisitionLot"})
    assert r_svc.status_code == 200
    assert r_svc.json()["local_name"] == "ServiceAcquisitionLot"

    r_sec = client.get("/v1/sparql/sector", params={"uri": "Peche"})
    assert r_sec.status_code == 200
    assert r_sec.json()["local_name"] == "Peche"
