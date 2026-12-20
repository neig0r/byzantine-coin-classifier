from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.ebay.client import (
    _infer_ebay_env,
    extract_numismatic_listing_fields,
    parse_ebay_item_identifier,
)
from app.main import app

client = TestClient(app)


def test_infer_ebay_env_from_keyset() -> None:
    assert _infer_ebay_env("MyApp-CoinApp-SBX-1234", "SBX-abcd", "production") == "sandbox"
    assert _infer_ebay_env("MyApp-CoinApp-PRD-1234", "PRD-abcd", "sandbox") == "production"
    assert _infer_ebay_env("custom-id", "custom-sec", "sandbox") == "sandbox"


def test_parse_ebay_item_identifier_formats() -> None:
    assert parse_ebay_item_identifier("https://www.ebay.com/itm/395812044163") == (
        "legacy",
        "395812044163",
    )
    assert parse_ebay_item_identifier(
        "https://www.ebay.de/itm/Byzantine-Justinian-Follis/395812044163?hash=item5c2"
    ) == ("legacy", "395812044163")
    assert parse_ebay_item_identifier("v1|286401992738|0") == (
        "restful",
        "v1|286401992738|0",
    )
    assert parse_ebay_item_identifier("176290518804") == ("legacy", "176290518804")

    with pytest.raises(ValueError):
        parse_ebay_item_identifier("https://example.com/not-an-ebay-item")


def test_extract_numismatic_listing_fields_from_html_and_aspects() -> None:
    seller_listing, specs, excerpt = extract_numismatic_listing_fields(
        title="Byzantine Justinian I AE Follis ANNO XII CON SB 163",
        description_html="<p>Weight: <b>21.8g</b>, Diameter: 40.5 mm, Die Axis: 6h. Authentic bronze coin.</p>",
        localized_aspects={"Ruler": "Justinian I", "Mint": "Constantinople"},
        asking_price_usd=295.0,
        item_web_url="https://www.ebay.com/itm/395812044163",
        seller_username="levant_numismatics",
        seller_feedback_pct=99.8,
    )
    assert seller_listing.stated_ruler == "Justinian I"
    assert seller_listing.stated_mint == "Constantinople"
    assert seller_listing.stated_reference == "SB 163"
    assert specs.weight_g == 21.8
    assert specs.diameter_mm == 40.5
    assert specs.die_axis_hours == 6
    assert "<b>" not in excerpt


def test_ebay_status_and_search_demo_fixtures() -> None:
    status = client.get("/api/ebay/status")
    assert status.status_code == 200
    body = status.json()
    assert body["mode"] in ("live", "demo_fixtures")

    search = client.post(
        "/api/ebay/search",
        json={
            "query": "byzantine coin",
            "sort": "price",
            "limit": 10,
            "credentials": {"use_demo_fixtures": True},
        },
    )
    assert search.status_code == 200
    sbody = search.json()
    assert sbody["mode"] == "demo_fixtures"
    assert len(sbody["items"]) == 4
    prices = [i["price_usd"] for i in sbody["items"]]
    assert prices == sorted(prices)


def test_ebay_fetch_misattributed_listing_and_audit_end_to_end() -> None:
    # Fixture 395812099901 claims Justin II / Nicomedia / SB 369, but photo is Justinian I / Constantinople / SB 163
    fetched = client.post(
        "/api/ebay/fetch-item",
        json={
            "url_or_item_id": "https://www.ebay.com/itm/395812099901",
            "credentials": {"use_demo_fixtures": True},
        },
    )
    assert fetched.status_code == 200
    payload = fetched.json()
    assert payload["item"]["legacy_item_id"] == "395812099901"
    assert payload["seller_listing"]["stated_ruler"] == "Justin II"
    assert payload["seller_listing"]["stated_mint"] == "Nicomedia"
    assert payload["physical_specs"]["weight_g"] == 21.8
    assert len(payload["detection"]["regions"]) == 2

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
                        for r in payload["detection"]["regions"]
                    ],
                    "physical_specs": payload["physical_specs"],
                    "seller_listing": payload["seller_listing"],
                }
            ],
        },
    )
    assert analyze_res.status_code == 200
    report = analyze_res.json()["reports"][0]
    assert report["attribution"]["ruler"] == "Justinian I"
    assert report["seller_verification"]["overall_status"] == "misattributed"
    mismatched_fields = {
        c["field"]
        for c in report["seller_verification"]["checks"]
        if c["status"] == "mismatch"
    }
    assert "Ruler / Emperor" in mismatched_fields
    assert "Mint / Mintmark" in mismatched_fields
    assert "Catalog Reference" in mismatched_fields
