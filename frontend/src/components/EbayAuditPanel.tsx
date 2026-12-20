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

const PRESET_QUERIES = [
  { label: "All Byzantine", q: "byzantine coin" },
  { label: "Justinian Follis", q: "Justinian follis" },
  { label: "Gold Solidus", q: "byzantine gold solidus" },
  { label: "Scyphate Trachy", q: "byzantine trachy" },
  { label: "Misattribution Test", q: "Justin II Nicomedia" },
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

  // Batch runner state
  const [batchMode, setBatchMode] = useState<BatchMode>("ending_auctions");
  const [batchSize, setBatchSize] = useState<number>(10);
  const [skipChecked, setSkipChecked] = useState<boolean>(true);
  const [batchStarting, setBatchStarting] = useState<boolean>(false);
  const [activeJob, setActiveJob] = useState<BatchJobStatus | null>(null);
  const pollTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Search scanner state
  const [searchQuery, setSearchQuery] = useState("byzantine coin");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sort, setSort] = useState<EbaySort>("endingSoonest");
  const [auctionsOnly, setAuctionsOnly] = useState(false);
  const [useByzantineCategory, setUseByzantineCategory] = useState(true);

  const [searching, setSearching] = useState(false);
  const [searchMode, setSearchMode] = useState<"live" | "demo_fixtures">("demo_fixtures");
  const [searchNotes, setSearchNotes] = useState<string[]>([]);
  const [items, setItems] = useState<EbayListingSummary[]>([]);
  const [totalEstimated, setTotalEstimated] = useState(0);

  const effectiveLive =
    !ebayCredentials.use_demo_fixtures &&
    Boolean(
      (ebayCredentials.client_id || ebayStatus?.client_id_configured) &&
        (ebayCredentials.client_secret || ebayStatus?.client_secret_configured)
    );

  const runSearch = async (overrideQuery?: string) => {
    setLocalError(null);
    setSearching(true);
    try {
      const q = overrideQuery !== undefined ? overrideQuery : searchQuery;
      const res = await searchEbayListings({
        query: q,
        category_id: useByzantineCategory ? "4734" : null,
        min_price_usd: minPrice ? Number(minPrice) : null,
        max_price_usd: maxPrice ? Number(maxPrice) : null,
        buying_option: auctionsOnly ? "AUCTION" : null,
        sort,
        limit: 12,
        credentials: ebayCredentials,
      });
      setItems(res.items);
      setTotalEstimated(res.total_estimated);
      setSearchMode(res.mode);
      setSearchNotes(res.notes);
    } catch (err: unknown) {
      setLocalError(err instanceof Error ? err.message : "eBay search failed.");
    } finally {
      setSearching(false);
    }
  };

  useEffect(() => {
    runSearch("byzantine coin");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ebayCredentials.client_id, ebayCredentials.use_demo_fixtures, ebayCredentials.env]);

  // Cleanup batch polling on unmount
  useEffect(() => {
    return () => {
      if (pollTimerRef.current) clearInterval(pollTimerRef.current);
    };
  }, []);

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
        category_id: useByzantineCategory ? "4734" : null,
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
      : Math.min(95, Math.round((batchProcessed / Math.max(1, activeJob.requested_batch_size)) * 100))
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

      {/* Phase 3: Batch Analysis Trigger (Up to 50 Next Auctions or 50 Newest Listings) */}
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
            <div className="spec-k">Batch Analysis Queue · Persistent Deduplication</div>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 600 }}>
              Analyze Next Batch of Byzantine Listings (Up to 50)
            </h2>
            <p style={{ margin: "4px 0 0", fontSize: "0.85rem", color: "var(--ink-secondary)" }}>
              Automatically scans upcoming Byzantine auctions by end time or newest listings, skips
              offers already in your check store, and saves every dossier to{" "}
              <strong>Past Results</strong>.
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

        <div className="batch-controls-grid">
          <div>
            <div className="spec-k" style={{ marginBottom: 6 }}>
              Selection Order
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
              Filter: <strong className="font-mono">&quot;{searchQuery || "byzantine coin"}&quot;</strong>
              {useByzantineCategory ? " · Cat #4734" : ""} · Engine:{" "}
              <strong className="font-mono">{activeProvider}</strong>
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
                  Newly Analyzed: <strong style={{ color: "var(--status-pass-ink)" }}>{activeJob.newly_analyzed}</strong>
                </span>
                <span>
                  Skipped (Cached): <strong>{activeJob.skipped_cached}</strong>
                </span>
                {activeJob.failed_count > 0 && (
                  <span>
                    Failed: <strong style={{ color: "var(--status-danger-ink)" }}>{activeJob.failed_count}</strong>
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
        <p style={{ margin: "0 0 14px", fontSize: "0.86rem", color: "var(--ink-secondary)" }}>
          Pulls high-res gallery photographs, seller feedback, asking price, item specifics, and
          stated weight/diameter—then splits coin regions and saves the outcome to Past Results.
        </p>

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

      {/* eBay Search Scanner */}
      <section className="plate plate-pad">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            gap: 12,
            flexWrap: "wrap",
            marginBottom: 12,
          }}
        >
          <div>
            <div className="spec-k">Byzantine Offer Scanner</div>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 600 }}>
              Browse eBay Byzantine Coin Listings
            </h2>
          </div>
          <span className="font-mono" style={{ fontSize: "0.78rem", color: "var(--ink-muted)" }}>
            {searching
              ? "Scanning..."
              : `${items.length} shown${totalEstimated > items.length ? ` of ${totalEstimated.toLocaleString()}` : ""} · ${searchMode === "live" ? "Live eBay" : "Demo Fixtures"}`}
          </span>
        </div>

        {/* Preset Query Chips */}
        <div className="ebay-preset-row">
          {PRESET_QUERIES.map((p) => (
            <button
              key={p.q}
              type="button"
              className={`btn btn-sm ${searchQuery === p.q ? "btn-primary" : "btn-secondary"}`}
              onClick={() => {
                setSearchQuery(p.q);
                runSearch(p.q);
              }}
            >
              {p.label}
            </button>
          ))}
        </div>

        {/* Search Controls */}
        <form
          className="form-grid"
          style={{ alignItems: "end", marginBottom: 14 }}
          onSubmit={(e) => {
            e.preventDefault();
            runSearch();
          }}
        >
          <div className="field" style={{ gridColumn: "span 2" }}>
            <label htmlFor="ebay-search-query">Search Keywords</label>
            <input
              id="ebay-search-query"
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="e.g. Justinian follis, Heraclius solidus, SB 163..."
            />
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
            <label htmlFor="ebay-sort">Sort Order</label>
            <select
              id="ebay-sort"
              value={sort}
              onChange={(e) => setSort(e.target.value as EbaySort)}
            >
              <option value="endingSoonest">Auctions: Ending Soonest</option>
              <option value="newlyListed">Newly Listed</option>
              <option value="bestMatch">Best Match</option>
              <option value="price">Price: Low → High</option>
              <option value="-price">Price: High → Low</option>
            </select>
          </div>
          <div className="field">
            <button
              id="ebay-run-search-btn"
              type="submit"
              className="btn btn-primary"
              disabled={searching}
            >
              {searching ? (
                <>
                  <span className="spinner" /> Scanning
                </>
              ) : (
                "Scan Offers"
              )}
            </button>
          </div>
        </form>

        <div
          style={{
            marginBottom: 16,
            fontSize: "0.8rem",
            color: "var(--ink-secondary)",
            display: "flex",
            gap: 18,
            flexWrap: "wrap",
          }}
        >
          <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={useByzantineCategory}
              onChange={(e) => setUseByzantineCategory(e.target.checked)}
            />
            Restrict live search to eBay Ancient Byzantine Coins (#4734)
          </label>
          <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={auctionsOnly}
              onChange={(e) => setAuctionsOnly(e.target.checked)}
            />
            Auctions only
          </label>
        </div>

        {searchNotes.length > 0 && (
          <div style={{ fontSize: "0.78rem", color: "var(--ink-muted)", marginBottom: 14 }}>
            {searchNotes.join(" ")}
          </div>
        )}

        {/* Listing Results Grid */}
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
            No listings matched your filter. Try broader keywords or clear the price bounds.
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
                        ✓ CHECKED · {(item.cached_seller_status || item.cached_risk_level || "SAVED").toUpperCase()}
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
                            title="Re-fetch and re-audit"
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
                        title="Open on eBay"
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
