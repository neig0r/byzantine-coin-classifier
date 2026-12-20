from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.schemas.ebay import EbayListingSummary

"""Offline eBay Byzantine listing fixtures backed by local high-resolution specimen photos.
Includes upcoming auctions with realistic end times and newly listed Buy-It-Now offers
so both 'Next Auctions (by end time)' and 'Newest Listings' batch flows can be tested offline.
"""


def _iso_offset(*, hours: float = 0.0) -> str:
    dt = datetime.now(timezone.utc) + timedelta(hours=hours)
    return dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_demo_ebay_fixtures() -> list[dict]:
    return [
        {
            "summary": EbayListingSummary(
                item_id="v1|395812044163|0",
                legacy_item_id="395812044163",
                title="Byzantine Empire Justinian I AE Follis ANNO XII 538/9 AD Constantinople CON SB 163 21.8g",
                price_usd=295.0,
                currency="USD",
                item_web_url="https://www.ebay.com/itm/395812044163",
                thumbnail_url="/api/samples/justinian-follis-pair/image",
                image_urls=["/api/samples/justinian-follis-pair/image"],
                seller_username="levant_numismatics",
                seller_feedback_pct=99.8,
                seller_feedback_score=4120,
                buying_options=["AUCTION", "FIXED_PRICE"],
                condition="Uncertified Ancient",
                location="Athens, Greece",
                item_end_date=_iso_offset(hours=1.5),
                item_creation_date=_iso_offset(hours=-18.0),
                is_demo_fixture=True,
            ),
            "sample_filename": "justinian_follis_pair.jpg",
            "localized_aspects": {
                "Historical Period": "Byzantine (300-1400 AD)",
                "Ruler": "Justinian I",
                "Denomination": "Follis (40 Nummi)",
                "Composition": "Bronze",
                "Year": "538/9 AD (ANNO XII)",
                "Mint": "Constantinople (CON)",
                "Reference": "SB 163 / DOC 37a",
                "Weight": "21.8 g",
                "Diameter": "40.5 mm",
            },
            "description": (
                "Authentic heavy-module bronze follis of Emperor Justinian I (527-565 AD), "
                "struck at Constantinople, Officina A, Regnal Year XII (538/9 AD). "
                "Weight: 21.8g, Diameter: 40.5mm, Die Axis: 6h. Sear Byzantine 163. "
                "Guaranteed genuine ancient coin with attractive dark brown patina."
            ),
        },
        {
            "summary": EbayListingSummary(
                item_id="v1|286401992738|0",
                legacy_item_id="286401992738",
                title="RARE AUTHENTIC Byzantine Gold Solidus Heraclius SB 738 CONOB 3.68g Guaranteed Genuine!",
                price_usd=890.0,
                currency="USD",
                item_web_url="https://www.ebay.com/itm/286401992738",
                thumbnail_url="/api/samples/suspect-cast-solidus/image",
                image_urls=["/api/samples/suspect-cast-solidus/image"],
                seller_username="estate_treasures_deals99",
                seller_feedback_pct=94.2,
                seller_feedback_score=63,
                buying_options=["AUCTION"],
                condition="Estate Find",
                location="Sofia, Bulgaria",
                item_end_date=_iso_offset(hours=3.5),
                item_creation_date=_iso_offset(hours=-1.2),
                is_demo_fixture=True,
            ),
            "sample_filename": "suspect_cast_solidus.jpg",
            "localized_aspects": {
                "Historical Period": "Byzantine (300-1400 AD)",
                "Ruler": "Heraclius",
                "Denomination": "Solidus",
                "Composition": "Gold",
                "Mint": "Constantinople (CONOB)",
                "Reference": "SB 738",
                "Weight": "3.68 g",
                "Diameter": "21.2 mm",
            },
            "description": (
                "RARE estate find genuine ancient gold solidus of Heraclius, Constantinople mint CONOB, "
                "3.68 grams, 21.2mm diameter. No returns, sold from private collection. Museum piece!"
            ),
        },
        {
            "summary": EbayListingSummary(
                item_id="v1|176290518804|0",
                legacy_item_id="176290518804",
                title="Lot of 3 Ancient Byzantine Coins — Gold Solidus + Cup Coin Trachy + Bronze Half Follis",
                price_usd=780.0,
                currency="USD",
                item_web_url="https://www.ebay.com/itm/176290518804",
                thumbnail_url="/api/samples/byzantine_lot_coins.jpg".replace("/api/samples/byzantine_lot_coins.jpg", "/api/samples/byzantine-lot-trio/image"),
                image_urls=["/api/samples/byzantine-lot-trio/image"],
                seller_username="aegean_collector_lots",
                seller_feedback_pct=99.1,
                seller_feedback_score=845,
                buying_options=["AUCTION"],
                condition="Unattributed Lot",
                location="Munich, Germany",
                item_end_date=_iso_offset(hours=7.0),
                item_creation_date=_iso_offset(hours=-4.5),
                is_demo_fixture=True,
            ),
            "sample_filename": "byzantine_lot_coins.jpg",
            "localized_aspects": {
                "Historical Period": "Byzantine (300-1400 AD)",
                "Lot": "Yes (3 Coins)",
                "Composition": "Gold, Billon, Bronze",
            },
            "description": (
                "Unattributed estate group lot of 3 ancient Byzantine coins: one gold solidus, "
                "one cup-shaped scyphate billon trachy, and one bronze half-follis with large K. "
                "Single-side photograph only, sold as-is."
            ),
        },
        {
            "summary": EbayListingSummary(
                item_id="v1|395812099901|0",
                legacy_item_id="395812099901",
                title="Byzantine Justin II AE Follis Nicomedia Mint Year XV SB 369 — HUGE 40mm Bronze",
                price_usd=420.0,
                currency="USD",
                item_web_url="https://www.ebay.com/itm/395812099901",
                thumbnail_url="/api/samples/justinian-follis-pair/image",
                image_urls=["/api/samples/justinian-follis-pair/image"],
                seller_username="quickflip_antiques",
                seller_feedback_pct=97.6,
                seller_feedback_score=312,
                buying_options=["AUCTION"],
                condition="Used",
                location="New Jersey, US",
                item_end_date=_iso_offset(hours=14.0),
                item_creation_date=_iso_offset(hours=-0.4),
                is_demo_fixture=True,
            ),
            "sample_filename": "justinian_follis_pair.jpg",
            "localized_aspects": {
                "Historical Period": "Byzantine (300-1400 AD)",
                "Ruler": "Justin II",
                "Denomination": "Follis",
                "Mint": "Nicomedia",
                "Year": "Year XV",
                "Reference": "SB 369",
                "Weight": "21.8 g",
                "Diameter": "40.5 mm",
            },
            "description": (
                "Large 40.5mm, 21.8g Byzantine bronze follis attributed as Justin II from Nicomedia mint (SB 369). "
                "Deliberate misattribution test fixture: photo actually shows Justinian I Constantinople ANNO XII SB 163!"
            ),
        },
        {
            "summary": EbayListingSummary(
                item_id="v1|405190882311|0",
                legacy_item_id="405190882311",
                title="Byzantine Justinian I Heavy Follis Year XII CON Officina A SB 163 — Low Buy It Now!",
                price_usd=165.0,
                currency="USD",
                item_web_url="https://www.ebay.com/itm/405190882311",
                thumbnail_url="/api/samples/justinian-follis-pair/image",
                image_urls=["/api/samples/justinian-follis-pair/image"],
                seller_username="balkan_hoard_finds",
                seller_feedback_pct=99.4,
                seller_feedback_score=1280,
                buying_options=["FIXED_PRICE"],
                condition="Uncertified Ancient",
                location="Vienna, Austria",
                item_end_date=_iso_offset(hours=120.0),
                item_creation_date=_iso_offset(hours=-0.15),
                is_demo_fixture=True,
            ),
            "sample_filename": "justinian_follis_pair.jpg",
            "localized_aspects": {
                "Historical Period": "Byzantine (300-1400 AD)",
                "Ruler": "Justinian I",
                "Denomination": "Follis",
                "Mint": "Constantinople",
                "Year": "538/9 AD (ANNO XII)",
                "Reference": "SB 163",
                "Weight": "22.1 g",
                "Diameter": "41.0 mm",
            },
            "description": (
                "Justinian I Year XII Constantinople heavy bronze follis, 22.1g, 41.0mm, Officina A, SB 163. "
                "Priced for quick sale from private European cabinet."
            ),
        },
        {
            "summary": EbayListingSummary(
                item_id="v1|286401999102|0",
                legacy_item_id="286401999102",
                title="Byzantine Gold Solidus Constans II CONOB 3.74g — No Reserve Auction!",
                price_usd=540.0,
                currency="USD",
                item_web_url="https://www.ebay.com/itm/286401999102",
                thumbnail_url="/api/samples/suspect-cast-solidus/image",
                image_urls=["/api/samples/suspect-cast-solidus/image"],
                seller_username="ancient_vault_outlet",
                seller_feedback_pct=96.1,
                seller_feedback_score=198,
                buying_options=["AUCTION"],
                condition="Estate Find",
                location="Istanbul, Turkey",
                item_end_date=_iso_offset(hours=26.0),
                item_creation_date=_iso_offset(hours=-2.8),
                is_demo_fixture=True,
            ),
            "sample_filename": "suspect_cast_solidus.jpg",
            "localized_aspects": {
                "Historical Period": "Byzantine (300-1400 AD)",
                "Ruler": "Constans II",
                "Denomination": "Solidus",
                "Composition": "Gold",
                "Mint": "Constantinople (CONOB)",
                "Reference": "SB 956",
                "Weight": "3.74 g",
                "Diameter": "20.9 mm",
            },
            "description": (
                "No reserve auction! Gold solidus of Constans II CONOB, weight 3.74g, 20.9mm. "
                "Sold as shown in white plastic tray."
            ),
        },
    ]
