"use client";

import { useMemo, useRef, useState } from "react";
import { createManualCrop } from "@/lib/api";
import type {
  DetectedRegion,
  ImageRole,
  PhysicalSpecsInput,
  ProviderName,
  SellerListingInput,
  SourceImageInfo,
} from "@/lib/types";

interface TriageStudioProps {
  sources: SourceImageInfo[];
  regions: DetectedRegion[];
  notes: string[];
  physicalSpecs: PhysicalSpecsInput;
  sellerListing: SellerListingInput;
  activeProvider: ProviderName;
  activeModel: string;
  analyzing: boolean;
  onUpdateRegion: (regionId: string, patch: Partial<DetectedRegion>) => void;
  onAddRegion: (region: DetectedRegion) => void;
  onRemoveRegion: (regionId: string) => void;
  onBulkSetRegions: (nextRegions: DetectedRegion[]) => void;
  onChangeSpecs: (specs: PhysicalSpecsInput) => void;
  onChangeListing: (listing: SellerListingInput) => void;
  onBackToUpload: () => void;
  onAnalyze: () => void;
}

const ROLE_OPTIONS: { value: ImageRole; label: string }[] = [
  { value: "obverse", label: "Obverse (Front)" },
  { value: "reverse", label: "Reverse (Back)" },
  { value: "edge", label: "Edge / Rim" },
  { value: "scale_readout", label: "Scale / Weight" },
  { value: "certificate", label: "Slab / Ticket" },
  { value: "unknown", label: "Unknown Side" },
  { value: "ignore", label: "Ignore Region" },
];

export function TriageStudio({
  sources,
  regions,
  notes,
  physicalSpecs,
  sellerListing,
  activeProvider,
  activeModel,
  analyzing,
  onUpdateRegion,
  onAddRegion,
  onRemoveRegion,
  onBulkSetRegions,
  onChangeSpecs,
  onChangeListing,
  onBackToUpload,
  onAnalyze,
}: TriageStudioProps) {
  const [selectedSourceId, setSelectedSourceId] = useState(sources[0]?.image_id || "");
  const [showEnhanced, setShowEnhanced] = useState(false);
  const [cropMode, setCropMode] = useState(false);
  const [croppingBusy, setCroppingBusy] = useState(false);
  const [editMetaOpen, setEditMetaOpen] = useState(false);
  const [dragStart, setDragStart] = useState<{ x: number; y: number } | null>(null);
  const [dragCurrent, setDragCurrent] = useState<{ x: number; y: number } | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);

  const currentSource =
    sources.find((s) => s.image_id === selectedSourceId) || sources[0];

  const sourceRegions = useMemo(
    () => regions.filter((r) => r.source_image_id === currentSource?.image_id),
    [regions, currentSource]
  );

  const distinctGroups = useMemo(() => {
    const ids = Array.from(new Set(regions.map((r) => r.coin_group_id)));
    ids.sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
    return ids;
  }, [regions]);

  const activeCoinGroupsCount = useMemo(() => {
    const active = regions.filter((r) => r.guessed_role !== "ignore");
    return new Set(active.map((r) => r.coin_group_id)).size;
  }, [regions]);

  const getRelativePoint = (e: React.PointerEvent<HTMLDivElement>) => {
    const el = stageRef.current;
    if (!el) return null;
    const rect = el.getBoundingClientRect();
    const x = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const y = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    return { x, y };
  };

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!cropMode || croppingBusy) return;
    const pt = getRelativePoint(e);
    if (!pt) return;
    setDragStart(pt);
    setDragCurrent(pt);
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!cropMode || !dragStart) return;
    const pt = getRelativePoint(e);
    if (pt) setDragCurrent(pt);
  };

  const handlePointerUp = async () => {
    if (!cropMode || !dragStart || !dragCurrent || !currentSource) {
      setDragStart(null);
      setDragCurrent(null);
      return;
    }
    const x = Math.min(dragStart.x, dragCurrent.x);
    const y = Math.min(dragStart.y, dragCurrent.y);
    const width = Math.abs(dragCurrent.x - dragStart.x);
    const height = Math.abs(dragCurrent.y - dragStart.y);
    setDragStart(null);
    setDragCurrent(null);

    if (width < 0.04 || height < 0.04) return;
    setCroppingBusy(true);
    try {
      const nextGroupId = `coin-${distinctGroups.length + 1}`;
      const created = await createManualCrop({
        image_data_url: currentSource.preview_data_url,
        source_image_id: currentSource.image_id,
        source_filename: currentSource.filename,
        x,
        y,
        width,
        height,
        coin_group_id: distinctGroups[0] || nextGroupId,
      });
      onAddRegion(created);
      setCropMode(false);
    } catch {
      // ignore if user dragged out of bounds
    } finally {
      setCroppingBusy(false);
    }
  };

  const handleSwapObverseReverse = () => {
    const next = regions.map((r) => {
      if (r.guessed_role === "obverse") return { ...r, guessed_role: "reverse" as ImageRole };
      if (r.guessed_role === "reverse") return { ...r, guessed_role: "obverse" as ImageRole };
      return r;
    });
    onBulkSetRegions(next);
  };

  const handleSplitAllIntoSeparateCoins = () => {
    const next = regions.map((r, idx) => ({
      ...r,
      coin_group_id: `coin-${idx + 1}`,
      guessed_role: r.guessed_role === "ignore" ? ("ignore" as ImageRole) : ("obverse" as ImageRole),
    }));
    onBulkSetRegions(next);
  };

  const handleMergeAllIntoSingleCoin = () => {
    const next = regions.map((r, idx) => ({
      ...r,
      coin_group_id: "coin-1",
      guessed_role:
        r.guessed_role === "ignore"
          ? ("ignore" as ImageRole)
          : idx === 0
            ? ("obverse" as ImageRole)
            : idx === 1
              ? ("reverse" as ImageRole)
              : ("edge" as ImageRole),
    }));
    onBulkSetRegions(next);
  };

  const draftBox =
    dragStart && dragCurrent
      ? {
          left: `${Math.min(dragStart.x, dragCurrent.x) * 100}%`,
          top: `${Math.min(dragStart.y, dragCurrent.y) * 100}%`,
          width: `${Math.abs(dragCurrent.x - dragStart.x) * 100}%`,
          height: `${Math.abs(dragCurrent.y - dragStart.y) * 100}%`,
        }
      : null;

  return (
    <div>
      <div className="triage-header">
        <div>
          <div className="hero-eyebrow">Stage 02 · Region &amp; Pairing Studio</div>
          <h1 style={{ fontSize: "clamp(1.65rem, 2.8vw, 2.2rem)", fontWeight: 600 }}>
            Verify detected coin crops &amp; side assignments
          </h1>
          <p style={{ margin: "4px 0 0", color: "var(--ink-secondary)", fontSize: "0.9rem" }}>
            Detected <strong>{regions.length}</strong> region(s) across{" "}
            <strong>{sources.length}</strong> source image(s), grouped into{" "}
            <strong>{activeCoinGroupsCount}</strong> coin(s). Adjust roles, split/merge coins, or
            draw a custom crop before analysis.
          </p>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button
            id="triage-back-btn"
            type="button"
            className="btn btn-secondary"
            onClick={onBackToUpload}
            disabled={analyzing}
          >
            ← Upload Different Photos
          </button>
          <button
            id="run-analysis-btn"
            type="button"
            className="btn btn-accent"
            disabled={analyzing || activeCoinGroupsCount === 0}
            onClick={onAnalyze}
          >
            {analyzing ? (
              <>
                <span className="spinner" /> Analyzing {activeCoinGroupsCount} Coin(s)...
              </>
            ) : (
              <>
                Analyze {activeCoinGroupsCount} Coin{activeCoinGroupsCount === 1 ? "" : "s"} →
              </>
            )}
          </button>
        </div>
      </div>

      {notes.length > 0 && (
        <div className="notice-banner notice-info">
          <div>
            {notes.map((n, i) => (
              <div key={i}>{n}</div>
            ))}
          </div>
          <span className="font-mono" style={{ fontSize: "0.74rem", opacity: 0.8 }}>
            {activeProvider.toUpperCase()} · {activeModel}
          </span>
        </div>
      )}

      <div className="triage-grid">
        {/* Left: Source photograph with bounding box overlay & manual draw-crop */}
        <div className="plate">
          <div className="source-viewer-bar">
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
              {sources.map((s, idx) => (
                <button
                  key={s.image_id}
                  type="button"
                  className={`btn btn-sm ${
                    currentSource?.image_id === s.image_id ? "btn-primary" : "btn-secondary"
                  }`}
                  onClick={() => setSelectedSourceId(s.image_id)}
                >
                  Photo {idx + 1}
                  <span className="font-mono" style={{ fontSize: "0.7rem", opacity: 0.78 }}>
                    ({s.regions_count})
                  </span>
                </button>
              ))}
            </div>

            <button
              id="toggle-manual-crop-btn"
              type="button"
              className={`btn btn-sm ${cropMode ? "btn-accent" : "btn-secondary"}`}
              disabled={croppingBusy}
              onClick={() => setCropMode((v) => !v)}
            >
              {croppingBusy
                ? "Cropping..."
                : cropMode
                  ? "Drag on Photo (Cancel)"
                  : "+ Draw Custom Crop"}
            </button>
          </div>

          {currentSource && (
            <div
              ref={stageRef}
              className={`source-stage ${cropMode ? "crop-mode" : ""}`}
              onPointerDown={handlePointerDown}
              onPointerMove={handlePointerMove}
              onPointerUp={handlePointerUp}
            >
              <img src={currentSource.preview_data_url} alt={currentSource.filename} />
              {sourceRegions.map((reg, idx) => (
                <div
                  key={reg.region_id}
                  className={`bbox-overlay ${reg.guessed_role === "ignore" ? "ignored" : ""}`}
                  style={{
                    left: `${reg.bbox.x * 100}%`,
                    top: `${reg.bbox.y * 100}%`,
                    width: `${reg.bbox.width * 100}%`,
                    height: `${reg.bbox.height * 100}%`,
                  }}
                >
                  <span className="bbox-tag">
                    #{idx + 1} · {reg.coin_group_id.toUpperCase()} · {reg.guessed_role}
                  </span>
                </div>
              ))}
              {draftBox && <div className="draft-crop-box" style={draftBox} />}
            </div>
          )}

          {currentSource && (
            <div
              style={{
                padding: "10px 16px",
                fontSize: "0.78rem",
                color: "var(--ink-muted)",
                display: "flex",
                justifyContent: "space-between",
                gap: 8,
                flexWrap: "wrap",
              }}
            >
              <span className="font-mono">{currentSource.filename}</span>
              <span>
                {currentSource.width}×{currentSource.height}px · Layout:{" "}
                <strong style={{ color: "var(--ink-secondary)" }}>
                  {currentSource.detected_layout.replaceAll("_", " ")}
                </strong>
              </span>
            </div>
          )}
        </div>

        {/* Right: Extracted crops, role & coin group controls */}
        <div>
          <div className="triage-toolbar">
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              <button
                id="swap-obv-rev-btn"
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleSwapObverseReverse}
              >
                ⇄ Swap Obv / Rev
              </button>
              <button
                id="split-all-coins-btn"
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleSplitAllIntoSeparateCoins}
              >
                Split as Separate Coins
              </button>
              <button
                id="merge-all-coins-btn"
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleMergeAllIntoSingleCoin}
              >
                Merge into 1 Coin
              </button>
            </div>

            <label
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                fontSize: "0.8rem",
                color: "var(--ink-secondary)",
                cursor: "pointer",
              }}
            >
              <input
                id="toggle-clahe-preview"
                type="checkbox"
                checked={showEnhanced}
                onChange={(e) => setShowEnhanced(e.target.checked)}
              />
              Legend-Enhanced Preview
            </label>
          </div>

          <div className="region-list">
            {regions.map((reg, idx) => (
              <div
                key={reg.region_id}
                className={`region-row ${reg.guessed_role === "ignore" ? "ignored" : ""}`}
              >
                <div className="region-thumb-box">
                  <img
                    src={showEnhanced ? reg.enhanced_crop_data_url : reg.crop_data_url}
                    alt={`Detected coin region ${idx + 1}`}
                  />
                  <span className="region-index">#{idx + 1}</span>
                </div>

                <div>
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: 8,
                    }}
                  >
                    <strong style={{ fontSize: "0.92rem" }}>
                      {reg.coin_group_id.replace("coin-", "Coin ")} ·{" "}
                      <span style={{ textTransform: "capitalize" }}>{reg.guessed_role}</span>
                    </strong>
                    <button
                      type="button"
                      className="btn btn-ghost btn-sm"
                      style={{ padding: "2px 7px", fontSize: "0.75rem" }}
                      onClick={() => onRemoveRegion(reg.region_id)}
                      title="Remove crop"
                    >
                      Remove
                    </button>
                  </div>

                  <div style={{ fontSize: "0.79rem", color: "var(--ink-secondary)", marginTop: 2 }}>
                    {reg.role_reason}
                  </div>

                  <div className="region-controls">
                    <select
                      aria-label={`Side role for region ${idx + 1}`}
                      value={reg.guessed_role}
                      onChange={(e) =>
                        onUpdateRegion(reg.region_id, {
                          guessed_role: e.target.value as ImageRole,
                        })
                      }
                    >
                      {ROLE_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>

                    <select
                      aria-label={`Coin group for region ${idx + 1}`}
                      value={reg.coin_group_id}
                      onChange={(e) => {
                        const val = e.target.value;
                        if (val === "__new__") {
                          const nextNum = distinctGroups.length + 1;
                          onUpdateRegion(reg.region_id, {
                            coin_group_id: `coin-${nextNum}`,
                          });
                        } else {
                          onUpdateRegion(reg.region_id, { coin_group_id: val });
                        }
                      }}
                    >
                      {distinctGroups.map((gid) => (
                        <option key={gid} value={gid}>
                          {gid.replace("coin-", "Coin ")}
                        </option>
                      ))}
                      <option value="__new__">+ New Coin Group</option>
                    </select>
                  </div>

                  <div className="meta-inline">
                    <span>Metal tone: {reg.dominant_metal_hint}</span>
                    <span>·</span>
                    <span>Flan: {reg.shape_profile.replace("_", " ")}</span>
                    <span>·</span>
                    <span>Sharpness: {Math.round(reg.sharpness_score)}/100</span>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Quick Specs / Seller Listing Editor in Triage */}
          <div className="context-accordion" style={{ marginTop: 16 }}>
            <button
              id="triage-meta-toggle"
              type="button"
              className="context-trigger"
              onClick={() => setEditMetaOpen((v) => !v)}
            >
              <div>
                <div className="context-trigger-title">
                  Specs &amp; Seller Listing Attached to Audit
                </div>
                <div className="context-trigger-sub">
                  {sellerListing.title
                    ? `Listing: "${sellerListing.title.slice(0, 56)}${sellerListing.title.length > 56 ? "…" : ""}"`
                    : "No seller claims attached yet — click to add weight, diameter, or eBay claims."}
                </div>
              </div>
              <span className="font-mono" style={{ fontSize: "0.82rem", color: "var(--ink-muted)" }}>
                {editMetaOpen ? "Hide −" : "Edit +"}
              </span>
            </button>
            {editMetaOpen && (
              <div className="context-body">
                <div className="form-grid">
                  <div className="field">
                    <label htmlFor="triage-weight">Weight (g)</label>
                    <input
                      id="triage-weight"
                      type="number"
                      step="0.01"
                      value={physicalSpecs.weight_g ?? ""}
                      onChange={(e) =>
                        onChangeSpecs({
                          ...physicalSpecs,
                          weight_g: e.target.value ? Number(e.target.value) : null,
                        })
                      }
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="triage-diam">Diameter (mm)</label>
                    <input
                      id="triage-diam"
                      type="number"
                      step="0.1"
                      value={physicalSpecs.diameter_mm ?? ""}
                      onChange={(e) =>
                        onChangeSpecs({
                          ...physicalSpecs,
                          diameter_mm: e.target.value ? Number(e.target.value) : null,
                        })
                      }
                    />
                  </div>
                  <div className="field">
                    <label htmlFor="triage-price">Asking Price ($)</label>
                    <input
                      id="triage-price"
                      type="number"
                      step="1"
                      value={sellerListing.asking_price_usd ?? ""}
                      onChange={(e) =>
                        onChangeListing({
                          ...sellerListing,
                          asking_price_usd: e.target.value ? Number(e.target.value) : null,
                        })
                      }
                    />
                  </div>
                </div>
                <div className="field" style={{ marginTop: 10 }}>
                  <label htmlFor="triage-title">Seller Listing Title</label>
                  <input
                    id="triage-title"
                    type="text"
                    value={sellerListing.title ?? ""}
                    onChange={(e) =>
                      onChangeListing({ ...sellerListing, title: e.target.value || null })
                    }
                  />
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
