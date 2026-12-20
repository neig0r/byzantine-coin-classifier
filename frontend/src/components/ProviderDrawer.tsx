"use client";

import type {
  EbayCredentialsOverride,
  EbayEnv,
  EbayStatusResponse,
  ProviderInfo,
  ProviderName,
} from "@/lib/types";

interface ProviderDrawerProps {
  open: boolean;
  onClose: () => void;
  providers: ProviderInfo[];
  selectedProvider: ProviderName;
  selectedModel: string;
  apiKey: string;
  enableNomismaLookup: boolean;
  ebayStatus: EbayStatusResponse | null;
  ebayCredentials: EbayCredentialsOverride;
  onChangeProvider: (provider: ProviderName, defaultModel: string) => void;
  onChangeModel: (model: string) => void;
  onChangeApiKey: (key: string) => void;
  onToggleNomisma: (enabled: boolean) => void;
  onChangeEbayCredentials: (next: EbayCredentialsOverride) => void;
}

export function ProviderDrawer({
  open,
  onClose,
  providers,
  selectedProvider,
  selectedModel,
  apiKey,
  enableNomismaLookup,
  ebayStatus,
  ebayCredentials,
  onChangeProvider,
  onChangeModel,
  onChangeApiKey,
  onToggleNomisma,
  onChangeEbayCredentials,
}: ProviderDrawerProps) {
  if (!open) return null;

  const activeInfo = providers.find((p) => p.id === selectedProvider);

  return (
    <div
      className="drawer-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Vision Model & eBay API Settings"
      onClick={onClose}
    >
      <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <h2 style={{ fontSize: "1.45rem" }}>Vision Model &amp; eBay API</h2>
            <p style={{ margin: "2px 0 0", fontSize: "0.82rem", color: "var(--ink-muted)" }}>
              Configure Vision LLM attribution and live eBay Browse API access.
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
          <div className="spec-k" style={{ marginBottom: 8 }}>
            Vision LLM Provider
          </div>
          <div style={{ marginBottom: 16 }}>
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
                {activeInfo.server_key_configured
                  ? "(optional — overrides server env)"
                  : "(required)"}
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
                Held only in browser tab memory and sent per-request; never written to disk or logged.
              </span>
            </div>
          )}

          {/* Phase 2: eBay Browse API Settings */}
          <div
            style={{
              padding: "16px",
              borderRadius: "var(--radius-md)",
              background: "var(--bg-canvas)",
              border: "1px solid var(--border-subtle)",
              marginBottom: 16,
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: 8,
                marginBottom: 8,
              }}
            >
              <span className="spec-k">Phase 2 · eBay Browse API</span>
              <span
                className={`badge ${
                  ebayStatus?.client_secret_configured ? "badge-pass" : "badge-caution"
                }`}
              >
                {ebayStatus?.client_secret_configured
                  ? "Secret Configured"
                  : "Needs Credentials"}
              </span>
            </div>

            <p style={{ margin: "0 0 12px", fontSize: "0.8rem", color: "var(--ink-secondary)" }}>
              eBay OAuth Client Credentials require both your <strong>Client ID (App ID)</strong>{" "}
              and <strong>Client Secret (Cert ID)</strong>.
            </p>

            <div className="field" style={{ marginBottom: 10 }}>
              <label htmlFor="ebay-client-id-input">
                eBay Client ID / App ID{" "}
                {ebayStatus?.client_id_configured ? "(server env set)" : "(needed for live API)"}
              </label>
              <input
                id="ebay-client-id-input"
                type="text"
                autoComplete="off"
                placeholder="e.g. YourApp-CoinClas-PRD-..."
                value={ebayCredentials.client_id ?? ""}
                onChange={(e) =>
                  onChangeEbayCredentials({
                    ...ebayCredentials,
                    client_id: e.target.value || null,
                  })
                }
              />
            </div>

            <div className="field" style={{ marginBottom: 10 }}>
              <label htmlFor="ebay-client-secret-input">
                eBay Client Secret / Cert ID{" "}
                {ebayStatus?.client_secret_configured
                  ? "(already set in server env — leave blank)"
                  : ""}
              </label>
              <input
                id="ebay-client-secret-input"
                type="password"
                autoComplete="off"
                placeholder={
                  ebayStatus?.client_secret_configured
                    ? "Using saved server EBAY_CLIENT_SECRET"
                    : "Paste eBay Cert ID..."
                }
                value={ebayCredentials.client_secret ?? ""}
                onChange={(e) =>
                  onChangeEbayCredentials({
                    ...ebayCredentials,
                    client_secret: e.target.value || null,
                  })
                }
              />
            </div>

            <div className="form-grid" style={{ marginTop: 8, marginBottom: 10 }}>
              <div className="field">
                <label htmlFor="ebay-env-select">Environment</label>
                <select
                  id="ebay-env-select"
                  value={ebayCredentials.env || "production"}
                  onChange={(e) =>
                    onChangeEbayCredentials({
                      ...ebayCredentials,
                      env: e.target.value as EbayEnv,
                    })
                  }
                >
                  <option value="production">Production (ebay.com)</option>
                  <option value="sandbox">Sandbox</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor="ebay-marketplace-select">Marketplace</label>
                <select
                  id="ebay-marketplace-select"
                  value={ebayCredentials.marketplace_id || "EBAY_US"}
                  onChange={(e) =>
                    onChangeEbayCredentials({
                      ...ebayCredentials,
                      marketplace_id: e.target.value,
                    })
                  }
                >
                  <option value="EBAY_US">EBAY_US</option>
                  <option value="EBAY_GB">EBAY_GB</option>
                  <option value="EBAY_DE">EBAY_DE</option>
                  <option value="EBAY_FR">EBAY_FR</option>
                  <option value="EBAY_IT">EBAY_IT</option>
                </select>
              </div>
            </div>

            <label
              style={{
                display: "flex",
                alignItems: "center",
                gap: 8,
                fontSize: "0.8rem",
                cursor: "pointer",
              }}
            >
              <input
                id="toggle-ebay-demo-fixtures"
                type="checkbox"
                checked={Boolean(ebayCredentials.use_demo_fixtures)}
                onChange={(e) =>
                  onChangeEbayCredentials({
                    ...ebayCredentials,
                    use_demo_fixtures: e.target.checked,
                  })
                }
              />
              Force offline Demo eBay Fixtures (even if live keys exist)
            </label>
          </div>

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
