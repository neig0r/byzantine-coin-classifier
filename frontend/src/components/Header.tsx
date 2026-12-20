"use client";

import type { ProviderName } from "@/lib/types";

export type AppStage = "upload" | "triage" | "report" | "history";

interface HeaderProps {
  stage: AppStage;
  canVisitTriage: boolean;
  canVisitReport: boolean;
  historyCount: number;
  onSelectStage: (stage: AppStage) => void;
  activeProvider: ProviderName;
  activeModel: string;
  onOpenProviders: () => void;
  onOpenCatalog: () => void;
}

const PROVIDER_LABELS: Record<ProviderName, string> = {
  demo: "Demo Mode",
  gemini: "Gemini",
  openai: "OpenAI",
  anthropic: "Claude",
};

export function Header({
  stage,
  canVisitTriage,
  canVisitReport,
  historyCount,
  onSelectStage,
  activeProvider,
  activeModel,
  onOpenProviders,
  onOpenCatalog,
}: HeaderProps) {
  return (
    <header className="masthead">
      <div className="container masthead-inner">
        <button
          id="brand-home-btn"
          type="button"
          className="brand"
          onClick={() => onSelectStage("upload")}
        >
          <span className="brand-monogram" aria-hidden="true">
            Μ
          </span>
          <span>
            <span className="brand-title">Nomisma Byzantium</span>
            <span className="brand-subtitle" style={{ display: "block" }}>
              Byzantine &amp; Ancient Coin Workbench
            </span>
          </span>
        </button>

        <nav className="stage-nav" aria-label="Workflow steps">
          <button
            id="nav-stage-upload"
            type="button"
            className={`stage-step ${stage === "upload" ? "active" : ""}`}
            onClick={() => onSelectStage("upload")}
          >
            <span className="stage-num">01</span> Intake
          </button>
          <button
            id="nav-stage-triage"
            type="button"
            className={`stage-step ${stage === "triage" ? "active" : ""}`}
            disabled={!canVisitTriage}
            onClick={() => onSelectStage("triage")}
          >
            <span className="stage-num">02</span> Crop &amp; Pair
          </button>
          <button
            id="nav-stage-report"
            type="button"
            className={`stage-step ${stage === "report" ? "active" : ""}`}
            disabled={!canVisitReport}
            onClick={() => onSelectStage("report")}
          >
            <span className="stage-num">03</span> Dossier
          </button>
          <button
            id="nav-stage-history"
            type="button"
            className={`stage-step ${stage === "history" ? "active" : ""}`}
            onClick={() => onSelectStage("history")}
          >
            <span className="stage-num">04</span> Past Results
            {historyCount > 0 && (
              <span className="history-count-pill">{historyCount}</span>
            )}
          </button>
        </nav>

        <div className="masthead-actions">
          <button
            id="open-catalog-btn"
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onOpenCatalog}
          >
            Reference Index
          </button>
          <button
            id="open-provider-btn"
            type="button"
            className="btn btn-primary btn-sm"
            onClick={onOpenProviders}
            title={`Active model: ${activeModel}`}
          >
            <span>{PROVIDER_LABELS[activeProvider]}</span>
            <span
              className="font-mono"
              style={{ fontSize: "0.7rem", opacity: 0.78 }}
            >
              ⚙
            </span>
          </button>
        </div>
      </div>
    </header>
  );
}
