export type ImageRole =
  | "obverse"
  | "reverse"
  | "edge"
  | "scale_readout"
  | "certificate"
  | "ignore"
  | "unknown";

export type ShapeProfile = "circular" | "oval" | "irregular_scyphate";
export type LayoutType =
  | "single_coin"
  | "obverse_reverse_pair"
  | "multi_coin_lot"
  | "full_frame_crop";
export type ProviderName = "demo" | "gemini" | "openai" | "anthropic";

export interface BoundingBox {
  x: number;
  y: number;
  width: number;
  height: number;
  px_x: number;
  px_y: number;
  px_width: number;
  px_height: number;
}

export interface DetectedRegion {
  region_id: string;
  source_image_id: string;
  source_filename: string;
  bbox: BoundingBox;
  crop_data_url: string;
  enhanced_crop_data_url: string;
  guessed_role: ImageRole;
  role_confidence: number;
  role_reason: string;
  coin_group_id: string;
  shape_profile: ShapeProfile;
  dominant_metal_hint: string;
  sharpness_score: number;
  detection_method: string;
}

export interface SourceImageInfo {
  image_id: string;
  filename: string;
  width: number;
  height: number;
  preview_data_url: string;
  detected_layout: LayoutType;
  regions_count: number;
}

export interface CoinGroupSuggestion {
  group_id: string;
  label: string;
  region_ids: string[];
  pairing_reason: string;
}

export interface DetectResponse {
  sources: SourceImageInfo[];
  regions: DetectedRegion[];
  suggested_groups: CoinGroupSuggestion[];
  notes: string[];
}

export interface PhysicalSpecsInput {
  weight_g?: number | null;
  diameter_mm?: number | null;
  die_axis_hours?: number | null;
  metal_hint?: string | null;
  notes?: string | null;
}

export interface SellerListingInput {
  source_platform?: "manual" | "ebay" | "vcoins" | "ma_shops" | "other";
  listing_url?: string | null;
  title?: string | null;
  description?: string | null;
  asking_price_usd?: number | null;
  stated_ruler?: string | null;
  stated_denomination?: string | null;
  stated_mint?: string | null;
  stated_year?: string | null;
  stated_reference?: string | null;
  stated_weight_g?: number | null;
  stated_diameter_mm?: number | null;
  seller_name?: string | null;
  seller_feedback_pct?: number | null;
}

export interface RegionForAnalysis {
  region_id: string;
  source_filename: string;
  role: ImageRole;
  crop_data_url: string;
  enhanced_crop_data_url?: string;
  shape_profile: ShapeProfile;
  dominant_metal_hint: string;
  sharpness_score: number;
}

export interface CoinGroupAnalysisInput {
  group_id: string;
  label: string;
  regions: RegionForAnalysis[];
  physical_specs?: PhysicalSpecsInput | null;
  seller_listing?: SellerListingInput | null;
}

export interface AnalyzeRequest {
  provider: ProviderName;
  model?: string | null;
  api_key?: string | null;
  groups: CoinGroupAnalysisInput[];
  enable_nomisma_lookup?: boolean;
  ebay_item_context?: { mode: string; item: EbayListingSummary } | null;
}

export interface CatalogRef {
  system: string;
  code: string;
  notes: string;
  external_url?: string | null;
}

export interface AlternativeAttribution {
  ruler: string;
  denomination: string;
  reference?: string | null;
  likelihood_note: string;
}

export interface AttributionResult {
  civilization: string;
  is_byzantine: boolean;
  era: string;
  ruler: string;
  ruler_reign: string;
  denomination: string;
  metal: string;
  mint: string;
  mintmark: string;
  officina: string;
  regnal_year_raw: string;
  mint_year_range: string;
  regnal_year_verified?: boolean | null;
  regnal_year_math_note: string;
  flan_type: string;
  obverse_description: string;
  obverse_legend: string;
  reverse_description: string;
  reverse_legend: string;
  catalog_references: CatalogRef[];
  confidence: number;
  reasoning_summary: string;
  alternative_attributions: AlternativeAttribution[];
}

export interface MetrologyCheck {
  expected_weight_g: string;
  expected_diameter_mm: string;
  observed_weight_g?: number | null;
  observed_diameter_mm?: number | null;
  status: "consistent" | "borderline" | "discrepant" | "not_provided";
  summary: string;
}

export interface CounterfeitSignal {
  indicator: string;
  severity: "pass" | "caution" | "red_flag";
  detail: string;
}

export interface AuthenticityAssessment {
  risk_level: "low" | "moderate" | "elevated" | "high";
  risk_score: number;
  verdict_label: string;
  summary: string;
  signals: CounterfeitSignal[];
  disclaimer: string;
}

export interface RarityAndValuation {
  rarity_tier: "Common" | "Scarce" | "Rare" | "Very Rare" | "Extremely Rare";
  uniqueness_notes: string;
  estimated_grade: string;
  market_value_usd_low: number;
  market_value_usd_high: number;
  valuation_factors: string[];
  price_vs_market_verdict: "great_deal" | "fair" | "overpriced" | "unknown";
  price_vs_market_note: string;
}

export interface ClaimDiscrepancy {
  field: string;
  seller_claim: string;
  observed_value: string;
  status: "match" | "partial" | "mismatch" | "unverifiable";
  note: string;
}

export interface SellerVerificationResult {
  overall_status:
    | "verified"
    | "minor_issues"
    | "misattributed"
    | "high_risk"
    | "not_provided";
  accuracy_score?: number | null;
  summary: string;
  checks: ClaimDiscrepancy[];
}

export interface ReferenceMatch {
  catalog_id: string;
  title: string;
  ruler: string;
  denomination: string;
  mint: string;
  date_range: string;
  expected_weight_g: string;
  expected_diameter_mm: string;
  rarity: string;
  match_score: number;
  source: string;
  external_url?: string | null;
}

export interface RegionThumbnail {
  region_id: string;
  role: ImageRole;
  crop_data_url: string;
}

export interface CoinAnalysisReport {
  group_id: string;
  label: string;
  provider_used: string;
  model_used: string;
  summary_headline: string;
  attribution: AttributionResult;
  metrology: MetrologyCheck;
  authenticity: AuthenticityAssessment;
  rarity_valuation: RarityAndValuation;
  seller_verification: SellerVerificationResult;
  reference_matches: ReferenceMatch[];
  nomisma_links: { label: string; url: string; source: string }[];
  collector_takeaways: string[];
  region_thumbnails: RegionThumbnail[];
}

export interface AnalyzeResponse {
  reports: CoinAnalysisReport[];
  warnings: string[];
}

export interface ProviderInfo {
  id: ProviderName;
  name: string;
  default_model: string;
  models: string[];
  requires_api_key: boolean;
  server_key_configured: boolean;
  description: string;
}

export interface ProvidersResponse {
  default_provider: ProviderName;
  providers: ProviderInfo[];
}

export interface SampleCoinSpec {
  id: string;
  title: string;
  subtitle: string;
  filename: string;
  scenario_tag: string;
  image_url: string;
  default_specs?: PhysicalSpecsInput | null;
  default_listing?: SellerListingInput | null;
}

export interface CatalogSearchResponse {
  query: string;
  byzantine_types: {
    sb: string;
    doc: string;
    civilization: string;
    ruler: string;
    denomination: string;
    metal: string;
    mint: string;
    mintmark: string;
    date_range: string;
    expected_weight_g: string;
    expected_diameter_mm: string;
    obverse: string;
    reverse: string;
    rarity: string;
    value_usd: [number, number];
    do_url?: string;
  }[];
  mints: {
    code: string;
    variants: string[];
    name: string;
    modern_location: string;
    nomisma_uri: string;
    notes: string;
  }[];
  emperors: {
    name: string;
    start: number;
    end: number;
    dynasty: string;
    notes: string;
  }[];
  regnal_conversion?: {
    ruler: string;
    regnal_year_raw: string;
    parsed_number: number | null;
    verified: boolean | null;
    calendar_year: string;
    note: string;
  } | null;
}

export type EbayEnv = "production" | "sandbox";
export type EbaySort = "newlyListed" | "endingSoonest" | "price" | "-price" | "bestMatch";
export type BuyingOptionFilter = "AUCTION" | "FIXED_PRICE";
export type BatchMode = "ending_auctions" | "newest_listings";
export type HistorySortBy = "checked_at" | "item_end_date" | "item_creation_date" | "risk_score";

export interface EbayCredentialsOverride {
  client_id?: string | null;
  client_secret?: string | null;
  env?: EbayEnv;
  marketplace_id?: string;
  use_demo_fixtures?: boolean;
}

export interface EbayStatusResponse {
  mode: "live" | "demo_fixtures";
  client_id_configured: boolean;
  client_secret_configured: boolean;
  env: EbayEnv;
  marketplace_id: string;
  note: string;
}

export interface EbayListingSummary {
  item_id: string;
  legacy_item_id: string;
  title: string;
  price_usd?: number | null;
  currency: string;
  item_web_url: string;
  thumbnail_url: string;
  image_urls: string[];
  seller_username: string;
  seller_feedback_pct?: number | null;
  seller_feedback_score?: number | null;
  buying_options: string[];
  condition: string;
  location: string;
  item_end_date?: string | null;
  item_creation_date?: string | null;
  is_demo_fixture: boolean;
  already_checked?: boolean;
  last_checked_at?: string | null;
  cached_risk_level?: string | null;
  cached_seller_status?: string | null;
}

export interface EbaySearchRequest {
  query: string;
  exclude_keywords?: string | null;
  category_id?: string | null;
  min_price_usd?: number | null;
  max_price_usd?: number | null;
  buying_option?: BuyingOptionFilter | null;
  sort?: EbaySort;
  limit?: number;
  offset?: number;
  credentials?: EbayCredentialsOverride | null;
}

export interface EbaySearchResponse {
  mode: "live" | "demo_fixtures";
  query: string;
  total_estimated: number;
  items: EbayListingSummary[];
  notes: string[];
}

export interface EbayFetchItemRequest {
  url_or_item_id: string;
  max_images?: number;
  credentials?: EbayCredentialsOverride | null;
}

export interface EbayFetchedListing {
  mode: "live" | "demo_fixtures";
  item: EbayListingSummary;
  seller_listing: SellerListingInput;
  physical_specs: PhysicalSpecsInput;
  localized_aspects: Record<string, string>;
  description_excerpt: string;
  detection: DetectResponse;
  notes: string[];
}

export interface StoredListingCheckSummary {
  listing_key: string;
  item_id: string;
  title: string;
  item_web_url: string;
  thumbnail_url: string;
  price_usd?: number | null;
  currency: string;
  seller_username: string;
  seller_feedback_pct?: number | null;
  buying_options: string[];
  item_end_date?: string | null;
  item_creation_date?: string | null;
  source_mode: "live" | "demo_fixtures" | "manual";
  checked_at: string;
  provider_used: string;
  model_used: string;
  coins_count: number;
  primary_ruler: string;
  primary_denomination: string;
  primary_mint: string;
  primary_reference: string;
  risk_level: "low" | "moderate" | "elevated" | "high";
  risk_score: number;
  seller_status: "verified" | "minor_issues" | "misattributed" | "high_risk" | "not_provided";
  seller_accuracy_score?: number | null;
  market_value_usd_low: number;
  market_value_usd_high: number;
  price_vs_market_verdict: string;
  summary_headline: string;
}

export interface StoredListingCheckDetail extends StoredListingCheckSummary {
  reports: CoinAnalysisReport[];
}

export interface StoredChecksStats {
  total_checked: number;
  verified_count: number;
  misattributed_count: number;
  high_risk_count: number;
  great_deal_count: number;
  auctions_count: number;
}

export interface StoredChecksListResponse {
  total: number;
  stats: StoredChecksStats;
  items: StoredListingCheckSummary[];
}

export interface BatchRunRequest {
  mode: BatchMode;
  batch_size: number;
  query: string;
  exclude_keywords?: string | null;
  category_id?: string | null;
  min_price_usd?: number | null;
  max_price_usd?: number | null;
  skip_checked?: boolean;
  provider: ProviderName;
  model?: string | null;
  api_key?: string | null;
  enable_nomisma_lookup?: boolean;
  ebay_credentials?: EbayCredentialsOverride | null;
}

export interface BatchItemOutcome {
  listing_key: string;
  title: string;
  status: "analyzed" | "skipped_cached" | "failed";
  risk_level?: string | null;
  seller_status?: string | null;
  error?: string | null;
}

export interface BatchJobStatus {
  job_id: string;
  status: "running" | "completed" | "failed";
  mode: BatchMode;
  query: string;
  requested_batch_size: number;
  candidates_scanned: number;
  newly_analyzed: number;
  skipped_cached: number;
  failed_count: number;
  started_at: string;
  finished_at?: string | null;
  notes: string[];
  outcomes: BatchItemOutcome[];
}

