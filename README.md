# Nomisma Byzantium — Byzantine & Ancient Coin Classifier & eBay Auditor

Full-stack web workbench for classifying Byzantine (491–1453 AD) and ancient coins from uncontrolled photographs, screening for modern counterfeits, checking metrology & regnal-year math, and auditing **eBay listings** via the official **eBay Browse API**.

## Architecture

- **Backend (`backend/`, Python FastAPI + OpenCV + eBay Browse API):**
  - `app/cv/detector.py`: Automatic coin region detection & cropping for uncontrolled photos (single coins, side-by-side pairs, multi-coin lots, white auction trays, and irregular cup-shaped *scyphate* flans) plus CLAHE legend enhancement and manual cropping.
  - `app/pipeline/triage.py`: Auto-guesses `obverse`, `reverse`, `edge`, `scale_readout`, and `certificate` roles and groups sides into individual coins.
  - `app/ebay/client.py`: **Phase 2 eBay Browse API integration** — OAuth2 Client Credentials token caching, eBay URL / legacy item ID parser, HTML description & `localizedAspects` numismatic extractor (ruler, denomination, mint, year, Sear/DOC reference, weight, diameter, die axis), SSRF-safe gallery photo downloader, live Byzantine search scanner (`buy/browse/v1/item_summary/search`), plus offline Demo eBay Fixtures (`app/ebay/fixtures.py`).
  - `app/llm/`: Model-agnostic `VisionProvider` adapters for **Google Gemini**, **OpenAI Vision**, **Anthropic Claude**, and **Offline Demo Mode**.
  - `app/numismatics/`: Curated Byzantine knowledge base (emperors, reign boundaries, `ANNO` regnal-year math including Greek stigma `Ϛ`/`Ч`/`G` = 6, imperial mintmarks, officinae, denomination metrology bands, Sear `SB` / `DOC` reference types, and optional Nomisma.org linked-data lookup).
  - `app/pipeline/analyzer.py`: Hybrid attribution + regnal calendar verification + metrology validation + counterfeit risk synthesis + deterministic seller-claim & seller-reputation audit.
- **Frontend (`frontend/`, Next.js App Router + TypeScript + Vanilla CSS):**
  - **Stage 1 (Photo Upload & eBay Offer Auditor / Scanner):** Switch cleanly between uncontrolled photo uploads (plus curated specimens) and the **Phase 2 eBay Auditor** (paste any eBay URL/Item ID or scan Byzantine coin listings with price/category filters and 1-click **Audit Listing →**).
  - **Stage 2 (Crop & Pair Studio):** Bounding-box overlay, manual drag-to-crop, CLAHE legend-enhanced toggle, role reassignment, Obverse/Reverse swap, and Split/Merge lot controls.
  - **Stage 3 (Collector Dossier):** Executive verdict banner, counterfeit risk meter, rarity & value band, seller-claim & reputation verification table, expandable epigraphy/regnal-year math, metrology diagnostics, and Sear/DOC + Dumbarton Oaks/Nomisma links.

## Running Locally

### 1. Backend (FastAPI on port 8000)

```bash
cd backend
cp .env.example .env   # optional: add GEMINI/OPENAI/ANTHROPIC keys and EBAY_CLIENT_ID / EBAY_CLIENT_SECRET
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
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

Vision LLM API keys and eBay Browse API credentials (`EBAY_CLIENT_ID` / `EBAY_CLIENT_SECRET`) can also be supplied per-session directly inside the **Settings** drawer in the UI without editing `.env`.
