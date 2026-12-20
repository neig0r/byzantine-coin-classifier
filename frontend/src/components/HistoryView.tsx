"use client";

import { useEffect, useState } from "react";
import { deleteStoredCheck, fetchStoredChecks } from "@/lib/api";
import type {
  HistorySortBy,
  StoredChecksStats,
  StoredListingCheckSummary,
} from "@/lib/types";

interface HistoryViewProps {
  refreshToken: number;
  onOpenCachedDossier: (listingKey: string) => void;
  onRecheckListing: (urlOrItemId: string) => void;
  onGoToBatchRunner: () => void;
  onCountChange: (total: number) => void;
}

type SortOptionKey =
  | "checked_desc"
  | "checked_asc"
  | "end_asc"
  | "created_desc"
  | "risk_desc";

const SORT_MAP: Record<SortOptionKey, { sort_by: HistorySortBy; order: "asc" | "desc"; label: string }> = {
  checked_desc: { sort_by: "checked_at", order: "desc", label: "Checked Time: Newest First" },
  checked_asc: { sort_by: "checked_at", order: "asc", label: "Checked Time: Oldest First" },
  end_asc: { sort_by: "item_end_date", order: "asc", label: "Auction End Time: Ending Soonest" },
  created_desc: { sort_by: "item_creation_date", order: "desc", label: "Listing Created: Newest First" },
  risk_desc: { sort_by: "risk_score", order: "desc", label: "Counterfeit Risk: Highest First" },
};

function formatTimestamp(iso?: string | null): string {
  if (!iso) return "—";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return iso;
  return dt.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatRelativeTime(iso?: string | null): string {
  if (!iso) return "";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return "";
  const diffMs = dt.getTime() - Date.now();
  const absMins = Math.round(Math.abs(diffMs) / 60000);
  if (absMins < 1) return diffMs >= 0 ? "ending now" : "just now";
  if (absMins < 60) return diffMs >= 0 ? `in ${absMins}m` : `${absMins}m ago`;
  const hrs = Math.floor(absMins / 60);
  const mins = absMins % 60;
  if (hrs < 48) {
    const label = mins > 0 ? `${hrs}h ${mins}m` : `${hrs}h`;
    return diffMs >= 0 ? `in ${label}` : `${label} ago`;
  }
  const days = Math.round(hrs / 24);
  return diffMs >= 0 ? `in ${days}d` : `${days}d ago`;
}

function riskBadgeClass(level: string): string {
  if (level === "low") return "badge-pass";
  if (level === "moderate") return "badge-caution";
  return "badge-danger";
}

function sellerBadgeClass(status: string): string {
  if (status === "verified") return "badge-pass";
  if (status === "minor_issues") return "badge-caution";
  if (status === "not_provided") return "badge-neutral";
  return "badge-danger";
}

export function HistoryView({
  refreshToken,
  onOpenCachedDossier,
  onRecheckListing,
  onGoToBatchRunner,
  onCountChange,
}: HistoryViewProps) {
  const [sortKey, setSortKey] = useState<SortOptionKey>("checked_desc");
  const [quickFilter, setQuickFilter] = useState<
    "all" | "auctions" | "high_risk" | "misattributed" | "verified"
  >("all");
  const [searchText, setSearchText] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [items, setItems] = useState<StoredListingCheckSummary[]>([]);
  const [stats, setStats] = useState<StoredChecksStats>({
    total_checked: 0,
    verified_count: 0,
    misattributed_count: 0,
    high_risk_count: 0,
    great_deal_count: 0,
    auctions_count: 0,
  });
  const [busyKey, setBusyKey] = useState<string | null>(null);

  const loadHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const sortConf = SORT_MAP[sortKey];
      const res = await fetchStoredChecks({
        sort_by: sortConf.sort_by,
        order: sortConf.order,
        auctions_only: quickFilter === "auctions",
        risk_level: quickFilter === "high_risk" ? "high" : undefined,
        seller_status:
          quickFilter === "misattributed"
            ? "misattributed"
            : quickFilter === "verified"
              ? "verified"
              : undefined,
        q: searchText.trim() || undefined,
        limit: 100,
      });
      setItems(res.items);
      setStats(res.stats);
      onCountChange(res.stats.total_checked);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Could not load stored check outcomes.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      loadHistory();
    }, 120);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sortKey, quickFilter, searchText, refreshToken]);

  const handleDelete = async (listingKey: string) => {
    setBusyKey(listingKey);
    try {
      await deleteStoredCheck(listingKey);
      await loadHistory();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Failed to remove cached check.");
    } finally {
      setBusyKey(null);
    }
  };

  return (
    <div>
      <div className="triage-header">
        <div>
          <div className="hero-eyebrow">Stage 04 · Persistent Check Outcome Store</div>
          <h1 style={{ fontSize: "clamp(1.65rem, 2.8vw, 2.2rem)", fontWeight: 600 }}>
            Past Listing Audits &amp; Time-Ordered Ledger
          </h1>
          <p style={{ margin: "4px 0 0", color: "var(--ink-secondary)", fontSize: "0.9rem" }}>
            Every analyzed eBay listing is cached automatically so future batch runs skip already-checked
            offers. Order results by checked time, upcoming auction end time, or listing creation time.
          </p>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button
            id="history-refresh-btn"
            type="button"
            className="btn btn-secondary"
            onClick={loadHistory}
            disabled={loading}
          >
            ↻ Refresh
          </button>
          <button
            id="history-go-batch-btn"
            type="button"
            className="btn btn-accent"
            onClick={onGoToBatchRunner}
          >
            + Run Next Batch →
          </button>
        </div>
      </div>

      {/* Aggregate KPI Strip */}
      <div className="plate" style={{ marginBottom: 18, overflow: "hidden" }}>
        <div className="metrics-strip">
          <div className="metric-cell">
            <div className="metric-label">Total Cached Listings</div>
            <div className="metric-value">{stats.total_checked}</div>
            <div className="metric-sub">{stats.auctions_count} auction(s) tracked</div>
          </div>
          <div className="metric-cell">
            <div className="metric-label">Verified Claims</div>
            <div className="metric-value" style={{ color: "var(--status-pass-ink)" }}>
              {stats.verified_count}
            </div>
            <div className="metric-sub">{stats.great_deal_count} flagged below market value</div>
          </div>
          <div className="metric-cell">
            <div className="metric-label">Misattributed</div>
            <div className="metric-value" style={{ color: "var(--status-caution-ink)" }}>
              {stats.misattributed_count}
            </div>
            <div className="metric-sub">Photo disagreed with seller claims</div>
          </div>
          <div className="metric-cell">
            <div className="metric-label">Elevated / High Forgery Risk</div>
            <div className="metric-value" style={{ color: "var(--status-danger-ink)" }}>
              {stats.high_risk_count}
            </div>
            <div className="metric-sub">Suspect cast, metrology, or legend flags</div>
          </div>
        </div>
      </div>

      {/* Filter & Time Ordering Bar */}
      <div className="plate plate-pad" style={{ marginBottom: 18 }}>
        <div className="history-controls-row">
          <div className="ebay-preset-row" style={{ marginBottom: 0 }}>
            {(
              [
                ["all", "All Checks"],
                ["auctions", "Auctions Only"],
                ["high_risk", "High Forgery Risk"],
                ["misattributed", "Misattributed"],
                ["verified", "Verified"],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                id={`history-filter-${id}`}
                type="button"
                className={`btn btn-sm ${quickFilter === id ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setQuickFilter(id)}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="history-sort-search">
            <input
              id="history-search-input"
              type="search"
              className="history-search-input"
              placeholder="Filter ruler, title, SB ref, seller, #ID..."
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
            />
            <select
              id="history-sort-select"
              aria-label="Order results by time or risk"
              className="history-sort-select"
              value={sortKey}
              onChange={(e) => setSortKey(e.target.value as SortOptionKey)}
            >
              {(Object.entries(SORT_MAP) as [SortOptionKey, { label: string }][]).map(
                ([k, conf]) => (
                  <option key={k} value={k}>
                    {conf.label}
                  </option>
                )
              )}
            </select>
          </div>
        </div>
      </div>

      {error && (
        <div className="notice-banner notice-error" role="alert">
          <span>{error}</span>
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => setError(null)}>
            Dismiss
          </button>
        </div>
      )}

      {/* Results Ledger */}
      {loading && items.length === 0 ? (
        <div className="plate plate-pad" style={{ textAlign: "center", color: "var(--ink-muted)" }}>
          Loading stored check outcomes...
        </div>
      ) : items.length === 0 ? (
        <div className="plate plate-pad" style={{ textAlign: "center" }}>
          <h2 style={{ fontSize: "1.4rem", marginBottom: 6 }}>No stored listing checks yet</h2>
          <p style={{ color: "var(--ink-secondary)", fontSize: "0.9rem", maxWidth: 500, margin: "0 auto 16px" }}>
            Run a batch scan on the next upcoming Byzantine auctions or newest listings, or audit any
            single eBay offer—every result will be stored here automatically.
          </p>
          <button
            type="button"
            className="btn btn-accent"
            onClick={onGoToBatchRunner}
          >
            Open eBay Batch Runner →
          </button>
        </div>
      ) : (
        <div className="history-ledger">
          {items.map((item) => {
            const isAuction = item.buying_options.includes("AUCTION");
            return (
              <article key={item.listing_key} className="plate history-row">
                <div className="history-thumb-col">
                  {item.thumbnail_url ? (
                    <img
                      src={item.thumbnail_url}
                      alt={item.title}
                      className="history-thumb"
                      loading="lazy"
                    />
                  ) : (
                    <div className="history-thumb-placeholder">No photo</div>
                  )}
                  <span className="font-mono" style={{ fontSize: "0.7rem", color: "var(--ink-muted)" }}>
                    #{item.listing_key}
                  </span>
                </div>

                <div className="history-main-col">
                  <div className="history-top-meta">
                    <span className={`badge ${riskBadgeClass(item.risk_level)}`}>
                      Risk: {item.risk_level.toUpperCase()} ({item.risk_score}/100)
                    </span>
                    <span className={`badge ${sellerBadgeClass(item.seller_status)}`}>
                      Seller: {item.seller_status.replaceAll("_", " ").toUpperCase()}
                      {item.seller_accuracy_score != null ? ` (${item.seller_accuracy_score}%)` : ""}
                    </span>
                    {isAuction && <span className="badge badge-neutral">AUCTION</span>}
                    {item.coins_count > 1 && (
                      <span className="badge badge-neutral">{item.coins_count} COINS LOT</span>
                    )}
                    {item.price_vs_market_verdict === "great_deal" && (
                      <span className="badge badge-pass">DEAL SIGNAL</span>
                    )}
                  </div>

                  <h3 className="history-item-title">{item.title}</h3>

                  <div className="history-attribution-line">
                    <strong>{item.primary_ruler}</strong> — {item.primary_denomination} ·{" "}
                    {item.primary_mint}
                    {item.primary_reference && (
                      <span className="font-mono" style={{ marginLeft: 6, color: "var(--accent-bronze)" }}>
                        [{item.primary_reference}]
                      </span>
                    )}
                  </div>

                  {/* Time Metadata Strip */}
                  <div className="history-times-strip">
                    <span>
                      <strong>Checked:</strong> {formatTimestamp(item.checked_at)}{" "}
                      <span style={{ color: "var(--ink-muted)" }}>
                        ({formatRelativeTime(item.checked_at)})
                      </span>
                    </span>
                    {item.item_end_date && (
                      <span>
                        <strong>{isAuction ? "Auction Ends:" : "Listing Ends:"}</strong>{" "}
                        {formatTimestamp(item.item_end_date)}{" "}
                        <span style={{ color: "var(--accent-bronze)", fontWeight: 600 }}>
                          ({formatRelativeTime(item.item_end_date)})
                        </span>
                      </span>
                    )}
                    {item.item_creation_date && (
                      <span>
                        <strong>Listed:</strong> {formatTimestamp(item.item_creation_date)}{" "}
                        <span style={{ color: "var(--ink-muted)" }}>
                          ({formatRelativeTime(item.item_creation_date)})
                        </span>
                      </span>
                    )}
                  </div>
                </div>

                <div className="history-side-col">
                  <div className="history-price-box">
                    <div className="spec-k">Ask vs Est. Market</div>
                    <div className="font-display" style={{ fontSize: "1.35rem", fontWeight: 700 }}>
                      {item.price_usd != null ? `$${item.price_usd.toLocaleString()}` : "See eBay"}
                    </div>
                    <div style={{ fontSize: "0.78rem", color: "var(--ink-secondary)" }}>
                      Est. ${item.market_value_usd_low.toLocaleString()}–$
                      {item.market_value_usd_high.toLocaleString()}
                    </div>
                  </div>

                  <div className="history-actions">
                    <button
                      id={`open-cached-dossier-${item.listing_key}`}
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => onOpenCachedDossier(item.listing_key)}
                    >
                      Open Dossier →
                    </button>
                    <div style={{ display: "flex", gap: 6 }}>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        style={{ flex: 1 }}
                        onClick={() => onRecheckListing(item.listing_key)}
                        title="Re-fetch photos and run fresh audit"
                      >
                        Re-audit
                      </button>
                      <a
                        href={item.item_web_url}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-secondary btn-sm"
                      >
                        eBay ↗
                      </a>
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        disabled={busyKey === item.listing_key}
                        onClick={() => handleDelete(item.listing_key)}
                        title="Delete from cache store"
                      >
                        ✕
                      </button>
                    </div>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
