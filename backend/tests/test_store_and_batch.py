from __future__ import annotations

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.store import sqlite_store

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_sqlite_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Use a clean temporary SQLite database per test so runs are deterministic."""
    db_file = tmp_path / "test_checks.db"
    monkeypatch.setenv("DB_PATH", str(db_file))
    get_settings.cache_clear()
    sqlite_store._STORE_SINGLETON = None
    yield db_file
    get_settings.cache_clear()
    sqlite_store._STORE_SINGLETON = None


def test_batch_deduplication_next_auctions_and_newest_listings() -> None:
    # Batch 1: analyze 2 soonest-ending Byzantine auctions
    r1 = client.post(
        "/api/batch/run",
        json={
            "mode": "ending_auctions",
            "batch_size": 2,
            "query": "byzantine coin",
            "skip_checked": True,
            "provider": "demo",
            "enable_nomisma_lookup": False,
            "ebay_credentials": {"use_demo_fixtures": True},
        },
    )
    assert r1.status_code == 200
    j1 = r1.json()
    assert j1["status"] == "completed"
    assert j1["newly_analyzed"] == 2
    assert j1["skipped_cached"] == 0
    first_two_keys = {o["listing_key"] for o in j1["outcomes"] if o["status"] == "analyzed"}
    assert len(first_two_keys) == 2

    # Batch 2: requesting next 2 auctions skips the first 2 cached auctions and analyzes the next 2!
    r2 = client.post(
        "/api/batch/run",
        json={
            "mode": "ending_auctions",
            "batch_size": 2,
            "query": "byzantine coin",
            "skip_checked": True,
            "provider": "demo",
            "enable_nomisma_lookup": False,
            "ebay_credentials": {"use_demo_fixtures": True},
        },
    )
    assert r2.status_code == 200
    j2 = r2.json()
    assert j2["status"] == "completed"
    assert j2["skipped_cached"] == 2
    assert j2["newly_analyzed"] == 2
    next_two_keys = {o["listing_key"] for o in j2["outcomes"] if o["status"] == "analyzed"}
    assert first_two_keys.isdisjoint(next_two_keys)

    # Batch 3: newest listings mode (up to 50) skips the 4 already-checked auctions and analyzes remaining 2!
    r3 = client.post(
        "/api/batch/run",
        json={
            "mode": "newest_listings",
            "batch_size": 50,
            "query": "byzantine coin",
            "skip_checked": True,
            "provider": "demo",
            "enable_nomisma_lookup": False,
            "ebay_credentials": {"use_demo_fixtures": True},
        },
    )
    assert r3.status_code == 200
    j3 = r3.json()
    assert j3["status"] == "completed"
    assert j3["skipped_cached"] == 4
    assert j3["newly_analyzed"] == 2

    # Verify /api/checks returns all 6 persisted outcomes ordered by auction end time
    hist_end = client.get("/api/checks", params={"sort_by": "item_end_date", "order": "asc"})
    assert hist_end.status_code == 200
    body = hist_end.json()
    assert body["total"] == 6
    assert body["stats"]["total_checked"] == 6
    assert body["stats"]["auctions_count"] == 5
    end_dates = [it["item_end_date"] for it in body["items"]]
    assert end_dates == sorted(end_dates)

    # Verify ordering by listing creation date (newest first)
    hist_created = client.get("/api/checks", params={"sort_by": "item_creation_date", "order": "desc"})
    assert hist_created.status_code == 200
    created_dates = [it["item_creation_date"] for it in hist_created.json()["items"]]
    assert created_dates == sorted(created_dates, reverse=True)

    # Verify /api/ebay/search annotates cached outcomes
    search_res = client.post(
        "/api/ebay/search",
        json={
            "query": "byzantine coin",
            "credentials": {"use_demo_fixtures": True},
        },
    )
    assert search_res.status_code == 200
    assert all(it["already_checked"] is True for it in search_res.json()["items"])

    # Verify retrieving a full cached dossier & deleting it
    sample_key = next(iter(first_two_keys))
    detail = client.get(f"/api/checks/{sample_key}")
    assert detail.status_code == 200
    assert len(detail.json()["reports"]) >= 1

    deleted = client.delete(f"/api/checks/{sample_key}")
    assert deleted.status_code == 200
    assert client.get(f"/api/checks/{sample_key}").status_code == 404


def test_single_listing_analyze_auto_saves_to_store() -> None:
    fetched = client.post(
        "/api/ebay/fetch-item",
        json={
            "url_or_item_id": "https://www.ebay.com/itm/395812044163",
            "credentials": {"use_demo_fixtures": True},
        },
    ).json()

    res = client.post(
        "/api/analyze",
        json={
            "provider": "demo",
            "enable_nomisma_lookup": False,
            "ebay_item_context": {"mode": fetched["mode"], "item": fetched["item"]},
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
                        for r in fetched["detection"]["regions"]
                    ],
                    "physical_specs": fetched["physical_specs"],
                    "seller_listing": fetched["seller_listing"],
                }
            ],
        },
    )
    assert res.status_code == 200

    cached = client.get("/api/checks/395812044163")
    assert cached.status_code == 200
    assert cached.json()["primary_ruler"] == "Justinian I"
    assert cached.json()["seller_status"] == "verified"


def test_custom_search_query_and_exclude_keywords_filtering() -> None:
    # Filter to Justinian follis, excluding Nicomedia / Justin II and setting max price $350
    res = client.post(
        "/api/ebay/search",
        json={
            "query": "Justinian follis",
            "exclude_keywords": "Nicomedia, lot",
            "max_price_usd": 350,
            "credentials": {"use_demo_fixtures": True},
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert "-nicomedia" in body["query"]
    assert len(body["items"]) == 2
    assert all("Justinian" in it["title"] and it["price_usd"] <= 350 for it in body["items"])

    # Run batch with the exact same custom query + exclude_keywords
    batch = client.post(
        "/api/batch/run",
        json={
            "mode": "newest_listings",
            "batch_size": 10,
            "query": "solidus",
            "exclude_keywords": "lot",
            "provider": "demo",
            "enable_nomisma_lookup": False,
            "ebay_credentials": {"use_demo_fixtures": True},
        },
    )
    assert batch.status_code == 200
    jb = batch.json()
    assert jb["newly_analyzed"] == 2
    assert all("Lot" not in o["title"] for o in jb["outcomes"])
