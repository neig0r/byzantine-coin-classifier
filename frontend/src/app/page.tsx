"use client";

import { useEffect, useState } from "react";
import { CatalogDrawer } from "@/components/CatalogDrawer";
import { EbayAuditPanel } from "@/components/EbayAuditPanel";
import { Header, type AppStage } from "@/components/Header";
import { HistoryView } from "@/components/HistoryView";
import { ProviderDrawer } from "@/components/ProviderDrawer";
import { ReportView } from "@/components/ReportView";
import { TriageStudio } from "@/components/TriageStudio";
import { UploadStage } from "@/components/UploadStage";
import {
  analyzeCoins,
  detectSampleSpecimen,
  detectUploadedFiles,
  fetchEbayItem,
  fetchEbayStatus,
  fetchProviders,
  fetchSamples,
  fetchStoredCheckDetail,
  fetchStoredChecks,
} from "@/lib/api";
import type {
  CoinAnalysisReport,
  CoinGroupAnalysisInput,
  DetectedRegion,
  EbayCredentialsOverride,
  EbayFetchedListing,
  EbayListingSummary,
  EbayStatusResponse,
  PhysicalSpecsInput,
  ProviderInfo,
  ProviderName,
  SampleCoinSpec,
  SellerListingInput,
  SourceImageInfo,
} from "@/lib/types";

type IntakeMode = "photos" | "ebay";

export default function HomePage() {
  const [stage, setStage] = useState<AppStage>("upload");
  const [intakeMode, setIntakeMode] = useState<IntakeMode>("photos");

  // Providers, eBay & reference catalog drawers
  const [providers, setProviders] = useState<ProviderInfo[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<ProviderName>("demo");
  const [selectedModel, setSelectedModel] = useState("numisma-demo-offline-v1");
  const [apiKey, setApiKey] = useState("");
  const [enableNomismaLookup, setEnableNomismaLookup] = useState(true);

  const [ebayStatus, setEbayStatus] = useState<EbayStatusResponse | null>(null);
  const [ebayCredentials, setEbayCredentials] = useState<EbayCredentialsOverride>({
    env: "production",
    marketplace_id: "EBAY_US",
    use_demo_fixtures: false,
  });

  const [providerDrawerOpen, setProviderDrawerOpen] = useState(false);
  const [catalogDrawerOpen, setCatalogDrawerOpen] = useState(false);

  // History counter & refresh trigger
  const [historyCount, setHistoryCount] = useState(0);
  const [historyRefreshToken, setHistoryRefreshToken] = useState(0);

  // Samples & workflow state
  const [samples, setSamples] = useState<SampleCoinSpec[]>([]);
  const [detecting, setDetecting] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [sources, setSources] = useState<SourceImageInfo[]>([]);
  const [regions, setRegions] = useState<DetectedRegion[]>([]);
  const [triageNotes, setTriageNotes] = useState<string[]>([]);
  const [activeEbayContext, setActiveEbayContext] = useState<{
    mode: string;
    item: EbayListingSummary;
  } | null>(null);

  const [physicalSpecs, setPhysicalSpecs] = useState<PhysicalSpecsInput>({});
  const [sellerListing, setSellerListing] = useState<SellerListingInput>({
    source_platform: "ebay",
  });

  const [reports, setReports] = useState<CoinAnalysisReport[]>([]);
  const [reportWarnings, setReportWarnings] = useState<string[]>([]);

  const refreshHistoryCount = () => {
    fetchStoredChecks({ limit: 1 })
      .then((res) => setHistoryCount(res.stats.total_checked))
      .catch(() => {});
  };

  useEffect(() => {
    let active = true;
    Promise.all([
      fetchProviders(),
      fetchSamples(),
      fetchEbayStatus(),
      fetchStoredChecks({ limit: 1 }),
    ])
      .then(([provRes, sampleList, ebayRes, checksRes]) => {
        if (!active) return;
        setProviders(provRes.providers);
        const def =
          provRes.providers.find((p) => p.id === provRes.default_provider) ||
          provRes.providers[0];
        if (def) {
          setSelectedProvider(def.id);
          setSelectedModel(def.default_model);
        }
        setSamples(sampleList);
        setEbayStatus(ebayRes);
        setHistoryCount(checksRes.stats.total_checked);
      })
      .catch((err: unknown) => {
        if (active) {
          setErrorMsg(
            err instanceof Error
              ? `Backend connection error: ${err.message}`
              : "Could not reach the coin analysis backend."
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const handleUploadFiles = async (files: File[]) => {
    setErrorMsg(null);
    setDetecting(true);
    try {
      const res = await detectUploadedFiles(files);
      setSources(res.sources);
      setRegions(res.regions);
      setTriageNotes(res.notes);
      setActiveEbayContext(null);
      setReports([]);
      setStage("triage");
    } catch (err: unknown) {
      setErrorMsg(
        err instanceof Error ? err.message : "Failed to detect coins in uploaded image."
      );
    } finally {
      setDetecting(false);
    }
  };

  const handleLoadSample = async (sample: SampleCoinSpec) => {
    setErrorMsg(null);
    setDetecting(true);
    try {
      const res = await detectSampleSpecimen(sample.id);
      setSources(res.sources);
      setRegions(res.regions);
      setTriageNotes(res.notes);
      setActiveEbayContext(null);
      setPhysicalSpecs(sample.default_specs ? { ...sample.default_specs } : {});
      setSellerListing(
        sample.default_listing
          ? { ...sample.default_listing }
          : { source_platform: "ebay" }
      );
      setReports([]);
      setStage("triage");
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load specimen.");
    } finally {
      setDetecting(false);
    }
  };

  const handleFetchedEbayListing = (fetched: EbayFetchedListing) => {
    setErrorMsg(null);
    setSources(fetched.detection.sources);
    setRegions(fetched.detection.regions);
    setTriageNotes([
      `eBay #${fetched.item.legacy_item_id}: "${fetched.item.title}"`,
      ...fetched.notes,
      ...fetched.detection.notes,
    ]);
    setActiveEbayContext({ mode: fetched.mode, item: fetched.item });
    setPhysicalSpecs(fetched.physical_specs ? { ...fetched.physical_specs } : {});
    setSellerListing(
      fetched.seller_listing
        ? { ...fetched.seller_listing }
        : { source_platform: "ebay" }
    );
    setReports([]);
    setStage("triage");
  };

  const handleOpenCachedDossier = async (listingKey: string) => {
    setErrorMsg(null);
    try {
      const detail = await fetchStoredCheckDetail(listingKey);
      setReports(detail.reports);
      setReportWarnings([
        `Loaded cached outcome for eBay #${detail.listing_key} (checked ${new Date(detail.checked_at).toLocaleString()}). No duplicate API call was needed.`,
      ]);
      setStage("report");
    } catch (err: unknown) {
      setErrorMsg(
        err instanceof Error ? err.message : "Could not load cached check dossier."
      );
    }
  };

  const handleRecheckListing = async (urlOrItemId: string) => {
    setErrorMsg(null);
    setDetecting(true);
    try {
      const fetched = await fetchEbayItem({
        url_or_item_id: urlOrItemId,
        max_images: 6,
        credentials: ebayCredentials,
      });
      handleFetchedEbayListing(fetched);
    } catch (err: unknown) {
      setErrorMsg(
        err instanceof Error ? err.message : "Could not re-fetch eBay listing."
      );
    } finally {
      setDetecting(false);
    }
  };

  const handleUpdateRegion = (regionId: string, patch: Partial<DetectedRegion>) => {
    setRegions((prev) =>
      prev.map((r) => (r.region_id === regionId ? { ...r, ...patch } : r))
    );
  };

  const handleAddRegion = (region: DetectedRegion) => {
    setRegions((prev) => [...prev, region]);
  };

  const handleRemoveRegion = (regionId: string) => {
    setRegions((prev) => prev.filter((r) => r.region_id !== regionId));
  };

  const handleAnalyze = async () => {
    setErrorMsg(null);
    const activeRegions = regions.filter((r) => r.guessed_role !== "ignore");
    if (activeRegions.length === 0) {
      setErrorMsg("At least one active coin region is required.");
      return;
    }

    const grouped = new Map<string, DetectedRegion[]>();
    for (const r of activeRegions) {
      const list = grouped.get(r.coin_group_id) || [];
      list.push(r);
      grouped.set(r.coin_group_id, list);
    }

    const sortedGroupIds = Array.from(grouped.keys()).sort((a, b) =>
      a.localeCompare(b, undefined, { numeric: true })
    );

    const hasSpecs = Boolean(
      physicalSpecs.weight_g ||
        physicalSpecs.diameter_mm ||
        physicalSpecs.die_axis_hours ||
        physicalSpecs.notes
    );
    const hasListing = Boolean(
      sellerListing.title ||
        sellerListing.description ||
        sellerListing.asking_price_usd != null ||
        sellerListing.stated_ruler ||
        sellerListing.stated_mint ||
        sellerListing.stated_reference
    );

    const groups: CoinGroupAnalysisInput[] = sortedGroupIds.map((gid, idx) => {
      const regs = grouped.get(gid) || [];
      return {
        group_id: gid,
        label: `Coin ${idx + 1}`,
        regions: regs.map((r) => ({
          region_id: r.region_id,
          source_filename: r.source_filename,
          role: r.guessed_role,
          crop_data_url: r.crop_data_url,
          enhanced_crop_data_url: r.enhanced_crop_data_url,
          shape_profile: r.shape_profile,
          dominant_metal_hint: r.dominant_metal_hint,
          sharpness_score: r.sharpness_score,
        })),
        physical_specs: sortedGroupIds.length === 1 && hasSpecs ? physicalSpecs : null,
        seller_listing: hasListing ? sellerListing : null,
      };
    });

    setAnalyzing(true);
    try {
      const res = await analyzeCoins({
        provider: selectedProvider,
        model: selectedModel,
        api_key: apiKey.trim() || null,
        groups,
        enable_nomisma_lookup: enableNomismaLookup,
        ebay_item_context: activeEbayContext,
      });
      setReports(res.reports);
      setReportWarnings(res.warnings);
      setHistoryRefreshToken((n) => n + 1);
      refreshHistoryCount();
      setStage("report");
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Coin attribution failed.");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleStartNew = () => {
    setSources([]);
    setRegions([]);
    setTriageNotes([]);
    setActiveEbayContext(null);
    setReports([]);
    setReportWarnings([]);
    setPhysicalSpecs({});
    setSellerListing({ source_platform: "ebay" });
    setErrorMsg(null);
    setStage("upload");
  };

  return (
    <div className="app-shell">
      <Header
        stage={stage}
        canVisitTriage={regions.length > 0}
        canVisitReport={reports.length > 0}
        historyCount={historyCount}
        onSelectStage={setStage}
        activeProvider={selectedProvider}
        activeModel={selectedModel}
        onOpenProviders={() => setProviderDrawerOpen(true)}
        onOpenCatalog={() => setCatalogDrawerOpen(true)}
      />

      <main className="main-workspace">
        <div className="container">
          {errorMsg && (
            <div className="notice-banner notice-error" role="alert">
              <span>{errorMsg}</span>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => setErrorMsg(null)}
              >
                Dismiss
              </button>
            </div>
          )}

          {stage === "upload" && (
            <div>
              <div className="mode-tabs" role="tablist" aria-label="Coin intake source">
                <button
                  id="intake-tab-photos"
                  type="button"
                  role="tab"
                  aria-selected={intakeMode === "photos"}
                  className={`mode-tab ${intakeMode === "photos" ? "active" : ""}`}
                  onClick={() => setIntakeMode("photos")}
                >
                  Photo Upload &amp; Specimens
                </button>
                <button
                  id="intake-tab-ebay"
                  type="button"
                  role="tab"
                  aria-selected={intakeMode === "ebay"}
                  className={`mode-tab ${intakeMode === "ebay" ? "active" : ""}`}
                  onClick={() => setIntakeMode("ebay")}
                >
                  eBay Batch Runner &amp; Auditor
                  <span className="mode-tab-tag">Up to 50</span>
                </button>
              </div>

              {intakeMode === "photos" ? (
                <UploadStage
                  samples={samples}
                  loading={detecting}
                  physicalSpecs={physicalSpecs}
                  sellerListing={sellerListing}
                  onChangeSpecs={setPhysicalSpecs}
                  onChangeListing={setSellerListing}
                  onUploadFiles={handleUploadFiles}
                  onLoadSample={handleLoadSample}
                />
              ) : (
                <EbayAuditPanel
                  ebayStatus={ebayStatus}
                  ebayCredentials={ebayCredentials}
                  activeProvider={selectedProvider}
                  activeModel={selectedModel}
                  apiKey={apiKey}
                  enableNomismaLookup={enableNomismaLookup}
                  onFetchedListing={handleFetchedEbayListing}
                  onOpenCachedDossier={handleOpenCachedDossier}
                  onOpenHistory={() => setStage("history")}
                  onBatchUpdated={() => {
                    setHistoryRefreshToken((n) => n + 1);
                    refreshHistoryCount();
                  }}
                  onOpenSettings={() => setProviderDrawerOpen(true)}
                />
              )}
            </div>
          )}

          {stage === "triage" && (
            <TriageStudio
              sources={sources}
              regions={regions}
              notes={triageNotes}
              physicalSpecs={physicalSpecs}
              sellerListing={sellerListing}
              activeProvider={selectedProvider}
              activeModel={selectedModel}
              analyzing={analyzing}
              onUpdateRegion={handleUpdateRegion}
              onAddRegion={handleAddRegion}
              onRemoveRegion={handleRemoveRegion}
              onBulkSetRegions={setRegions}
              onChangeSpecs={setPhysicalSpecs}
              onChangeListing={setSellerListing}
              onBackToUpload={() => setStage("upload")}
              onAnalyze={handleAnalyze}
            />
          )}

          {stage === "report" && (
            <ReportView
              reports={reports}
              warnings={reportWarnings}
              onBackToTriage={() =>
                setStage(regions.length > 0 ? "triage" : "history")
              }
              onStartNew={handleStartNew}
              onOpenProviders={() => setProviderDrawerOpen(true)}
            />
          )}

          {stage === "history" && (
            <HistoryView
              refreshToken={historyRefreshToken}
              onOpenCachedDossier={handleOpenCachedDossier}
              onRecheckListing={handleRecheckListing}
              onGoToBatchRunner={() => {
                setIntakeMode("ebay");
                setStage("upload");
              }}
              onCountChange={setHistoryCount}
            />
          )}
        </div>
      </main>

      <footer className="footer-bar">
        <div
          className="container"
          style={{
            display: "flex",
            justifyContent: "space-between",
            gap: 12,
            flexWrap: "wrap",
          }}
        >
          <span>
            Nomisma Byzantium · Coin Classifier, eBay Batch Runner &amp; Persistent Check Store
          </span>
          <span>
            Visual counterfeit screening is advisory only — confirm high-value coins in hand.
          </span>
        </div>
      </footer>

      <ProviderDrawer
        open={providerDrawerOpen}
        onClose={() => setProviderDrawerOpen(false)}
        providers={providers}
        selectedProvider={selectedProvider}
        selectedModel={selectedModel}
        apiKey={apiKey}
        enableNomismaLookup={enableNomismaLookup}
        ebayStatus={ebayStatus}
        ebayCredentials={ebayCredentials}
        onChangeProvider={(prov, defModel) => {
          setSelectedProvider(prov);
          setSelectedModel(defModel);
        }}
        onChangeModel={setSelectedModel}
        onChangeApiKey={setApiKey}
        onToggleNomisma={setEnableNomismaLookup}
        onChangeEbayCredentials={setEbayCredentials}
      />

      <CatalogDrawer
        open={catalogDrawerOpen}
        onClose={() => setCatalogDrawerOpen(false)}
      />
    </div>
  );
}
