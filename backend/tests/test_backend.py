from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.numismatics.lookup import (
    evaluate_metrology,
    parse_byzantine_regnal_numeral,
    verify_regnal_year,
)

client = TestClient(app)


def test_byzantine_regnal_year_parsing_and_verification() -> None:
    assert parse_byzantine_regnal_numeral("XII") == 12
    assert parse_byzantine_regnal_numeral("ANNO Ϛ") == 6
    assert parse_byzantine_regnal_numeral("G") == 6
    assert parse_byzantine_regnal_numeral("II/II") == 4

    verified, cal, note = verify_regnal_year("Justinian I", "XII")
    assert verified is True
    assert "538/39 AD" in cal
    assert "Verified" in note

    # Impossible regnal year for Phocas (reigned 602-610 AD, max 9 years)
    verified_bad, _, note_bad = verify_regnal_year("Phocas", "XV")
    assert verified_bad is False
    assert "mismatch" in note_bad.lower()


def test_metrology_validation() -> None:
    ok = evaluate_metrology(
        denomination="AE Follis (40 Nummi, Heavy Reform)",
        ruler="Justinian I",
        metal="Bronze (AE)",
        observed_weight_g=21.8,
        observed_diameter_mm=40.5,
    )
    assert ok.status == "consistent"

    bad = evaluate_metrology(
        denomination="AV Solidus",
        ruler="Heraclius",
        metal="Gold (AV)",
        observed_weight_g=3.45,
        observed_diameter_mm=21.0,
    )
    assert bad.status == "discrepant"


def test_health_providers_and_samples_endpoints() -> None:
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_prov = client.get("/api/providers")
    assert r_prov.status_code == 200
    prov_ids = {p["id"] for p in r_prov.json()["providers"]}
    assert {"demo", "gemini", "openai", "anthropic"}.issubset(prov_ids)

    r_samples = client.get("/api/samples")
    assert r_samples.status_code == 200
    assert len(r_samples.json()) == 3


def test_detect_and_analyze_justinian_pair_verified() -> None:
    det = client.post("/api/samples/justinian-follis-pair/detect")
    assert det.status_code == 200
    payload = det.json()
    assert len(payload["regions"]) == 2
    assert len(payload["suggested_groups"]) == 1
    roles = [r["guessed_role"] for r in payload["regions"]]
    assert roles == ["obverse", "reverse"]

    samples = {s["id"]: s for s in client.get("/api/samples").json()}
    spec = samples["justinian-follis-pair"]

    analyze_res = client.post(
        "/api/analyze",
        json={
            "provider": "demo",
            "enable_nomisma_lookup": False,
            "groups": [
                {
                    "group_id": "coin-1",
                    "label": "Coin 1",
                    "regions": [
                        {
                            "region_id": r["region_id"],
                            "source_filename": r["source_filename"],
                            "role": r["guessed_role"],
                            "crop_data_url": r["crop_data_url"],
                            "shape_profile": r["shape_profile"],
                            "dominant_metal_hint": r["dominant_metal_hint"],
                            "sharpness_score": r["sharpness_score"],
                        }
                        for r in payload["regions"]
                    ],
                    "physical_specs": spec["default_specs"],
                    "seller_listing": spec["default_listing"],
                }
            ],
        },
    )
    assert analyze_res.status_code == 200
    report = analyze_res.json()["reports"][0]
    assert report["attribution"]["ruler"] == "Justinian I"
    assert report["attribution"]["regnal_year_verified"] is True
    assert report["metrology"]["status"] == "consistent"
    assert report["authenticity"]["risk_level"] == "low"
    assert report["seller_verification"]["overall_status"] == "verified"
    assert len(report["reference_matches"]) >= 1


def test_detect_and_analyze_suspect_forgery_flags_ebay_mismatch() -> None:
    det = client.post("/api/samples/suspect-cast-solidus/detect")
    assert det.status_code == 200
    payload = det.json()
    assert len(payload["regions"]) == 2

    samples = {s["id"]: s for s in client.get("/api/samples").json()}
    spec = samples["suspect-cast-solidus"]

    analyze_res = client.post(
        "/api/analyze",
        json={
            "provider": "demo",
            "enable_nomisma_lookup": False,
            "groups": [
                {
                    "group_id": "coin-1",
                    "label": "Coin 1",
                    "regions": [
                        {
                            "region_id": r["region_id"],
                            "source_filename": r["source_filename"],
                            "role": r["guessed_role"],
                            "crop_data_url": r["crop_data_url"],
                            "shape_profile": r["shape_profile"],
                            "dominant_metal_hint": r["dominant_metal_hint"],
                            "sharpness_score": r["sharpness_score"],
                        }
                        for r in payload["regions"]
                    ],
                    "physical_specs": spec["default_specs"],
                    "seller_listing": spec["default_listing"],
                }
            ],
        },
    )
    assert analyze_res.status_code == 200
    report = analyze_res.json()["reports"][0]
    assert report["authenticity"]["risk_level"] == "high"
    assert report["metrology"]["status"] == "discrepant"
    assert report["seller_verification"]["overall_status"] == "high_risk"


def test_detect_multi_coin_lot_splits_into_three_groups() -> None:
    det = client.post("/api/samples/byzantine-lot-trio/detect")
    assert det.status_code == 200
    payload = det.json()
    assert len(payload["regions"]) == 3
    assert len(payload["suggested_groups"]) == 3


def test_catalog_search_and_regnal_calculator() -> None:
    res = client.get("/api/catalog/search", params={"q": "CON", "regnal_year": "XII", "ruler": "Justinian I"})
    assert res.status_code == 200
    body = res.json()
    assert len(body["mints"]) >= 1
    assert body["regnal_conversion"]["verified"] is True
    assert "538/39 AD" in body["regnal_conversion"]["calendar_year"]
