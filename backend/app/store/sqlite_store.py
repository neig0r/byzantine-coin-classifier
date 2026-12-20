from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from app.config import get_settings
from app.schemas.coin import CoinAnalysisReport
from app.schemas.ebay import (
    EbayListingSummary,
    HistorySortBy,
    StoredChecksListResponse,
    StoredChecksStats,
    StoredListingCheckDetail,
    StoredListingCheckSummary,
)

_RISK_ORDER = {"low": 0, "moderate": 1, "elevated": 2, "high": 3}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class ListingCheckStore:
    """Thread-safe SQLite store caching coin check outcomes per listing key so work is never duplicated."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS listing_checks (
                    listing_key TEXT PRIMARY KEY,
                    item_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    item_web_url TEXT NOT NULL,
                    thumbnail_url TEXT NOT NULL DEFAULT '',
                    price_usd REAL,
                    currency TEXT NOT NULL DEFAULT 'USD',
                    seller_username TEXT NOT NULL DEFAULT '',
                    seller_feedback_pct REAL,
                    buying_options_json TEXT NOT NULL DEFAULT '[]',
                    item_end_date TEXT,
                    item_creation_date TEXT,
                    source_mode TEXT NOT NULL DEFAULT 'demo_fixtures',
                    checked_at TEXT NOT NULL,
                    provider_used TEXT NOT NULL,
                    model_used TEXT NOT NULL,
                    coins_count INTEGER NOT NULL DEFAULT 1,
                    primary_ruler TEXT NOT NULL,
                    primary_denomination TEXT NOT NULL,
                    primary_mint TEXT NOT NULL,
                    primary_reference TEXT NOT NULL DEFAULT '',
                    risk_level TEXT NOT NULL,
                    risk_score INTEGER NOT NULL,
                    seller_status TEXT NOT NULL,
                    seller_accuracy_score INTEGER,
                    market_value_usd_low INTEGER NOT NULL DEFAULT 0,
                    market_value_usd_high INTEGER NOT NULL DEFAULT 0,
                    price_vs_market_verdict TEXT NOT NULL DEFAULT 'unknown',
                    summary_headline TEXT NOT NULL,
                    reports_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_checks_checked_at ON listing_checks(checked_at DESC)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_checks_end_date ON listing_checks(item_end_date ASC)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_checks_created_date ON listing_checks(item_creation_date DESC)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_checks_risk ON listing_checks(risk_score DESC)"
            )
            conn.commit()

    def save_outcome(
        self,
        *,
        listing_key: str,
        item: EbayListingSummary,
        reports: list[CoinAnalysisReport],
        source_mode: str = "demo_fixtures",
    ) -> StoredListingCheckDetail:
        if not reports:
            raise ValueError("Cannot save a check outcome with empty reports.")

        # Pick the highest-risk report as the primary triage headline for multi-coin lots
        primary = max(reports, key=lambda r: (_RISK_ORDER.get(r.authenticity.risk_level, 0), r.authenticity.risk_score))
        checked_at = utc_now_iso()
        primary_ref = primary.attribution.catalog_references[0].code if primary.attribution.catalog_references else ""
        total_low = sum(r.rarity_valuation.market_value_usd_low for r in reports)
        total_high = sum(r.rarity_valuation.market_value_usd_high for r in reports)
        thumb = item.thumbnail_url or (
            primary.region_thumbnails[0].crop_data_url if primary.region_thumbnails else ""
        )

        reports_json = json.dumps([r.model_dump(mode="json") for r in reports])
        buying_json = json.dumps(item.buying_options or [])

        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO listing_checks (
                    listing_key, item_id, title, item_web_url, thumbnail_url,
                    price_usd, currency, seller_username, seller_feedback_pct,
                    buying_options_json, item_end_date, item_creation_date, source_mode,
                    checked_at, provider_used, model_used, coins_count,
                    primary_ruler, primary_denomination, primary_mint, primary_reference,
                    risk_level, risk_score, seller_status, seller_accuracy_score,
                    market_value_usd_low, market_value_usd_high, price_vs_market_verdict,
                    summary_headline, reports_json
                ) VALUES (
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?
                )
                ON CONFLICT(listing_key) DO UPDATE SET
                    item_id = excluded.item_id,
                    title = excluded.title,
                    item_web_url = excluded.item_web_url,
                    thumbnail_url = excluded.thumbnail_url,
                    price_usd = excluded.price_usd,
                    currency = excluded.currency,
                    seller_username = excluded.seller_username,
                    seller_feedback_pct = excluded.seller_feedback_pct,
                    buying_options_json = excluded.buying_options_json,
                    item_end_date = excluded.item_end_date,
                    item_creation_date = excluded.item_creation_date,
                    source_mode = excluded.source_mode,
                    checked_at = excluded.checked_at,
                    provider_used = excluded.provider_used,
                    model_used = excluded.model_used,
                    coins_count = excluded.coins_count,
                    primary_ruler = excluded.primary_ruler,
                    primary_denomination = excluded.primary_denomination,
                    primary_mint = excluded.primary_mint,
                    primary_reference = excluded.primary_reference,
                    risk_level = excluded.risk_level,
                    risk_score = excluded.risk_score,
                    seller_status = excluded.seller_status,
                    seller_accuracy_score = excluded.seller_accuracy_score,
                    market_value_usd_low = excluded.market_value_usd_low,
                    market_value_usd_high = excluded.market_value_usd_high,
                    price_vs_market_verdict = excluded.price_vs_market_verdict,
                    summary_headline = excluded.summary_headline,
                    reports_json = excluded.reports_json
                """,
                (
                    listing_key,
                    item.item_id,
                    item.title,
                    item.item_web_url,
                    thumb,
                    item.price_usd,
                    item.currency,
                    item.seller_username,
                    item.seller_feedback_pct,
                    buying_json,
                    item.item_end_date,
                    item.item_creation_date,
                    source_mode,
                    checked_at,
                    primary.provider_used,
                    primary.model_used,
                    len(reports),
                    primary.attribution.ruler,
                    primary.attribution.denomination,
                    primary.attribution.mint,
                    primary_ref,
                    primary.authenticity.risk_level,
                    primary.authenticity.risk_score,
                    primary.seller_verification.overall_status,
                    primary.seller_verification.accuracy_score,
                    total_low,
                    total_high,
                    primary.rarity_valuation.price_vs_market_verdict,
                    primary.summary_headline,
                    reports_json,
                ),
            )
            conn.commit()

        saved = self.get_check(listing_key)
        assert saved is not None
        return saved

    def _row_to_summary(self, row: sqlite3.Row) -> StoredListingCheckSummary:
        return StoredListingCheckSummary(
            listing_key=row["listing_key"],
            item_id=row["item_id"],
            title=row["title"],
            item_web_url=row["item_web_url"],
            thumbnail_url=row["thumbnail_url"] or "",
            price_usd=row["price_usd"],
            currency=row["currency"] or "USD",
            seller_username=row["seller_username"] or "",
            seller_feedback_pct=row["seller_feedback_pct"],
            buying_options=json.loads(row["buying_options_json"] or "[]"),
            item_end_date=row["item_end_date"],
            item_creation_date=row["item_creation_date"],
            source_mode=row["source_mode"],
            checked_at=row["checked_at"],
            provider_used=row["provider_used"],
            model_used=row["model_used"],
            coins_count=row["coins_count"],
            primary_ruler=row["primary_ruler"],
            primary_denomination=row["primary_denomination"],
            primary_mint=row["primary_mint"],
            primary_reference=row["primary_reference"] or "",
            risk_level=row["risk_level"],
            risk_score=row["risk_score"],
            seller_status=row["seller_status"],
            seller_accuracy_score=row["seller_accuracy_score"],
            market_value_usd_low=row["market_value_usd_low"],
            market_value_usd_high=row["market_value_usd_high"],
            price_vs_market_verdict=row["price_vs_market_verdict"] or "unknown",
            summary_headline=row["summary_headline"],
        )

    def get_checked_metadata(self, listing_keys: list[str]) -> dict[str, dict]:
        if not listing_keys:
            return {}
        placeholders = ",".join("?" for _ in listing_keys)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT listing_key, checked_at, risk_level, seller_status
                FROM listing_checks
                WHERE listing_key IN ({placeholders})
                """,
                listing_keys,
            ).fetchall()
        return {
            row["listing_key"]: {
                "checked_at": row["checked_at"],
                "risk_level": row["risk_level"],
                "seller_status": row["seller_status"],
            }
            for row in rows
        }

    def get_check(self, listing_key: str) -> StoredListingCheckDetail | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM listing_checks WHERE listing_key = ?",
                (listing_key,),
            ).fetchone()
        if row is None:
            return None
        summary = self._row_to_summary(row)
        raw_reports = json.loads(row["reports_json"] or "[]")
        reports = [CoinAnalysisReport.model_validate(r) for r in raw_reports]
        return StoredListingCheckDetail(**summary.model_dump(), reports=reports)

    def list_checks(
        self,
        *,
        sort_by: HistorySortBy = "checked_at",
        order: str = "desc",
        risk_level: str | None = None,
        seller_status: str | None = None,
        auctions_only: bool = False,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> StoredChecksListResponse:
        where_clauses: list[str] = []
        params: list[object] = []

        if risk_level:
            where_clauses.append("risk_level = ?")
            params.append(risk_level)
        if seller_status:
            where_clauses.append("seller_status = ?")
            params.append(seller_status)
        if auctions_only:
            where_clauses.append("buying_options_json LIKE '%AUCTION%'")
        if search and search.strip():
            like = f"%{search.strip()}%"
            where_clauses.append(
                "(title LIKE ? OR primary_ruler LIKE ? OR primary_denomination LIKE ? OR primary_mint LIKE ? OR primary_reference LIKE ? OR seller_username LIKE ? OR listing_key LIKE ?)"
            )
            params.extend([like, like, like, like, like, like, like])

        where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

        dir_sql = "ASC" if order.lower() == "asc" else "DESC"
        if sort_by == "item_end_date":
            # Put listings with known auction end dates first in requested chronological order
            order_sql = f"CASE WHEN item_end_date IS NULL OR item_end_date = '' THEN 1 ELSE 0 END ASC, item_end_date {dir_sql}, checked_at DESC"
        elif sort_by == "item_creation_date":
            order_sql = f"CASE WHEN item_creation_date IS NULL OR item_creation_date = '' THEN 1 ELSE 0 END ASC, item_creation_date {dir_sql}, checked_at DESC"
        elif sort_by == "risk_score":
            order_sql = f"risk_score {dir_sql}, checked_at DESC"
        else:
            order_sql = f"checked_at {dir_sql}"

        with self._lock, self._connect() as conn:
            total = int(
                conn.execute(
                    f"SELECT COUNT(*) FROM listing_checks {where_sql}", params
                ).fetchone()[0]
            )
            rows = conn.execute(
                f"SELECT * FROM listing_checks {where_sql} ORDER BY {order_sql} LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()

            stats_row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_checked,
                    SUM(CASE WHEN seller_status = 'verified' THEN 1 ELSE 0 END) AS verified_count,
                    SUM(CASE WHEN seller_status = 'misattributed' THEN 1 ELSE 0 END) AS misattributed_count,
                    SUM(CASE WHEN risk_level IN ('high', 'elevated') THEN 1 ELSE 0 END) AS high_risk_count,
                    SUM(CASE WHEN price_vs_market_verdict = 'great_deal' THEN 1 ELSE 0 END) AS great_deal_count,
                    SUM(CASE WHEN buying_options_json LIKE '%AUCTION%' THEN 1 ELSE 0 END) AS auctions_count
                FROM listing_checks
                """
            ).fetchone()

        stats = StoredChecksStats(
            total_checked=int(stats_row["total_checked"] or 0),
            verified_count=int(stats_row["verified_count"] or 0),
            misattributed_count=int(stats_row["misattributed_count"] or 0),
            high_risk_count=int(stats_row["high_risk_count"] or 0),
            great_deal_count=int(stats_row["great_deal_count"] or 0),
            auctions_count=int(stats_row["auctions_count"] or 0),
        )
        return StoredChecksListResponse(
            total=total,
            stats=stats,
            items=[self._row_to_summary(r) for r in rows],
        )

    def delete_check(self, listing_key: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM listing_checks WHERE listing_key = ?",
                (listing_key,),
            )
            conn.commit()
            return cur.rowcount > 0

    def clear_all(self) -> int:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM listing_checks")
            conn.commit()
            return cur.rowcount


_STORE_SINGLETON: ListingCheckStore | None = None
_SINGLETON_LOCK = threading.Lock()


def get_check_store() -> ListingCheckStore:
    global _STORE_SINGLETON
    settings = get_settings()
    target = settings.resolved_db_path
    with _SINGLETON_LOCK:
        if _STORE_SINGLETON is None or _STORE_SINGLETON.db_path != target:
            _STORE_SINGLETON = ListingCheckStore(target)
        return _STORE_SINGLETON
