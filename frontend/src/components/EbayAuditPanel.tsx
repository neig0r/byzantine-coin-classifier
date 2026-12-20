"use client";

import { useEffect, useState } from "react";
import { fetchEbayItem, searchEbayListings } from "@/lib/api";
import type {
  EbayCredentialsOverride,
  EbayFetchedListing,
  EbayListingSummary,
  EbaySort,
  EbayStatusResponse,
} from "@/lib/types";

interface EbayAuditPanelProps {
  ebayStatus: EbayStatusResponse | null;
  ebayCredentials: EbayCredentialsOverride;
  onFetchedListing: (fetched: EbayFetchedListing) => void;
  onOpenSettings: () => void;
}

const PRESET_QUERIES = [
  { label: "All Byzantine", q: "byzantine coin" },
  { label: "Justinian Follis", q: "Justinian follis" },
  { label: "Gold Solidus", q: "byzantine gold solidus" },
  { label: "Scyphate Trachy", q: "byzantine trachy" },
  { label: "Misattribution Test", q: "Justin II Nicomedia" },
];

export function EbayAuditPanel({
  ebayStatus,
  ebayCredentials,
  onFetchedListing,
  onOpenSettings,
}: EbayAuditPanelProps) {
  const [urlInput, setUrlInput] = useState("");
  const [fetchingId, setFetchingId] = useState<string | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState("byzantine coin");
  const [minPrice, setMinPrice] = useState("");
  const [maxPrice, setMaxPrice] = useState("");
  const [sort, setSort] = useState<EbaySort>("newlyListed");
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

  return (
    <div>
      {/* Status Banner */}
      <div className="notice-banner notice-info">
        <div>
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <strong>eBay Browse API Integration</strong>
            <span className={`badge ${effectiveLive ? "badge-pass" : "badge-caution"}`}>
              {effectiveLive ? "LIVE EBAY API" : "DEMO EBAY FIXTURES"}
            </span>
          </div>
          <div style={{ fontSize: "0.82rem", color: "var(--ink-secondary)", marginTop: 3 }}>
            {effectiveLive
              ? `Connected to eBay ${ebayCredentials.env || ebayStatus?.env || "production"} (${ebayCredentials.marketplace_id || ebayStatus?.marketplace_id || "EBAY_US"}). Paste any live eBay listing URL or scan live Byzantine coin offers.`
              : ebayStatus?.note ||
                "Using realistic Demo eBay Fixtures. Add your eBay Client ID (App ID) in Settings to query live eBay listings."}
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

      {/* Direct eBay URL / Item ID Auditor */}
      <section className="plate plate-pad" style={{ marginBottom: 22 }}>
        <div className="spec-k" style={{ marginBottom: 6 }}>
          Instant Single-Listing eBay Audit
        </div>
        <h2 style={{ fontSize: "1.45rem", fontWeight: 600, marginBottom: 6 }}>
          Paste an eBay listing URL or Item ID
        </h2>
        <p style={{ margin: "0 0 14px", fontSize: "0.86rem", color: "var(--ink-secondary)" }}>
          Automatically pulls high-res listing photographs, seller feedback, asking price, item
          specifics, and stated weight/diameter—then splits coin regions and cross-checks every
          seller claim.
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
              Scan eBay Byzantine Coin Listings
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
          style={{ alignItems: "end", marginBottom: 16 }}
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

        <div style={{ marginBottom: 16, fontSize: "0.8rem", color: "var(--ink-secondary)" }}>
          <label style={{ display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={useByzantineCategory}
              onChange={(e) => setUseByzantineCategory(e.target.checked)}
            />
            Restrict live search to eBay Ancient Byzantine Coins category (#4734)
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
              const isBusy = fetchingId === item.legacy_item_id || fetchingId === item.item_id;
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
                    {item.is_demo_fixture && (
                      <span className="ebay-fixture-pill">DEMO LISTING</span>
                    )}
                  </div>

                  <div className="ebay-card-body">
                    <div className="ebay-card-price-row">
                      <strong className="font-display" style={{ fontSize: "1.35rem" }}>
                        {item.price_usd != null
                          ? `$${item.price_usd.toLocaleString(undefined, { maximumFractionDigits: 2 })}`
                          : "Auction / See eBay"}
                      </strong>
                      <span className="font-mono" style={{ fontSize: "0.72rem", color: "var(--ink-muted)" }}>
                        #{item.legacy_item_id}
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
                      <button
                        id={`audit-ebay-${item.legacy_item_id}`}
                        type="button"
                        className="btn btn-accent btn-sm"
                        style={{ flex: 1 }}
                        disabled={Boolean(fetchingId)}
                        onClick={() => handleAuditTarget(item.legacy_item_id || item.item_id)}
                      >
                        {isBusy ? (
                          <>
                            <span className="spinner" /> Fetching...
                          </>
                        ) : (
                          "Audit Listing →"
                        )}
                      </button>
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
