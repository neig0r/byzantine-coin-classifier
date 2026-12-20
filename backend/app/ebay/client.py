from __future__ import annotations

import asyncio
import base64
import html
import re
import time
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import Settings
from app.ebay.fixtures import build_demo_ebay_fixtures
from app.pipeline.triage import triage_uploaded_images
from app.schemas.coin import PhysicalSpecsInput, SellerListingInput
from app.schemas.ebay import (
    EbayCredentialsOverride,
    EbayEnv,
    EbayFetchedListing,
    EbayFetchItemRequest,
    EbayListingSummary,
    EbaySearchRequest,
    EbaySearchResponse,
    EbayStatusResponse,
)
from app.store.sqlite_store import ListingCheckStore, get_check_store

# In-memory OAuth2 application token cache keyed by (env, client_id)
_TOKEN_CACHE: dict[tuple[str, str], tuple[str, float]] = {}

_ALLOWED_EBAY_IMAGE_SUFFIXES = (
    ".ebayimg.com",
    ".ebaystatic.com",
    ".ebayimg.sandbox.ebay.com",
)

_KNOWN_RULERS = [
    "Constantine XI",
    "Andronicus II",
    "Michael VIII",
    "Alexius III",
    "Isaac II",
    "Manuel I",
    "John II",
    "Alexius I",
    "Michael VII",
    "Constantine X",
    "Constantine IX",
    "Basil II",
    "Anonymous Follis",
    "Constantine VII",
    "Leo VI",
    "Basil I",
    "Theophilus",
    "Constantine V",
    "Leo III",
    "Justinian II",
    "Constantine IV",
    "Constans II",
    "Heraclius",
    "Phocas",
    "Maurice Tiberius",
    "Maurice",
    "Tiberius II",
    "Justin II",
    "Justinian I",
    "Justinian",
    "Justin I",
    "Anastasius I",
    "Anastasius",
    "Trajan",
    "Augustus",
    "Hadrian",
    "Marcus Aurelius",
]

_KNOWN_DENOMS = [
    "Half Follis",
    "Half-Follis",
    "Anonymous Follis",
    "Follis",
    "Solidus",
    "Hyperpyron",
    "Histamenon",
    "Aspron Trachy",
    "Trachy",
    "Tetarteron",
    "Miliaresion",
    "Hexagram",
    "Semissis",
    "Tremissis",
    "Decanummium",
    "Pentanummium",
    "Dodecanummium",
    "Tetradrachm",
    "Denarius",
    "Antoninianus",
    "Sestertius",
]

_KNOWN_MINTS = [
    "Constantinople",
    "Thessalonica",
    "Nicomedia",
    "Cyzicus",
    "Antioch",
    "Theoupolis",
    "Alexandria",
    "Carthage",
    "Ravenna",
    "Syracuse",
    "Cherson",
    "CONOB",
    "THEUP",
    "NIKO",
    "CON",
    "NIK",
    "KYZ",
    "ALE",
    "CAR",
    "RAV",
]


def _infer_ebay_env(client_id: str, client_secret: str, requested_env: str) -> EbayEnv:
    cid_up = client_id.upper()
    csec_up = client_secret.upper()
    if "-SBX-" in cid_up or csec_up.startswith("SBX-"):
        return "sandbox"
    if "-PRD-" in cid_up or csec_up.startswith("PRD-"):
        return "production"
    return "sandbox" if requested_env.lower() == "sandbox" else "production"


def _resolve_credentials(
    settings: Settings,
    override: EbayCredentialsOverride | None,
) -> tuple[str, str, EbayEnv, str, bool]:
    client_id = ((override.client_id if override else None) or settings.ebay_client_id or "").strip()
    client_secret = (
        (override.client_secret if override else None) or settings.ebay_client_secret or ""
    ).strip()
    requested_env = (override.env if override else settings.ebay_env or "production").lower()
    env: EbayEnv = _infer_ebay_env(client_id, client_secret, requested_env)
    marketplace = (
        (override.marketplace_id if override else None) or settings.ebay_marketplace_id or "EBAY_US"
    ).strip()
    force_demo = bool(override and override.use_demo_fixtures)
    return client_id, client_secret, env, marketplace, force_demo


def _ebay_base_url(env: EbayEnv) -> str:
    return "https://api.sandbox.ebay.com" if env == "sandbox" else "https://api.ebay.com"


def get_ebay_status(
    settings: Settings,
    override: EbayCredentialsOverride | None = None,
) -> EbayStatusResponse:
    client_id, client_secret, env, marketplace, force_demo = _resolve_credentials(settings, override)
    has_id = bool(client_id)
    has_secret = bool(client_secret)
    live_ready = has_id and has_secret and not force_demo

    if live_ready:
        note = f"Live eBay Browse API ready ({env}, {marketplace})."
    elif has_secret and not has_id:
        note = (
            "EBAY_CLIENT_SECRET is configured on the server, but EBAY_CLIENT_ID (App ID) is missing. "
            "Add your eBay App ID in Settings or .env to query live eBay listings — using Demo eBay Fixtures meanwhile."
        )
    elif has_id and not has_secret:
        note = "EBAY_CLIENT_ID is set, but EBAY_CLIENT_SECRET is missing — using Demo eBay Fixtures meanwhile."
    else:
        note = "Using offline Demo eBay Fixtures. Supply EBAY_CLIENT_ID and EBAY_CLIENT_SECRET to query live eBay offers."

    return EbayStatusResponse(
        mode="live" if live_ready else "demo_fixtures",
        client_id_configured=has_id,
        client_secret_configured=has_secret,
        env=env,
        marketplace_id=marketplace,
        note=note,
    )


def parse_ebay_item_identifier(raw: str) -> tuple[str, str]:
    """Extract (kind, identifier) from an eBay URL, RESTful v1 ID, or legacy numeric item ID.

    Returns:
      ('restful', 'v1|123456789012|0') OR ('legacy', '123456789012')
    """
    cleaned = (raw or "").strip()
    if not cleaned:
        raise ValueError("Provide an eBay listing URL or item ID.")

    # Already a RESTful item id like v1|395812044163|0
    rest_match = re.search(r"(v1\|\d{8,15}\|\d+)", cleaned)
    if rest_match:
        return ("restful", rest_match.group(1))

    # Standard eBay URL patterns: /itm/123456789012 or /itm/slug-title/123456789012 or ?item=123456789012
    itm_match = re.search(r"/itm/(?:[^/?#]+/)?(\d{8,15})(?:[/?#]|$)", cleaned)
    if itm_match:
        return ("legacy", itm_match.group(1))

    qp_match = re.search(r"[?&](?:item|itemId)=(\d{8,15})", cleaned, flags=re.IGNORECASE)
    if qp_match:
        return ("legacy", qp_match.group(1))

    # Bare numeric legacy item ID
    if re.fullmatch(r"\d{8,15}", cleaned):
        return ("legacy", cleaned)

    raise ValueError(
        "Could not parse an eBay item ID. Paste a full URL like https://www.ebay.com/itm/395812044163 or a 10–14 digit item number."
    )


def _strip_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    no_scripts = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
    no_tags = re.sub(r"<[^>]+>", " ", no_scripts)
    text = html.unescape(no_tags)
    return re.sub(r"\s+", " ", text).strip()


def _extract_float(pattern: str, text: str, *, lo: float, hi: float) -> float | None:
    m = re.search(pattern, text, flags=re.IGNORECASE)
    if not m:
        return None
    try:
        val = float(m.group(1).replace(",", "."))
        return val if lo <= val <= hi else None
    except ValueError:
        return None


def _match_first(text: str, candidates: list[str]) -> str | None:
    for c in candidates:
        if re.search(rf"(?<![a-z0-9]){re.escape(c)}(?![a-z0-9])", text, flags=re.IGNORECASE):
            return c
    return None


def extract_numismatic_listing_fields(
    *,
    title: str,
    description_html: str,
    localized_aspects: dict[str, str],
    asking_price_usd: float | None,
    item_web_url: str,
    seller_username: str = "",
    seller_feedback_pct: float | None = None,
) -> tuple[SellerListingInput, PhysicalSpecsInput, str]:
    """Parse structured numismatic claims and physical measurements from eBay Browse API item data."""
    plain_desc = _strip_html(description_html)
    aspects_text = " ".join(f"{k}: {v}" for k, v in localized_aspects.items())
    combined = f"{title} {aspects_text} {plain_desc}".strip()

    # Prefer explicit item specifics first, fall back to regex parsing
    aspect_lower = {k.lower(): v.strip() for k, v in localized_aspects.items() if v and v.strip()}

    stated_ruler = (
        aspect_lower.get("ruler")
        or aspect_lower.get("emperor")
        or _match_first(combined, _KNOWN_RULERS)
    )
    stated_denomination = (
        aspect_lower.get("denomination")
        or _match_first(combined, _KNOWN_DENOMS)
    )
    stated_mint = (
        aspect_lower.get("mint")
        or aspect_lower.get("mint location")
        or _match_first(combined, _KNOWN_MINTS)
    )
    stated_year = aspect_lower.get("year") or aspect_lower.get("date")
    if not stated_year:
        ym = re.search(r"\b(ANNO\s+[IVXϚЧG/]+|\d{3,4}\s*(?:/\d{2})?\s*AD)\b", combined, flags=re.IGNORECASE)
        if ym:
            stated_year = ym.group(1)

    stated_reference = aspect_lower.get("reference") or aspect_lower.get("catalog")
    if not stated_reference:
        rm = re.search(r"\b((?:SB|Sear|DOC|MIB|RIC|BMC)\s*#?\s*\d+[a-z]?)\b", combined, flags=re.IGNORECASE)
        if rm:
            stated_reference = rm.group(1)

    # Weight in grams (e.g. "21.8 g", "3.68g", "4.46 gr", "4.45 grams")
    weight_source = aspect_lower.get("weight", "") + " " + title + " " + plain_desc
    weight_g = _extract_float(
        r"\b(\d{1,3}(?:[.,]\d{1,3})?)\s*(?:g|gr|gm|grams?)\b",
        weight_source,
        lo=0.2,
        hi=120.0,
    )

    # Diameter in mm (e.g. "40.5 mm", "21mm")
    diam_source = aspect_lower.get("diameter", "") + " " + title + " " + plain_desc
    diameter_mm = _extract_float(
        r"\b(\d{1,2}(?:[.,]\d{1,2})?)\s*mm\b",
        diam_source,
        lo=6.0,
        hi=80.0,
    )

    # Die axis (e.g. "6h", "die axis 6")
    die_axis: int | None = None
    dm = re.search(r"(?:die\s*axis[:\s]*(\d{1,2})h?|\b(\d{1,2})h\b)", combined, flags=re.IGNORECASE)
    if dm:
        raw_axis = int(dm.group(1) or dm.group(2))
        if 1 <= raw_axis <= 12:
            die_axis = raw_axis

    excerpt = plain_desc[:900] + ("..." if len(plain_desc) > 900 else "")

    seller_listing = SellerListingInput(
        source_platform="ebay",
        listing_url=item_web_url or None,
        title=title or None,
        description=excerpt or None,
        asking_price_usd=asking_price_usd,
        stated_ruler=stated_ruler,
        stated_denomination=stated_denomination,
        stated_mint=stated_mint,
        stated_year=stated_year,
        stated_reference=stated_reference,
        stated_weight_g=weight_g,
        stated_diameter_mm=diameter_mm,
        seller_name=seller_username or None,
        seller_feedback_pct=seller_feedback_pct,
    )
    physical_specs = PhysicalSpecsInput(
        weight_g=weight_g,
        diameter_mm=diameter_mm,
        die_axis_hours=die_axis,
        metal_hint=aspect_lower.get("composition") or aspect_lower.get("metal"),
    )
    return seller_listing, physical_specs, excerpt


async def _get_oauth_token(client_id: str, client_secret: str, env: EbayEnv) -> str:
    """Mint and cache an eBay OAuth2 Client Credentials access token."""
    cache_key = (env, client_id)
    now = time.time()
    cached = _TOKEN_CACHE.get(cache_key)
    if cached and cached[1] > now + 60.0:
        return cached[0]

    basic = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("ascii")
    token_url = f"{_ebay_base_url(env)}/identity/v1/oauth2/token"

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            token_url,
            headers={
                "Authorization": f"Basic {basic}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "grant_type": "client_credentials",
                "scope": "https://api.ebay.com/oauth/api_scope",
            },
        )

    if resp.status_code >= 400:
        raise RuntimeError(
            f"eBay OAuth token request failed ({resp.status_code}). Verify EBAY_CLIENT_ID and EBAY_CLIENT_SECRET match the '{env}' environment."
        )

    data = resp.json()
    token = data.get("access_token")
    expires_in = float(data.get("expires_in", 7200))
    if not token:
        raise RuntimeError("eBay OAuth response did not contain an access_token.")

    _TOKEN_CACHE[cache_key] = (token, now + expires_in)
    return token


def _upgrade_ebay_image_url(url: str) -> str:
    """Upgrade low-res eBay s-l225 / s-l500 image URLs to high-res s-l1600 when applicable."""
    if not url:
        return url
    return re.sub(r"/s-l\d+\.(jpg|jpeg|png|webp)$", r"/s-l1600.\1", url, flags=re.IGNORECASE)


def _is_allowed_ebay_image_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme not in ("https", "http"):
        return False
    host = (parsed.hostname or "").lower()
    return any(host == s.lstrip(".") or host.endswith(s) for s in _ALLOWED_EBAY_IMAGE_SUFFIXES)


async def _download_ebay_images(urls: list[str], max_images: int = 6) -> list[tuple[str, bytes]]:
    candidate_pairs: list[tuple[str, str]] = []
    seen: set[str] = set()
    for raw in urls:
        if not raw or not _is_allowed_ebay_image_url(raw):
            continue
        upgraded = _upgrade_ebay_image_url(raw)
        key = upgraded.lower()
        if key not in seen:
            seen.add(key)
            candidate_pairs.append((upgraded, raw))
        if len(candidate_pairs) >= max_images:
            break

    if not candidate_pairs:
        raise RuntimeError("No downloadable eBay gallery images found on this listing.")

    async def _fetch_one(
        client: httpx.AsyncClient, idx: int, upgraded: str, original: str
    ) -> tuple[str, bytes] | None:
        for url in (upgraded, original):
            try:
                r = await client.get(url)
                if r.status_code == 200 and r.content and len(r.content) <= 12 * 1024 * 1024:
                    return (f"ebay_photo_{idx + 1}.jpg", r.content)
            except Exception:
                continue
        return None

    async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
        results = await asyncio.gather(
            *[_fetch_one(client, i, up, orig) for i, (up, orig) in enumerate(candidate_pairs)]
        )

    downloaded = [r for r in results if r is not None]
    if not downloaded:
        raise RuntimeError("Could not download coin photographs from eBay image servers.")
    return downloaded


def _parse_summary_from_browse_item(raw: dict[str, Any]) -> EbayListingSummary:
    item_id = str(raw.get("itemId") or "")
    legacy_id = str(raw.get("legacyItemId") or "")
    if not legacy_id and "|" in item_id:
        parts = item_id.split("|")
        if len(parts) >= 2:
            legacy_id = parts[1]

    price_obj = raw.get("price") or {}
    price_usd: float | None = None
    currency = str(price_obj.get("currency") or "USD")
    try:
        if price_obj.get("value") is not None:
            price_usd = float(price_obj["value"])
    except (TypeError, ValueError):
        price_usd = None

    primary_img = (raw.get("image") or {}).get("imageUrl") or ""
    extra_imgs = [
        img.get("imageUrl")
        for img in (raw.get("additionalImages") or [])
        if isinstance(img, dict) and img.get("imageUrl")
    ]
    all_imgs = [u for u in [primary_img, *extra_imgs] if u]
    thumb = (
        (raw.get("thumbnailImages") or [{}])[0].get("imageUrl")
        if isinstance(raw.get("thumbnailImages"), list) and raw.get("thumbnailImages")
        else primary_img
    )

    seller = raw.get("seller") or {}
    fb_pct: float | None = None
    try:
        if seller.get("feedbackPercentage") is not None:
            fb_pct = float(seller["feedbackPercentage"])
    except (TypeError, ValueError):
        fb_pct = None

    fb_score: int | None = None
    try:
        if seller.get("feedbackScore") is not None:
            fb_score = int(seller["feedbackScore"])
    except (TypeError, ValueError):
        fb_score = None

    loc = raw.get("itemLocation") or {}
    loc_str = ", ".join(p for p in [loc.get("city"), loc.get("stateOrProvince"), loc.get("country")] if p)

    return EbayListingSummary(
        item_id=item_id or f"v1|{legacy_id}|0",
        legacy_item_id=legacy_id,
        title=str(raw.get("title") or "Untitled eBay Listing"),
        price_usd=price_usd,
        currency=currency,
        item_web_url=str(raw.get("itemWebUrl") or f"https://www.ebay.com/itm/{legacy_id}"),
        thumbnail_url=thumb or primary_img,
        image_urls=all_imgs,
        seller_username=str(seller.get("username") or ""),
        seller_feedback_pct=fb_pct,
        seller_feedback_score=fb_score,
        buying_options=[str(b) for b in (raw.get("buyingOptions") or [])],
        condition=str(raw.get("condition") or ""),
        location=loc_str,
        item_end_date=raw.get("itemEndDate") or None,
        item_creation_date=raw.get("itemCreationDate") or raw.get("itemOriginDate") or None,
        is_demo_fixture=False,
    )


def _annotate_checked_status(
    items: list[EbayListingSummary],
    store: ListingCheckStore | None,
) -> list[EbayListingSummary]:
    if not items or store is None:
        return items
    keys = [i.legacy_item_id or i.item_id for i in items]
    meta = store.get_checked_metadata(keys)
    for item in items:
        key = item.legacy_item_id or item.item_id
        hit = meta.get(key)
        if hit:
            item.already_checked = True
            item.last_checked_at = hit["checked_at"]
            item.cached_risk_level = hit["risk_level"]
            item.cached_seller_status = hit["seller_status"]
    return items


def _parse_exclude_terms(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [t.strip().lower() for t in re.split(r"[,;\n]+", raw) if t.strip()]


def _build_ebay_query_string(query: str, exclude_keywords: str | None) -> str:
    base = (query or "").strip() or "byzantine coin"
    excludes = _parse_exclude_terms(exclude_keywords)
    if not excludes:
        return base
    # eBay Browse API supports -word exclusion tokens in q
    suffix = " ".join(f"-{t}" if " " not in t else f'-"{t}"' for t in excludes)
    return f"{base} {suffix}".strip()


def _search_demo_fixtures(
    req: EbaySearchRequest,
    store: ListingCheckStore | None = None,
) -> EbaySearchResponse:
    q = (req.query or "").strip().lower()
    # Keep meaningful user query tokens (treat generic default 'byzantine coin' as matching all Byzantine fixtures)
    raw_tokens = [t for t in re.split(r"\W+", q) if len(t) > 1]
    tokens = [t for t in raw_tokens if t not in ("byzantine", "coin", "coins", "ancient")]
    excludes = _parse_exclude_terms(req.exclude_keywords)

    matched: list[EbayListingSummary] = []
    for fx in build_demo_ebay_fixtures():
        summary: EbayListingSummary = fx["summary"]
        haystack = f"{summary.title} {fx['description']} {' '.join(fx['localized_aspects'].values())} {summary.seller_username} {summary.location}".lower()
        if tokens and not all(t in haystack for t in tokens):
            continue
        if excludes and any(ex in haystack for ex in excludes):
            continue
        if req.buying_option and req.buying_option not in summary.buying_options:
            continue
        if req.min_price_usd is not None and (summary.price_usd or 0) < req.min_price_usd:
            continue
        if req.max_price_usd is not None and (summary.price_usd or 0) > req.max_price_usd:
            continue
        matched.append(summary)

    if req.sort == "price":
        matched.sort(key=lambda x: x.price_usd or 0.0)
    elif req.sort == "-price":
        matched.sort(key=lambda x: x.price_usd or 0.0, reverse=True)
    elif req.sort == "endingSoonest":
        matched.sort(key=lambda x: x.item_end_date or "9999-12-31T00:00:00Z")
    elif req.sort == "newlyListed":
        matched.sort(key=lambda x: x.item_creation_date or "", reverse=True)

    page = matched[req.offset : req.offset + req.limit]
    _annotate_checked_status(page, store)

    return EbaySearchResponse(
        mode="demo_fixtures",
        query=_build_ebay_query_string(req.query, req.exclude_keywords),
        total_estimated=len(matched),
        items=page,
        notes=[
            "Showing offline Demo eBay Fixtures with simulated upcoming auction end times and recent listing timestamps."
        ],
    )


async def search_ebay_listings(
    req: EbaySearchRequest,
    settings: Settings,
    store: ListingCheckStore | None = None,
) -> EbaySearchResponse:
    active_store = store or get_check_store()
    client_id, client_secret, env, marketplace, force_demo = _resolve_credentials(
        settings, req.credentials
    )
    if force_demo or not (client_id and client_secret):
        return _search_demo_fixtures(req, active_store)

    token = await _get_oauth_token(client_id, client_secret, env)
    effective_query = _build_ebay_query_string(req.query, req.exclude_keywords)
    params: dict[str, Any] = {
        "q": effective_query,
        "limit": req.limit,
        "offset": req.offset,
    }
    if req.category_id:
        params["category_ids"] = req.category_id
    if req.sort and req.sort != "bestMatch":
        params["sort"] = req.sort

    filters: list[str] = []
    if req.buying_option:
        filters.append(f"buyingOptions:{{{req.buying_option}}}")
    if req.min_price_usd is not None or req.max_price_usd is not None:
        lo = "" if req.min_price_usd is None else f"{req.min_price_usd:.0f}"
        hi = "" if req.max_price_usd is None else f"{req.max_price_usd:.0f}"
        filters.append(f"price:[{lo}..{hi}]")
        filters.append("priceCurrency:USD")
    if filters:
        params["filter"] = ",".join(filters)

    url = f"{_ebay_base_url(env)}/buy/browse/v1/item_summary/search"
    async with httpx.AsyncClient(timeout=25.0) as client:
        resp = await client.get(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "X-EBAY-C-MARKETPLACE-ID": marketplace,
            },
            params=params,
        )

    if resp.status_code >= 400:
        raise RuntimeError(f"eBay Browse Search failed ({resp.status_code}): {resp.text[:250]}")

    data = resp.json()
    excludes = _parse_exclude_terms(req.exclude_keywords)
    summaries = [
        _parse_summary_from_browse_item(item)
        for item in (data.get("itemSummaries") or [])
        if isinstance(item, dict)
    ]
    if excludes:
        summaries = [
            s for s in summaries if not any(ex in s.title.lower() for ex in excludes)
        ]
    _annotate_checked_status(summaries, active_store)
    return EbaySearchResponse(
        mode="live",
        query=effective_query,
        total_estimated=int(data.get("total") or len(summaries)),
        items=summaries,
        notes=[],
    )


def _fetch_demo_fixture(
    legacy_or_rest_id: str,
    settings: Settings,
) -> EbayFetchedListing | None:
    digits = re.sub(r"\D", "", legacy_or_rest_id)
    for fx in build_demo_ebay_fixtures():
        summary: EbayListingSummary = fx["summary"]
        if summary.legacy_item_id == digits or summary.item_id == legacy_or_rest_id:
            sample_path = settings.samples_dir / fx["sample_filename"]
            detection = triage_uploaded_images([(fx["sample_filename"], sample_path.read_bytes())])
            seller_listing, specs, excerpt = extract_numismatic_listing_fields(
                title=summary.title,
                description_html=fx["description"],
                localized_aspects=fx["localized_aspects"],
                asking_price_usd=summary.price_usd,
                item_web_url=summary.item_web_url,
                seller_username=summary.seller_username,
                seller_feedback_pct=summary.seller_feedback_pct,
            )
            return EbayFetchedListing(
                mode="demo_fixtures",
                item=summary,
                seller_listing=seller_listing,
                physical_specs=specs,
                localized_aspects=fx["localized_aspects"],
                description_excerpt=excerpt,
                detection=detection,
                notes=[
                    "Loaded from offline Demo eBay Fixture. Photos ran through the live OpenCV detector and all seller claims/specs were extracted automatically."
                ],
            )
    return None


async def fetch_ebay_listing(
    req: EbayFetchItemRequest,
    settings: Settings,
) -> EbayFetchedListing:
    kind, identifier = parse_ebay_item_identifier(req.url_or_item_id)
    client_id, client_secret, env, marketplace, force_demo = _resolve_credentials(
        settings, req.credentials
    )

    # Allow matching demo fixtures directly even when testing URLs like https://www.ebay.com/itm/395812044163
    if force_demo or not (client_id and client_secret):
        demo_hit = _fetch_demo_fixture(identifier, settings)
        if demo_hit is not None:
            return demo_hit
        raise ValueError(
            "eBay live credentials (EBAY_CLIENT_ID + EBAY_CLIENT_SECRET) are required to fetch external live eBay URLs. "
            "Add EBAY_CLIENT_ID in eBay Settings or backend .env, or pick one of the Demo eBay Fixtures."
        )

    token = await _get_oauth_token(client_id, client_secret, env)
    base = _ebay_base_url(env)
    headers = {
        "Authorization": f"Bearer {token}",
        "X-EBAY-C-MARKETPLACE-ID": marketplace,
    }

    async with httpx.AsyncClient(timeout=25.0) as client:
        if kind == "restful":
            resp = await client.get(f"{base}/buy/browse/v1/item/{identifier}", headers=headers)
        else:
            resp = await client.get(
                f"{base}/buy/browse/v1/item/get_item_by_legacy_id",
                headers=headers,
                params={"legacy_item_id": identifier},
            )

    if resp.status_code == 404:
        raise ValueError(f"eBay item '{identifier}' was not found or has ended.")
    if resp.status_code >= 400:
        raise RuntimeError(f"eBay Browse GetItem failed ({resp.status_code}): {resp.text[:250]}")

    raw_item = resp.json()
    summary = _parse_summary_from_browse_item(raw_item)
    localized_aspects = {
        str(a.get("name")): str(a.get("value"))
        for a in (raw_item.get("localizedAspects") or [])
        if isinstance(a, dict) and a.get("name") and a.get("value")
    }
    seller_listing, physical_specs, excerpt = extract_numismatic_listing_fields(
        title=summary.title,
        description_html=str(raw_item.get("description") or raw_item.get("shortDescription") or ""),
        localized_aspects=localized_aspects,
        asking_price_usd=summary.price_usd,
        item_web_url=summary.item_web_url,
        seller_username=summary.seller_username,
        seller_feedback_pct=summary.seller_feedback_pct,
    )

    downloaded_images = await _download_ebay_images(summary.image_urls, max_images=req.max_images)
    detection = triage_uploaded_images(downloaded_images)

    return EbayFetchedListing(
        mode="live",
        item=summary,
        seller_listing=seller_listing,
        physical_specs=physical_specs,
        localized_aspects=localized_aspects,
        description_excerpt=excerpt,
        detection=detection,
        notes=[
            f"Fetched {len(downloaded_images)} gallery photo(s) and {len(localized_aspects)} item specifics live from eBay ({marketplace})."
        ],
    )
