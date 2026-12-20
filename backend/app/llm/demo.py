from __future__ import annotations

from typing import Any

from app.llm.base import VisionProvider
from app.schemas.coin import CoinGroupAnalysisInput


class DemoVisionProvider(VisionProvider):
    """Offline demonstration provider that produces historically accurate Byzantine dossiers
    for bundled specimens and optical-heuristic previews for custom user photos without requiring an API key.
    """

    provider_id = "demo"
    model_name = "numisma-demo-offline-v1"

    async def analyze_coin(self, group: CoinGroupAnalysisInput) -> dict[str, Any]:
        filenames = " ".join(r.source_filename.lower() for r in group.regions)
        metals = " ".join(r.dominant_metal_hint.lower() for r in group.regions)
        shapes = " ".join(r.shape_profile.lower() for r in group.regions)
        label_low = group.label.lower()

        # Specimen 1: Justinian I heavy reform follis pair
        if "justinian" in filenames or "follis_pair" in filenames:
            return {
                "summary_headline": "Justinian I Heavy Reform AE Follis — Constantinople, Regnal Year XII (538/9 AD), Officina A",
                "attribution": {
                    "civilization": "Byzantine Empire",
                    "is_byzantine": True,
                    "era": "Justinianic Dynasty (527–565 AD)",
                    "ruler": "Justinian I",
                    "ruler_reign": "527–565 AD",
                    "denomination": "AE Follis (40 Nummi, Heavy Reform)",
                    "metal": "Bronze / Copper (AE)",
                    "mint": "Constantinople",
                    "mintmark": "CON",
                    "officina": "A (1st workshop)",
                    "regnal_year_raw": "XII",
                    "mint_year_range": "538/9 AD",
                    "flan_type": "Broad heavy hammered bronze flan (post-538 reform module)",
                    "obverse_description": "Helmeted and cuirassed facing bust of Justinian I, holding globus cruciger in right hand and shield decorated with horseman motif on left shoulder; cross in right field.",
                    "obverse_legend": "DN IVSTIN-IANVS PP AVG",
                    "reverse_description": "Large capital M (40 nummi), cross above, ANNO vertically to left, XII to right, officina letter A beneath, CON in exergue.",
                    "reverse_legend": "ANNO / XII / M / A / CON",
                    "catalog_references": [
                        {"system": "SB", "code": "SB 163", "notes": "Constantinople dated facing-bust follis"},
                        {"system": "DOC", "code": "DOC 37a", "notes": "Regnal Year XII (538/9 AD), Officina A"},
                        {"system": "MIB", "code": "MIB 95a", "notes": "Hahn Year 12 reform issue"},
                    ],
                    "confidence": 94,
                    "reasoning_summary": "Crisp facing helmeted bust with 'DN IVSTIN-IANVS PP AVG' paired with the iconic Year XII (538/9 AD) large-module M reverse, officina A, and CON exergue. Year XII marks the inaugural year of Justinian's monumental copper reform.",
                    "alternative_attributions": [
                        {
                            "ruler": "Justinian I (Nicomedia Mint)",
                            "denomination": "AE Follis (SB 201)",
                            "reference": "SB 201",
                            "likelihood_note": "Ruled out by clear CON exergue mintmark.",
                        }
                    ],
                },
                "authenticity": {
                    "risk_level": "low",
                    "risk_score": 14,
                    "verdict_label": "Consistent with Authentic Struck Coin",
                    "summary": "Natural struck metal flow, crisp beaded borders, minor authentic flan edge splits, and uneven dark brown patina with earthen highlights are consistent with a genuine 6th-century hammered bronze follis.",
                    "signals": [
                        {"indicator": "Surface & Patina", "severity": "pass", "detail": "Coherent dark brown copper patina with organic earthen recesses; no casting pits or glassy air bubbles detected."},
                        {"indicator": "Lettering & Epigraphy", "severity": "pass", "detail": "Sharp serifed Latin epigraphy ('DN IVSTIN-IANVS PP AVG' and 'ANNO XII') matching 538/9 AD Constantinople die engravers."},
                        {"indicator": "Flan Fabric & Rim", "severity": "pass", "detail": "Subtle radial flan cracks and irregular hammered edge profile typical of heavy Justinianic bronze strikes."},
                    ],
                },
                "rarity_valuation": {
                    "rarity_tier": "Scarce",
                    "uniqueness_notes": "While Justinian folles are widely collected, inaugural Year XII (538/9 AD) heavy-module specimens in sharp, uncorroded condition with full legends and clear CON/A marks carry strong collector demand.",
                    "estimated_grade": "gVF – EF (Good Very Fine to Extremely Fine)",
                    "market_value_usd_low": 220,
                    "market_value_usd_high": 480,
                    "valuation_factors": [
                        "First year (ANNO XII) of the historic 538 AD reform",
                        "Complete obverse and reverse legends with bold portrait",
                        "Attractive untouched brown patina without bronze disease",
                    ],
                },
                "collector_takeaways": [
                    "Year XII (538/9 AD) is the landmark first year of dated Byzantine bronze coinage—expect weights near 20–23 g.",
                    "Always verify the coin edge in hand to confirm absence of a filed casting seam on high-grade bronzes.",
                ],
            }

        # Specimen 2: Suspect modern cast forgery solidus
        if "suspect" in filenames or "cast" in filenames or "forgery" in filenames:
            return {
                "summary_headline": "HIGH RISK: Suspect Modern Cast Forgery Imitating 7th-Century Byzantine Gold Solidus",
                "attribution": {
                    "civilization": "Byzantine Empire (Modern Imitation / Forgery)",
                    "is_byzantine": True,
                    "era": "Imitating 7th-Century Heraclian / Phocas Solidus Style",
                    "ruler": "Uncertain (Imitating Phocas / Constans II)",
                    "ruler_reign": "c. 602–668 AD prototype",
                    "denomination": "AV Solidus (Suspected Modern Cast Counterfeit)",
                    "metal": "Suspicious brassy gold-colored alloy (verify specific gravity / XRF)",
                    "mint": "Constantinople (Imitative CONOB)",
                    "mintmark": "CONOB",
                    "officina": "Unclear / Blundered",
                    "regnal_year_raw": "",
                    "mint_year_range": "Modern cast (imitating 7th c. AD)",
                    "flan_type": "Suspect cast flan with soft rounded rim",
                    "obverse_description": "Facing bearded crowned bust holding globus cruciger in derivative modern style with overly rounded relief.",
                    "obverse_legend": "Blundered pseudo-legend (garbled non-imperial letterforms)",
                    "reverse_description": "Cross potent on three steps above 'CONOB' in exergue, flanked by blundered pseudo-legend ('CONCTAS ...') instead of canonical 'VICTORIA AVGu'.",
                    "reverse_legend": "CONCTAS [...] KACNHOS / CONOB (Non-canonical)",
                    "catalog_references": [
                        {"system": "SB", "code": "Imitates SB 956 / SB 738", "notes": "Does NOT match authentic imperial dies"},
                    ],
                    "confidence": 89,
                    "reasoning_summary": "Although the iconography borrows from 7th-century Constantinople solidi (facing bust + cross potent on steps over CONOB), the legends are incoherent modern pseudo-epigraphy and the flat fields show pervasive microscopic casting pores.",
                    "alternative_attributions": [
                        {
                            "ruler": "Contemporary Barbarous / Arab-Byzantine Imitation",
                            "denomination": "Imitative AV Solidus",
                            "reference": "cf. Goodwin / DOC",
                            "likelihood_note": "Unlikely: genuine Arab-Byzantine imitations are struck from engraved dies and lack round gas-bubble casting porosity.",
                        }
                    ],
                },
                "authenticity": {
                    "risk_level": "high",
                    "risk_score": 88,
                    "verdict_label": "High Counterfeit Risk — Suspect Cast Forgery",
                    "summary": "Multiple converging counterfeit red flags: widespread pinhead casting bubbles across both fields, soapy soft-edged lettering lacking die-strike flow lines, and garbled non-canonical legends incompatible with official Constantinople dies.",
                    "signals": [
                        {"indicator": "Casting Porosity & Bubbles", "severity": "red_flag", "detail": "Numerous tiny circular depressions (gas-bubble pits) scattered across the flat obverse and reverse fields."},
                        {"indicator": "Epigraphy & Legend Canonical Check", "severity": "red_flag", "detail": "Reverse legend reads pseudo-Greek/Latin gibberish instead of canonical 'VICTORIA AVGu' + officina."},
                        {"indicator": "Strike Crispness & Surface Flow", "severity": "red_flag", "detail": "Soft, soapy rounded letter edges and dull matte brassy luster without radial struck flow lines."},
                        {"indicator": "Rim & Edge Warning", "severity": "caution", "detail": "Uniformly thick rounded border; inspect edge under 10x loupe for a filed mold seam."},
                    ],
                },
                "rarity_valuation": {
                    "rarity_tier": "Common",
                    "uniqueness_notes": "Tourist/modern cast replica — no numismatic collector value beyond possible melt value if actually gold (frequently brass or low-karat gilt).",
                    "estimated_grade": "Modern Cast Forgery (Not Gradable as Ancient)",
                    "market_value_usd_low": 0,
                    "market_value_usd_high": 25,
                    "valuation_factors": [
                        "Suspected modern cast counterfeit — avoid paying authentic solidus prices",
                        "Verify metal purity via non-destructive XRF/specific gravity before assuming any bullion value",
                    ],
                },
                "collector_takeaways": [
                    "DO NOT purchase as an authentic solidus without independent authentication (NGC Ancients / David Sear / reputable VCoins dealer).",
                    "Cross-check weight against the strict 4.35–4.52 g Constantinople solidus standard—cast brass fakes often weigh 3.5–4.0 g or >4.8 g.",
                ],
            }

        # Specimen 3: Multi-coin Byzantine lot (3 distinct coins split by CV!)
        if "byzantine_lot" in filenames or "lot_coins" in filenames:
            # Differentiate the 3 coins in the lot by metal hint / group label / index
            if "gold" in metals or "coin 1" in label_low or group.group_id.endswith("-1"):
                return {
                    "summary_headline": "Phocas / Heraclian Style AV Solidus (Lot Coin 1 — Single-Side View)",
                    "attribution": {
                        "civilization": "Byzantine Empire",
                        "is_byzantine": True,
                        "era": "Early 7th Century (602–641 AD)",
                        "ruler": "Phocas",
                        "ruler_reign": "602–610 AD",
                        "denomination": "AV Solidus",
                        "metal": "Gold (AV)",
                        "mint": "Constantinople (tentative — reverse needed)",
                        "mintmark": "CONOB (expected)",
                        "officina": "Unknown (reverse not shown)",
                        "regnal_year_raw": "",
                        "mint_year_range": "c. 602–610 AD",
                        "flan_type": "Flat struck gold flan",
                        "obverse_description": "Crowned, draped and cuirassed facing bust with neat beard holding cross/globus cruciger.",
                        "obverse_legend": "Partially legible stylized imperial legend (verify sharper macro)",
                        "reverse_description": "Reverse side not included in this lot photograph—request reverse photo to verify angel/cross potent type and CONOB officina.",
                        "reverse_legend": "Not visible",
                        "catalog_references": [
                            {"system": "SB", "code": "cf. SB 620", "notes": "Provisional obverse match; reverse required"},
                            {"system": "DOC", "code": "cf. DOC 10", "notes": "Constantinople solidus"},
                        ],
                        "confidence": 72,
                        "reasoning_summary": "Bright gold coloration, crowned bearded facing portrait, and 7th-century imperial drapery point toward a Phocas or early Heraclian solidus, though the reverse is essential to confirm exact Sear reference and rule out modern die imitation.",
                        "alternative_attributions": [
                            {"ruler": "Heraclius", "denomination": "AV Solidus (SB 731)", "reference": "SB 731", "likelihood_note": "Possible early sole-reign facing bust type."}
                        ],
                    },
                    "authenticity": {
                        "risk_level": "moderate",
                        "risk_score": 46,
                        "verdict_label": "Incomplete Evidence — Reverse & Weight Required",
                        "summary": "Only one side is visible in the lot photo and portions of the peripheral legend appear stylized/blundered. Never bid full gold solidus value on a single-sided lot photo without reverse, edge, and 0.01 g weight verification.",
                        "signals": [
                            {"indicator": "Missing Reverse View", "severity": "caution", "detail": "Lot photo shows only the obverse; reverse mintmark (CONOB) and die style cannot be checked."},
                            {"indicator": "Legend Epigraphy Check", "severity": "caution", "detail": "Peripheral lettering appears somewhat irregular; request high-res macro photos."},
                            {"indicator": "Color & Fabric", "severity": "pass", "detail": "Warm high-karat gold hue consistent with Byzantine solidi."},
                        ],
                    },
                    "rarity_valuation": {
                        "rarity_tier": "Common",
                        "uniqueness_notes": "Standard early 7th-century Constantinople gold solidus if verified genuine.",
                        "estimated_grade": "VF – gVF (provisional, obverse only)",
                        "market_value_usd_low": 550,
                        "market_value_usd_high": 1150,
                        "valuation_factors": [
                            "Requires reverse photo and ~4.45 g weight verification before valuation is firm",
                            "Strong intrinsic gold bullion floor (~4.4 g of ~23k gold) if genuine",
                        ],
                    },
                    "collector_takeaways": [
                        "Ask the seller for reverse & edge photos plus a digital scale photo (authentic solidi weigh 4.35–4.52 g).",
                        "Be cautious when gold solidi are mixed into casual unattributed bronze lots.",
                    ],
                }

            if "coin 2" in label_low or group.group_id.endswith("-2") or "oval" in shapes or "scyphate" in shapes:
                return {
                    "summary_headline": "Isaac II Angelus / Manuel I Cup-Shaped BI Aspron Trachy (Lot Coin 2)",
                    "attribution": {
                        "civilization": "Byzantine Empire",
                        "is_byzantine": True,
                        "era": "Komnenian / Angelid Dynasty (1143–1203 AD)",
                        "ruler": "Isaac II Angelus",
                        "ruler_reign": "1185–1195 AD",
                        "denomination": "BI Aspron Trachy (Scyphate)",
                        "metal": "Billon / Bronze (BI/AE)",
                        "mint": "Constantinople",
                        "mintmark": "None (imperial metropolitan issue)",
                        "officina": "N/A",
                        "regnal_year_raw": "",
                        "mint_year_range": "c. 1185–1195 AD",
                        "flan_type": "Concave cup-shaped (scyphate) wavy flan",
                        "obverse_description": "Standing imperial figure on left crowned/blessed by Christ (or Virgin/Archangel) standing facing on right, nimbus cruciger visible.",
                        "obverse_legend": "IC XC / flanking Greek titulature (partially off-flan)",
                        "reverse_description": "Convex opposite side not shown in lot image (typically Virgin enthroned or Christ Pantocrator).",
                        "reverse_legend": "Not visible",
                        "catalog_references": [
                            {"system": "SB", "code": "cf. SB 2003 / SB 1966", "notes": "12th-century Constantinople scyphate billon trachy"},
                            {"system": "DOC", "code": "DOC IV, 3", "notes": "Standard Angelid/Komnenian cup coin"},
                        ],
                        "confidence": 81,
                        "reasoning_summary": "Unmistakable concave cup-shaped (scyphate) flan with undulating edge and paired standing imperial + sacred figures characteristic of 12th-century Constantinople billon trachea.",
                        "alternative_attributions": [
                            {"ruler": "Manuel I Comnenus", "denomination": "BI Aspron Trachy (SB 1966)", "reference": "SB 1966", "likelihood_note": "Very close twin-figure standing iconography; confirm with opposite side."},
                            {"ruler": "Alexius III Angelus-Comnenus", "denomination": "BI Aspron Trachy (SB 2012)", "reference": "SB 2012", "likelihood_note": "Emperor & St. Constantine standing holding patriarchal cross."},
                        ],
                    },
                    "authenticity": {
                        "risk_level": "low",
                        "risk_score": 19,
                        "verdict_label": "Consistent with Authentic Scyphate Trachy",
                        "summary": "Characteristic undulating scyphate fabric, olive-brown patina, and hand-struck double-figure relief are typical of genuine 12th-century Byzantine cup coins, which are rarely forged individually due to modest market value.",
                        "signals": [
                            {"indicator": "Scyphate Flan Geometry", "severity": "pass", "detail": "Natural hammered concave waviness and slight edge irregularity."},
                            {"indicator": "Patina & Toning", "severity": "pass", "detail": "Even olive-brown bronze/billon patina with subtle high-point wear."},
                            {"indicator": "Single-Side Caveat", "severity": "caution", "detail": "Convex reverse not shown; check for weak strike or flattening on the opposite side."},
                        ],
                    },
                    "rarity_valuation": {
                        "rarity_tier": "Common",
                        "uniqueness_notes": "Abundant in Balkan and Anatolian hoards, though specimens with both standing figures centered and crisp facial detail command a premium over typical weakly struck examples.",
                        "estimated_grade": "VF+ (Very Fine Plus — unusually well-centered strike)",
                        "market_value_usd_low": 35,
                        "market_value_usd_high": 95,
                        "valuation_factors": [
                            "Above-average centering and facial clarity for a trachy",
                            "Intact wavy flan without major edge cracks",
                        ],
                    },
                    "collector_takeaways": [
                        "Scyphate trachea are struck in two rocking blows—full preservation of both figures is uncommon and adds collector value.",
                    ],
                }

            # Lot Coin 3: Half-follis with large K
            return {
                "summary_headline": "Early Byzantine AE Half Follis (20 Nummi, Large K) — Regnal Year VI (Lot Coin 3)",
                "attribution": {
                    "civilization": "Byzantine Empire",
                    "is_byzantine": True,
                    "era": "6th-Century Justinianic Era (538–602 AD)",
                    "ruler": "Justinian I (or Justin II / Maurice Tiberius)",
                    "ruler_reign": "527–602 AD range (obverse needed)",
                    "denomination": "AE Half Follis (20 Nummi)",
                    "metal": "Bronze / Copper (AE)",
                    "mint": "Constantinople (or Thessalonica / Nicomedia)",
                    "mintmark": "Officina / mint mark partly worn below K",
                    "officina": "Uncertain (worn beneath K)",
                    "regnal_year_raw": "Ϛ (6)",
                    "mint_year_range": "c. 570/1 AD (if Justin II) or 587/8 AD (if Maurice)",
                    "flan_type": "Flat struck copper flan",
                    "obverse_description": "Obverse not visible in this lot photo; required to pin down the exact 6th-century emperor.",
                    "obverse_legend": "Not visible",
                    "reverse_description": "Large value numeral K (20 nummi), cross above, ANNO vertically to left, Greek stigma/digamma (Ϛ = 6) to right.",
                    "reverse_legend": "ANNO / K / Ϛ",
                    "catalog_references": [
                        {"system": "SB", "code": "cf. SB 165 / SB 361 / SB 497", "notes": "6th-century dated half follis (20 nummi)"},
                    ],
                    "confidence": 79,
                    "reasoning_summary": "The bold value mark K flanked by ANNO and the Byzantine 6-numeral stigma (Ϛ) with cross above is unmistakable for a 6th-century Byzantine 20-nummi half follis. Viewing the obverse portrait will immediately distinguish Justin II & Sophia from Maurice or Justinian.",
                    "alternative_attributions": [
                        {"ruler": "Justin II", "denomination": "AE Half Follis (SB 361)", "reference": "SB 361", "likelihood_note": "Very common Year VI (570/1 AD) issue."},
                        {"ruler": "Maurice Tiberius", "denomination": "AE Half Follis (SB 497)", "reference": "SB 497", "likelihood_note": "Year VI = 587/8 AD."},
                    ],
                },
                "authenticity": {
                    "risk_level": "low",
                    "risk_score": 16,
                    "verdict_label": "Consistent with Authentic Struck Bronze",
                    "summary": "Organic copper-brown patina, genuine die-strike wear, and characteristic flan irregularity match authentic 6th-century Byzantine half folles.",
                    "signals": [
                        {"indicator": "Metal & Patina", "severity": "pass", "detail": "Natural reddish-brown copper oxidation and honest circulation wear."},
                        {"indicator": "Epigraphy", "severity": "pass", "detail": "Authentic Byzantine stigma (Ϛ) numeral and vertical ANNO style."},
                    ],
                },
                "rarity_valuation": {
                    "rarity_tier": "Common",
                    "uniqueness_notes": "Classic 6th-century circulating bronze denomination; strong collector starter piece.",
                    "estimated_grade": "VF (Very Fine)",
                    "market_value_usd_low": 30,
                    "market_value_usd_high": 85,
                    "valuation_factors": [
                        "Clear K, ANNO, and regnal numeral Ϛ",
                        "Final value depends on obverse portrait sharpness",
                    ],
                },
                "collector_takeaways": [
                    "In Byzantine regnal dating, the S-like/G-like symbol (Ϛ / stigma) stands for 6 — a classic trap for eBay sellers who misread it as 'S' or '8'!",
                ],
            }

        # Generic user-uploaded coin in Demo Mode
        is_gold = "gold" in metals
        is_scyphate = "scyphate" in shapes
        if is_gold:
            ruler, denom, sb, doc, low, high = "Heraclius", "AV Solidus", "SB 738", "DOC 13", 620, 1250
            mint, mm = "Constantinople", "CONOB"
        elif is_scyphate:
            ruler, denom, sb, doc, low, high = "Isaac II Angelus", "BI Aspron Trachy (Scyphate)", "SB 2003", "DOC 3", 30, 95
            mint, mm = "Constantinople", "None"
        else:
            ruler, denom, sb, doc, low, high = "Justinian I", "AE Follis (40 Nummi)", "SB 163", "DOC 37", 95, 290
            mint, mm = "Constantinople", "CON"

        return {
            "summary_headline": f"[Demo Mode Preview] Provisional {ruler} {denom} — Connect a Vision LLM API Key for Live Legend Reading",
            "attribution": {
                "civilization": "Byzantine Empire",
                "is_byzantine": True,
                "era": "Demo Mode Optical Heuristic Preview",
                "ruler": ruler,
                "ruler_reign": "Demo placeholder — switch provider for live vision analysis",
                "denomination": denom,
                "metal": group.regions[0].dominant_metal_hint if group.regions else "Bronze (AE)",
                "mint": mint,
                "mintmark": mm,
                "officina": "A (demo preview)",
                "regnal_year_raw": "",
                "mint_year_range": "Connect Gemini / OpenAI / Claude for live date reading",
                "flan_type": group.regions[0].shape_profile if group.regions else "Flat flan",
                "obverse_description": "Demo Mode analyzed your image crops using OpenCV color, shape, and sharpness heuristics. Connect a Gemini, OpenAI, or Anthropic API key in Provider Settings to read the actual portraits and legends on your uploaded photo.",
                "obverse_legend": "[Requires live Vision LLM provider]",
                "reverse_description": "Your coin regions were cropped and CLAHE-enhanced cleanly and are ready for live Vision LLM attribution.",
                "reverse_legend": "[Requires live Vision LLM provider]",
                "catalog_references": [
                    {"system": "SB", "code": sb, "notes": "Demo mode provisional match based on metal/shape heuristics"},
                    {"system": "DOC", "code": doc, "notes": "Switch provider for exact die attribution"},
                ],
                "confidence": 42,
                "reasoning_summary": "Running in offline Demo Mode (no external API key used). OpenCV detected metal tone, flan geometry, and sharpness, and the local Byzantine catalog + metrology + seller-claim engine ran live.",
                "alternative_attributions": [],
            },
            "authenticity": {
                "risk_level": "moderate",
                "risk_score": 45,
                "verdict_label": "Demo Mode — Connect Vision LLM for Visual Forgery Screening",
                "summary": "Offline Demo Mode verifies metrology and seller listing consistency, but deep visual counterfeit screening (casting bubbles, die style, legend sanity) requires a live Vision LLM provider.",
                "signals": [
                    {"indicator": "Optical Sharpness Check", "severity": "pass" if (group.regions and group.regions[0].sharpness_score >= 45) else "caution", "detail": f"Detected crop sharpness score: {group.regions[0].sharpness_score if group.regions else 0}/100."},
                    {"indicator": "Live Visual Inspection", "severity": "caution", "detail": "Open Provider Settings (top right) and select Gemini, OpenAI, or Claude to inspect surface pores and die style."},
                ],
            },
            "rarity_valuation": {
                "rarity_tier": "Common",
                "uniqueness_notes": "Provisional demo estimate; live Vision LLM attribution will identify exact mint/officina/year scarcity.",
                "estimated_grade": "Requires live visual inspection",
                "market_value_usd_low": low,
                "market_value_usd_high": high,
                "valuation_factors": [
                    "Demo estimate derived from detected metal & flan class",
                    "Metrology & seller-claim checks below are computed live",
                ],
            },
            "collector_takeaways": [
                "Open Provider Settings to plug in a Gemini, OpenAI, or Anthropic API key for full live legend transcription and visual counterfeit screening.",
                "Try the 3 built-in Byzantine specimens on the upload screen to see full Demo Mode reports including multi-coin lot splitting and counterfeit detection.",
            ],
        }
