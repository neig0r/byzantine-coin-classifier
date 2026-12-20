"use client";

import { useEffect, useState } from "react";
import { searchCatalog } from "@/lib/api";
import type { CatalogSearchResponse } from "@/lib/types";

interface CatalogDrawerProps {
  open: boolean;
  onClose: () => void;
}

export function CatalogDrawer({ open, onClose }: CatalogDrawerProps) {
  const [query, setQuery] = useState("");
  const [regnalRuler, setRegnalRuler] = useState("Justinian I");
  const [regnalNumeral, setRegnalNumeral] = useState("XII");
  const [data, setData] = useState<CatalogSearchResponse | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!open) return;
    let active = true;
    setLoading(true);
    const timer = setTimeout(async () => {
      try {
        const res = await searchCatalog({
          q: query,
          ruler: regnalRuler,
          regnal_year: regnalNumeral,
        });
        if (active) setData(res);
      } catch {
        // ignore transient lookup errors
      } finally {
        if (active) setLoading(false);
      }
    }, 180);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [open, query, regnalRuler, regnalNumeral]);

  if (!open) return null;

  return (
    <div
      className="drawer-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Byzantine Reference Index"
      onClick={onClose}
    >
      <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <h2 style={{ fontSize: "1.45rem" }}>Byzantine Reference Index</h2>
            <p style={{ margin: "2px 0 0", fontSize: "0.82rem", color: "var(--ink-muted)" }}>
              Sear (SB) / DOC types, mintmarks, and live ANNO regnal-year calculator
            </p>
          </div>
          <button
            id="close-catalog-drawer-btn"
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={onClose}
          >
            Close ✕
          </button>
        </div>

        <div className="drawer-body">
          {/* ANNO Regnal Year Calculator */}
          <div
            style={{
              padding: "14px 16px",
              borderRadius: "var(--radius-md)",
              background: "var(--bg-canvas)",
              border: "1px solid var(--border-subtle)",
              marginBottom: 18,
            }}
          >
            <div className="spec-k" style={{ marginBottom: 8 }}>
              ANNO Regnal Year Calculator (Supports Ϛ / Ч / G = 6)
            </div>
            <div className="form-grid" style={{ marginTop: 0 }}>
              <div className="field">
                <label htmlFor="calc-ruler">Emperor</label>
                <select
                  id="calc-ruler"
                  value={regnalRuler}
                  onChange={(e) => setRegnalRuler(e.target.value)}
                >
                  {[
                    "Justinian I",
                    "Justin II",
                    "Tiberius II Constantine",
                    "Maurice Tiberius",
                    "Phocas",
                    "Heraclius",
                    "Constans II",
                    "Constantine IV",
                    "Justinian II",
                  ].map((emp) => (
                    <option key={emp} value={emp}>
                      {emp}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label htmlFor="calc-numeral">ANNO Numeral</label>
                <input
                  id="calc-numeral"
                  type="text"
                  value={regnalNumeral}
                  onChange={(e) => setRegnalNumeral(e.target.value)}
                  placeholder="e.g. XII, Ϛ, G, II/II"
                />
              </div>
            </div>
            {data?.regnal_conversion && (
              <div
                style={{
                  marginTop: 10,
                  padding: "9px 11px",
                  borderRadius: "var(--radius-sm)",
                  background:
                    data.regnal_conversion.verified === true
                      ? "var(--status-pass-bg)"
                      : data.regnal_conversion.verified === false
                        ? "var(--status-danger-bg)"
                        : "var(--bg-subtle)",
                  color:
                    data.regnal_conversion.verified === true
                      ? "var(--status-pass-ink)"
                      : data.regnal_conversion.verified === false
                        ? "var(--status-danger-ink)"
                        : "var(--ink-secondary)",
                  fontSize: "0.82rem",
                }}
              >
                <strong className="font-mono">
                  {data.regnal_conversion.calendar_year || "Check numeral"}
                </strong>
                <div style={{ marginTop: 2 }}>{data.regnal_conversion.note}</div>
              </div>
            )}
          </div>

          {/* Search input */}
          <div className="field" style={{ marginBottom: 16 }}>
            <label htmlFor="catalog-search-input">Search Sear / DOC, Mintmarks, or Rulers</label>
            <input
              id="catalog-search-input"
              type="search"
              placeholder="Try 'SB 163', 'CONOB', 'THEUP', 'Trachy', 'Heraclius'..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>

          {loading && (
            <div style={{ fontSize: "0.84rem", color: "var(--ink-muted)", marginBottom: 12 }}>
              Searching catalog...
            </div>
          )}

          {data && (
            <>
              {data.mints.length > 0 && (
                <div style={{ marginBottom: 20 }}>
                  <h3 style={{ fontSize: "1.15rem", marginBottom: 8 }}>Imperial Mintmarks</h3>
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    {data.mints.map((m) => (
                      <div
                        key={m.code}
                        style={{
                          padding: "10px 12px",
                          background: "var(--bg-canvas)",
                          border: "1px solid var(--border-subtle)",
                          borderRadius: "var(--radius-sm)",
                          fontSize: "0.83rem",
                        }}
                      >
                        <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                          <span>
                            <strong className="font-mono" style={{ color: "var(--accent-bronze)" }}>
                              {m.code}
                            </strong>{" "}
                            — <strong>{m.name}</strong> ({m.modern_location})
                          </span>
                          <a href={m.nomisma_uri} target="_blank" rel="noreferrer">
                            Nomisma ↗
                          </a>
                        </div>
                        <div style={{ color: "var(--ink-secondary)", marginTop: 3 }}>
                          Variants:{" "}
                          <span className="font-mono">{m.variants.join(", ")}</span> · {m.notes}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {data.byzantine_types.length > 0 && (
                <div>
                  <h3 style={{ fontSize: "1.15rem", marginBottom: 8 }}>
                    Curated Sear / DOC Reference Types
                  </h3>
                  <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                    {data.byzantine_types.map((t) => (
                      <div
                        key={t.sb}
                        style={{
                          padding: "11px 13px",
                          background: "var(--bg-canvas)",
                          border: "1px solid var(--border-subtle)",
                          borderRadius: "var(--radius-sm)",
                          fontSize: "0.83rem",
                        }}
                      >
                        <div
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            gap: 8,
                            flexWrap: "wrap",
                          }}
                        >
                          <strong>
                            {t.ruler} — {t.denomination}
                          </strong>
                          <span className="font-mono" style={{ color: "var(--accent-bronze)" }}>
                            {t.sb} · {t.doc}
                          </span>
                        </div>
                        <div style={{ color: "var(--ink-muted)", fontSize: "0.78rem", marginTop: 2 }}>
                          {t.mint} ({t.mintmark}) · {t.date_range} · {t.expected_weight_g} ·{" "}
                          {t.expected_diameter_mm} · {t.rarity}
                        </div>
                        <div style={{ color: "var(--ink-secondary)", marginTop: 4 }}>
                          <strong>Obv:</strong> {t.obverse}
                          <br />
                          <strong>Rev:</strong> {t.reverse}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
