from __future__ import annotations

import asyncio
import uuid

from app.config import Settings
from app.ebay.client import fetch_ebay_listing, search_ebay_listings
from app.pipeline.analyzer import analyze_coin_groups
from app.schemas.coin import (
    AnalyzeRequest,
    CoinGroupAnalysisInput,
    RegionForAnalysis,
)
from app.schemas.ebay import (
    BatchItemOutcome,
    BatchJobStatus,
    BatchRunRequest,
    EbayFetchItemRequest,
    EbayListingSummary,
    EbaySearchRequest,
)
from app.store.sqlite_store import ListingCheckStore, get_check_store, utc_now_iso

# In-memory registry of active & recent batch jobs (persisted outcomes live in SQLite)
_BATCH_JOBS: dict[str, BatchJobStatus] = {}
_BATCH_TASKS: dict[str, asyncio.Task] = {}


def get_batch_job(job_id: str) -> BatchJobStatus | None:
    return _BATCH_JOBS.get(job_id)


def list_batch_jobs(limit: int = 10) -> list[BatchJobStatus]:
    jobs = sorted(_BATCH_JOBS.values(), key=lambda j: j.started_at, reverse=True)
    return jobs[:limit]


async def _execute_batch_job(
    job: BatchJobStatus,
    req: BatchRunRequest,
    settings: Settings,
    store: ListingCheckStore,
) -> None:
    try:
        sort_mode = "endingSoonest" if req.mode == "ending_auctions" else "newlyListed"
        buying_opt = "AUCTION" if req.mode == "ending_auctions" else None

        # Page through eBay results (up to 4 pages of 50 = 200 items) to find up to batch_size unchecked listings
        to_process: list[EbayListingSummary] = []
        seen_keys: set[str] = set()
        page_size = min(50, max(req.batch_size, 25))
        max_pages = 4

        for page_idx in range(max_pages):
            if len(to_process) >= req.batch_size:
                break
            search_res = await search_ebay_listings(
                EbaySearchRequest(
                    query=req.query,
                    exclude_keywords=req.exclude_keywords,
                    category_id=req.category_id,
                    min_price_usd=req.min_price_usd,
                    max_price_usd=req.max_price_usd,
                    buying_option=buying_opt,
                    sort=sort_mode,
                    limit=page_size,
                    offset=page_idx * page_size,
                    credentials=req.ebay_credentials,
                ),
                settings=settings,
                store=store,
            )
            if page_idx == 0 and search_res.notes:
                job.notes.extend(search_res.notes)

            if not search_res.items:
                break

            keys = [it.legacy_item_id or it.item_id for it in search_res.items]
            checked_map = store.get_checked_metadata(keys) if req.skip_checked else {}

            for item in search_res.items:
                key = item.legacy_item_id or item.item_id
                if key in seen_keys:
                    continue
                seen_keys.add(key)
                job.candidates_scanned += 1

                if req.skip_checked and key in checked_map:
                    cached = checked_map[key]
                    job.skipped_cached += 1
                    job.outcomes.append(
                        BatchItemOutcome(
                            listing_key=key,
                            title=item.title,
                            status="skipped_cached",
                            risk_level=cached["risk_level"],
                            seller_status=cached["seller_status"],
                        )
                    )
                    continue

                to_process.append(item)
                if len(to_process) >= req.batch_size:
                    break

            if len(search_res.items) < page_size:
                break

        if not to_process:
            job.notes.append(
                "No unchecked listings found matching this filter — all discovered listings are already in your check store."
            )
            job.status = "completed"
            job.finished_at = utc_now_iso()
            return

        # Process unchecked listings with bounded concurrency (3 workers)
        sem = asyncio.Semaphore(3)

        async def _process_one(summary: EbayListingSummary) -> None:
            key = summary.legacy_item_id or summary.item_id
            async with sem:
                try:
                    fetched = await fetch_ebay_listing(
                        EbayFetchItemRequest(
                            url_or_item_id=summary.legacy_item_id or summary.item_id,
                            max_images=4,
                            credentials=req.ebay_credentials,
                        ),
                        settings=settings,
                    )
                    # Preserve end/creation timestamps from search summary if GetItem omitted them
                    if not fetched.item.item_end_date and summary.item_end_date:
                        fetched.item.item_end_date = summary.item_end_date
                    if not fetched.item.item_creation_date and summary.item_creation_date:
                        fetched.item.item_creation_date = summary.item_creation_date

                    grouped: dict[str, list[RegionForAnalysis]] = {}
                    for reg in fetched.detection.regions:
                        if reg.guessed_role == "ignore":
                            continue
                        grouped.setdefault(reg.coin_group_id, []).append(
                            RegionForAnalysis(
                                region_id=reg.region_id,
                                source_filename=reg.source_filename,
                                role=reg.guessed_role,
                                crop_data_url=reg.crop_data_url,
                                enhanced_crop_data_url=reg.enhanced_crop_data_url,
                                shape_profile=reg.shape_profile,
                                dominant_metal_hint=reg.dominant_metal_hint,
                                sharpness_score=reg.sharpness_score,
                            )
                        )

                    if not grouped:
                        raise ValueError("No coin regions detected in listing photos.")

                    groups = [
                        CoinGroupAnalysisInput(
                            group_id=gid,
                            label=f"Coin {idx}",
                            regions=regs,
                            physical_specs=fetched.physical_specs if len(grouped) == 1 else None,
                            seller_listing=fetched.seller_listing,
                        )
                        for idx, (gid, regs) in enumerate(sorted(grouped.items()), start=1)
                    ]

                    analysis = await analyze_coin_groups(
                        AnalyzeRequest(
                            provider=req.provider,
                            model=req.model,
                            api_key=req.api_key,
                            groups=groups,
                            enable_nomisma_lookup=req.enable_nomisma_lookup,
                        ),
                        settings=settings,
                    )
                    saved = store.save_outcome(
                        listing_key=key,
                        item=fetched.item,
                        reports=analysis.reports,
                        source_mode=fetched.mode,
                    )
                    job.newly_analyzed += 1
                    job.outcomes.append(
                        BatchItemOutcome(
                            listing_key=key,
                            title=fetched.item.title,
                            status="analyzed",
                            risk_level=saved.risk_level,
                            seller_status=saved.seller_status,
                        )
                    )
                except Exception as exc:
                    job.failed_count += 1
                    job.outcomes.append(
                        BatchItemOutcome(
                            listing_key=key,
                            title=summary.title,
                            status="failed",
                            error=str(exc)[:220],
                        )
                    )

        await asyncio.gather(*[_process_one(it) for it in to_process])
        job.status = "completed"
        job.finished_at = utc_now_iso()
    except Exception as exc:
        job.status = "failed"
        job.notes.append(f"Batch failed: {exc}")
        job.finished_at = utc_now_iso()


async def run_batch_sync(
    req: BatchRunRequest,
    settings: Settings,
    store: ListingCheckStore | None = None,
) -> BatchJobStatus:
    active_store = store or get_check_store()
    job = BatchJobStatus(
        job_id=f"batch-{uuid.uuid4().hex[:8]}",
        status="running",
        mode=req.mode,
        query=req.query,
        requested_batch_size=req.batch_size,
        started_at=utc_now_iso(),
    )
    _BATCH_JOBS[job.job_id] = job
    await _execute_batch_job(job, req, settings, active_store)
    return job


def start_batch_background(
    req: BatchRunRequest,
    settings: Settings,
    store: ListingCheckStore | None = None,
) -> BatchJobStatus:
    active_store = store or get_check_store()
    job = BatchJobStatus(
        job_id=f"batch-{uuid.uuid4().hex[:8]}",
        status="running",
        mode=req.mode,
        query=req.query,
        requested_batch_size=req.batch_size,
        started_at=utc_now_iso(),
    )
    _BATCH_JOBS[job.job_id] = job
    task = asyncio.create_task(_execute_batch_job(job, req, settings, active_store))
    _BATCH_TASKS[job.job_id] = task
    return job
