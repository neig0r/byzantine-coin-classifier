from __future__ import annotations

import re

from app.cv.detector import detect_coin_regions
from app.schemas.coin import (
    CoinGroupSuggestion,
    DetectedRegion,
    DetectResponse,
    ImageRole,
    SourceImageInfo,
)


def _role_from_filename(filename: str) -> tuple[ImageRole, float, str] | None:
    low = filename.lower()
    if re.search(r"(^|[\W_])(obv|obverse|front|heads)([\W_]|$)", low):
        return ("obverse", 0.92, "Filename explicitly indicates obverse side.")
    if re.search(r"(^|[\W_])(rev|reverse|back|tails)([\W_]|$)", low):
        return ("reverse", 0.92, "Filename explicitly indicates reverse side.")
    if re.search(r"(^|[\W_])(edge|rim|side)([\W_]|$)", low):
        return ("edge", 0.90, "Filename indicates coin edge view.")
    if re.search(r"(^|[\W_])(scale|weight|gram|balance)([\W_]|$)", low):
        return ("scale_readout", 0.88, "Filename indicates scale/weight photo.")
    if re.search(r"(^|[\W_])(cert|slab|ngc|tag|ticket|provenance)([\W_]|$)", low):
        return ("certificate", 0.85, "Filename indicates slab/certificate/collector tag.")
    return None


def triage_uploaded_images(files: list[tuple[str, bytes]]) -> DetectResponse:
    """Detect coins across 1..N uncontrolled photos, auto-guess obverse/reverse/edge roles,
    and group regions into individual coins ready for user confirmation or direct analysis.
    """
    sources: list[SourceImageInfo] = []
    all_regions: list[DetectedRegion] = []
    notes: list[str] = []

    raw_per_image: list[tuple[SourceImageInfo, list[DetectedRegion]]] = []
    for filename, raw_bytes in files:
        src, regs = detect_coin_regions(raw_bytes, filename)
        sources.append(src)
        raw_per_image.append((src, regs))

    group_counter = 0
    group_map: dict[str, list[DetectedRegion]] = {}
    group_reasons: dict[str, str] = {}

    # Special case: user uploaded 2 or 3 separate single-coin photos (typical Obv + Rev [+ Edge] upload)
    all_single = len(raw_per_image) in (2, 3) and all(len(regs) == 1 for _, regs in raw_per_image)

    if all_single:
        group_counter += 1
        gid = f"coin-{group_counter}"
        group_map[gid] = []
        group_reasons[gid] = (
            f"Paired {len(raw_per_image)} separate single-coin photographs into one coin specimen "
            "(reassign groups below if these are different coins)."
        )
        fallback_roles: list[tuple[ImageRole, float, str]] = [
            ("obverse", 0.72, "First uploaded single-coin image guessed as obverse."),
            ("reverse", 0.72, "Second uploaded single-coin image guessed as reverse."),
            ("edge", 0.68, "Third uploaded image guessed as edge/supplementary view."),
        ]
        for idx, (_, regs) in enumerate(raw_per_image):
            reg = regs[0]
            fn_guess = _role_from_filename(reg.source_filename)
            role, conf, reason = fn_guess if fn_guess else fallback_roles[idx]
            reg.guessed_role = role
            reg.role_confidence = conf
            reg.role_reason = reason
            reg.coin_group_id = gid
            group_map[gid].append(reg)
            all_regions.append(reg)
    else:
        for src, regs in raw_per_image:
            if src.detected_layout == "obverse_reverse_pair" and len(regs) == 2:
                group_counter += 1
                gid = f"coin-{group_counter}"
                group_map[gid] = []
                group_reasons[gid] = (
                    f"Auto-split side-by-side pair from '{src.filename}' into Obverse (left) + Reverse (right)."
                )
                regs[0].guessed_role = "obverse"
                regs[0].role_confidence = 0.80
                regs[0].role_reason = "Left half of matched side-by-side coin pair (standard numismatic obverse placement)."
                regs[0].coin_group_id = gid

                regs[1].guessed_role = "reverse"
                regs[1].role_confidence = 0.80
                regs[1].role_reason = "Right half of matched side-by-side coin pair (standard numismatic reverse placement)."
                regs[1].coin_group_id = gid

                group_map[gid].extend(regs)
                all_regions.extend(regs)
                notes.append(
                    f"Split '{src.filename}' into 2 matched sides (Obverse + Reverse). Swap roles if reversed."
                )

            elif src.detected_layout == "multi_coin_lot" and len(regs) >= 2:
                notes.append(
                    f"Detected {len(regs)} distinct coin regions in '{src.filename}' — separated into individual coins for batch analysis."
                )
                for idx, reg in enumerate(regs, start=1):
                    group_counter += 1
                    gid = f"coin-{group_counter}"
                    reg.guessed_role = "obverse"
                    reg.role_confidence = 0.56
                    reg.role_reason = (
                        f"Extracted coin #{idx} from multi-coin lot image; verify whether this face is obverse or reverse."
                    )
                    reg.coin_group_id = gid
                    group_map[gid] = [reg]
                    group_reasons[gid] = f"Separated from multi-coin lot '{src.filename}' (Region #{idx})."
                    all_regions.append(reg)
            else:
                for reg in regs:
                    group_counter += 1
                    gid = f"coin-{group_counter}"
                    fn_guess = _role_from_filename(reg.source_filename)
                    if fn_guess:
                        reg.guessed_role, reg.role_confidence, reg.role_reason = fn_guess
                    else:
                        reg.guessed_role = "obverse"
                        reg.role_confidence = 0.58
                        reg.role_reason = "Single-coin image detected; adjust role to Reverse or Edge if needed."
                    reg.coin_group_id = gid
                    group_map[gid] = [reg]
                    group_reasons[gid] = f"Single coin detected in '{src.filename}'."
                    all_regions.append(reg)

    suggested_groups = [
        CoinGroupSuggestion(
            group_id=gid,
            label=f"Coin {idx}",
            region_ids=[r.region_id for r in regs],
            pairing_reason=group_reasons.get(gid, "Detected coin group"),
        )
        for idx, (gid, regs) in enumerate(group_map.items(), start=1)
    ]

    return DetectResponse(
        sources=sources,
        regions=all_regions,
        suggested_groups=suggested_groups,
        notes=notes,
    )
