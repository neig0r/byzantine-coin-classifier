"use client";

import type { ProviderInfo, ProviderName } from "@/lib/types";

interface ProviderDrawerProps {
  open: boolean;
  onClose: () => void;
  providers: ProviderInfo[];
  selectedProvider: ProviderName;
  selectedModel: string;
  apiKey: string;
  enableNomismaLookup: boolean;
  onChangeProvider: (provider: ProviderName, defaultModel: string) => void;
  onChangeModel: (model: string) => void;
  onChangeApiKey: (key: string) => void;
  onToggleNomisma: (enabled: boolean) => void;
}

export function ProviderDrawer({
  open,
  onClose,
  providers,
  selectedProvider,
  selectedModel,
  apiKey,
  enableNomismaLookup,
  onChangeProvider,
  onChangeModel,
  onChangeApiKey,
  onToggleNomisma,
}: ProviderDrawerProps) {
  if (!open) return null;

  const activeInfo = providers.find((p) => p.id === selectedProvider);

  return (
    <div
      className="drawer-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Vision LLM Provider Settings"
      onClick={onClose}
    >
      <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <h2 style={{ fontSize: "1.45rem" }}>Vision Model &amp; Provider</h2>
            <p style={{ margin: "2px 0 0", fontSize: "0.82rem", color: "var(--ink-muted)" }}>
              Bring your own API key or test offline in Demo Mode.
            </p>
          </div>
          <button
            id="close-provider-drawer-btn"
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={onClose}
          >
            Close ✕
          </button>
        </div>

        <div className="drawer-body">
          <div style={{ marginBottom: 18 }}>
            {providers.map((p) => (
              <button
                key={p.id}
                id={`provider-option-${p.id}`}
                type="button"
                className={`provider-option ${selectedProvider === p.id ? "selected" : ""}`}
                onClick={() => onChangeProvider(p.id, p.default_model)}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                    gap: 8,
                    marginBottom: 4,
                  }}
                >
                  <strong style={{ fontSize: "0.95rem" }}>{p.name}</strong>
                  <span
                    className={`badge ${
                      p.id === "demo"
                        ? "badge-neutral"
                        : p.server_key_configured
                          ? "badge-pass"
                          : "badge-caution"
                    }`}
                  >
                    {p.id === "demo"
                      ? "No key required"
                      : p.server_key_configured
                        ? "Server key ready"
                        : "BYO API Key"}
                  </span>
                </div>
                <div style={{ fontSize: "0.82rem", color: "var(--ink-secondary)" }}>
                  {p.description}
                </div>
              </button>
            ))}
          </div>

          {activeInfo && activeInfo.models.length > 0 && (
            <div className="field" style={{ marginBottom: 14 }}>
              <label htmlFor="provider-model-select">Model Version</label>
              <select
                id="provider-model-select"
                value={selectedModel}
                onChange={(e) => onChangeModel(e.target.value)}
              >
                {activeInfo.models.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
          )}

          {activeInfo?.requires_api_key && (
            <div className="field" style={{ marginBottom: 18 }}>
              <label htmlFor="provider-api-key-input">
                {activeInfo.name} API Key{" "}
                {activeInfo.server_key_configured ? "(optional — overrides server env)" : "(required)"}
              </label>
              <input
                id="provider-api-key-input"
                type="password"
                autoComplete="off"
                placeholder={`Paste your ${activeInfo.name} API key...`}
                value={apiKey}
                onChange={(e) => onChangeApiKey(e.target.value)}
              />
              <span style={{ fontSize: "0.76rem", color: "var(--ink-muted)" }}>
                Held only in your current browser tab memory and sent per-request; never written to disk or logged.
              </span>
            </div>
          )}

          <div
            style={{
              padding: "12px 14px",
              borderRadius: "var(--radius-sm)",
              background: "var(--bg-canvas)",
              border: "1px solid var(--border-subtle)",
              marginBottom: 20,
            }}
          >
            <label
              style={{
                display: "flex",
                alignItems: "flex-start",
                gap: 10,
                cursor: "pointer",
                fontSize: "0.85rem",
              }}
            >
              <input
                id="toggle-nomisma-lookup"
                type="checkbox"
                checked={enableNomismaLookup}
                onChange={(e) => onToggleNomisma(e.target.checked)}
                style={{ marginTop: 3 }}
              />
              <span>
                <strong>Enable Nomisma.org Linked Data &amp; Dumbarton Oaks Cross-Links</strong>
                <span style={{ display: "block", fontSize: "0.78rem", color: "var(--ink-muted)" }}>
                  Resolves mint URIs and catalog search links alongside the local Sear/DOC knowledge pack.
                </span>
              </span>
            </label>
          </div>

          <button
            id="save-provider-settings-btn"
            type="button"
            className="btn btn-primary"
            style={{ width: "100%" }}
            onClick={onClose}
          >
            Apply Settings
          </button>
        </div>
      </div>
    </div>
  );
}
