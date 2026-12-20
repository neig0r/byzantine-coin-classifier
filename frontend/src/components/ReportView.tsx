"use client";

import { useState } from "react";
import type { CoinAnalysisReport } from "@/lib/types";

interface ReportViewProps {
  reports: CoinAnalysisReport[];
  warnings: string[];
  onBackToTriage: () => void;
  onStartNew: () => void;
  onOpenProviders: () => void;
}

function riskBadgeClass(level: string): string {
  if (level === "low") return "badge-pass";
  if (level === "moderate") return "badge-caution";
  return "badge-danger";
}

function riskFillColor(level: string): string {
  if (level === "low") return "var(--status-pass-ink)";
  if (level === "moderate") return "var(--status-caution-ink)";
  return "var(--status-danger-ink)";
}

function claimBadgeClass(status: string): string {
  if (status === "match" || status === "verified") return "badge-pass";
  if (status === "partial" || status === "minor_issues" || status === "unverifiable")
    return "badge-caution";
  if (status === "not_provided") return "badge-neutral";
  return "badge-danger";
}

export function ReportView({
  reports,
  warnings,
  onBackToTriage,
  onStartNew,
  onOpenProviders,
}: ReportViewProps) {
  const [selectedIdx, setSelectedIdx] = useState(0);
  const [openSections, setOpenSections] = useState<Record<string, boolean>>({
    epigraphy: true,
    authenticity: true,
    references: true,
    takeaways: false,
  });

  const report = reports[selectedIdx] || reports[0];
  if (!report) return null;

  const { attribution, metrology, authenticity, rarity_valuation, seller_verification } =
    report;

  const toggleSection = (key: string) => {
    setOpenSections((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div>
      <div className="triage-header">
        <div>
          <div className="hero-eyebrow">Stage 03 · Numismatic Attribution Dossier</div>
          <h1 style={{ fontSize: "clamp(1.65rem, 2.8vw, 2.2rem)", fontWeight: 600 }}>
            Analysis Report
            {reports.length > 1 ? ` (${reports.length} Coins Extracted)` : ""}
          </h1>
        </div>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
          <button
            id="report-back-triage-btn"
            type="button"
            className="btn btn-secondary"
            onClick={onBackToTriage}
          >
            ← Adjust Crops / Pairing
          </button>
          <button
            id="report-new-scan-btn"
            type="button"
            className="btn btn-primary"
            onClick={onStartNew}
          >
            + Analyze New Coin
          </button>
        </div>
      </div>

      {warnings.length > 0 && (
        <div className="notice-banner notice-info">
          <div>
            {warnings.map((w, i) => (
              <div key={i}>{w}</div>
            ))}
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onOpenProviders}
          >
            Configure API Key
          </button>
        </div>
      )}

      {/* Multi-coin Lot Selector */}
      {reports.length > 1 && (
        <div className="lot-tabs" role="tablist" aria-label="Analyzed coins in lot">
          {reports.map((rep, idx) => (
            <button
              key={rep.group_id}
              id={`lot-tab-${idx}`}
              type="button"
              role="tab"
              aria-selected={idx === selectedIdx}
              className={`lot-tab ${idx === selectedIdx ? "active" : ""}`}
              onClick={() => setSelectedIdx(idx)}
            >
              <span className="font-mono" style={{ opacity: 0.78 }}>
                {rep.label}
              </span>
              <span>
                {rep.attribution.ruler} · {rep.attribution.denomination.split("(")[0].trim()}
              </span>
            </button>
          ))}
        </div>
      )}

      {/* Main Dossier Plate */}
      <article className="plate" aria-label="Coin Attribution Dossier">
        {/* Executive Verdict Hero */}
        <div className="dossier-hero">
          <div className="dossier-thumbs">
            {report.region_thumbnails.map((thumb) => (
              <div key={thumb.region_id} className="dossier-coin-frame">
                <img src={thumb.crop_data_url} alt={`${thumb.role} view`} />
                <div className="dossier-coin-caption">{thumb.role}</div>
              </div>
            ))}
          </div>

          <div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
              <span className="hero-eyebrow" style={{ marginBottom: 0 }}>
                {attribution.civilization}
                {attribution.era ? ` · ${attribution.era}` : ""}
              </span>
              <span className={`badge ${riskBadgeClass(authenticity.risk_level)}`}>
                {authenticity.verdict_label}
              </span>
            </div>

            <h2 className="dossier-title">
              {attribution.ruler} — {attribution.denomination}
            </h2>
            <p className="dossier-headline">{report.summary_headline}</p>

            <div className="ref-strip">
              <span className="ref-chip">
                Mint: {attribution.mint}
                {attribution.mintmark ? ` (${attribution.mintmark})` : ""}
              </span>
              {attribution.mint_year_range && (
                <span className="ref-chip">Date: {attribution.mint_year_range}</span>
              )}
              {attribution.officina && (
                <span className="ref-chip">Officina: {attribution.officina}</span>
              )}
              {attribution.catalog_references.map((ref, idx) => (
                <span key={idx} className="ref-chip">
                  {ref.code}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* 4 Scannable Collector Metrics */}
        <div className="metrics-strip">
          <div className="metric-cell">
            <div className="metric-label">Attribution Confidence</div>
            <div className="metric-value">{attribution.confidence}%</div>
            <div className="metric-sub">
              Engine: <span className="font-mono">{report.provider_used}</span> ({report.model_used})
            </div>
          </div>

          <div className="metric-cell">
            <div className="metric-label">Counterfeit Risk Screen</div>
            <div
              className="metric-value"
              style={{ color: riskFillColor(authenticity.risk_level), textTransform: "capitalize" }}
            >
              {authenticity.risk_level} ({authenticity.risk_score}/100)
            </div>
            <div className="risk-meter" aria-hidden="true">
              <div
                className="risk-meter-fill"
                style={{
                  width: `${Math.max(6, authenticity.risk_score)}%`,
                  background: riskFillColor(authenticity.risk_level),
                }}
              />
            </div>
          </div>

          <div className="metric-cell">
            <div className="metric-label">Rarity &amp; Collector Range</div>
            <div className="metric-value">
              ${rarity_valuation.market_value_usd_low.toLocaleString()}–$
              {rarity_valuation.market_value_usd_high.toLocaleString()}
            </div>
            <div className="metric-sub">
              <strong>{rarity_valuation.rarity_tier}</strong> · {rarity_valuation.estimated_grade}
            </div>
          </div>

          <div className="metric-cell">
            <div className="metric-label">Seller Listing Audit</div>
            {seller_verification.overall_status === "not_provided" ? (
              <>
                <div className="metric-value" style={{ color: "var(--ink-muted)" }}>
                  Not Provided
                </div>
                <div className="metric-sub">Add eBay listing text to cross-check claims</div>
              </>
            ) : (
              <>
                <div className="metric-value">
                  {seller_verification.accuracy_score ?? 0}% Accuracy
                </div>
                <div className="metric-sub">
                  <span className={`badge ${claimBadgeClass(seller_verification.overall_status)}`}>
                    {seller_verification.overall_status.replaceAll("_", " ").toUpperCase()}
                  </span>
                </div>
              </>
            )}
          </div>
        </div>

        {/* Seller Claim Verification Table (Prominent when listing supplied) */}
        {seller_verification.overall_status !== "not_provided" && (
          <div className="dossier-section" style={{ padding: "20px 24px" }}>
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
                <h3 className="dossier-section-title">Seller Listing &amp; eBay Claim Audit</h3>
                <p style={{ margin: "3px 0 0", fontSize: "0.86rem", color: "var(--ink-secondary)" }}>
                  {seller_verification.summary}
                </p>
              </div>
              {rarity_valuation.price_vs_market_verdict !== "unknown" && (
                <span
                  className={`badge ${
                    rarity_valuation.price_vs_market_verdict === "overpriced"
                      ? "badge-danger"
                      : "badge-pass"
                  }`}
                >
                  Price: {rarity_valuation.price_vs_market_verdict.replace("_", " ").toUpperCase()}
                </span>
              )}
            </div>

            {seller_verification.checks.length > 0 && (
              <div style={{ overflowX: "auto" }}>
                <table className="audit-table">
                  <thead>
                    <tr>
                      <th>Claim Field</th>
                      <th>Seller Stated</th>
                      <th>Observed Evidence</th>
                      <th>Verdict</th>
                    </tr>
                  </thead>
                  <tbody>
                    {seller_verification.checks.map((c, idx) => (
                      <tr key={idx}>
                        <td>
                          <strong>{c.field}</strong>
                        </td>
                        <td>{c.seller_claim}</td>
                        <td>
                          <div>{c.observed_value}</div>
                          {c.note && (
                            <div style={{ fontSize: "0.78rem", color: "var(--ink-muted)", marginTop: 2 }}>
                              {c.note}
                            </div>
                          )}
                        </td>
                        <td>
                          <span className={`badge ${claimBadgeClass(c.status)}`}>
                            {c.status.toUpperCase()}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* Section 1: Detailed Attribution, Epigraphy & Regnal Year Math */}
        <section className="dossier-section">
          <button
            id="toggle-section-epigraphy"
            type="button"
            className="dossier-section-toggle"
            onClick={() => toggleSection("epigraphy")}
          >
            <span className="dossier-section-title">
              Attribution, Legends &amp; Regnal-Year Verification
            </span>
            <span className="font-mono" style={{ color: "var(--ink-muted)", fontSize: "0.82rem" }}>
              {openSections.epigraphy ? "Collapse −" : "Expand +"}
            </span>
          </button>

          {openSections.epigraphy && (
            <div className="dossier-section-body">
              <div className="spec-table">
                <div>
                  <div className="spec-k">Ruler &amp; Reign</div>
                  <div className="spec-v">
                    {attribution.ruler}
                    {attribution.ruler_reign ? ` (${attribution.ruler_reign})` : ""}
                  </div>
                </div>
                <div>
                  <div className="spec-k">Denomination &amp; Metal</div>
                  <div className="spec-v">
                    {attribution.denomination} · {attribution.metal}
                  </div>
                </div>
                <div>
                  <div className="spec-k">Mint &amp; Exergue</div>
                  <div className="spec-v">
                    {attribution.mint}
                    {attribution.mintmark ? (
                      <span className="font-mono"> [{attribution.mintmark}]</span>
                    ) : null}
                  </div>
                </div>
                <div>
                  <div className="spec-k">Officina Workshop</div>
                  <div className="spec-v">{attribution.officina || "Not visible / N/A"}</div>
                </div>
                <div>
                  <div className="spec-k">ANNO Regnal Year &amp; Date</div>
                  <div className="spec-v">
                    {attribution.regnal_year_raw ? (
                      <span className="font-mono">ANNO {attribution.regnal_year_raw} · </span>
                    ) : null}
                    {attribution.mint_year_range || "Undated"}
                  </div>
                </div>
                <div>
                  <div className="spec-k">Flan Geometry &amp; Fabric</div>
                  <div className="spec-v">{attribution.flan_type}</div>
                </div>
              </div>

              {attribution.regnal_year_math_note && (
                <div
                  style={{
                    padding: "10px 14px",
                    borderRadius: "var(--radius-sm)",
                    marginBottom: 14,
                    fontSize: "0.84rem",
                    background:
                      attribution.regnal_year_verified === true
                        ? "var(--status-pass-bg)"
                        : attribution.regnal_year_verified === false
                          ? "var(--status-danger-bg)"
                          : "var(--bg-subtle)",
                    color:
                      attribution.regnal_year_verified === true
                        ? "var(--status-pass-ink)"
                        : attribution.regnal_year_verified === false
                          ? "var(--status-danger-ink)"
                          : "var(--ink-secondary)",
                  }}
                >
                  <strong>Regnal Calendar Check:</strong> {attribution.regnal_year_math_note}
                </div>
              )}

              {attribution.reasoning_summary && (
                <p style={{ margin: "0 0 14px", fontSize: "0.9rem", color: "var(--ink-secondary)" }}>
                  {attribution.reasoning_summary}
                </p>
              )}

              <div className="legend-box">
                <div className="legend-plate">
                  <div className="spec-k">Obverse Epigraphy &amp; Type</div>
                  <div className="legend-inscription">
                    {attribution.obverse_legend || "Legend illegible or off-flan"}
                  </div>
                  <div style={{ fontSize: "0.84rem", color: "var(--ink-secondary)" }}>
                    {attribution.obverse_description || "No obverse description available."}
                  </div>
                </div>
                <div className="legend-plate">
                  <div className="spec-k">Reverse Epigraphy &amp; Type</div>
                  <div className="legend-inscription">
                    {attribution.reverse_legend || "Legend illegible or not photographed"}
                  </div>
                  <div style={{ fontSize: "0.84rem", color: "var(--ink-secondary)" }}>
                    {attribution.reverse_description || "No reverse description available."}
                  </div>
                </div>
              </div>
            </div>
          )}
        </section>

        {/* Section 2: Authenticity & Metrology Diagnostics */}
        <section className="dossier-section">
          <button
            id="toggle-section-authenticity"
            type="button"
            className="dossier-section-toggle"
            onClick={() => toggleSection("authenticity")}
          >
            <span className="dossier-section-title">
              Authenticity Screening &amp; Metrology Verification
            </span>
            <span className="font-mono" style={{ color: "var(--ink-muted)", fontSize: "0.82rem" }}>
              {openSections.authenticity ? "Collapse −" : "Expand +"}
            </span>
          </button>

          {openSections.authenticity && (
            <div className="dossier-section-body">
              <p style={{ margin: "0 0 14px", fontSize: "0.9rem", color: "var(--ink-secondary)" }}>
                {authenticity.summary}
              </p>

              {/* Metrology Box */}
              <div className="spec-table">
                <div>
                  <div className="spec-k">Expected Weight</div>
                  <div className="spec-v font-mono">{metrology.expected_weight_g}</div>
                </div>
                <div>
                  <div className="spec-k">Observed Weight</div>
                  <div className="spec-v font-mono">
                    {metrology.observed_weight_g != null
                      ? `${metrology.observed_weight_g.toFixed(2)} g`
                      : "Not supplied"}
                  </div>
                </div>
                <div>
                  <div className="spec-k">Expected Diameter</div>
                  <div className="spec-v font-mono">{metrology.expected_diameter_mm}</div>
                </div>
                <div>
                  <div className="spec-k">Metrology Verdict</div>
                  <div className="spec-v">
                    <span
                      className={`badge ${
                        metrology.status === "consistent"
                          ? "badge-pass"
                          : metrology.status === "borderline"
                            ? "badge-caution"
                            : metrology.status === "discrepant"
                              ? "badge-danger"
                              : "badge-neutral"
                      }`}
                    >
                      {metrology.status.replace("_", " ").toUpperCase()}
                    </span>
                  </div>
                </div>
              </div>
              <div style={{ fontSize: "0.83rem", color: "var(--ink-secondary)", marginBottom: 14 }}>
                {metrology.summary}
              </div>

              {/* Signals Checklist */}
              <div className="signal-list">
                {authenticity.signals.map((sig, idx) => (
                  <div key={idx} className="signal-item">
                    <span
                      className={`badge ${
                        sig.severity === "pass"
                          ? "badge-pass"
                          : sig.severity === "caution"
                            ? "badge-caution"
                            : "badge-danger"
                      }`}
                    >
                      {sig.severity === "red_flag" ? "RED FLAG" : sig.severity.toUpperCase()}
                    </span>
                    <div>
                      <strong style={{ fontSize: "0.88rem" }}>{sig.indicator}</strong>
                      <div style={{ fontSize: "0.83rem", color: "var(--ink-secondary)", marginTop: 2 }}>
                        {sig.detail}
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              <div className="disclaimer-box">{authenticity.disclaimer}</div>
            </div>
          )}
        </section>

        {/* Section 3: Rarity, Catalog Concordance & External Links */}
        <section className="dossier-section">
          <button
            id="toggle-section-references"
            type="button"
            className="dossier-section-toggle"
            onClick={() => toggleSection("references")}
          >
            <span className="dossier-section-title">
              Rarity, Valuation &amp; Sear / Dumbarton Oaks References
            </span>
            <span className="font-mono" style={{ color: "var(--ink-muted)", fontSize: "0.82rem" }}>
              {openSections.references ? "Collapse −" : "Expand +"}
            </span>
          </button>

          {openSections.references && (
            <div className="dossier-section-body">
              <div style={{ marginBottom: 16 }}>
                <p style={{ margin: "0 0 8px", fontSize: "0.9rem", color: "var(--ink-secondary)" }}>
                  <strong>{rarity_valuation.rarity_tier}:</strong> {rarity_valuation.uniqueness_notes}
                </p>
                {rarity_valuation.valuation_factors.length > 0 && (
                  <ul
                    style={{
                      margin: "6px 0 0",
                      paddingLeft: 18,
                      fontSize: "0.85rem",
                      color: "var(--ink-secondary)",
                    }}
                  >
                    {rarity_valuation.valuation_factors.map((f, i) => (
                      <li key={i} style={{ marginBottom: 4 }}>
                        {f}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {report.reference_matches.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <div className="spec-k" style={{ marginBottom: 8 }}>
                    Closest Local Sear / DOC Catalog Matches
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    {report.reference_matches.map((m, idx) => (
                      <div
                        key={idx}
                        style={{
                          padding: "11px 14px",
                          background: "var(--bg-canvas)",
                          border: "1px solid var(--border-subtle)",
                          borderRadius: "var(--radius-sm)",
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "center",
                          gap: 12,
                          flexWrap: "wrap",
                        }}
                      >
                        <div>
                          <strong className="font-mono" style={{ color: "var(--accent-bronze)" }}>
                            {m.catalog_id}
                          </strong>{" "}
                          — <strong>{m.title}</strong>
                          <div style={{ fontSize: "0.79rem", color: "var(--ink-muted)", marginTop: 2 }}>
                            {m.mint} · {m.date_range} · {m.expected_weight_g} ·{" "}
                            {m.expected_diameter_mm} · {m.rarity}
                          </div>
                        </div>
                        <span className="badge badge-neutral">{m.match_score}% match</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {report.nomisma_links.length > 0 && (
                <div>
                  <div className="spec-k" style={{ marginBottom: 8 }}>
                    External Numismatic Verification Links
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    {report.nomisma_links.map((link, idx) => (
                      <a
                        key={idx}
                        href={link.url}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-secondary btn-sm"
                      >
                        {link.label} ↗
                      </a>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </section>

        {/* Section 4: Collector Takeaways & Alternative Possibilities */}
        <section className="dossier-section">
          <button
            id="toggle-section-takeaways"
            type="button"
            className="dossier-section-toggle"
            onClick={() => toggleSection("takeaways")}
          >
            <span className="dossier-section-title">
              Collector Takeaways &amp; Alternative Attributions
            </span>
            <span className="font-mono" style={{ color: "var(--ink-muted)", fontSize: "0.82rem" }}>
              {openSections.takeaways ? "Collapse −" : "Expand +"}
            </span>
          </button>

          {openSections.takeaways && (
            <div className="dossier-section-body">
              {report.collector_takeaways.length > 0 && (
                <ul
                  style={{
                    margin: "0 0 14px",
                    paddingLeft: 18,
                    fontSize: "0.88rem",
                    color: "var(--ink-secondary)",
                  }}
                >
                  {report.collector_takeaways.map((t, idx) => (
                    <li key={idx} style={{ marginBottom: 6 }}>
                      {t}
                    </li>
                  ))}
                </ul>
              )}

              {attribution.alternative_attributions.length > 0 && (
                <div>
                  <div className="spec-k" style={{ marginBottom: 8 }}>
                    Alternative Types Considered
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                    {attribution.alternative_attributions.map((alt, idx) => (
                      <div
                        key={idx}
                        style={{
                          padding: "10px 13px",
                          background: "var(--bg-canvas)",
                          border: "1px solid var(--border-subtle)",
                          borderRadius: "var(--radius-sm)",
                          fontSize: "0.84rem",
                        }}
                      >
                        <strong>
                          {alt.ruler} — {alt.denomination}
                        </strong>{" "}
                        {alt.reference && <span className="font-mono">({alt.reference})</span>}
                        <div style={{ color: "var(--ink-secondary)", marginTop: 2 }}>
                          {alt.likelihood_note}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </section>
      </article>
    </div>
  );
}
