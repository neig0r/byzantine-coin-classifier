from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.config import Settings, get_settings
from app.cv.detector import crop_normalized_region
from app.ebay.client import (
    fetch_ebay_listing,
    get_ebay_status,
    search_ebay_listings,
)
from app.llm.factory import list_providers
from app.numismatics.lookup import search_catalog
from app.pipeline.analyzer import analyze_coin_groups
from app.pipeline.triage import triage_uploaded_images
from app.schemas.coin import (
    AnalyzeRequest,
    AnalyzeResponse,
    CatalogSearchResponse,
    DetectedRegion,
    DetectResponse,
    PhysicalSpecsInput,
    ProvidersResponse,
    SampleCoinSpec,
    SellerListingInput,
)
from app.schemas.ebay import (
    EbayFetchedListing,
    EbayFetchItemRequest,
    EbaySearchRequest,
    EbaySearchResponse,
    EbayStatusResponse,
)

router = APIRouter(prefix="/api", tags=["coins"])


SAMPLES_CATALOG: list[SampleCoinSpec] = [
    SampleCoinSpec(
        id="justinian-follis-pair",
        title="Justinian I Heavy Reform Follis (Pair)",
        subtitle="Obverse & reverse side-by-side collage — ANNO XII (538/9 AD), Constantinople Officina A",
        filename="justinian_follis_pair.jpg",
        scenario_tag="Auto-Split Pair · Verified Listing",
        image_url="/api/samples/justinian-follis-pair/image",
        default_specs=PhysicalSpecsInput(weight_g=21.8, diameter_mm=40.5, die_axis_hours=6),
        default_listing=SellerListingInput(
            source_platform="ebay",
            title="Byzantine Empire Justinian I AE Follis ANNO XII 538/9 AD Constantinople CON SB 163",
            description="Authentic heavy reform bronze follis of Emperor Justinian I, Constantinople mint, Officina A, Year XII. Attractive brown patina.",
            asking_price_usd=295.0,
            stated_ruler="Justinian I",
            stated_denomination="Follis",
            stated_mint="Constantinople",
            stated_year="538/9 AD (Year XII)",
            stated_reference="SB 163",
            stated_weight_g=21.8,
            stated_diameter_mm=40.5,
        ),
    ),
    SampleCoinSpec(
        id="suspect-cast-solidus",
        title="Suspect Cast Gold Solidus (Counterfeit Audit)",
        subtitle="White auction tray pair with casting bubbles, blundered legends & suspicious eBay claims",
        filename="suspect_cast_solidus.jpg",
        scenario_tag="Forgery Red Flags · eBay Mismatch",
        image_url="/api/samples/suspect-cast-solidus/image",
        default_specs=PhysicalSpecsInput(weight_g=3.68, diameter_mm=21.2),
        default_listing=SellerListingInput(
            source_platform="ebay",
            title="RARE AUTHENTIC Byzantine Gold Solidus Heraclius SB 738 CONOB Guaranteed Genuine!",
            description="Estate find genuine ancient gold solidus of Heraclius, Constantinople mint, 3.68 grams. Museum piece!",
            asking_price_usd=890.0,
            stated_ruler="Heraclius",
            stated_denomination="Solidus",
            stated_mint="Constantinople",
            stated_reference="SB 738",
            stated_weight_g=3.68,
            stated_diameter_mm=21.2,
        ),
    ),
    SampleCoinSpec(
        id="byzantine-lot-trio",
        title="Unattributed 3-Coin Byzantine Lot",
        subtitle="Single uncontrolled photo with Solidus, cup-shaped Trachy & Half Follis (large K)",
        filename="byzantine_lot_coins.jpg",
        scenario_tag="Multi-Coin Lot Auto-Split (3 Coins)",
        image_url="/api/samples/byzantine-lot-trio/image",
        default_specs=None,
        default_listing=SellerListingInput(
            source_platform="ebay",
            title="Lot of 3 Ancient Byzantine Coins — Gold Solidus + Cup Coin + Bronze Half Follis",
            description="Estate group lot of 3 ancient coins, sold as-is, single-side photograph only.",
            asking_price_usd=780.0,
        ),
    ),
]

_SAMPLES_BY_ID = {s.id: s for s in SAMPLES_CATALOG}


class ManualCropRequest(BaseModel):
    image_data_url: str
    source_image_id: str
    source_filename: str
    x: float = Field(ge=0.0, lt=1.0)
    y: float = Field(ge=0.0, lt=1.0)
    width: float = Field(gt=0.02, le=1.0)
    height: float = Field(gt=0.02, le=1.0)
    coin_group_id: str = "coin-1"


@router.get("/health")
def health(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "default_provider": settings.default_provider,
    }


@router.get("/providers", response_model=ProvidersResponse)
def get_providers(settings: Settings = Depends(get_settings)) -> ProvidersResponse:
    return list_providers(settings)


@router.get("/samples", response_model=list[SampleCoinSpec])
def get_samples() -> list[SampleCoinSpec]:
    return SAMPLES_CATALOG


@router.get("/samples/{sample_id}/image")
def get_sample_image(sample_id: str, settings: Settings = Depends(get_settings)):
    spec = _SAMPLES_BY_ID.get(sample_id)
    if not spec:
        raise HTTPException(status_code=404, detail="Sample specimen not found")
    path = settings.samples_dir / spec.filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Sample image file missing on disk")
    return FileResponse(path, media_type="image/jpeg")


@router.post("/samples/{sample_id}/detect", response_model=DetectResponse)
def detect_sample(sample_id: str, settings: Settings = Depends(get_settings)) -> DetectResponse:
    spec = _SAMPLES_BY_ID.get(sample_id)
    if not spec:
        raise HTTPException(status_code=404, detail="Sample specimen not found")
    path = settings.samples_dir / spec.filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Sample image file missing on disk")
    return triage_uploaded_images([(spec.filename, path.read_bytes())])


@router.post("/detect", response_model=DetectResponse)
async def detect_coins(
    files: list[UploadFile] = File(...),
    settings: Settings = Depends(get_settings),
) -> DetectResponse:
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one coin image.")
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 images per batch.")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    loaded: list[tuple[str, bytes]] = []
    for f in files:
        data = await f.read()
        if not data:
            continue
        if len(data) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File '{f.filename}' exceeds {settings.max_upload_mb} MB limit.",
            )
        loaded.append((f.filename or "upload.jpg", data))

    if not loaded:
        raise HTTPException(status_code=400, detail="Uploaded files were empty.")

    try:
        return triage_uploaded_images(loaded)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not process image(s): {exc}") from exc


@router.post("/crop", response_model=DetectedRegion)
def manual_crop(req: ManualCropRequest) -> DetectedRegion:
    try:
        return crop_normalized_region(
            req.image_data_url,
            x=req.x,
            y=req.y,
            width=req.width,
            height=req.height,
            source_image_id=req.source_image_id,
            source_filename=req.source_filename,
            coin_group_id=req.coin_group_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Manual crop failed: {exc}") from exc


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    req: AnalyzeRequest,
    settings: Settings = Depends(get_settings),
) -> AnalyzeResponse:
    if not req.groups:
        raise HTTPException(status_code=400, detail="Provide at least one coin group to analyze.")
    try:
        return await analyze_coin_groups(req, settings)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/catalog/search", response_model=CatalogSearchResponse)
def catalog_search(
    q: str = Query(default="", description="Search Sear/DOC types, rulers, or Byzantine mintmarks"),
    regnal_year: str | None = Query(default=None, description="Optional ANNO numeral to convert (e.g. XII, Ϛ)"),
    ruler: str | None = Query(default=None, description="Emperor name for regnal year calculation"),
) -> CatalogSearchResponse:
    return search_catalog(q, regnal_year=regnal_year, ruler_for_regnal=ruler)


# ---------- Phase 2: eBay Browse API Endpoints ----------


@router.get("/ebay/status", response_model=EbayStatusResponse)
def ebay_status(settings: Settings = Depends(get_settings)) -> EbayStatusResponse:
    return get_ebay_status(settings)


@router.post("/ebay/search", response_model=EbaySearchResponse)
async def ebay_search(
    req: EbaySearchRequest,
    settings: Settings = Depends(get_settings),
) -> EbaySearchResponse:
    try:
        return await search_ebay_listings(req, settings)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/ebay/fetch-item", response_model=EbayFetchedListing)
async def ebay_fetch_item(
    req: EbayFetchItemRequest,
    settings: Settings = Depends(get_settings),
) -> EbayFetchedListing:
    try:
        return await fetch_ebay_listing(req, settings)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

