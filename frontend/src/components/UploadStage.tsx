"use client";

import { useRef, useState } from "react";
import type {
  PhysicalSpecsInput,
  SampleCoinSpec,
  SellerListingInput,
} from "@/lib/types";

interface UploadStageProps {
  samples: SampleCoinSpec[];
  loading: boolean;
  physicalSpecs: PhysicalSpecsInput;
  sellerListing: SellerListingInput;
  onChangeSpecs: (specs: PhysicalSpecsInput) => void;
  onChangeListing: (listing: SellerListingInput) => void;
  onUploadFiles: (files: File[]) => void;
  onLoadSample: (sample: SampleCoinSpec) => void;
}

export function UploadStage({
  samples,
  loading,
  physicalSpecs,
  sellerListing,
  onChangeSpecs,
  onChangeListing,
  onUploadFiles,
  onLoadSample,
}: UploadStageProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragging, setDragging] = useState(false);
  const [contextOpen, setContextOpen] = useState(false);

  const handleFiles = (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return;
    const valid = Array.from(fileList).filter((f) => f.type.startsWith("image/"));
    if (valid.length > 0) {
      onUploadFiles(valid);
    }
  };

  const hasOptionalData = Boolean(
    physicalSpecs.weight_g ||
      physicalSpecs.diameter_mm ||
      sellerListing.title ||
      sellerListing.asking_price_usd ||
      sellerListing.stated_ruler
  );

  return (
    <div>
      <div className="hero-header">
        <div className="hero-eyebrow">Byzantine Specialization · Roman &amp; Greek Support</div>
        <h1 className="hero-title">
          Identify ancient coins, verify seller claims, and screen for forgeries.
        </h1>
        <p className="hero-lead">
          Upload any uncontrolled coin photograph—single shots, obverse/reverse collages, or
          multi-coin auction lots. We automatically crop each flan, infer sides, validate Byzantine
          regnal-year math &amp; metrology, and cross-check listings against Sear &amp; Dumbarton Oaks
          references.
        </p>
      </div>

      {/* Main Dropzone */}
      <div
        id="coin-upload-dropzone"
        className={`dropzone ${dragging ? "dragging" : ""}`}
        onClick={() => !loading && inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          if (!loading) handleFiles(e.dataTransfer.files);
        }}
      >
        <input
          id="coin-file-input"
          ref={inputRef}
          type="file"
          accept="image/*"
          multiple
          hidden
          onChange={(e) => {
            handleFiles(e.target.files);
            e.target.value = "";
          }}
        />
        <div className="dropzone-icon" aria-hidden="true">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
            <path d="M12 16V4m0 0-4 4m4-4 4 4" strokeLinecap="round" strokeLinejoin="round" />
            <path d="M4 16.5v1.25A2.25 2.25 0 0 0 6.25 20h11.5A2.25 2.25 0 0 0 20 17.75V16.5" strokeLinecap="round" />
          </svg>
        </div>
        <div className="dropzone-title">
          {loading ? "Detecting & cropping coin regions..." : "Drop coin photographs here, or click to browse"}
        </div>
        <p className="dropzone-sub">
          Upload separate Obverse / Reverse / Edge images, a combined side-by-side eBay photo, or an
          entire lot photo up to 20 files at once.
        </p>
        <div className="dropzone-hints">
          <span>Auto-crops irregular &amp; scyphate flans</span>
          <span>·</span>
          <span>Auto-guesses Obverse / Reverse / Edge</span>
          <span>·</span>
          <span>CLAHE legend enhancement</span>
        </div>
      </div>

      {/* Collapsible Optional Metrology & Seller Listing Context */}
      <div className="context-accordion">
        <button
          id="toggle-listing-context-btn"
          type="button"
          className="context-trigger"
          onClick={() => setContextOpen((v) => !v)}
        >
          <div>
            <div className="context-trigger-title">
              Optional: Physical Measurements &amp; eBay / Seller Claim Audit{" "}
              {hasOptionalData && <span className="badge badge-pass">Added</span>}
            </div>
            <div className="context-trigger-sub">
              Add weight (g), diameter (mm), or paste an eBay title, description, and asking price to
              verify seller accuracy (Phase 2 will auto-fetch via eBay API).
            </div>
          </div>
          <span className="font-mono" style={{ color: "var(--ink-muted)", fontSize: "0.85rem" }}>
            {contextOpen ? "Hide −" : "Add details +"}
          </span>
        </button>

        {contextOpen && (
          <div className="context-body">
            <div className="spec-k" style={{ marginTop: 12 }}>
              Physical Metrology (Dramatically improves counterfeit &amp; denomination accuracy)
            </div>
            <div className="form-grid">
              <div className="field">
                <label htmlFor="spec-weight">Weight (grams)</label>
                <input
                  id="spec-weight"
                  type="number"
                  step="0.01"
                  min="0"
                  placeholder="e.g. 21.80 or 4.46"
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
                <label htmlFor="spec-diameter">Diameter (mm)</label>
                <input
                  id="spec-diameter"
                  type="number"
                  step="0.1"
                  min="0"
                  placeholder="e.g. 40.5 or 20.5"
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
                <label htmlFor="spec-die-axis">Die Axis (clock 1–12h)</label>
                <input
                  id="spec-die-axis"
                  type="number"
                  min="1"
                  max="12"
                  placeholder="e.g. 6"
                  value={physicalSpecs.die_axis_hours ?? ""}
                  onChange={(e) =>
                    onChangeSpecs({
                      ...physicalSpecs,
                      die_axis_hours: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                />
              </div>
            </div>

            <div className="spec-k" style={{ marginTop: 20 }}>
              Seller Listing Claims (eBay / Auction Cross-Check)
            </div>
            <div className="form-grid form-grid-wide">
              <div className="field" style={{ gridColumn: "1 / -1" }}>
                <label htmlFor="listing-title">Listing Title</label>
                <input
                  id="listing-title"
                  type="text"
                  placeholder="Paste eBay listing title, e.g. 'Byzantine Justinian I AE Follis ANNO XII CON SB 163'"
                  value={sellerListing.title ?? ""}
                  onChange={(e) =>
                    onChangeListing({ ...sellerListing, title: e.target.value || null })
                  }
                />
              </div>
              <div className="field">
                <label htmlFor="listing-price">Asking Price (USD)</label>
                <input
                  id="listing-price"
                  type="number"
                  step="1"
                  min="0"
                  placeholder="e.g. 295"
                  value={sellerListing.asking_price_usd ?? ""}
                  onChange={(e) =>
                    onChangeListing({
                      ...sellerListing,
                      asking_price_usd: e.target.value ? Number(e.target.value) : null,
                    })
                  }
                />
              </div>
              <div className="field">
                <label htmlFor="listing-ruler">Stated Ruler</label>
                <input
                  id="listing-ruler"
                  type="text"
                  placeholder="e.g. Justinian I"
                  value={sellerListing.stated_ruler ?? ""}
                  onChange={(e) =>
                    onChangeListing({ ...sellerListing, stated_ruler: e.target.value || null })
                  }
                />
              </div>
              <div className="field">
                <label htmlFor="listing-mint">Stated Mint</label>
                <input
                  id="listing-mint"
                  type="text"
                  placeholder="e.g. Constantinople (CON)"
                  value={sellerListing.stated_mint ?? ""}
                  onChange={(e) =>
                    onChangeListing({ ...sellerListing, stated_mint: e.target.value || null })
                  }
                />
              </div>
              <div className="field">
                <label htmlFor="listing-ref">Stated Sear / DOC Ref</label>
                <input
                  id="listing-ref"
                  type="text"
                  placeholder="e.g. SB 163"
                  value={sellerListing.stated_reference ?? ""}
                  onChange={(e) =>
                    onChangeListing({
                      ...sellerListing,
                      stated_reference: e.target.value || null,
                    })
                  }
                />
              </div>
              <div className="field" style={{ gridColumn: "1 / -1" }}>
                <label htmlFor="listing-desc">Seller Description (optional)</label>
                <textarea
                  id="listing-desc"
                  placeholder="Paste seller notes, stated provenance, or authenticity claims..."
                  value={sellerListing.description ?? ""}
                  onChange={(e) =>
                    onChangeListing({ ...sellerListing, description: e.target.value || null })
                  }
                />
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Curated Byzantine Specimen Gallery */}
      {samples.length > 0 && (
        <section aria-labelledby="specimens-heading">
          <div className="section-heading">
            <h2 id="specimens-heading">Try with Curated Byzantine Specimens</h2>
            <span>Runs the live OpenCV region detector, pairing studio, and full audit</span>
          </div>
          <div className="samples-grid">
            {samples.map((s) => (
              <button
                key={s.id}
                id={`sample-card-${s.id}`}
                type="button"
                className="sample-card"
                disabled={loading}
                onClick={() => onLoadSample(s)}
              >
                <div className="sample-thumb-wrap">
                  <img
                    className="sample-thumb"
                    src={s.image_url}
                    alt={s.title}
                    loading="lazy"
                  />
                </div>
                <div className="sample-body">
                  <span className="sample-tag">{s.scenario_tag}</span>
                  <div className="sample-title">{s.title}</div>
                  <p className="sample-desc">{s.subtitle}</p>
                </div>
              </button>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
