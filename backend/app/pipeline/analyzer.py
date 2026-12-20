from __future__ import annotations

import asyncio
import re
from typing import Any

from app.config import Settings
from app.llm.factory import get_vision_provider
from app.numismatics.lookup import (
    evaluate_metrology,
    fetch_nomisma_links,
    match_reference_types,
    verify_regnal_year,
)
from app.schemas.coin import (
    AlternativeAttribution,
    AnalyzeRequest,
    AnalyzeResponse,
    AttributionResult,
    AuthenticityAssessment,
    CatalogRef,
    ClaimDiscrepancy,
    CoinAnalysisReport,
    CoinGroupAnalysisInput,
    CounterfeitSignal,
    MetrologyCheck,
    RarityAndValuation,
    RegionThumbnail,
    SellerListingInput,
    SellerVerificationResult,
)


def _normalize_text(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def _tokens_overlap(a: str, b: str) -> bool:
    ta = {t for t in _normalize_text(a).split() if len(t) > 1}
    tb = {t for t in _normalize_text(b).split() if len(t) > 1}
    if not ta or not tb:
        return False
    return bool(ta & tb)


def _extract_claim_from_title(title: str, keywords: list[str]) -> str | None:
    low = (title or "").lower()
    for kw in keywords:
        if kw.lower() in low:
            return kw
    return None


def _verify_seller_listing(
    *,
    listing: SellerListingInput | None,
    attribution: AttributionResult,
    metrology: MetrologyCheck,
    authenticity: AuthenticityAssessment,
    valuation: RarityAndValuation,
    is_multi_coin_lot: bool = False,
) -> SellerVerificationResult:
    """Deterministically audit seller listing claims against observed coin attribution, metrology, and authenticity."""
    if listing is None:
        return SellerVerificationResult(
            overall_status="not_provided",
            accuracy_score=None,
            summary="No seller listing claims provided. Paste an eBay title, specs, or asking price to run claim verification.",
            checks=[],
        )

    has_any_claim = any(
        [
            listing.title,
            listing.description,
            listing.asking_price_usd is not None,
            listing.stated_ruler,
            listing.stated_denomination,
            listing.stated_mint,
            listing.stated_year,
            listing.stated_reference,
            listing.stated_weight_g is not None,
            listing.stated_diameter_mm is not None,
        ]
    )
    if not has_any_claim:
        return SellerVerificationResult(
            overall_status="not_provided",
            accuracy_score=None,
            summary="Seller listing panel was left empty.",
            checks=[],
        )

    checks: list[ClaimDiscrepancy] = []
    combined_text = f"{listing.title or ''} {listing.description or ''}".strip()

    # 1. Authenticity claim vs counterfeit screening
    if authenticity.risk_level in ("elevated", "high"):
        claims_authentic = bool(
            re.search(r"\b(authentic|genuine|guaranteed|original|ancient|real|rare)\b", combined_text.lower())
        ) or bool(listing.title)
        if claims_authentic:
            checks.append(
                ClaimDiscrepancy(
                    field="Authenticity",
                    seller_claim="Listed as authentic ancient coin",
                    observed_value=authenticity.verdict_label,
                    status="mismatch",
                    note=f"Counterfeit screening flagged {authenticity.risk_level.upper()} risk ({authenticity.risk_score}/100).",
                )
            )
    elif combined_text:
        checks.append(
            ClaimDiscrepancy(
                field="Authenticity",
                seller_claim="Offered as genuine ancient coin",
                observed_value=authenticity.verdict_label,
                status="match" if authenticity.risk_level == "low" else "partial",
                note="No major visual counterfeit red flags detected (always confirm in hand).",
            )
        )

    # 2. Ruler check
    claimed_ruler = listing.stated_ruler or (
        None
        if is_multi_coin_lot
        else _extract_claim_from_title(
            combined_text,
            [
                "Justinian II",
                "Justinian I",
                "Justinian",
                "Justin II",
                "Justin I",
                "Anastasius",
                "Maurice",
                "Phocas",
                "Heraclius",
                "Constans II",
                "Constantine IV",
                "Constantine X",
                "Basil II",
                "Leo VI",
                "Alexius I",
                "Alexius III",
                "Manuel I",
                "Isaac II",
                "Michael VIII",
                "Trajan",
                "Augustus",
                "Constantine",
            ],
        )
    )
    if claimed_ruler:
        if "forgery" in attribution.denomination.lower() or "imitation" in attribution.civilization.lower():
            checks.append(
                ClaimDiscrepancy(
                    field="Ruler / Attribution",
                    seller_claim=claimed_ruler,
                    observed_value=attribution.ruler,
                    status="mismatch",
                    note="Coin appears to be a modern imitation/forgery rather than an official issue of the claimed ruler.",
                )
            )
        elif _normalize_text(claimed_ruler) in _normalize_text(attribution.ruler) or _normalize_text(attribution.ruler) in _normalize_text(claimed_ruler):
            checks.append(
                ClaimDiscrepancy(
                    field="Ruler / Emperor",
                    seller_claim=claimed_ruler,
                    observed_value=attribution.ruler,
                    status="match",
                    note="Seller's ruler attribution aligns with visual evidence.",
                )
            )
        elif _tokens_overlap(claimed_ruler, attribution.ruler):
            checks.append(
                ClaimDiscrepancy(
                    field="Ruler / Emperor",
                    seller_claim=claimed_ruler,
                    observed_value=attribution.ruler,
                    status="partial",
                    note="Partial ruler match—verify exact regnal number (e.g., Justin I vs II, Justinian I vs II).",
                )
            )
        else:
            checks.append(
                ClaimDiscrepancy(
                    field="Ruler / Emperor",
                    seller_claim=claimed_ruler,
                    observed_value=attribution.ruler,
                    status="mismatch",
                    note="Visual attribution points to a different ruler than advertised.",
                )
            )

    # 3. Denomination check
    claimed_denom = listing.stated_denomination or (
        None
        if is_multi_coin_lot
        else _extract_claim_from_title(
            combined_text,
            ["Solidus", "Hyperpyron", "Histamenon", "Half Follis", "Follis", "Trachy", "Decanummium", "Pentanummium", "Miliaresion", "Hexagram", "Denarius", "Tetradrachm"],
        )
    )
    if claimed_denom:
        if _normalize_text(claimed_denom) in _normalize_text(attribution.denomination):
            checks.append(
                ClaimDiscrepancy(
                    field="Denomination",
                    seller_claim=claimed_denom,
                    observed_value=attribution.denomination,
                    status="match" if authenticity.risk_level != "high" else "partial",
                    note="Denomination class matches visual type." if authenticity.risk_level != "high" else "Matches prototype denomination, but authenticity is suspect.",
                )
            )
        else:
            checks.append(
                ClaimDiscrepancy(
                    field="Denomination",
                    seller_claim=claimed_denom,
                    observed_value=attribution.denomination,
                    status="mismatch",
                    note="Advertised denomination differs from observed value mark/module.",
                )
            )

    # 4. Mint check
    claimed_mint = listing.stated_mint or (
        None
        if is_multi_coin_lot
        else _extract_claim_from_title(
            combined_text,
            ["Constantinople", "Nicomedia", "Cyzicus", "Antioch", "Theoupolis", "Thessalonica", "Alexandria", "Carthage", "Ravenna", "Syracuse", "CONOB", "CON"],
        )
    )
    if claimed_mint:
        obs_mint_all = f"{attribution.mint} {attribution.mintmark}"
        norm_claimed = _normalize_text(claimed_mint)
        norm_obs = _normalize_text(obs_mint_all)
        if (
            norm_claimed in norm_obs
            or _tokens_overlap(claimed_mint, obs_mint_all)
            or (claimed_mint.upper() in ("CON", "CONOB") and "constantinople" in norm_obs)
        ):
            checks.append(
                ClaimDiscrepancy(
                    field="Mint / Mintmark",
                    seller_claim=claimed_mint,
                    observed_value=f"{attribution.mint} ({attribution.mintmark})" if attribution.mintmark else attribution.mint,
                    status="match",
                    note="Mint attribution matches exergue mark.",
                )
            )
        else:
            checks.append(
                ClaimDiscrepancy(
                    field="Mint / Mintmark",
                    seller_claim=claimed_mint,
                    observed_value=f"{attribution.mint} ({attribution.mintmark})" if attribution.mintmark else attribution.mint,
                    status="mismatch",
                    note="Observed mintmark does not match the seller's claimed mint.",
                )
            )

    # 5. Catalog reference check (SB / DOC / RIC)
    claimed_ref = listing.stated_reference
    if not claimed_ref and not is_multi_coin_lot:
        ref_match = re.search(r"\b(SB|Sear|DOC|MIB|RIC)\s*#?\s*\d+[a-z]?\b", combined_text, flags=re.IGNORECASE)
        if ref_match:
            claimed_ref = ref_match.group(0)
    if claimed_ref:
        obs_refs = ", ".join(f"{r.code}" for r in attribution.catalog_references) or "Uncertain"
        claimed_digits = re.findall(r"\d+", claimed_ref)
        obs_digits = re.findall(r"\d+", obs_refs)
        if claimed_digits and any(d in obs_digits for d in claimed_digits) and authenticity.risk_level != "high":
            checks.append(
                ClaimDiscrepancy(
                    field="Catalog Reference",
                    seller_claim=claimed_ref,
                    observed_value=obs_refs,
                    status="match",
                    note="Catalog reference number aligns with attributed type.",
                )
            )
        else:
            checks.append(
                ClaimDiscrepancy(
                    field="Catalog Reference",
                    seller_claim=claimed_ref,
                    observed_value=obs_refs,
                    status="mismatch",
                    note="Advertised Sear/DOC/RIC number does not match observed coin or coin is a suspected forgery.",
                )
            )

    # 6. Metrology check (weight / diameter)
    if listing.stated_weight_g is not None or listing.stated_diameter_mm is not None:
        stated_parts = []
        if listing.stated_weight_g is not None:
            stated_parts.append(f"{listing.stated_weight_g:.2f} g")
        if listing.stated_diameter_mm is not None:
            stated_parts.append(f"{listing.stated_diameter_mm:.1f} mm")
        m_status = (
            "match"
            if metrology.status == "consistent"
            else ("partial" if metrology.status == "borderline" else "mismatch")
        )
        checks.append(
            ClaimDiscrepancy(
                field="Stated Metrology",
                seller_claim=" / ".join(stated_parts),
                observed_value=f"Expected {metrology.expected_weight_g}, {metrology.expected_diameter_mm}",
                status=m_status,
                note=metrology.summary,
            )
        )

    # 7. Asking price vs market value check
    if listing.asking_price_usd is not None:
        ask = listing.asking_price_usd
        low, high = valuation.market_value_usd_low, valuation.market_value_usd_high
        if is_multi_coin_lot:
            valuation.price_vs_market_verdict = "unknown"
            valuation.price_vs_market_note = (
                f"Listing price (${ask:,.0f}) covers the full multi-coin lot; sum all individual coin estimates to evaluate lot value."
            )
            checks.append(
                ClaimDiscrepancy(
                    field="Lot Asking Price",
                    seller_claim=f"${ask:,.2f} (entire lot)",
                    observed_value=f"This coin: ${low:,}–${high:,}",
                    status="unverifiable",
                    note=valuation.price_vs_market_note,
                )
            )
        elif authenticity.risk_level == "high":
            valuation.price_vs_market_verdict = "overpriced"
            valuation.price_vs_market_note = (
                f"Asking ${ask:,.0f} for a suspected counterfeit (estimated collector value ${low}–${high})."
            )
            checks.append(
                ClaimDiscrepancy(
                    field="Asking Price",
                    seller_claim=f"${ask:,.2f}",
                    observed_value=f"${low}–${high} (Suspect forgery)",
                    status="mismatch",
                    note=valuation.price_vs_market_note,
                )
            )
        elif high > 0:
            if ask < low * 0.9:
                valuation.price_vs_market_verdict = "great_deal"
                valuation.price_vs_market_note = f"Asking ${ask:,.0f} is below typical market range (${low:,}–${high:,}) — good value if authenticity is confirmed."
                p_status = "match"
            elif ask <= high * 1.15:
                valuation.price_vs_market_verdict = "fair"
                valuation.price_vs_market_note = f"Asking ${ask:,.0f} is within normal collector retail range (${low:,}–${high:,})."
                p_status = "match"
            else:
                valuation.price_vs_market_verdict = "overpriced"
                valuation.price_vs_market_note = f"Asking ${ask:,.0f} exceeds estimated market band (${low:,}–${high:,})."
                p_status = "partial"
            checks.append(
                ClaimDiscrepancy(
                    field="Asking Price",
                    seller_claim=f"${ask:,.2f}",
                    observed_value=f"Est. ${low:,}–${high:,}",
                    status=p_status,
                    note=valuation.price_vs_market_note,
                )
            )

    # 8. eBay Seller Reputation signal (when fetched from eBay Browse API)
    if listing.seller_feedback_pct is not None:
        pct = listing.seller_feedback_pct
        seller_label = f"{listing.seller_name} ({pct:.1f}% positive)" if listing.seller_name else f"{pct:.1f}% positive feedback"
        if pct >= 99.0:
            checks.append(
                ClaimDiscrepancy(
                    field="Seller Reputation",
                    seller_claim=seller_label,
                    observed_value="Strong feedback track record",
                    status="match",
                    note="High feedback rating on eBay (still verify coin independently, as general estate sellers can misattribute ancient coins).",
                )
            )
        elif pct >= 97.0:
            checks.append(
                ClaimDiscrepancy(
                    field="Seller Reputation",
                    seller_claim=seller_label,
                    observed_value="Moderate feedback rating",
                    status="partial",
                    note="Check negative feedback comments for prior authenticity or return disputes before buying.",
                )
            )
        else:
            checks.append(
                ClaimDiscrepancy(
                    field="Seller Reputation",
                    seller_claim=seller_label,
                    observed_value="Low feedback (<97%)",
                    status="mismatch",
                    note="Below-average seller feedback rating is an elevated risk signal on ancient coin marketplaces.",
                )
            )

    if not checks:
        return SellerVerificationResult(
            overall_status="minor_issues",
            accuracy_score=70,
            summary="Listing text was provided, but no specific structured ruler/mint/ref claims could be parsed automatically.",
            checks=[],
        )

    score_map = {"match": 100, "partial": 60, "unverifiable": 70, "mismatch": 0}
    accuracy = int(round(sum(score_map[c.status] for c in checks) / len(checks)))
    mismatches = [c for c in checks if c.status == "mismatch"]
    partials = [c for c in checks if c.status == "partial"]

    if authenticity.risk_level == "high":
        overall = "high_risk"
        summary = f"High-risk listing: {len(mismatches)} major discrepancy/red-flag finding(s) including suspected counterfeit risk."
    elif len(mismatches) >= 2:
        overall = "misattributed"
        summary = f"Listing appears misattributed ({len(mismatches)} discrepancies found between photos and seller claims)."
    elif len(mismatches) == 1:
        overall = "misattributed"
        summary = f"Found 1 key discrepancy ({mismatches[0].field}) between the coin photos and the seller's listing."
    elif partials:
        overall = "minor_issues"
        summary = "Listing is broadly consistent with minor caveats or incomplete photo/spec verification."
    else:
        overall = "verified"
        summary = "All checked seller claims align with the coin's visual attribution and reference standards."

    return SellerVerificationResult(
        overall_status=overall,
        accuracy_score=accuracy,
        summary=summary,
        checks=checks,
    )


def _coerce_attribution(raw: dict[str, Any]) -> AttributionResult:
    refs = []
    for item in raw.get("catalog_references") or []:
        if isinstance(item, dict) and item.get("code"):
            refs.append(
                CatalogRef(
                    system=str(item.get("system") or "Ref"),
                    code=str(item.get("code")),
                    notes=str(item.get("notes") or ""),
                    external_url=item.get("external_url"),
                )
            )
    alts = []
    for item in raw.get("alternative_attributions") or []:
        if isinstance(item, dict) and item.get("ruler"):
            alts.append(
                AlternativeAttribution(
                    ruler=str(item.get("ruler")),
                    denomination=str(item.get("denomination") or ""),
                    reference=item.get("reference"),
                    likelihood_note=str(item.get("likelihood_note") or ""),
                )
            )
    conf = raw.get("confidence", 65)
    try:
        conf_int = max(0, min(100, int(round(float(conf)))))
    except (TypeError, ValueError):
        conf_int = 65

    return AttributionResult(
        civilization=str(raw.get("civilization") or "Byzantine Empire"),
        is_byzantine=bool(raw.get("is_byzantine", True)),
        era=str(raw.get("era") or ""),
        ruler=str(raw.get("ruler") or "Uncertain"),
        ruler_reign=str(raw.get("ruler_reign") or ""),
        denomination=str(raw.get("denomination") or "Uncertain Denomination"),
        metal=str(raw.get("metal") or "Unknown"),
        mint=str(raw.get("mint") or "Uncertain"),
        mintmark=str(raw.get("mintmark") or ""),
        officina=str(raw.get("officina") or ""),
        regnal_year_raw=str(raw.get("regnal_year_raw") or ""),
        mint_year_range=str(raw.get("mint_year_range") or ""),
        flan_type=str(raw.get("flan_type") or "Flat struck flan"),
        obverse_description=str(raw.get("obverse_description") or ""),
        obverse_legend=str(raw.get("obverse_legend") or ""),
        reverse_description=str(raw.get("reverse_description") or ""),
        reverse_legend=str(raw.get("reverse_legend") or ""),
        catalog_references=refs,
        confidence=conf_int,
        reasoning_summary=str(raw.get("reasoning_summary") or ""),
        alternative_attributions=alts,
    )


def _coerce_authenticity(raw: dict[str, Any]) -> AuthenticityAssessment:
    signals = []
    for s in raw.get("signals") or []:
        if isinstance(s, dict) and s.get("indicator"):
            sev = str(s.get("severity") or "caution").lower()
            if sev not in ("pass", "caution", "red_flag"):
                sev = "caution"
            signals.append(
                CounterfeitSignal(
                    indicator=str(s.get("indicator")),
                    severity=sev,  # type: ignore[arg-type]
                    detail=str(s.get("detail") or ""),
                )
            )

    risk_level = str(raw.get("risk_level") or "moderate").lower()
    if risk_level not in ("low", "moderate", "elevated", "high"):
        risk_level = "moderate"
    try:
        risk_score = max(0, min(100, int(round(float(raw.get("risk_score", 35))))))
    except (TypeError, ValueError):
        risk_score = 35

    return AuthenticityAssessment(
        risk_level=risk_level,  # type: ignore[arg-type]
        risk_score=risk_score,
        verdict_label=str(raw.get("verdict_label") or "Visual Screening Complete"),
        summary=str(raw.get("summary") or "Review signals below alongside in-hand weight and edge checks."),
        signals=signals,
    )


def _coerce_valuation(raw: dict[str, Any]) -> RarityAndValuation:
    tier = str(raw.get("rarity_tier") or "Common")
    if tier not in ("Common", "Scarce", "Rare", "Very Rare", "Extremely Rare"):
        tier = "Common"
    low = max(0, int(round(float(raw.get("market_value_usd_low", 30) or 0))))
    high = max(low, int(round(float(raw.get("market_value_usd_high", max(low, 100)) or 0))))
    factors = [str(f) for f in (raw.get("valuation_factors") or []) if f]
    return RarityAndValuation(
        rarity_tier=tier,  # type: ignore[arg-type]
        uniqueness_notes=str(raw.get("uniqueness_notes") or ""),
        estimated_grade=str(raw.get("estimated_grade") or "Uncertain"),
        market_value_usd_low=low,
        market_value_usd_high=high,
        valuation_factors=factors,
    )


async def _analyze_single_group(
    group: CoinGroupAnalysisInput,
    *,
    request: AnalyzeRequest,
    settings: Settings,
) -> CoinAnalysisReport:
    provider = get_vision_provider(
        provider=request.provider,
        model=request.model,
        api_key=request.api_key,
        settings=settings,
    )

    active_regions = [r for r in group.regions if r.role != "ignore"]
    if not active_regions:
        raise ValueError(f"Coin group '{group.label}' has no active image regions.")

    working_group = group.model_copy(update={"regions": active_regions})
    raw_result = await provider.analyze_coin(working_group)

    attribution = _coerce_attribution(raw_result.get("attribution") or {})
    authenticity = _coerce_authenticity(raw_result.get("authenticity") or {})
    valuation = _coerce_valuation(raw_result.get("rarity_valuation") or {})

    # Enrichment 1: Byzantine ANNO Regnal Year Mathematical Verification
    verified, computed_years, math_note = verify_regnal_year(
        attribution.ruler, attribution.regnal_year_raw
    )
    attribution.regnal_year_verified = verified
    attribution.regnal_year_math_note = math_note
    if verified is True and computed_years and not attribution.mint_year_range:
        attribution.mint_year_range = computed_years
    elif verified is False:
        authenticity.signals.append(
            CounterfeitSignal(
                indicator="Regnal Year Calendar Conflict",
                severity="red_flag",
                detail=math_note,
            )
        )
        authenticity.risk_score = min(100, max(authenticity.risk_score + 20, 65))
        if authenticity.risk_level in ("low", "moderate"):
            authenticity.risk_level = "elevated"

    # Enrichment 2: Metrology Cross-Check (prefers user physical_specs, falls back to seller listing specs)
    obs_weight = (
        working_group.physical_specs.weight_g
        if (working_group.physical_specs and working_group.physical_specs.weight_g is not None)
        else (working_group.seller_listing.stated_weight_g if working_group.seller_listing else None)
    )
    obs_diam = (
        working_group.physical_specs.diameter_mm
        if (working_group.physical_specs and working_group.physical_specs.diameter_mm is not None)
        else (working_group.seller_listing.stated_diameter_mm if working_group.seller_listing else None)
    )
    metrology = evaluate_metrology(
        denomination=attribution.denomination,
        ruler=attribution.ruler,
        metal=attribution.metal,
        observed_weight_g=obs_weight,
        observed_diameter_mm=obs_diam,
    )
    if metrology.status == "discrepant":
        authenticity.signals.append(
            CounterfeitSignal(
                indicator="Metrology Weight/Diameter Deviation",
                severity="red_flag",
                detail=metrology.summary,
            )
        )
        authenticity.risk_score = min(100, max(authenticity.risk_score + 18, 72))
        if authenticity.risk_level != "high":
            authenticity.risk_level = "high" if authenticity.risk_score >= 75 else "elevated"
    elif metrology.status == "consistent":
        authenticity.signals.append(
            CounterfeitSignal(
                indicator="Metrology Verification",
                severity="pass",
                detail=metrology.summary,
            )
        )

    # Enrichment 3: Local Sear/DOC Reference Matching + Nomisma/Dumbarton Oaks Links
    sb_hint = " ".join(r.code for r in attribution.catalog_references)
    ref_matches = match_reference_types(
        ruler=attribution.ruler,
        denomination=attribution.denomination,
        mint=attribution.mint,
        metal=attribution.metal,
        sb_hint=sb_hint,
    )
    nomisma_links = await fetch_nomisma_links(
        ruler=attribution.ruler,
        mint=attribution.mint,
        denomination=attribution.denomination,
        enabled=request.enable_nomisma_lookup and settings.enable_nomisma_lookup,
    )

    # Enrichment 4: Seller Listing Claim Verification
    seller_verification = _verify_seller_listing(
        listing=working_group.seller_listing,
        attribution=attribution,
        metrology=metrology,
        authenticity=authenticity,
        valuation=valuation,
        is_multi_coin_lot=len(request.groups) > 1,
    )

    takeaways = [str(t) for t in (raw_result.get("collector_takeaways") or []) if t]
    headline = str(
        raw_result.get("summary_headline")
        or f"{attribution.ruler} — {attribution.denomination} ({attribution.mint})"
    )

    return CoinAnalysisReport(
        group_id=working_group.group_id,
        label=working_group.label,
        provider_used=provider.provider_id,
        model_used=provider.model_name,
        summary_headline=headline,
        attribution=attribution,
        metrology=metrology,
        authenticity=authenticity,
        rarity_valuation=valuation,
        seller_verification=seller_verification,
        reference_matches=ref_matches,
        nomisma_links=nomisma_links,
        collector_takeaways=takeaways,
        region_thumbnails=[
            RegionThumbnail(
                region_id=r.region_id,
                role=r.role,
                crop_data_url=r.crop_data_url,
            )
            for r in active_regions
        ],
    )


async def analyze_coin_groups(
    request: AnalyzeRequest,
    settings: Settings,
) -> AnalyzeResponse:
    tasks = [
        _analyze_single_group(group, request=request, settings=settings)
        for group in request.groups
    ]
    reports = await asyncio.gather(*tasks)
    warnings: list[str] = []
    if request.provider == "demo":
        warnings.append(
            "Running in Offline Demo Mode. Connect Gemini, OpenAI, or Anthropic in Provider Settings for live Vision LLM reading of arbitrary coin uploads."
        )
    return AnalyzeResponse(reports=list(reports), warnings=warnings)
