from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

ImageRole = Literal[
    "obverse",
    "reverse",
    "edge",
    "scale_readout",
    "certificate",
    "ignore",
    "unknown",
]

ShapeProfile = Literal["circular", "oval", "irregular_scyphate"]
LayoutType = Literal[
    "single_coin",
    "obverse_reverse_pair",
    "multi_coin_lot",
    "full_frame_crop",
]
ProviderName = Literal["demo", "gemini", "openai", "anthropic"]


class BoundingBox(BaseModel):
    """Normalized [0..1] and pixel coordinates for a detected coin region."""

    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    width: float = Field(gt=0.0, le=1.0)
    height: float = Field(gt=0.0, le=1.0)
    px_x: int = Field(ge=0)
    px_y: int = Field(ge=0)
    px_width: int = Field(gt=0)
    px_height: int = Field(gt=0)


class DetectedRegion(BaseModel):
    region_id: str
    source_image_id: str
    source_filename: str
    bbox: BoundingBox
    crop_data_url: str
    enhanced_crop_data_url: str
    guessed_role: ImageRole
    role_confidence: float = Field(ge=0.0, le=1.0)
    role_reason: str
    coin_group_id: str
    shape_profile: ShapeProfile
    dominant_metal_hint: str
    sharpness_score: float
    detection_method: str


class SourceImageInfo(BaseModel):
    image_id: str
    filename: str
    width: int
    height: int
    preview_data_url: str
    detected_layout: LayoutType
    regions_count: int


class CoinGroupSuggestion(BaseModel):
    group_id: str
    label: str
    region_ids: list[str]
    pairing_reason: str


class DetectResponse(BaseModel):
    sources: list[SourceImageInfo]
    regions: list[DetectedRegion]
    suggested_groups: list[CoinGroupSuggestion]
    notes: list[str] = Field(default_factory=list)


class PhysicalSpecsInput(BaseModel):
    weight_g: float | None = Field(default=None, gt=0.0, le=500.0)
    diameter_mm: float | None = Field(default=None, gt=2.0, le=120.0)
    die_axis_hours: int | None = Field(default=None, ge=1, le=12)
    metal_hint: str | None = None
    notes: str | None = None


class SellerListingInput(BaseModel):
    """Structured seller claim payload — populated manually in Phase 1 or via eBay Browse API in Phase 2."""

    source_platform: Literal["manual", "ebay", "vcoins", "ma_shops", "other"] = "ebay"
    listing_url: str | None = None
    title: str | None = None
    description: str | None = None
    asking_price_usd: float | None = Field(default=None, ge=0.0)
    stated_ruler: str | None = None
    stated_denomination: str | None = None
    stated_mint: str | None = None
    stated_year: str | None = None
    stated_reference: str | None = None
    stated_weight_g: float | None = Field(default=None, gt=0.0)
    stated_diameter_mm: float | None = Field(default=None, gt=2.0)
    seller_name: str | None = None
    seller_feedback_pct: float | None = Field(default=None, ge=0.0, le=100.0)


class RegionForAnalysis(BaseModel):
    region_id: str
    source_filename: str = ""
    role: ImageRole = "unknown"
    crop_data_url: str
    enhanced_crop_data_url: str | None = None
    shape_profile: ShapeProfile = "circular"
    dominant_metal_hint: str = "unknown"
    sharpness_score: float = 0.0


class CoinGroupAnalysisInput(BaseModel):
    group_id: str
    label: str
    regions: list[RegionForAnalysis]
    physical_specs: PhysicalSpecsInput | None = None
    seller_listing: SellerListingInput | None = None


class AnalyzeRequest(BaseModel):
    provider: ProviderName = "demo"
    model: str | None = None
    api_key: str | None = None
    groups: list[CoinGroupAnalysisInput]
    enable_nomisma_lookup: bool = True
    ebay_item_context: dict | None = None


class CatalogRef(BaseModel):
    system: str  # SB (Sear Byzantine), DOC, MIB, RIC, BMC, RPC, etc.
    code: str
    notes: str = ""
    external_url: str | None = None


class AlternativeAttribution(BaseModel):
    ruler: str
    denomination: str
    reference: str | None = None
    likelihood_note: str


class AttributionResult(BaseModel):
    civilization: str  # Byzantine Empire, Roman Imperial, Ancient Greek, etc.
    is_byzantine: bool = True
    era: str = ""
    ruler: str
    ruler_reign: str = ""
    denomination: str
    metal: str
    mint: str
    mintmark: str = ""
    officina: str = ""
    regnal_year_raw: str = ""
    mint_year_range: str = ""
    regnal_year_verified: bool | None = None
    regnal_year_math_note: str = ""
    flan_type: str = "Flat struck flan"
    obverse_description: str = ""
    obverse_legend: str = ""
    reverse_description: str = ""
    reverse_legend: str = ""
    catalog_references: list[CatalogRef] = Field(default_factory=list)
    confidence: int = Field(ge=0, le=100)
    reasoning_summary: str = ""
    alternative_attributions: list[AlternativeAttribution] = Field(default_factory=list)


class MetrologyCheck(BaseModel):
    expected_weight_g: str = "Unknown"
    expected_diameter_mm: str = "Unknown"
    observed_weight_g: float | None = None
    observed_diameter_mm: float | None = None
    status: Literal["consistent", "borderline", "discrepant", "not_provided"] = "not_provided"
    summary: str = ""


class CounterfeitSignal(BaseModel):
    indicator: str
    severity: Literal["pass", "caution", "red_flag"]
    detail: str


class AuthenticityAssessment(BaseModel):
    risk_level: Literal["low", "moderate", "elevated", "high"]
    risk_score: int = Field(ge=0, le=100)
    verdict_label: str
    summary: str
    signals: list[CounterfeitSignal] = Field(default_factory=list)
    disclaimer: str = (
        "Visual screening only. High-grade pressed or cast forgeries can evade photography; "
        "verify weight, specific gravity, edge seam, and metal composition in hand before high-value purchases."
    )


class RarityAndValuation(BaseModel):
    rarity_tier: Literal["Common", "Scarce", "Rare", "Very Rare", "Extremely Rare"]
    uniqueness_notes: str
    estimated_grade: str
    market_value_usd_low: int = Field(ge=0)
    market_value_usd_high: int = Field(ge=0)
    valuation_factors: list[str] = Field(default_factory=list)
    price_vs_market_verdict: Literal["great_deal", "fair", "overpriced", "unknown"] = "unknown"
    price_vs_market_note: str = ""


class ClaimDiscrepancy(BaseModel):
    field: str
    seller_claim: str
    observed_value: str
    status: Literal["match", "partial", "mismatch", "unverifiable"]
    note: str = ""


class SellerVerificationResult(BaseModel):
    overall_status: Literal["verified", "minor_issues", "misattributed", "high_risk", "not_provided"]
    accuracy_score: int | None = Field(default=None, ge=0, le=100)
    summary: str
    checks: list[ClaimDiscrepancy] = Field(default_factory=list)


class ReferenceMatch(BaseModel):
    catalog_id: str
    title: str
    ruler: str
    denomination: str
    mint: str
    date_range: str
    expected_weight_g: str
    expected_diameter_mm: str
    rarity: str
    match_score: int = Field(ge=0, le=100)
    source: str
    external_url: str | None = None


class RegionThumbnail(BaseModel):
    region_id: str
    role: ImageRole
    crop_data_url: str


class CoinAnalysisReport(BaseModel):
    group_id: str
    label: str
    provider_used: str
    model_used: str
    summary_headline: str
    attribution: AttributionResult
    metrology: MetrologyCheck
    authenticity: AuthenticityAssessment
    rarity_valuation: RarityAndValuation
    seller_verification: SellerVerificationResult
    reference_matches: list[ReferenceMatch] = Field(default_factory=list)
    nomisma_links: list[dict[str, str]] = Field(default_factory=list)
    collector_takeaways: list[str] = Field(default_factory=list)
    region_thumbnails: list[RegionThumbnail] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    reports: list[CoinAnalysisReport]
    warnings: list[str] = Field(default_factory=list)


class ProviderInfo(BaseModel):
    id: ProviderName
    name: str
    default_model: str
    models: list[str]
    requires_api_key: bool
    server_key_configured: bool
    description: str


class ProvidersResponse(BaseModel):
    default_provider: ProviderName
    providers: list[ProviderInfo]


class SampleCoinSpec(BaseModel):
    id: str
    title: str
    subtitle: str
    filename: str
    scenario_tag: str
    image_url: str
    default_specs: PhysicalSpecsInput | None = None
    default_listing: SellerListingInput | None = None


class CatalogSearchResponse(BaseModel):
    query: str
    byzantine_types: list[dict]
    mints: list[dict]
    emperors: list[dict]
    regnal_conversion: dict | None = None
