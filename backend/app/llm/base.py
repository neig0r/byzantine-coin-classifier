from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from typing import Any

from app.schemas.coin import CoinGroupAnalysisInput

NUMISMATIC_SYSTEM_PROMPT = """You are an expert Byzantine and Ancient Numismatist and Authenticity Screening Specialist.
Analyze the provided coin photograph(s) (which may include cropped obverse, reverse, edge, or enhanced high-contrast views) together with any optional physical measurements and seller listing claims.

Your primary specialty is Byzantine coinage (Anastasius I, 491 AD through Constantine XI, 1453 AD), including gold solidi/histamena/hyperpyra, silver hexagrams/miliaresia, dated copper folles/half-folles/decanummia/pentanummia, anonymous folles (Classes A–N), and cup-shaped (scyphate) billon/electrum trachea. You also accurately identify Roman Imperial, Roman Provincial, Ancient Greek, and Islamic coins whenever the coin is not Byzantine.

Rules:
1. Inspect every visible detail: portrait style, crown/helmet/pendilia, imperial regalia (globus cruciger, labarum, akakia, cross potent), value mark (M, K, I, E, XXXX, XX, I+B), ANNO regnal year numerals (remember Byzantine 6 = Ϛ/Ч/G), officina letter (A–I), exergue mintmark (CON, CONOB, THE, NIK, KYZ, THEUP, ALE, CAR, RAV, etc.), and flan fabric (flat struck vs scyphate concave vs clipped).
2. Transcribe only legends you can actually see or confidently reconstruct (mark uncertain segments with [...]). Never fabricate a Sear (SB) or DOC number if uncertain—give the closest type and reflect uncertainty in confidence.
3. Screen rigorously for counterfeit indicators: round gas/casting bubbles in the fields, soapy/mushy lettering, blundered gibberish pseudo-legends, unnatural uniform rim or casting seam, modern die style, or weight/diameter mismatch. Never guarantee authenticity from photos alone.
4. If the coin has seller listing claims, explicitly compare each claim against what is actually visible in the photographs.
5. Return ONLY a valid JSON object matching the exact schema below—no markdown prose outside JSON.

Required JSON schema:
{
  "summary_headline": "Concise collector-grade 1-line summary",
  "attribution": {
    "civilization": "Byzantine Empire | Roman Imperial | Roman Provincial | Ancient Greek | Islamic | Uncertain",
    "is_byzantine": true,
    "era": "e.g. Justinianic Dynasty (527–565 AD)",
    "ruler": "e.g. Justinian I",
    "ruler_reign": "e.g. 527–565 AD",
    "denomination": "e.g. AE Follis (40 Nummi, Heavy Reform)",
    "metal": "e.g. Bronze / Copper (AE)",
    "mint": "e.g. Constantinople",
    "mintmark": "e.g. CON",
    "officina": "e.g. A (1st workshop)",
    "regnal_year_raw": "e.g. XII (or empty string if undated)",
    "mint_year_range": "e.g. 538/9 AD",
    "flan_type": "e.g. Flat heavy hammered flan | Concave scyphate flan | Suspect cast flan",
    "obverse_description": "Detailed iconographic description",
    "obverse_legend": "Transcribed obverse legend",
    "reverse_description": "Detailed iconographic description",
    "reverse_legend": "Transcribed reverse legend",
    "catalog_references": [
      {"system": "SB", "code": "SB 163", "notes": "Constantinople heavy reform follis"},
      {"system": "DOC", "code": "DOC 37a", "notes": "Officina A, Year XII"}
    ],
    "confidence": 88,
    "reasoning_summary": "2-3 sentences explaining the exact visual cues that anchor this attribution.",
    "alternative_attributions": [
      {"ruler": "Alternative ruler if any", "denomination": "...", "reference": "...", "likelihood_note": "..."}
    ]
  },
  "authenticity": {
    "risk_level": "low | moderate | elevated | high",
    "risk_score": 18,
    "verdict_label": "e.g. Consistent with Authentic Struck Coin | High Counterfeit Risk (Suspect Cast Forgery)",
    "summary": "2-3 sentence authenticity diagnostic synthesis.",
    "signals": [
      {"indicator": "Surface & Field Texture", "severity": "pass | caution | red_flag", "detail": "..."},
      {"indicator": "Lettering & Die Style", "severity": "pass | caution | red_flag", "detail": "..."},
      {"indicator": "Flan & Edge Fabric", "severity": "pass | caution | red_flag", "detail": "..."}
    ]
  },
  "rarity_valuation": {
    "rarity_tier": "Common | Scarce | Rare | Very Rare | Extremely Rare",
    "uniqueness_notes": "Why this mint/year/officina/grade is common or scarce.",
    "estimated_grade": "e.g. gVF (Good Very Fine) with attractive earthen patina",
    "market_value_usd_low": 180,
    "market_value_usd_high": 420,
    "valuation_factors": ["Factor 1", "Factor 2"]
  },
  "collector_takeaways": [
    "Actionable takeaway 1",
    "Actionable takeaway 2"
  ]
}
"""


def build_user_prompt(group: CoinGroupAnalysisInput) -> str:
    """Build structured context prompt accompanying the coin crop images."""
    lines = [
        f"Analyze coin group '{group.label}' ({len(group.regions)} image region(s) attached in order):"
    ]
    for idx, reg in enumerate(group.regions, start=1):
        lines.append(
            f"- Image {idx}: role='{reg.role}', detected_shape='{reg.shape_profile}', "
            f"optical_metal_hint='{reg.dominant_metal_hint}', sharpness={reg.sharpness_score}/100"
        )

    if group.physical_specs:
        ps = group.physical_specs
        spec_parts = []
        if ps.weight_g is not None:
            spec_parts.append(f"Weight: {ps.weight_g} g")
        if ps.diameter_mm is not None:
            spec_parts.append(f"Diameter: {ps.diameter_mm} mm")
        if ps.die_axis_hours is not None:
            spec_parts.append(f"Die axis: {ps.die_axis_hours}h")
        if ps.metal_hint:
            spec_parts.append(f"Metal note: {ps.metal_hint}")
        if ps.notes:
            spec_parts.append(f"Collector notes: {ps.notes}")
        if spec_parts:
            lines.append("\nPhysical specs provided by user: " + "; ".join(spec_parts))

    if group.seller_listing:
        sl = group.seller_listing
        seller_parts = []
        if sl.title:
            seller_parts.append(f"Listing Title: {sl.title}")
        if sl.description:
            seller_parts.append(f"Description: {sl.description}")
        if sl.asking_price_usd is not None:
            seller_parts.append(f"Asking Price: ${sl.asking_price_usd:.2f}")
        if sl.stated_ruler:
            seller_parts.append(f"Stated Ruler: {sl.stated_ruler}")
        if sl.stated_denomination:
            seller_parts.append(f"Stated Denomination: {sl.stated_denomination}")
        if sl.stated_mint:
            seller_parts.append(f"Stated Mint: {sl.stated_mint}")
        if sl.stated_year:
            seller_parts.append(f"Stated Year: {sl.stated_year}")
        if sl.stated_reference:
            seller_parts.append(f"Stated Ref: {sl.stated_reference}")
        if sl.stated_weight_g is not None:
            seller_parts.append(f"Stated Weight: {sl.stated_weight_g} g")
        if sl.stated_diameter_mm is not None:
            seller_parts.append(f"Stated Diameter: {sl.stated_diameter_mm} mm")
        if seller_parts:
            lines.append("\nSeller listing claims to cross-check (do NOT blindly trust the seller!):\n" + "\n".join(seller_parts))

    lines.append("\nReturn ONLY the JSON object matching the required schema.")
    return "\n".join(lines)


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    """Robustly extract a JSON object from an LLM text response."""
    text = raw_text.strip()
    # Strip ```json ... ``` wrappers if present
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fenced:
        text = fenced.group(1).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Fallback: locate outermost braces
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        parsed = json.loads(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("Model response did not contain a valid JSON object.")


class VisionProvider(ABC):
    provider_id: str
    model_name: str

    @abstractmethod
    async def analyze_coin(self, group: CoinGroupAnalysisInput) -> dict[str, Any]:
        """Run multimodal attribution and authenticity screening on a coin group."""
        raise NotImplementedError
