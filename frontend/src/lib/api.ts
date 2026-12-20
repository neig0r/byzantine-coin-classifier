import type {
  AnalyzeRequest,
  AnalyzeResponse,
  BatchJobStatus,
  BatchRunRequest,
  CatalogSearchResponse,
  DetectedRegion,
  DetectResponse,
  EbayFetchedListing,
  EbayFetchItemRequest,
  EbaySearchRequest,
  EbaySearchResponse,
  EbayStatusResponse,
  HistorySortBy,
  ProvidersResponse,
  SampleCoinSpec,
  StoredChecksListResponse,
  StoredListingCheckDetail,
} from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "";

async function parseError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body?.detail === "string") return body.detail;
    if (body?.detail) return JSON.stringify(body.detail);
  } catch {
    // ignore JSON error
  }
  return `Request failed (${res.status} ${res.statusText})`;
}

export async function fetchProviders(): Promise<ProvidersResponse> {
  const res = await fetch(`${API_BASE}/api/providers`, { cache: "no-store" });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchSamples(): Promise<SampleCoinSpec[]> {
  const res = await fetch(`${API_BASE}/api/samples`, { cache: "no-store" });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function detectUploadedFiles(files: File[]): Promise<DetectResponse> {
  const form = new FormData();
  for (const file of files) {
    form.append("files", file);
  }
  const res = await fetch(`${API_BASE}/api/detect`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function detectSampleSpecimen(sampleId: string): Promise<DetectResponse> {
  const res = await fetch(`${API_BASE}/api/samples/${encodeURIComponent(sampleId)}/detect`, {
    method: "POST",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function createManualCrop(payload: {
  image_data_url: string;
  source_image_id: string;
  source_filename: string;
  x: number;
  y: number;
  width: number;
  height: number;
  coin_group_id: string;
}): Promise<DetectedRegion> {
  const res = await fetch(`${API_BASE}/api/crop`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function analyzeCoins(payload: AnalyzeRequest): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function searchCatalog(params: {
  q?: string;
  regnal_year?: string;
  ruler?: string;
}): Promise<CatalogSearchResponse> {
  const sp = new URLSearchParams();
  if (params.q) sp.set("q", params.q);
  if (params.regnal_year) sp.set("regnal_year", params.regnal_year);
  if (params.ruler) sp.set("ruler", params.ruler);
  const res = await fetch(`${API_BASE}/api/catalog/search?${sp.toString()}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchEbayStatus(): Promise<EbayStatusResponse> {
  const res = await fetch(`${API_BASE}/api/ebay/status`, { cache: "no-store" });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function searchEbayListings(
  payload: EbaySearchRequest
): Promise<EbaySearchResponse> {
  const res = await fetch(`${API_BASE}/api/ebay/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchEbayItem(
  payload: EbayFetchItemRequest
): Promise<EbayFetchedListing> {
  const res = await fetch(`${API_BASE}/api/ebay/fetch-item`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchStoredChecks(params?: {
  sort_by?: HistorySortBy;
  order?: "asc" | "desc";
  risk_level?: string;
  seller_status?: string;
  auctions_only?: boolean;
  q?: string;
  limit?: number;
  offset?: number;
}): Promise<StoredChecksListResponse> {
  const sp = new URLSearchParams();
  if (params?.sort_by) sp.set("sort_by", params.sort_by);
  if (params?.order) sp.set("order", params.order);
  if (params?.risk_level) sp.set("risk_level", params.risk_level);
  if (params?.seller_status) sp.set("seller_status", params.seller_status);
  if (params?.auctions_only) sp.set("auctions_only", "true");
  if (params?.q) sp.set("q", params.q);
  if (params?.limit) sp.set("limit", String(params.limit));
  if (params?.offset) sp.set("offset", String(params.offset));
  const res = await fetch(`${API_BASE}/api/checks?${sp.toString()}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchStoredCheckDetail(
  listingKey: string
): Promise<StoredListingCheckDetail> {
  const res = await fetch(`${API_BASE}/api/checks/${encodeURIComponent(listingKey)}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function deleteStoredCheck(listingKey: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/checks/${encodeURIComponent(listingKey)}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error(await parseError(res));
}

export async function startBatchAnalysis(
  payload: BatchRunRequest
): Promise<BatchJobStatus> {
  const res = await fetch(`${API_BASE}/api/batch/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function fetchBatchJob(jobId: string): Promise<BatchJobStatus> {
  const res = await fetch(`${API_BASE}/api/batch/jobs/${encodeURIComponent(jobId)}`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}
