from __future__ import annotations

from app.schemas.ebay import EbayListingSummary

"""Offline eBay Byzantine listing fixtures backed by local high-resolution specimen photos.
Used automatically when eBay API credentials are not configured or when 'Demo Fixtures' mode is selected.
"""

DEMO_EBAY_FIXTURES: list[dict] = [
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
            buying_options=["FIXED_PRICE", "BEST_OFFER"],
            condition="Uncertified Ancient",
            location="Athens, Greece",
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
            buying_options=["FIXED_PRICE"],
            condition="Estate Find",
            location="Sofia, Bulgaria",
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
            thumbnail_url="/api/samples/byzantine-lot-trio/image",
            image_urls=["/api/samples/byzantine-lot-trio/image"],
            seller_username="aegean_collector_lots",
            seller_feedback_pct=99.1,
            seller_feedback_score=845,
            buying_options=["AUCTION", "FIXED_PRICE"],
            condition="Unattributed Lot",
            location="Munich, Germany",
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
            buying_options=["FIXED_PRICE"],
            condition="Used",
            location="New Jersey, US",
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
]
