from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

from app.schemas.coin import (
    CoinAnalysisReport,
    DetectResponse,
    PhysicalSpecsInput,
    ProviderName,
    SellerListingInput,
)

EbayEnv = Literal["production", "sandbox"]
EbaySort = Literal["newlyListed", "endingSoonest", "price", "-price", "bestMatch"]
BuyingOptionFilter = Literal["AUCTION", "FIXED_PRICE"]
BatchMode = Literal["ending_auctions", "newest_listings"]
HistorySortBy = Literal["checked_at", "item_end_date", "item_creation_date", "risk_score"]


class EbayCredentialsOverride(BaseModel):
    """Optional per-request eBay OAuth credentials (held in browser session memory only, never logged)."""

    client_id: str | None = None
    client_secret: str | None = None
    env: EbayEnv = "production"
    marketplace_id: str = "EBAY_US"
    use_demo_fixtures: bool = False


class EbayStatusResponse(BaseModel):
    mode: Literal["live", "demo_fixtures"]
    client_id_configured: bool
    client_secret_configured: bool
    env: EbayEnv
    marketplace_id: str
    note: str


class EbayListingSummary(BaseModel):
    item_id: str
    legacy_item_id: str
    title: str
    price_usd: float | None = None
    currency: str = "USD"
    item_web_url: str
    thumbnail_url: str
    image_urls: list[str] = Field(default_factory=list)
    seller_username: str = ""
    seller_feedback_pct: float | None = None
    seller_feedback_score: int | None = None
    buying_options: list[str] = Field(default_factory=list)
    condition: str = ""
    location: str = ""
    item_end_date: str | None = None
    item_creation_date: str | None = None
    is_demo_fixture: bool = False
    # Enriched from persistent check outcome store to avoid redoing work
    already_checked: bool = False
    last_checked_at: str | None = None
    cached_risk_level: str | None = None
    cached_seller_status: str | None = None


class EbaySearchRequest(BaseModel):
    query: str = "byzantine coin"
    exclude_keywords: str | None = None
    category_id: str | None = "4734"  # eBay: Coins: Ancient > Byzantine (300-1400 AD)
    min_price_usd: float | None = Field(default=None, ge=0.0)
    max_price_usd: float | None = Field(default=None, ge=0.0)
    buying_option: BuyingOptionFilter | None = None
    sort: EbaySort = "newlyListed"
    limit: int = Field(default=12, ge=1, le=50)
    offset: int = Field(default=0, ge=0, le=500)
    credentials: EbayCredentialsOverride | None = None


class EbaySearchResponse(BaseModel):
    mode: Literal["live", "demo_fixtures"]
    query: str
    total_estimated: int
    items: list[EbayListingSummary]
    notes: list[str] = Field(default_factory=list)


class EbayFetchItemRequest(BaseModel):
    url_or_item_id: str = Field(min_length=3)
    max_images: int = Field(default=6, ge=1, le=12)
    credentials: EbayCredentialsOverride | None = None


class EbayFetchedListing(BaseModel):
    mode: Literal["live", "demo_fixtures"]
    item: EbayListingSummary
    seller_listing: SellerListingInput
    physical_specs: PhysicalSpecsInput
    localized_aspects: dict[str, str] = Field(default_factory=dict)
    description_excerpt: str = ""
    detection: DetectResponse
    notes: list[str] = Field(default_factory=list)


# ---------- Persistent Listing Check Outcome Store & Batch Runner ----------


class StoredListingCheckSummary(BaseModel):
    listing_key: str
    item_id: str
    title: str
    item_web_url: str
    thumbnail_url: str = ""
    price_usd: float | None = None
    currency: str = "USD"
    seller_username: str = ""
    seller_feedback_pct: float | None = None
    buying_options: list[str] = Field(default_factory=list)
    item_end_date: str | None = None
    item_creation_date: str | None = None
    source_mode: Literal["live", "demo_fixtures", "manual"] = "demo_fixtures"
    checked_at: str
    provider_used: str
    model_used: str
    coins_count: int = 1
    primary_ruler: str
    primary_denomination: str
    primary_mint: str
    primary_reference: str = ""
    risk_level: Literal["low", "moderate", "elevated", "high"]
    risk_score: int = Field(ge=0, le=100)
    seller_status: Literal["verified", "minor_issues", "misattributed", "high_risk", "not_provided"]
    seller_accuracy_score: int | None = None
    market_value_usd_low: int = 0
    market_value_usd_high: int = 0
    price_vs_market_verdict: str = "unknown"
    summary_headline: str


class StoredListingCheckDetail(StoredListingCheckSummary):
    reports: list[CoinAnalysisReport] = Field(default_factory=list)


class StoredChecksStats(BaseModel):
    total_checked: int = 0
    verified_count: int = 0
    misattributed_count: int = 0
    high_risk_count: int = 0
    great_deal_count: int = 0
    auctions_count: int = 0


class StoredChecksListResponse(BaseModel):
    total: int
    stats: StoredChecksStats
    items: list[StoredListingCheckSummary]


class BatchRunRequest(BaseModel):
    mode: BatchMode = "ending_auctions"
    batch_size: int = Field(default=10, ge=1, le=50)
    query: str = "byzantine coin"
    exclude_keywords: str | None = None
    category_id: str | None = "4734"
    min_price_usd: float | None = Field(default=None, ge=0.0)
    max_price_usd: float | None = Field(default=None, ge=0.0)
    skip_checked: bool = True
    provider: ProviderName = "demo"
    model: str | None = None
    api_key: str | None = None
    enable_nomisma_lookup: bool = True
    ebay_credentials: EbayCredentialsOverride | None = None


class BatchItemOutcome(BaseModel):
    listing_key: str
    title: str
    status: Literal["analyzed", "skipped_cached", "failed"]
    risk_level: str | None = None
    seller_status: str | None = None
    error: str | None = None


class BatchJobStatus(BaseModel):
    job_id: str
    status: Literal["running", "completed", "failed"]
    mode: BatchMode
    query: str
    requested_batch_size: int
    candidates_scanned: int = 0
    newly_analyzed: int = 0
    skipped_cached: int = 0
    failed_count: int = 0
    started_at: str
    finished_at: str | None = None
    notes: list[str] = Field(default_factory=list)
    outcomes: list[BatchItemOutcome] = Field(default_factory=list)
