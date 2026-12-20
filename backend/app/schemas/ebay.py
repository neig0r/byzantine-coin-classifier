from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field

from app.schemas.coin import DetectResponse, PhysicalSpecsInput, SellerListingInput

EbayEnv = Literal["production", "sandbox"]
EbaySort = Literal["newlyListed", "price", "-price", "bestMatch"]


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
    is_demo_fixture: bool = False


class EbaySearchRequest(BaseModel):
    query: str = "byzantine coin"
    category_id: str | None = "4734"  # eBay: Coins: Ancient > Byzantine (300-1400 AD)
    min_price_usd: float | None = Field(default=None, ge=0.0)
    max_price_usd: float | None = Field(default=None, ge=0.0)
    sort: EbaySort = "newlyListed"
    limit: int = Field(default=12, ge=1, le=30)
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
