# Nomisma Byzantium — Byzantine & Ancient Coin Classifier

Phase 1 web workbench for classifying Byzantine (491–1453 AD) and ancient coins from uncontrolled photographs, screening for modern counterfeits, checking metrology & regnal-year math, and auditing seller/eBay listing claims.

## Architecture

- **Backend (`backend/`, Python FastAPI + OpenCV):**
  - `app/cv/detector.py`: Automatic coin region detection & cropping for uncontrolled photos (single coins, side-by-side pairs, multi-coin lots, dark velvet, light linen, white auction trays, and irregular cup-shaped *scyphate* flans) plus CLAHE legend enhancement and manual cropping.
  - `app/pipeline/triage.py`: Auto-guesses `obverse`, `reverse`, `edge`, `scale_readout`, and `certificate` roles and groups sides into individual coins.
  - `app/llm/`: Model-agnostic `VisionProvider` adapters for **Google Gemini**, **OpenAI Vision**, **Anthropic Claude**, and an **Offline Demo Mode**.
  - `app/numismatics/`: Curated Byzantine knowledge base (emperors, reign boundaries, `ANNO` regnal-year math including Greek stigma `Ϛ`/`Ч`/`G` = 6, imperial mintmarks, officinae, denomination metrology bands, Sear `SB` / `DOC` reference types, and optional Nomisma.org linked-data lookup).
  - `app/pipeline/analyzer.py`: Hybrid attribution + regnal calendar verification + metrology validation + counterfeit risk synthesis + deterministic seller-claim verification (ready for Phase 2 eBay Browse API ingestion).
- **Frontend (`frontend/`, Next.js App Router + TypeScript + Vanilla CSS):**
  - **Stage 1 (Upload):** Drag-and-drop 1–20 uncontrolled photos, curated Byzantine specimens, and optional metrology / seller-listing audit panel.
  - **Stage 2 (Crop & Pair Studio):** Bounding-box overlay, manual drag-to-crop, CLAHE legend-enhanced toggle, role reassignment, Obverse/Reverse swap, and Split/Merge lot controls.
  - **Stage 3 (Collector Dossier):** Executive verdict banner, counterfeit risk meter, rarity & value band, seller-claim verification table, expandable epigraphy/regnal-year math, metrology diagnostics, and Sear/DOC + Dumbarton Oaks/Nomisma links.

## Running Locally

### 1. Backend (FastAPI on port 8000)

```bash
cd backend
cp .env.example .env   # optional: add GEMINI_API_KEY, OPENAI_API_KEY, or ANTHROPIC_API_KEY
.venv/bin/uvicorn app.main:app --reload --port 8000
```

Run tests:
```bash
cd backend
.venv/bin/pytest -v
```

### 2. Frontend (Next.js on port 3000)

```bash
cd frontend
npm install
npm run dev
```

API keys can also be supplied per-session directly inside the **Provider Settings** drawer in the UI without editing `.env`.

## Phase 2 Roadmap (eBay Browse API Integration)

The `SellerListingInput` schema and `_verify_seller_listing` engine in `backend/app/pipeline/analyzer.py` already share the exact field contract needed for eBay's `buy/browse/v1/item/{item_id}` and `item_summary/search` endpoints—Phase 2 will add an eBay OAuth fetcher to populate photos, title, price, item specifics, and seller metrics automatically from an eBay URL or saved search query.
