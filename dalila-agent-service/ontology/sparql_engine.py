"""SPARQL 1.1 query engine and OWL 2 RL validator for afi_dalila.ttl."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import owlrl
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import OWL, RDF

AFI_NS = "http://afi.nat.tn/ontology/dalila#"
AFI = Namespace(AFI_NS)
DEFAULT_TTL_PATH = Path(__file__).resolve().parent / "afi_dalila.ttl"

LANG_ALIAS: dict[str, str] = {
    "tn": "ar-TN",
    "dz": "ar-DZ",
    "ly": "ar-LY",
    "ar-tn": "ar-TN",
    "ar-dz": "ar-DZ",
    "ar-ly": "ar-LY",
}


def _normalize_uri(uri_or_name: str) -> URIRef:
    """Resolve a full URI, prefixed afi:Name, or bare local name to a URIRef."""
    if uri_or_name.startswith("http://") or uri_or_name.startswith("https://"):
        return URIRef(uri_or_name)
    if uri_or_name.startswith("afi:"):
        return AFI[uri_or_name.split(":", 1)[1]]
    return AFI[uri_or_name]


def _normalize_lang(lang: str | None) -> str | None:
    if not lang:
        return None
    low = lang.strip().lower()
    return LANG_ALIAS.get(low, lang.strip())


@lru_cache(maxsize=2)
def load_ontology(ttl_path: Path = DEFAULT_TTL_PATH, apply_reasoning: bool = False) -> Graph:
    """Load afi_dalila.ttl into an rdflib Graph, optionally applying OWL 2 RL closure."""
    g = Graph()
    g.parse(str(ttl_path), format="turtle")
    if apply_reasoning:
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g


def validate_owl_consistency(ttl_path: Path = DEFAULT_TTL_PATH) -> tuple[bool, int, int]:
    """Run OWL 2 RL closure and verify no owl:Nothing contradictions exist."""
    g = Graph()
    g.parse(str(ttl_path), format="turtle")
    base_count = len(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    inferred_count = len(g)
    nothing_instances = list(g.subjects(RDF.type, OWL.Nothing))
    return (len(nothing_instances) == 0, base_count, inferred_count)


def resolve_concepts(
    text: str,
    lang: str | None = None,
    graph: Graph | None = None,
) -> list[dict[str, Any]]:
    """Resolve multilingual or Arabizi text into matching ontology concepts via SPARQL 1.1."""
    g = graph or load_ontology()
    target_lang = _normalize_lang(lang)
    query_lower = text.strip().lower()
    tokens = [t for t in re.split(r"[\s,.;:!?/'\"()]+", query_lower) if len(t) >= 2]

    sparql = """
    PREFIX afi: <http://afi.nat.tn/ontology/dalila#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

    SELECT ?concept ?type ?label (LANG(?label) AS ?lblLang)
    WHERE {
        ?concept (rdfs:label|skos:altLabel) ?label .
        OPTIONAL { ?concept rdf:type ?type . }
        FILTER(STRSTARTS(STR(?concept), "http://afi.nat.tn/ontology/dalila#"))
    }
    """

    candidates: dict[str, dict[str, Any]] = {}
    for row in g.query(sparql):
        uri_str = str(row.concept)
        label_str = str(row.label)
        label_low = label_str.lower()
        lbl_lang = str(row.lblLang) if row.lblLang else ""

        score = 0
        if label_low == query_lower:
            score = 100
        elif query_lower in label_low or label_low in query_lower:
            score = 80
        else:
            matched_tokens = sum(1 for tok in tokens if tok in label_low)
            if matched_tokens > 0:
                score = 40 + min(30, matched_tokens * 15)

        if score == 0:
            continue

        if target_lang and lbl_lang.lower() == target_lang.lower():
            score += 15

        entry = candidates.get(uri_str)
        type_str = str(row.type) if row.type else None
        if entry is None:
            candidates[uri_str] = {
                "uri": uri_str,
                "local_name": uri_str.split("#")[-1],
                "rdf_types": [type_str] if type_str else [],
                "matched_label": label_str,
                "matched_lang": lbl_lang,
                "score": score,
            }
        else:
            if type_str and type_str not in entry["rdf_types"]:
                entry["rdf_types"].append(type_str)
            if score > entry["score"]:
                entry["score"] = score
                entry["matched_label"] = label_str
                entry["matched_lang"] = lbl_lang

    return sorted(candidates.values(), key=lambda x: x["score"], reverse=True)


def get_service_details(service_uri: str, graph: Graph | None = None) -> dict[str, Any] | None:
    """Query all BF22-BF24 metadata for a given ServiceAFI URI or local name."""
    g = graph or load_ontology()
    target = _normalize_uri(service_uri)

    sparql = """
    PREFIX afi: <http://afi.nat.tn/ontology/dalila#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>

    SELECT ?docs ?conds ?fees ?loc ?url
    WHERE {
        ?svc rdf:type afi:ServiceAFI .
        OPTIONAL { ?svc afi:requiredDocuments ?docs . }
        OPTIONAL { ?svc afi:conditions ?conds . }
        OPTIONAL { ?svc afi:fees ?fees . }
        OPTIONAL { ?svc afi:depositLocation ?loc . }
        OPTIONAL { ?svc afi:sourceUrl ?url . }
    }
    """
    rows = list(g.query(sparql, initBindings={"svc": target}))
    if not rows:
        return None

    row = rows[0]
    labels = {
        str(lbl.language): str(lbl)
        for lbl in g.objects(target, URIRef("http://www.w3.org/2000/01/rdf-schema#label"))
        if getattr(lbl, "language", None)
    }

    demarches = [
        str(d).split("#")[-1]
        for d in g.objects(target, AFI.involvesDemarche)
    ]
    handled_by = [
        str(o).split("#")[-1]
        for o in g.objects(target, AFI.handledByOrganisme)
    ]

    return {
        "uri": str(target),
        "local_name": str(target).split("#")[-1],
        "labels": labels,
        "requiredDocuments": str(row.docs) if row.docs else None,
        "conditions": str(row.conds) if row.conds else None,
        "fees": str(row.fees) if row.fees else None,
        "depositLocation": str(row.loc) if row.loc else None,
        "sourceUrl": str(row.url) if row.url else None,
        "demarches": sorted(demarches),
        "handledBy": sorted(handled_by),
    }


def infer_sector_requirements(sector_uri: str, graph: Graph | None = None) -> dict[str, Any] | None:
    """Infer required Organismes, Commodites, and eligible Incitations for a SecteurActivite."""
    g = graph or load_ontology()
    target = _normalize_uri(sector_uri)

    exists_q = """
    PREFIX afi: <http://afi.nat.tn/ontology/dalila#>
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
    ASK { ?sec rdf:type afi:SecteurActivite . }
    """
    if not bool(g.query(exists_q, initBindings={"sec": target})):
        return None

    def _query_related(prop: URIRef) -> list[dict[str, str]]:
        q = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT ?rel (SAMPLE(?lbl) AS ?frLabel)
        WHERE {
            ?sec ?prop ?rel .
            OPTIONAL { ?rel rdfs:label ?lbl . FILTER(LANG(?lbl) = "fr") }
        }
        GROUP BY ?rel
        """
        results = []
        for r in g.query(q, initBindings={"sec": target, "prop": prop}):
            uri_s = str(r.rel)
            results.append({
                "uri": uri_s,
                "local_name": uri_s.split("#")[-1],
                "label_fr": str(r.frLabel) if r.frLabel else uri_s.split("#")[-1],
            })
        return sorted(results, key=lambda item: item["local_name"])

    labels = {
        str(lbl.language): str(lbl)
        for lbl in g.objects(target, URIRef("http://www.w3.org/2000/01/rdf-schema#label"))
        if getattr(lbl, "language", None)
    }

    return {
        "uri": str(target),
        "local_name": str(target).split("#")[-1],
        "labels": labels,
        "requiredOrganismes": _query_related(AFI.requiresOrganisme),
        "requiredCommodites": _query_related(AFI.requiresCommodite),
        "eligibleIncitations": _query_related(AFI.eligibleForIncitation),
    }
