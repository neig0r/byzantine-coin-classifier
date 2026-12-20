from __future__ import annotations

import re
from urllib.parse import quote_plus

import httpx

from app.numismatics.knowledge_base import (
    BYZANTINE_EMPERORS,
    BYZANTINE_MINTS,
    CATALOG_TYPES,
    DENOMINATION_METROLOGY,
    OFFICINAE,
)
from app.schemas.coin import CatalogSearchResponse, MetrologyCheck, ReferenceMatch


def parse_byzantine_regnal_numeral(raw: str) -> int | None:
    """Parse Byzantine ANNO regnal numerals, including Greek stigma/digamma (G/Ч/Ϛ = 6) and stacked forms (II/II)."""
    if not raw:
        return None
    cleaned = raw.upper().strip()
    cleaned = re.sub(r"\bANNO\b", "", cleaned).strip()
    cleaned = re.sub(r"[^IVXGЧϚS0-9/+ ]", "", cleaned)
    if not cleaned:
        return None

    # Pure Arabic integer (e.g. user/LLM normalized "12")
    if cleaned.isdigit():
        val = int(cleaned)
        return val if 1 <= val <= 60 else None

    # Replace Byzantine 6-numeral variants (Ϛ, Ч, G, or standalone S) with VI
    normalized = cleaned.replace("/", "").replace("+", "").replace(" ", "")
    normalized = normalized.replace("Ϛ", "VI").replace("Ч", "VI").replace("G", "VI")
    if normalized == "S":
        normalized = "VI"
    # Handle archaic additive IIII / VIIII cleanly
    roman_map = {"I": 1, "V": 5, "X": 10, "L": 50}
    if not all(ch in roman_map for ch in normalized):
        return None

    total = 0
    prev = 0
    for ch in reversed(normalized):
        val = roman_map[ch]
        if val < prev:
            total -= val
        else:
            total += val
            prev = val
    return total if 1 <= total <= 60 else None


def find_emperor(ruler_name: str) -> dict | None:
    if not ruler_name:
        return None
    q = ruler_name.lower().strip()
    # 1. Exact name/alias match first (prevents 'justinian i' matching 'justinian ii')
    for emp in BYZANTINE_EMPERORS:
        candidates = [emp["name"].lower(), *emp.get("aliases", [])]
        if q in candidates:
            return emp

    # 2. Longest word-boundary alias contained within ruler_name
    best: dict | None = None
    best_len = 0
    for emp in BYZANTINE_EMPERORS:
        candidates = [emp["name"].lower(), *emp.get("aliases", [])]
        for alias in candidates:
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", q):
                if len(alias) > best_len:
                    best = emp
                    best_len = len(alias)
    return best


def verify_regnal_year(ruler_name: str, regnal_year_raw: str) -> tuple[bool | None, str, str]:
    """Validate ANNO regnal year against the emperor's historical reign dates."""
    if not regnal_year_raw or regnal_year_raw.lower() in {"none", "n/a", "undated", "unknown"}:
        return None, "", "No ANNO regnal year present on this issue."

    emp = find_emperor(ruler_name)
    regnal_num = parse_byzantine_regnal_numeral(regnal_year_raw)
    if regnal_num is None:
        return None, "", f"Could not parse regnal numeral '{regnal_year_raw}' into an integer."
    if emp is None:
        return None, "", f"Parsed regnal year {regnal_num}, but emperor '{ruler_name}' is outside the local Byzantine calendar table."

    start = int(emp["start"])
    end = int(emp["end"])
    max_years = end - start + 1
    cal_start = start + regnal_num - 1
    cal_end = cal_start + 1

    if regnal_num <= max_years:
        return (
            True,
            f"{cal_start}/{str(cal_end)[-2:]} AD",
            f"Verified: {emp['name']} acceded in {start} AD → Regnal Year {regnal_num} ({regnal_year_raw}) corresponds to {cal_start}/{str(cal_end)[-2:]} AD (within reign {start}–{end} AD).",
        )

    return (
        False,
        f"{cal_start}/{str(cal_end)[-2:]} AD (impossible)",
        f"Calendar mismatch: {emp['name']} reigned {start}–{end} AD ({max_years} regnal years max), so Regnal Year {regnal_num} ({regnal_year_raw}) exceeds the reign — check for misread numerals, co-emperor dating, or forgery.",
    )


def _metrology_key(denomination: str, ruler: str, metal: str) -> str | None:
    d = (denomination or "").lower()
    r = (ruler or "").lower()
    m = (metal or "").lower()

    if "solidus" in d or "nomisma" in d:
        if "histamenon" in d:
            return "histamenon"
        return "solidus"
    if "histamenon" in d:
        return "histamenon"
    if "hyperpyron" in d:
        return "hyperpyron"
    if "semissis" in d:
        return "semissis"
    if "tremissis" in d:
        return "tremissis"
    if "hexagram" in d:
        return "hexagram"
    if "miliaresion" in d:
        return "miliaresion"
    if "trachy" in d or "scyphate" in d:
        return "trachy"
    if "tetarteron" in d:
        return "tetarteron"
    if "dodecanummium" in d or "12 nummi" in d:
        return "dodecanummium"
    if "half follis" in d or "half-follis" in d or "20 nummi" in d:
        return "half follis"
    if "decanummium" in d or "10 nummi" in d:
        return "decanummium"
    if "pentanummium" in d or "5 nummi" in d:
        return "pentanummium"
    if "anonymous" in d or "anonymous" in r:
        return "anonymous_follis"
    if "follis" in d or "40 nummi" in d:
        if "justinian" in r and ("heavy" in d or "reform" in d or "xii" in d):
            return "follis_justinian_heavy"
        if any(x in r for x in ("anastasius", "justin", "maurice", "tiberius", "phocas")):
            return "follis_early"
        return "follis_mid"
    if "denarius" in d:
        return "denarius"
    if "antoninianus" in d:
        return "antoninianus"
    if "tetradrachm" in d:
        return "tetradrachm"
    if "gold" in m or "av" in m:
        return "solidus"
    return None


def evaluate_metrology(
    *,
    denomination: str,
    ruler: str,
    metal: str,
    observed_weight_g: float | None,
    observed_diameter_mm: float | None,
) -> MetrologyCheck:
    key = _metrology_key(denomination, ruler, metal)
    spec = DENOMINATION_METROLOGY.get(key) if key else None

    if not spec:
        return MetrologyCheck(
            expected_weight_g="Reference range varies",
            expected_diameter_mm="Reference range varies",
            observed_weight_g=observed_weight_g,
            observed_diameter_mm=observed_diameter_mm,
            status="not_provided" if (observed_weight_g is None and observed_diameter_mm is None) else "consistent",
            summary="No strict metrology table matched this exact denomination; verify against Dumbarton Oaks or Sear reference weights.",
        )

    exp_w = f"{spec['weight_min']:.1f}–{spec['weight_max']:.1f} g"
    exp_d = f"{spec['diam_min']:.1f}–{spec['diam_max']:.1f} mm"

    if observed_weight_g is None and observed_diameter_mm is None:
        return MetrologyCheck(
            expected_weight_g=exp_w,
            expected_diameter_mm=exp_d,
            observed_weight_g=None,
            observed_diameter_mm=None,
            status="not_provided",
            summary=f"No weight/diameter supplied. Expected for this type: {exp_w}, {exp_d}. {spec['note']}",
        )

    issues: list[str] = []
    severity = "consistent"
    is_gold = "gold" in spec["metal"].lower() or "av" in spec["metal"].lower()
    low_tol = 0.93 if is_gold else 0.85
    high_tol = 1.05 if is_gold else 1.12

    if observed_weight_g is not None:
        w_min, w_max = spec["weight_min"], spec["weight_max"]
        if w_min <= observed_weight_g <= w_max:
            issues.append(f"Weight ({observed_weight_g:.2f} g) falls squarely within expected {exp_w}.")
        elif (w_min * low_tol) <= observed_weight_g <= (w_max * high_tol):
            severity = "borderline"
            issues.append(f"Weight ({observed_weight_g:.2f} g) is slightly outside typical {exp_w} — possible clipping, wear, or flan variance.")
        else:
            severity = "discrepant"
            issues.append(f"Weight ({observed_weight_g:.2f} g) deviates sharply from expected {exp_w} — strong counterfeit or misattribution warning!")

    if observed_diameter_mm is not None:
        d_min, d_max = spec["diam_min"], spec["diam_max"]
        if d_min <= observed_diameter_mm <= d_max:
            issues.append(f"Diameter ({observed_diameter_mm:.1f} mm) matches expected {exp_d}.")
        elif (d_min - 3.0) <= observed_diameter_mm <= (d_max + 3.0):
            if severity == "consistent":
                severity = "borderline"
            issues.append(f"Diameter ({observed_diameter_mm:.1f} mm) is slightly outside typical {exp_d}.")
        else:
            severity = "discrepant"
            issues.append(f"Diameter ({observed_diameter_mm:.1f} mm) is far outside expected {exp_d}.")

    return MetrologyCheck(
        expected_weight_g=exp_w,
        expected_diameter_mm=exp_d,
        observed_weight_g=observed_weight_g,
        observed_diameter_mm=observed_diameter_mm,
        status=severity,
        summary=" ".join(issues) + f" ({spec['note']})",
    )


def match_reference_types(
    *,
    ruler: str,
    denomination: str,
    mint: str,
    metal: str,
    sb_hint: str = "",
    limit: int = 3,
) -> list[ReferenceMatch]:
    """Score and rank local Sear/DOC catalog entries against the attributed coin."""
    r_q = (ruler or "").lower()
    d_q = (denomination or "").lower()
    m_q = (mint or "").lower()
    met_q = (metal or "").lower()
    sb_q = (sb_hint or "").lower()

    scored: list[tuple[int, dict]] = []
    for entry in CATALOG_TYPES:
        score = 0
        if sb_q and entry["sb"].lower() in sb_q:
            score += 50
        if r_q and (entry["ruler"].lower() in r_q or r_q in entry["ruler"].lower()):
            score += 38
        elif r_q:
            # Token overlap
            r_tokens = {t for t in re.split(r"\W+", r_q) if len(t) > 2}
            e_tokens = {t for t in re.split(r"\W+", entry["ruler"].lower()) if len(t) > 2}
            if r_tokens & e_tokens:
                score += 24

        for kw in ("solidus", "follis", "half follis", "trachy", "hyperpyron", "denarius", "tetradrachm", "anonymous"):
            if kw in d_q and kw in entry["denomination"].lower():
                score += 26
                break

        if m_q and (entry["mint"].lower() in m_q or entry["mintmark"].lower() in m_q):
            score += 14
        if met_q and any(tok in entry["metal"].lower() for tok in ("gold", "av", "silver", "ar", "bronze", "copper", "billon") if tok in met_q):
            score += 10

        if score >= 25:
            scored.append((min(99, score), entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    results: list[ReferenceMatch] = []
    for score, entry in scored[:limit]:
        results.append(
            ReferenceMatch(
                catalog_id=f"{entry['sb']} / {entry['doc']}",
                title=f"{entry['ruler']} — {entry['denomination']}",
                ruler=entry["ruler"],
                denomination=entry["denomination"],
                mint=f"{entry['mint']} ({entry['mintmark']})" if entry["mintmark"] != "None" else entry["mint"],
                date_range=entry["date_range"],
                expected_weight_g=entry["expected_weight_g"],
                expected_diameter_mm=entry["expected_diameter_mm"],
                rarity=entry["rarity"],
                match_score=score,
                source="Curated Sear / DOC Reference Index",
                external_url=entry.get("do_url"),
            )
        )
    return results


async def fetch_nomisma_links(
    *,
    ruler: str,
    mint: str,
    denomination: str,
    enabled: bool = True,
) -> list[dict[str, str]]:
    """Build curated external reference links plus optional live Nomisma.org linked-open-data resolution."""
    links: list[dict[str, str]] = []

    # Always include deterministic mint URI from our local Nomisma mapping
    m_low = (mint or "").lower()
    for m_info in BYZANTINE_MINTS:
        if m_info["name"].lower() in m_low or m_info["code"].lower() == m_low:
            links.append(
                {
                    "label": f"Nomisma Mint: {m_info['name']} ({m_info['code']})",
                    "url": m_info["nomisma_uri"],
                    "source": "Nomisma.org",
                }
            )
            break

    # Dumbarton Oaks Online Byzantine Catalogue search link
    q_text = f"{ruler} {denomination}".strip()
    if q_text:
        links.append(
            {
                "label": f"Dumbarton Oaks Catalogue Search: {q_text}",
                "url": f"https://www.doaks.org/resources/coins/catalogue#q={quote_plus(q_text)}",
                "source": "Dumbarton Oaks",
            }
        )

    if not enabled or not ruler:
        return links

    # Optional non-blocking live Nomisma.org API lookup (strict short timeout, safe offline fallback)
    try:
        async with httpx.AsyncClient(timeout=2.2) as client:
            resp = await client.get(
                "https://nomisma.org/apis/getRdf",
                params={"identifiers": ruler.lower().replace(" ", "_")},
                headers={"Accept": "application/json"},
            )
            if resp.status_code == 200:
                links.append(
                    {
                        "label": f"Nomisma Linked Data Entity: {ruler}",
                        "url": f"https://nomisma.org/id/{quote_plus(ruler.lower().replace(' ', '_'))}",
                        "source": "Nomisma.org Live",
                    }
                )
    except Exception:
        # Silently fall back to offline deterministic links
        pass

    return links


def search_catalog(query: str, regnal_year: str | None = None, ruler_for_regnal: str | None = None) -> CatalogSearchResponse:
    """Interactive Byzantine Reference Lookup for the frontend Reference Drawer."""
    q = (query or "").strip().lower()

    if not q:
        matched_types = CATALOG_TYPES[:12]
        matched_mints = BYZANTINE_MINTS[:10]
        matched_emperors = BYZANTINE_EMPERORS[:12]
    else:
        matched_types = [
            t
            for t in CATALOG_TYPES
            if q in t["sb"].lower()
            or q in t["doc"].lower()
            or q in t["ruler"].lower()
            or q in t["denomination"].lower()
            or q in t["mint"].lower()
            or q in t["mintmark"].lower()
            or q in t["obverse"].lower()
            or q in t["reverse"].lower()
        ]
        matched_mints = [
            m
            for m in BYZANTINE_MINTS
            if q in m["code"].lower()
            or q in m["name"].lower()
            or q in m["modern_location"].lower()
            or any(q in v.lower() for v in m["variants"])
        ]
        matched_emperors = [
            e
            for e in BYZANTINE_EMPERORS
            if q in e["name"].lower()
            or q in e["dynasty"].lower()
            or any(q in a for a in e.get("aliases", []))
            or q in str(e["start"])
            or q in str(e["end"])
        ]

    regnal_conv = None
    if regnal_year and ruler_for_regnal:
        verified, year_range, note = verify_regnal_year(ruler_for_regnal, regnal_year)
        regnal_conv = {
            "ruler": ruler_for_regnal,
            "regnal_year_raw": regnal_year,
            "parsed_number": parse_byzantine_regnal_numeral(regnal_year),
            "verified": verified,
            "calendar_year": year_range,
            "note": note,
            "officinae_reference": OFFICINAE,
        }

    return CatalogSearchResponse(
        query=query,
        byzantine_types=matched_types,
        mints=matched_mints,
        emperors=matched_emperors,
        regnal_conversion=regnal_conv,
    )
