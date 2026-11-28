"""Standalone E2E mock pipeline smoke test using FastAPI TestClient."""

from __future__ import annotations

from fastapi.testclient import TestClient

from language.arabizi import normalize_to_canonical
from language.detector import detect_language
from language.guardrails import enforce_or_fallback, verify_numeric_and_tag_integrity
from main import app


def test_e2e_mock_arabizi_pipeline() -> None:
    """Run full round-trip: Arabizi input -> dialect -> SPARQL -> MariaDB mock -> guardrails."""
    client = TestClient(app)

    # 1. Input in Tunisian Arabizi
    user_input = "n7eb terrain 3000 m2 f Sfax"

    # 2. Dialect & script detection
    lang_res = detect_language(user_input)
    assert lang_res.lang == "tn"
    assert lang_res.script == "arabizi"

    # 3. Canonical normalization + SPARQL concept resolution
    canonical = normalize_to_canonical(user_input)
    assert "terrain" in canonical and "sfax" in canonical

    r_lot = client.get("/v1/sparql/resolve", params={"text": "terrain", "lang": lang_res.lang})
    assert r_lot.status_code == 200
    assert any("Lot" in m["local_name"] for m in r_lot.json()["matches"])

    r_zone = client.get("/v1/sparql/resolve", params={"text": "Sfax", "lang": lang_res.lang})
    assert r_zone.status_code == 200
    assert any("ZISfax" in m["local_name"] for m in r_zone.json()["matches"])

    # 4. Mocked MariaDB carte_v_lots row
    mock_lot = {
        "zone_tag": "[[ZONE:12:ZI Thyna]]",
        "lot_tag": "[[LOT:42:Lot 42]]",
        "surface_m2": 3000,
        "prix_m2": 45,
    }
    source_facts = (
        f"{mock_lot['zone_tag']} {mock_lot['lot_tag']} "
        f"Surface: {mock_lot['surface_m2']} m², Prix: {mock_lot['prix_m2']} DT/m²."
    )

    # 5. Simulated LLM response in Tunisian Arabizi + Numeric & Tag Lock verification
    llm_response = (
        f"Famma {mock_lot['lot_tag']} f {mock_lot['zone_tag']} : "
        f"misa7a {mock_lot['surface_m2']} m² b {mock_lot['prix_m2']} DT/m²."
    )
    report = verify_numeric_and_tag_integrity(source_facts, llm_response)
    assert "3000" in report.numbers and "45" in report.numbers
    assert len(report.tags) == 2

    final_output, used_fallback = enforce_or_fallback(
        source_facts, llm_response, fallback_template=source_facts
    )
    assert used_fallback is False
    assert "[[ZONE:12:ZI Thyna]]" in final_output
    assert "3000" in final_output and "45" in final_output


def test_e2e_all_service_endpoints() -> None:
    """Verify GET /health and all /v1/* router mounts respond cleanly."""
    client = TestClient(app)

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"
    assert r_health.json()["ontology_ready"] is True

    for path in (
        "/v1/chat/status",
        "/v1/voice/status",
        "/v1/sources/status",
        "/v1/sources/list",
        "/v1/learn/status",
        "/v1/learn/audit",
    ):
        resp = client.get(path)
        assert resp.status_code == 200, f"Endpoint {path} failed with {resp.status_code}"
