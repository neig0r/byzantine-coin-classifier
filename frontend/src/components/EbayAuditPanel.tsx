"use client";

import { useEffect, useRef, useState } from "react";
import {
  fetchBatchJob,
  fetchEbayItem,
  searchEbayListings,
  startBatchAnalysis,
} from "@/lib/api";
import type {
  BatchJobStatus,
  BatchMode,
  EbayCredentialsOverride,
  EbayFetchedListing,
  EbayListingSummary,
  EbaySort,
  EbayStatusResponse,
  ProviderName,
} from "@/lib/types";

interface EbayAuditPanelProps {
  ebayStatus: EbayStatusResponse | null;
  ebayCredentials: EbayCredentialsOverride;
  activeProvider: ProviderName;
  activeModel: string;
  apiKey: string;
  enableNomismaLookup: boolean;
  onFetchedListing: (fetched: EbayFetchedListing) => void;
  onOpenCachedDossier: (listingKey: string) => void;
  onOpenHistory: () => void;
  onBatchUpdated: () => void;
  onOpenSettings: () => void;
}

const PRESET_FILTERS: {
  label: string;
  query: string;
  exclude: string;
  categoryId: string;
}[] = [
  { label: "All Byzantine", query: "byzantine coin", exclude: "", categoryId: "4734" },
  { label: "Justinian Follis", query: "Justinian follis", exclude: "replica, copy", categoryId: "4734" },
  { label: "Gold Solidus", query: "solidus CONOB", exclude: "replica, copy", categoryId: "4734" },
  { label: "Scyphate Trachy", query: "trachy", exclude: "replica", categoryId: "4734" },
  { label: "No Lots / Replicas", query: "byzantine coin", exclude: "lot, replica, copy", categoryId: "4734" },
  { label: "Misattribution Test", query: "Justin II Nicomedia", exclude: "", categoryId: "4734" },
];

const EBAY_CATEGORY_OPTIONS = [
  { id: "4734", label: "Byzantine Coins (#4734)" },
  { id: "4732", label: "All Ancient Coins (#4732)" },
  { id: "4733", label: "Roman Imperial (#4733)" },
  { id: "4735", label: "Ancient Greek (#4735)" },
  { id: "", label: "All eBay Categories (None)" },
];

const BATCH_SIZE_PRESETS = [5, 10, 25, 50];

function formatShortRelative(iso?: string | null): string {
  if (!iso) return "";
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return "";
  const diffMins = Math.round((dt.getTime() - Date.now()) / 60000);
  const abs = Math.abs(diffMins);
  if (abs < 60) return diffMins >= 0 ? `ends in ${abs}m` : `listed ${abs}m ago`;
  const hrs = Math.round(abs / 60);
  if (hrs < 48) return diffMins >= 0 ? `ends in ${hrs}h` : `listed ${hrs}h ago`;
  const days = Math.round(hrs / 24);
  return diffMins >= 0 ? `ends in ${days}d` : `listed ${days}d ago`;
}

export function EbayAuditPanel({
  ebayStatus,
  ebayCredentials,
  activeProvider,
  activeModel,
  apiKey,
  enableNomismaLookup,
  onFetchedListing,
  onOpenCachedDossier,
  onOpenHistory,
  onBatchUpdated,
  onOpenSettings,
}: EbayAuditPanelProps) {
  const [urlInput, setUrlInput] = useState("");
  const [fetchingId, setFetchingId] = useState<string | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);

  // Unified customizable search & filter state (shared by Batch Runner + Listing Scanner)
  const [searchQuery, setSearchQuery] = useState("byzantine coin");
  const [excludeKeywords, setExcludeKeywords] = useState("");
  const [categoryId, setCategoryId] = useState("4734");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sort, setSort] = useState<EbaySort>("endingSoonest");
  const [auctionsOnly, setAuctionsOnly] = useState(false);

  // Batch runner state
  const [batchMode, setBatchMode] = useState<BatchMode>("ending_auctions");
  const [batchSize, setBatchSize] = useState<number>(10);
  const [skipChecked, setSkipChecked] = useState<boolean>(true);
  const [batchStarting, setBatchStarting] = useState<boolean>(false);
  const [activeJob, setActiveJob] = useState<BatchJobStatus | null>(null);
  const pollTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Search results state
  const [searching, setSearching] = useState(false);
  const [searchMode, setSearchMode] = useState<"live" | "demo_fixtures">("demo_fixtures");
  const [effectiveQueryEcho, setEffectiveQueryEcho] = useState("byzantine coin");
  const [searchNotes, setSearchNotes] = useState<string[]>([]);
  const [items, setItems] = useState<EbayListingSummary[]>([]);
  const [totalEstimated, setTotalEstimated] = useState(0);

  const effectiveLive =
    !ebayCredentials.use_demo_fixtures &&
    Boolean(
      (ebayCredentials.client_id || ebayStatus?.client_id_configured) &&
        (ebayCredentials.client_secret || ebayStatus?.client_secret_configured)
    );

  const runSearch = async (overrides?: {
    query?: string;
    exclude?: string;
    categoryId?: string;
    minPrice?: string;
    maxPrice?: string;
    sort?: EbaySort;
    auctionsOnly?: boolean;
  }) => {
    setLocalError(null);
    setSearching(true);
    try {
      const q = overrides?.query !== undefined ? overrides.query : searchQuery;
      const ex = overrides?.exclude !== undefined ? overrides.exclude : excludeKeywords;
      const cat = overrides?.categoryId !== undefined ? overrides.categoryId : categoryId;
      const minP = overrides?.minPrice !== undefined ? overrides.minPrice : minPrice;
      const maxP = overrides?.maxPrice !== undefined ? overrides.maxPrice : maxPrice;
      const srt = overrides?.sort !== undefined ? overrides.sort : sort;
      const auc = overrides?.auctionsOnly !== undefined ? overrides.auctionsOnly : auctionsOnly;

      const res = await searchEbayListings({
        query: q.trim() || "byzantine coin",
        exclude_keywords: ex.trim() || null,
        category_id: cat || null,
        min_price_usd: minP ? Number(minP) : null,
        max_price_usd: maxP ? Number(maxP) : null,
        buying_option: auc ? "AUCTION" : null,
        sort: srt,
        limit: 16,
        credentials: ebayCredentials,
      });
      setItems(res.items);
      setTotalEstimated(res.total_estimated);
      setSearchMode(res.mode);
      setEffectiveQueryEcho(res.query);
      setSearchNotes(res.notes);
    } catch (err: unknown) {
      setLocalError(err instanceof Error ? err.message : "eBay search failed.");
    } finally {
      setSearching(false);
    }
  };

  useEffect(() => {
    runSearch();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ebayCredentials.client_id, ebayCredentials.use_demo_fixtures, ebayCredentials.env]);

  useEffect(() => {
    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, []);

  const handleApplyPreset = (p: (typeof PRESET_FILTERS)[number]) => {
    setSearchQuery(p.query);
    setExcludeKeywords(p.exclude);
    setCategoryId(p.categoryId);
    runSearch({ query: p.query, exclude: p.exclude, categoryId: p.categoryId });
  };

  const handleStartBatch = async () => {
    setLocalError(null);
    setBatchStarting(true);
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }

    const clampedSize = Math.max(1, Math.min(50, Number(batchSize) || 10));
    try {
      const job = await startBatchAnalysis({
        mode: batchMode,
        batch_size: clampedSize,
        query: searchQuery.trim() || "byzantine coin",
        exclude_keywords: excludeKeywords.trim() || null,
        category_id: categoryId || null,
        min_price_usd: minPrice ? Number(minPrice) : null,
        max_price_usd: maxPrice ? Number(maxPrice) : null,
        skip_checked: skipChecked,
        provider: activeProvider,
        model: activeModel,
        api_key: apiKey.trim() || null,
        enable_nomisma_lookup: enableNomismaLookup,
        ebay_credentials: ebayCredentials,
      });
      setActiveJob(job);

      pollTimerRef.current = setInterval(async () => {
        try {
          const latest = await fetchBatchJob(job.job_id);
          setActiveJob(latest);
          if (latest.status !== "running") {
            if (pollTimerRef.current) {
              clearInterval(pollTimerRef.current);
              pollTimerRef.current = null;
            }
            onBatchUpdated();
            runSearch();
          }
        } catch {
          if (pollTimerRef.current) {
            clearInterval(pollTimerRef.current);
            pollTimerRef.current = null;
          }
        }
      }, 900);
    } catch (err: unknown) {
      setLocalError(err instanceof Error ? err.message : "Could not start batch analysis.");
    } finally {
      setBatchStarting(false);
    }
  };

  const handleAuditTarget = async (urlOrItemId: string) => {
    const trimmed = urlOrItemId.trim();
    if (!trimmed) {
      setLocalError("Paste an eBay listing URL or 10–14 digit item number first.");
      return;
    }
    setLocalError(null);
    setFetchingId(trimmed);
    try {
      const fetched = await fetchEbayItem({
        url_or_item_id: trimmed,
        max_images: 6,
        credentials: ebayCredentials,
      });
      onFetchedListing(fetched);
    } catch (err: unknown) {
      setLocalError(err instanceof Error ? err.message : "Could not fetch eBay listing.");
    } finally {
      setFetchingId(null);
    }
  };

  const batchProcessed = activeJob
    ? activeJob.newly_analyzed + activeJob.failed_count
    : 0;
  const batchProgressPct = activeJob
    ? activeJob.status === "completed"
      ? 100
      : Math.min(
          95,
          Math.round((batchProcessed / Math.max(1, activeJob.requested_batch_size)) * 100)
        )
    : 0;

  return (
    <div>
      {/* Status Banner */}
      <div className="notice-banner notice-info">
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <strong>eBay Browse API Integration</strong>
            <span className={`badge ${effectiveLive ? "badge-pass" : "badge-caution"}`}>
              {effectiveLive
                ? `LIVE EBAY (${(ebayCredentials.env || ebayStatus?.env || "production").toUpperCase()})`
                : "DEMO EBAY FIXTURES"}
            </span>
          </div>
          <div style={{ fontSize: "0.82rem", color: "var(--ink-secondary)", marginTop: 3 }}>
            {effectiveLive
              ? `Connected to eBay ${ebayCredentials.env || ebayStatus?.env || "production"} (${ebayCredentials.marketplace_id || ebayStatus?.marketplace_id || "EBAY_US"}). Outcomes are cached automatically in SQLite to avoid redoing work.`
              : ebayStatus?.note ||
                "Using realistic Demo eBay Fixtures. Outcomes are persisted in SQLite so repeat batches skip already-checked listings."}
          </div>
        </div>
        <button
          id="ebay-open-settings-btn"
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={onOpenSettings}
        >
          eBay API Settings ⚙
        </button>
      </div>

      {localError && (
        <div className="notice-banner notice-error" role="alert">
          <span>{localError}</span>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() => setLocalError(null)}
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Unified Custom Query Filter & Batch Runner */}
      <section className="plate plate-pad batch-runner-card" style={{ marginBottom: 22 }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "flex-start",
            gap: 12,
            flexWrap: "wrap",
            marginBottom: 14,
          }}
        >
          <div>
            <div className="spec-k">Custom Search Filter &amp; Batch Queue (Up to 50)</div>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 600 }}>
              Filter Byzantine Listings &amp; Run Next Batch
            </h2>
            <p style={{ margin: "4px 0 0", fontSize: "0.85rem", color: "var(--ink-secondary)" }}>
              Customize your eBay search query, excluded terms, category, and price range below—it
              drives both the live preview grid and the deduplicated batch analyzer.
            </p>
          </div>
          <button
            id="batch-open-history-btn"
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onOpenHistory}
          >
            View Past Results →
          </button>
        </div>

        {/* Preset Filter Chips */}
        <div className="ebay-preset-row">
          {PRESET_FILTERS.map((p) => (
            <button
              key={p.label}
              type="button"
              className={`btn btn-sm ${
                searchQuery === p.query && excludeKeywords === p.exclude
                  ? "btn-primary"
                  : "btn-secondary"
              }`}
              onClick={() => handleApplyPreset(p)}
            >
              {p.label}
            </button>
          ))}
        </div>

        {/* Custom Query, Exclusions, Category, Price Form */}
        <form
          className="form-grid"
          style={{ alignItems: "end", marginBottom: 16 }}
          onSubmit={(e) => {
            e.preventDefault();
            runSearch();
          }}
        >
          <div className="field" style={{ gridColumn: "span 2" }}>
            <label htmlFor="ebay-search-query">Custom Search Query</label>
            <input
              id="ebay-search-query"
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="e.g. Justinian follis, solidus CONOB, SB 163, Heraclius..."
            />
          </div>
          <div className="field" style={{ gridColumn: "span 2" }}>
            <label htmlFor="ebay-exclude-keywords">Exclude Keywords (comma-separated)</label>
            <input
              id="ebay-exclude-keywords"
              type="text"
              value={excludeKeywords}
              onChange={(e) => setExcludeKeywords(e.target.value)}
              placeholder="e.g. replica, copy, lot, reproduction"
            />
          </div>
          <div className="field">
            <label htmlFor="ebay-category-select">eBay Category</label>
            <select
              id="ebay-category-select"
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
            >
              {EBAY_CATEGORY_OPTIONS.map((c) => (
                <option key={c.id || "all"} value={c.id}>
                  {c.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="ebay-min-price">Min USD</label>
            <input
              id="ebay-min-price"
              type="number"
              min="0"
              placeholder="0"
              value={minPrice}
              onChange={(e) => setMinPrice(e.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="ebay-max-price">Max USD</label>
            <input
              id="ebay-max-price"
              type="number"
              min="0"
              placeholder="Any"
              value={maxPrice}
              onChange={(e) => setMaxPrice(e.target.value)}
            />
          </div>
          <div className="field">
            <button
              id="ebay-run-search-btn"
              type="submit"
              className="btn btn-secondary"
              disabled={searching}
            >
              {searching ? (
                <>
                  <span className="spinner" /> Filtering...
                </>
              ) : (
                "Apply Filter"
              )}
            </button>
          </div>
        </form>

        {/* Batch Mode & Size Controls */}
        <div
          className="batch-controls-grid"
          style={{ paddingTop: 14, borderTop: "1px solid var(--border-subtle)" }}
        >
          <div>
            <div className="spec-k" style={{ marginBottom: 6 }}>
              Batch Selection Order
            </div>
            <div className="batch-mode-toggle" role="radiogroup" aria-label="Batch selection order">
              <button
                id="batch-mode-auctions"
                type="button"
                className={`btn btn-sm ${batchMode === "ending_auctions" ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setBatchMode("ending_auctions")}
              >
                Next Auctions (by End Time)
              </button>
              <button
                id="batch-mode-newest"
                type="button"
                className={`btn btn-sm ${batchMode === "newest_listings" ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setBatchMode("newest_listings")}
              >
                Newest Listings
              </button>
            </div>
          </div>

          <div>
            <div className="spec-k" style={{ marginBottom: 6 }}>
              Batch Size (1–50 Unchecked)
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
              {BATCH_SIZE_PRESETS.map((sz) => (
                <button
                  key={sz}
                  id={`batch-size-${sz}`}
                  type="button"
                  className={`btn btn-sm ${batchSize === sz ? "btn-primary" : "btn-secondary"}`}
                  onClick={() => setBatchSize(sz)}
                >
                  {sz}
                </button>
              ))}
              <input
                id="batch-size-input"
                type="number"
                min={1}
                max={50}
                value={batchSize}
                onChange={(e) =>
                  setBatchSize(Math.max(1, Math.min(50, Number(e.target.value) || 1)))
                }
                style={{
                  width: 68,
                  padding: "6px 8px",
                  borderRadius: "var(--radius-sm)",
                  border: "1px solid var(--border-strong)",
                  background: "var(--bg-canvas)",
                  fontSize: "0.82rem",
                }}
                aria-label="Custom batch size up to 50"
              />
            </div>
          </div>
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            flexWrap: "wrap",
            marginTop: 14,
            paddingTop: 14,
            borderTop: "1px solid var(--border-subtle)",
          }}
        >
          <div style={{ display: "flex", gap: 16, flexWrap: "wrap", fontSize: "0.82rem" }}>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
              <input
                id="batch-skip-checked-chk"
                type="checkbox"
                checked={skipChecked}
                onChange={(e) => setSkipChecked(e.target.checked)}
              />
              Skip already-checked listings (avoid redoing work)
            </label>
            <span style={{ color: "var(--ink-muted)" }}>
              Active Query: <strong className="font-mono">{effectiveQueryEcho}</strong>
              {categoryId ? ` · Cat #${categoryId}` : ""}
            </span>
          </div>

          <button
            id="trigger-batch-analysis-btn"
            type="button"
            className="btn btn-accent"
            disabled={batchStarting || activeJob?.status === "running"}
            onClick={handleStartBatch}
          >
            {batchStarting || activeJob?.status === "running" ? (
              <>
                <span className="spinner" /> Running Batch...
              </>
            ) : (
              `Run Next ${batchSize} ${batchMode === "ending_auctions" ? "Auctions" : "Newest"} →`
            )}
          </button>
        </div>

        {/* Live Batch Progress Panel */}
        {activeJob && (
          <div className="batch-progress-box">
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 10,
                flexWrap: "wrap",
              }}
            >
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span
                  className={`badge ${
                    activeJob.status === "completed"
                      ? "badge-pass"
                      : activeJob.status === "failed"
                        ? "badge-danger"
                        : "badge-caution"
                  }`}
                >
                  {activeJob.status.toUpperCase()}
                </span>
                <strong style={{ fontSize: "0.88rem" }}>
                  Batch {activeJob.job_id} ·{" "}
                  {activeJob.mode === "ending_auctions" ? "Auctions by End Time" : "Newest Listings"}
                </strong>
              </div>
              <div style={{ display: "flex", gap: 12, fontSize: "0.8rem", color: "var(--ink-secondary)" }}>
                <span>
                  Scanned: <strong>{activeJob.candidates_scanned}</strong>
                </span>
                <span>
                  Newly Analyzed:{" "}
                  <strong style={{ color: "var(--status-pass-ink)" }}>
                    {activeJob.newly_analyzed}
                  </strong>
                </span>
                <span>
                  Skipped (Cached): <strong>{activeJob.skipped_cached}</strong>
                </span>
                {activeJob.failed_count > 0 && (
                  <span>
                    Failed:{" "}
                    <strong style={{ color: "var(--status-danger-ink)" }}>
                      {activeJob.failed_count}
                    </strong>
                  </span>
                )}
              </div>
            </div>

            <div className="risk-meter" style={{ marginTop: 10 }}>
              <div
                className="risk-meter-fill"
                style={{
                  width: `${Math.max(8, batchProgressPct)}%`,
                  background:
                    activeJob.status === "failed"
                      ? "var(--status-danger-ink)"
                      : "var(--accent-bronze)",
                }}
              />
            </div>

            {activeJob.notes.length > 0 && (
              <div style={{ marginTop: 8, fontSize: "0.8rem", color: "var(--ink-secondary)" }}>
                {activeJob.notes.join(" ")}
              </div>
            )}

            {activeJob.outcomes.length > 0 && (
              <div className="batch-outcome-list">
                {activeJob.outcomes.slice(0, 8).map((o, idx) => (
                  <div key={`${o.listing_key}-${idx}`} className="batch-outcome-row">
                    <span
                      className={`badge ${
                        o.status === "analyzed"
                          ? "badge-pass"
                          : o.status === "skipped_cached"
                            ? "badge-neutral"
                            : "badge-danger"
                      }`}
                    >
                      {o.status === "skipped_cached" ? "CACHED" : o.status.toUpperCase()}
                    </span>
                    <span className="batch-outcome-title">
                      <span className="font-mono" style={{ opacity: 0.7 }}>
                        #{o.listing_key}
                      </span>{" "}
                      {o.title}
                    </span>
                    {(o.status === "analyzed" || o.status === "skipped_cached") && (
                      <button
                        type="button"
                        className="btn btn-ghost btn-sm"
                        onClick={() => onOpenCachedDossier(o.listing_key)}
                      >
                        Dossier →
                      </button>
                    )}
                  </div>
                ))}
              </div>
            )}

            {activeJob.status === "completed" && (
              <div style={{ marginTop: 10, display: "flex", justifyContent: "flex-end" }}>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  onClick={onOpenHistory}
                >
                  Inspect All Results Ordered by Time →
                </button>
              </div>
            )}
          </div>
        )}
      </section>

      {/* Direct eBay URL / Item ID Auditor */}
      <section className="plate plate-pad" style={{ marginBottom: 22 }}>
        <div className="spec-k" style={{ marginBottom: 6 }}>
          Instant Single-Listing eBay Audit
        </div>
        <h2 style={{ fontSize: "1.45rem", fontWeight: 600, marginBottom: 6 }}>
          Paste an eBay listing URL or Item ID
        </h2>
        <form
          className="ebay-url-form"
          onSubmit={(e) => {
            e.preventDefault();
            handleAuditTarget(urlInput);
          }}
        >
          <input
            id="ebay-url-input"
            type="text"
            className="ebay-url-input"
            placeholder="https://www.ebay.com/itm/395812044163  or  286401992738"
            value={urlInput}
            onChange={(e) => setUrlInput(e.target.value)}
            disabled={Boolean(fetchingId)}
          />
          <button
            id="ebay-fetch-url-btn"
            type="submit"
            className="btn btn-accent"
            disabled={Boolean(fetchingId)}
          >
            {fetchingId && fetchingId === urlInput.trim() ? (
              <>
                <span className="spinner" /> Fetching Listing...
              </>
            ) : (
              "Fetch & Audit Listing →"
            )}
          </button>
        </form>
      </section>

      {/* Matching Listings Grid */}
      <section className="plate plate-pad">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            flexWrap: "wrap",
            marginBottom: 14,
          }}
        >
          <div>
            <div className="spec-k">Matching Listings Preview</div>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 600 }}>
              {searching
                ? "Scanning..."
                : `${items.length} Listing${items.length === 1 ? "" : "s"} Matched${totalEstimated > items.length ? ` (of ${totalEstimated.toLocaleString()})` : ""}`}
            </h2>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
            <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: "0.82rem", cursor: "pointer" }}>
              <input
                type="checkbox"
                checked={auctionsOnly}
                onChange={(e) => {
                  const next = e.target.checked;
                  setAuctionsOnly(next);
                  runSearch({ auctionsOnly: next });
                }}
              />
              Auctions only
            </label>
            <select
              id="ebay-sort"
              aria-label="Sort listings"
              className="history-sort-select"
              value={sort}
              onChange={(e) => {
                const next = e.target.value as EbaySort;
                setSort(next);
                runSearch({ sort: next });
              }}
            >
              <option value="endingSoonest">Auctions: Ending Soonest</option>
              <option value="newlyListed">Newly Listed</option>
              <option value="bestMatch">Best Match</option>
              <option value="price">Price: Low → High</option>
              <option value="-price">Price: High → Low</option>
            </select>
          </div>
        </div>

        {searchNotes.length > 0 && (
          <div style={{ fontSize: "0.78rem", color: "var(--ink-muted)", marginBottom: 14 }}>
            {searchNotes.join(" ")} · Mode: <strong>{searchMode === "live" ? "Live eBay" : "Demo Fixtures"}</strong>
          </div>
        )}

        {items.length === 0 && !searching ? (
          <div
            style={{
              padding: "28px 16px",
              textAlign: "center",
              color: "var(--ink-muted)",
              background: "var(--bg-canvas)",
              borderRadius: "var(--radius-md)",
              border: "1px solid var(--border-subtle)",
            }}
          >
            No listings matched your query &quot;{effectiveQueryEcho}&quot;. Try broadening keywords
            or clearing price/exclusion filters.
          </div>
        ) : (
          <div className="ebay-results-grid">
            {items.map((item) => {
              const key = item.legacy_item_id || item.item_id;
              const isBusy = fetchingId === key || fetchingId === item.item_id;
              const isAuction = item.buying_options.includes("AUCTION");
              return (
                <article key={item.item_id} className="ebay-listing-card">
                  <div className="sample-thumb-wrap">
                    {item.thumbnail_url ? (
                      <img
                        className="sample-thumb"
                        src={item.thumbnail_url}
                        alt={item.title}
                        loading="lazy"
                      />
                    ) : (
                      <div
                        style={{
                          height: "100%",
                          display: "grid",
                          placeItems: "center",
                          color: "var(--ink-muted)",
                          fontSize: "0.8rem",
                        }}
                      >
                        No thumbnail
                      </div>
                    )}
                    {item.already_checked ? (
                      <span className="ebay-checked-pill">
                        ✓ CHECKED ·{" "}
                        {(item.cached_seller_status || item.cached_risk_level || "SAVED").toUpperCase()}
                      </span>
                    ) : item.is_demo_fixture ? (
                      <span className="ebay-fixture-pill">
                        {isAuction ? "DEMO AUCTION" : "DEMO BIN"}
                      </span>
                    ) : null}
                  </div>

                  <div className="ebay-card-body">
                    <div className="ebay-card-price-row">
                      <strong className="font-display" style={{ fontSize: "1.35rem" }}>
                        {item.price_usd != null
                          ? `$${item.price_usd.toLocaleString(undefined, { maximumFractionDigits: 2 })}`
                          : "Auction / See eBay"}
                      </strong>
                      <span className="font-mono" style={{ fontSize: "0.72rem", color: "var(--ink-muted)" }}>
                        {isAuction && item.item_end_date
                          ? formatShortRelative(item.item_end_date)
                          : item.item_creation_date
                            ? formatShortRelative(item.item_creation_date)
                            : `#${item.legacy_item_id}`}
                      </span>
                    </div>

                    <h3 className="ebay-card-title">{item.title}</h3>

                    <div className="ebay-card-meta">
                      {item.seller_username && (
                        <span>
                          Seller: <strong>{item.seller_username}</strong>
                          {item.seller_feedback_pct != null && (
                            <span
                              style={{
                                marginLeft: 4,
                                color:
                                  item.seller_feedback_pct < 97
                                    ? "var(--status-danger-ink)"
                                    : "var(--ink-secondary)",
                              }}
                            >
                              ({item.seller_feedback_pct.toFixed(1)}%)
                            </span>
                          )}
                        </span>
                      )}
                      {item.location && <span>· {item.location}</span>}
                    </div>

                    <div className="ebay-card-actions">
                      {item.already_checked ? (
                        <>
                          <button
                            id={`view-cached-${key}`}
                            type="button"
                            className="btn btn-primary btn-sm"
                            style={{ flex: 1 }}
                            onClick={() => onOpenCachedDossier(key)}
                          >
                            Cached Dossier →
                          </button>
                          <button
                            type="button"
                            className="btn btn-secondary btn-sm"
                            disabled={Boolean(fetchingId)}
                            onClick={() => handleAuditTarget(key)}
                          >
                            Re-audit
                          </button>
                        </>
                      ) : (
                        <button
                          id={`audit-ebay-${key}`}
                          type="button"
                          className="btn btn-accent btn-sm"
                          style={{ flex: 1 }}
                          disabled={Boolean(fetchingId)}
                          onClick={() => handleAuditTarget(key)}
                        >
                          {isBusy ? (
                            <>
                              <span className="spinner" /> Fetching...
                            </>
                          ) : (
                            "Audit Listing →"
                          )}
                        </button>
                      )}
                      <a
                        href={item.item_web_url}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-secondary btn-sm"
                      >
                        eBay ↗
                      </a>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
