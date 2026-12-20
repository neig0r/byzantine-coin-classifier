from __future__ import annotations

import base64
import io
import math
import uuid
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image, ImageOps

from app.schemas.coin import (
    BoundingBox,
    DetectedRegion,
    LayoutType,
    ShapeProfile,
    SourceImageInfo,
)


@dataclass
class _CandidateBox:
    x: int
    y: int
    w: int
    h: int
    area: float
    solidity: float
    circularity: float
    score: float
    method: str


def decode_image_bytes(data: bytes) -> tuple[Image.Image, np.ndarray]:
    """Decode raw image bytes with EXIF orientation applied and return (PIL RGB, OpenCV BGR)."""
    pil_img = Image.open(io.BytesIO(data))
    pil_img = ImageOps.exif_transpose(pil_img).convert("RGB")
    rgb = np.array(pil_img)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    return pil_img, bgr


def encode_image_to_data_url(
    pil_img: Image.Image,
    *,
    max_side: int = 720,
    quality: int = 88,
) -> str:
    img = pil_img.copy()
    if max(img.size) > max_side:
        img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def decode_data_url(data_url: str) -> tuple[str, bytes]:
    """Parse a data URL ('data:image/jpeg;base64,...') into (mime_type, raw_bytes)."""
    if "," not in data_url:
        raise ValueError("Invalid data URL format")
    header, b64_payload = data_url.split(",", 1)
    mime = "image/jpeg"
    if header.startswith("data:") and ";" in header:
        mime = header[5 : header.index(";")]
    return mime, base64.b64decode(b64_payload)


def _enhance_coin_crop(crop_rgb: np.ndarray) -> Image.Image:
    """Apply gentle LAB CLAHE + unsharp mask to improve readability of worn legends."""
    lab = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.2, tileGridSize=(6, 6))
    l_enh = clahe.apply(l_chan)
    merged = cv2.merge((l_enh, a_chan, b_chan))
    rgb_enh = cv2.cvtColor(merged, cv2.COLOR_LAB2RGB)
    blurred = cv2.GaussianBlur(rgb_enh, (0, 0), 1.2)
    sharpened = cv2.addWeighted(rgb_enh, 1.35, blurred, -0.35, 0)
    return Image.fromarray(sharpened)


def _estimate_metal_hint(crop_rgb: np.ndarray) -> str:
    """Estimate dominant metal appearance from the inner 60% ellipse of the coin crop."""
    h, w = crop_rgb.shape[:2]
    if h < 16 or w < 16:
        return "unknown"
    mask = np.zeros((h, w), dtype=np.uint8)
    cv2.ellipse(mask, (w // 2, h // 2), (int(w * 0.32), int(h * 0.32)), 0, 0, 360, 255, -1)
    hsv = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2HSV)
    pixels = hsv[mask == 255]
    if pixels.size == 0:
        return "unknown"

    med_h = float(np.median(pixels[:, 0]))
    med_s = float(np.median(pixels[:, 1]))
    med_v = float(np.median(pixels[:, 2]))
    p75_v = float(np.percentile(pixels[:, 2], 75))

    # OpenCV Hue is [0..179]. Gold/brass sits roughly around 16..34 with high saturation & brightness.
    if 15.0 <= med_h <= 34.0 and med_s >= 72.0 and p75_v >= 135.0:
        return "gold (AV)"
    if med_s < 34.0 and med_v >= 120.0:
        return "silver / billon (AR/BI)"
    if med_v < 85.0 and med_s < 55.0:
        return "dark patinated bronze / billon (AE/BI)"
    if 5.0 <= med_h <= 28.0:
        return "bronze / copper (AE)"
    if 28.0 < med_h <= 55.0 and med_s >= 40.0:
        return "olive-patinated bronze / billon (AE/BI)"
    return "bronze / ancient alloy"


def _compute_sharpness_score(crop_rgb: np.ndarray) -> float:
    gray = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2GRAY)
    if gray.shape[0] > 320 or gray.shape[1] > 320:
        scale = 320.0 / max(gray.shape[:2])
        gray = cv2.resize(gray, (max(16, int(gray.shape[1] * scale)), max(16, int(gray.shape[0] * scale))))
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    # Map roughly [0..1200+] to [0..100] smoothly
    score = 100.0 * (1.0 - math.exp(-lap_var / 280.0))
    return round(min(100.0, max(0.0, score)), 1)


def _classify_shape(solidity: float, circularity: float, w: int, h: int) -> ShapeProfile:
    aspect = w / max(1, h)
    if circularity >= 0.78 and 0.85 <= aspect <= 1.18:
        return "circular"
    if solidity >= 0.86 and circularity >= 0.64:
        return "oval"
    return "irregular_scyphate"


def _box_iou(a: _CandidateBox, b: _CandidateBox) -> float:
    x1 = max(a.x, b.x)
    y1 = max(a.y, b.y)
    x2 = min(a.x + a.w, b.x + b.w)
    y2 = min(a.y + a.h, b.y + b.h)
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    if inter <= 0:
        return 0.0
    union = a.w * a.h + b.w * b.h - inter
    return inter / max(1, union)


def _is_contained(inner: _CandidateBox, outer: _CandidateBox) -> bool:
    margin_x = int(outer.w * 0.08)
    margin_y = int(outer.h * 0.08)
    return (
        inner.x >= outer.x - margin_x
        and inner.y >= outer.y - margin_y
        and inner.x + inner.w <= outer.x + outer.w + margin_x
        and inner.y + inner.h <= outer.y + outer.h + margin_y
    )


def _extract_candidates_from_mask(
    mask: np.ndarray,
    img_w: int,
    img_h: int,
    method: str,
) -> list[_CandidateBox]:
    img_area = float(img_w * img_h)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates: list[_CandidateBox] = []

    for cnt in contours:
        area = float(cv2.contourArea(cnt))
        area_ratio = area / img_area
        if area_ratio < 0.015 or area_ratio > 0.86:
            continue

        x, y, w, h = cv2.boundingRect(cnt)
        # Skip boxes that hug almost the entire image
        if w / img_w > 0.94 and h / img_h > 0.94:
            continue

        aspect = w / max(1, h)
        # Check for two touching coins merged horizontally
        if 1.75 <= aspect <= 2.65 and area_ratio >= 0.14:
            sub_mask = mask[y : y + h, x : x + w]
            col_sums = sub_mask.sum(axis=0)
            mid_start = int(w * 0.35)
            mid_end = int(w * 0.65)
            if mid_end > mid_start:
                split_rel = mid_start + int(np.argmin(col_sums[mid_start:mid_end]))
                peak = float(np.max(col_sums)) if col_sums.size else 1.0
                if peak > 0 and col_sums[split_rel] < peak * 0.45:
                    # Split cleanly into left & right sub-regions
                    left_box = _CandidateBox(
                        x=x,
                        y=y,
                        w=split_rel,
                        h=h,
                        area=area * 0.5,
                        solidity=0.82,
                        circularity=0.72,
                        score=0.78,
                        method=f"{method}_split",
                    )
                    right_box = _CandidateBox(
                        x=x + split_rel,
                        y=y,
                        w=w - split_rel,
                        h=h,
                        area=area * 0.5,
                        solidity=0.82,
                        circularity=0.72,
                        score=0.78,
                        method=f"{method}_split",
                    )
                    candidates.extend([left_box, right_box])
                    continue

        if not (0.55 <= aspect <= 1.80):
            continue

        hull = cv2.convexHull(cnt)
        hull_area = float(cv2.contourArea(hull))
        if hull_area <= 0:
            continue
        solidity = area / hull_area
        if solidity < 0.62:
            continue

        extent = area / max(1.0, float(w * h))
        if extent < 0.42:
            continue

        perim = float(cv2.arcLength(cnt, True))
        circularity = (4.0 * math.pi * area) / max(1.0, perim * perim)
        if circularity < 0.34:
            continue

        aspect_penalty = abs(1.0 - min(aspect, 1.0 / aspect))
        score = (
            0.40 * solidity
            + 0.35 * min(1.0, circularity / 0.85)
            + 0.25 * max(0.0, 1.0 - aspect_penalty)
        )
        candidates.append(
            _CandidateBox(
                x=x,
                y=y,
                w=w,
                h=h,
                area=area,
                solidity=solidity,
                circularity=circularity,
                score=score,
                method=method,
            )
        )
    return candidates


def _build_masks(bgr: np.ndarray) -> list[tuple[str, np.ndarray]]:
    h, w = bgr.shape[:2]
    blurred = cv2.bilateralFilter(bgr, d=7, sigmaColor=35, sigmaSpace=35)
    lab = cv2.cvtColor(blurred, cv2.COLOR_BGR2LAB).astype(np.float32)
    hsv = cv2.cvtColor(blurred, cv2.COLOR_BGR2HSV)

    # Estimate border background LAB color
    m = max(6, int(min(h, w) * 0.045))
    border_pixels = np.concatenate(
        [
            lab[:m, :, :].reshape(-1, 3),
            lab[-m:, :, :].reshape(-1, 3),
            lab[:, :m, :].reshape(-1, 3),
            lab[:, -m:, :].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_lab = np.median(border_pixels, axis=0)
    bg_sat_med = float(
        np.median(
            np.concatenate(
                [
                    hsv[:m, :, 1].ravel(),
                    hsv[-m:, :, 1].ravel(),
                    hsv[:, :m, 1].ravel(),
                    hsv[:, -m:, 1].ravel(),
                ]
            )
        )
    )

    # Distance in LAB space (weight a/b chroma slightly higher so coins pop off neutral white/gray trays)
    diff = lab - bg_lab
    delta = np.sqrt(
        (diff[:, :, 0] * 0.9) ** 2
        + (diff[:, :, 1] * 1.45) ** 2
        + (diff[:, :, 2] * 1.45) ** 2
    )
    delta_norm = np.clip((delta / max(1.0, float(np.percentile(delta, 99.5)))) * 255.0, 0, 255).astype(np.uint8)

    k_small = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    k_med = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))

    # Mask 1: Otsu on LAB background distance
    otsu_val, mask_lab = cv2.threshold(delta_norm, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # Guard against near-uniform images
    if otsu_val < 18:
        _, mask_lab = cv2.threshold(delta_norm, 28, 255, cv2.THRESH_BINARY)
    mask_lab = cv2.morphologyEx(mask_lab, cv2.MORPH_CLOSE, k_med)
    mask_lab = cv2.morphologyEx(mask_lab, cv2.MORPH_OPEN, k_small)

    # Mask 2: Chroma + Darkness contrast (specifically excels on metallic coins resting on white/light trays with shadows)
    sat = hsv[:, :, 1].astype(np.float32)
    sat_diff = np.clip(sat - bg_sat_med, 0, 255)
    # Combine chroma boost and lightness contrast
    chroma_map = np.clip(sat_diff * 1.5 + np.abs(diff[:, :, 0]) * 0.7, 0, 255).astype(np.uint8)
    _, mask_chroma = cv2.threshold(chroma_map, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    mask_chroma = cv2.morphologyEx(mask_chroma, cv2.MORPH_CLOSE, k_med)
    mask_chroma = cv2.morphologyEx(mask_chroma, cv2.MORPH_OPEN, k_small)

    # Mask 3: Canny edges closed into solid discs (works even if metal color matches background!)
    gray = cv2.cvtColor(blurred, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 45, 130)
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
    mask_edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, k_close)
    # Fill interior of closed contours
    edge_contours, _ = cv2.findContours(mask_edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mask_edges_filled = np.zeros_like(mask_edges)
    cv2.drawContours(mask_edges_filled, edge_contours, -1, 255, thickness=cv2.FILLED)
    mask_edges_filled = cv2.morphologyEx(mask_edges_filled, cv2.MORPH_OPEN, k_small)

    return [
        ("lab_segmentation", mask_lab),
        ("chroma_segmentation", mask_chroma),
        ("edge_contour_segmentation", mask_edges_filled),
    ]


def _select_best_candidates(
    mask_results: list[tuple[str, list[_CandidateBox]]],
) -> list[_CandidateBox]:
    """Choose the cleanest segmentation pass and apply NMS / nested-ring cleanup."""
    # Prefer lab_segmentation or chroma_segmentation if they yield crisp, high-scoring coins.
    all_candidates: list[_CandidateBox] = []
    # Give lab_segmentation & chroma_segmentation a slight priority over edge_contour_segmentation
    method_bonus = {
        "lab_segmentation": 0.08,
        "lab_segmentation_split": 0.06,
        "chroma_segmentation": 0.06,
        "chroma_segmentation_split": 0.05,
        "edge_contour_segmentation": 0.0,
        "edge_contour_segmentation_split": 0.0,
    }

    for _, cands in mask_results:
        for c in cands:
            c.score += method_bonus.get(c.method, 0.0)
            all_candidates.append(c)

    if not all_candidates:
        return []

    # Sort highest score first
    all_candidates.sort(key=lambda c: c.score, reverse=True)
    kept: list[_CandidateBox] = []

    for cand in all_candidates:
        duplicate = False
        for idx, existing in enumerate(kept):
            iou = _box_iou(cand, existing)
            if iou > 0.42:
                duplicate = True
                break
            # If one box is tightly enclosed inside another (e.g., coin inside a white tray recess),
            # prefer the tighter inner coin when it is at least 35% of the outer area.
            if _is_contained(cand, existing) and (cand.w * cand.h) >= 0.35 * (existing.w * existing.h):
                if cand.score >= existing.score - 0.10:
                    kept[idx] = cand
                duplicate = True
                break
            if _is_contained(existing, cand) and (existing.w * existing.h) >= 0.35 * (cand.w * cand.h):
                duplicate = True
                break
        if not duplicate:
            kept.append(cand)

    # Cap to reasonable maximum per single image (e.g., 24 coins in a lot)
    kept = kept[:24]

    # Sort top-to-bottom in rows, then left-to-right
    if kept:
        avg_h = sum(c.h for c in kept) / len(kept)
        row_tol = max(20.0, avg_h * 0.45)
        kept.sort(key=lambda c: (int((c.y + c.h / 2) / row_tol), c.x))

    return kept


def _hough_fallback(bgr: np.ndarray) -> list[_CandidateBox]:
    h, w = bgr.shape[:2]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    gray = cv2.medianBlur(gray, 5)
    min_r = max(24, int(min(h, w) * 0.09))
    max_r = int(min(h, w) * 0.47)
    circles = cv2.HoughCircles(
        gray,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=max(32, int(min(h, w) * 0.25)),
        param1=90,
        param2=42,
        minRadius=min_r,
        maxRadius=max_r,
    )
    if circles is None:
        return []
    out: list[_CandidateBox] = []
    for cx, cy, r in np.round(circles[0, :6]).astype(int):
        x1 = max(0, cx - r)
        y1 = max(0, cy - r)
        x2 = min(w, cx + r)
        y2 = min(h, cy + r)
        bw, bh = x2 - x1, y2 - y1
        if bw > 20 and bh > 20:
            out.append(
                _CandidateBox(
                    x=x1,
                    y=y1,
                    w=bw,
                    h=bh,
                    area=float(math.pi * r * r),
                    solidity=0.95,
                    circularity=0.95,
                    score=0.65,
                    method="hough_circle_fallback",
                )
            )
    out.sort(key=lambda c: c.x)
    return out


def detect_coin_regions(
    image_bytes: bytes,
    filename: str,
    image_id: str | None = None,
) -> tuple[SourceImageInfo, list[DetectedRegion]]:
    """Detect and crop individual coin regions from an uncontrolled photograph."""
    img_id = image_id or f"img-{uuid.uuid4().hex[:8]}"
    pil_img, bgr_full = decode_image_bytes(image_bytes)
    orig_w, orig_h = pil_img.size

    # Resize working copy for consistent CV kernel sizing
    max_work = 960
    scale = 1.0
    if max(orig_w, orig_h) > max_work:
        scale = max_work / float(max(orig_w, orig_h))
        work_w = max(32, int(orig_w * scale))
        work_h = max(32, int(orig_h * scale))
        bgr_work = cv2.resize(bgr_full, (work_w, work_h), interpolation=cv2.INTER_AREA)
    else:
        work_w, work_h = orig_w, orig_h
        bgr_work = bgr_full

    masks = _build_masks(bgr_work)
    mask_results = [
        (name, _extract_candidates_from_mask(mask, work_w, work_h, name))
        for name, mask in masks
    ]
    candidates = _select_best_candidates(mask_results)

    if not candidates:
        candidates = _hough_fallback(bgr_work)

    # Full-frame fallback when photo is already a tight single-coin macro shot
    full_frame_used = False
    if not candidates:
        full_frame_used = True
        pad_x = int(work_w * 0.03)
        pad_y = int(work_h * 0.03)
        candidates = [
            _CandidateBox(
                x=pad_x,
                y=pad_y,
                w=max(16, work_w - 2 * pad_x),
                h=max(16, work_h - 2 * pad_y),
                area=float((work_w - 2 * pad_x) * (work_h - 2 * pad_y)),
                solidity=0.90,
                circularity=0.80,
                score=0.5,
                method="full_frame_fallback",
            )
        ]

    # Determine detected layout classification
    if full_frame_used:
        layout: LayoutType = "full_frame_crop"
    elif len(candidates) == 1:
        layout = "single_coin"
    elif len(candidates) == 2:
        # Check if the two coins have similar sizes (typical obverse/reverse collage)
        a0, a1 = candidates[0].w * candidates[0].h, candidates[1].w * candidates[1].h
        size_ratio = min(a0, a1) / max(1, max(a0, a1))
        layout = "obverse_reverse_pair" if size_ratio >= 0.65 else "multi_coin_lot"
    else:
        layout = "multi_coin_lot"

    regions: list[DetectedRegion] = []
    inv_scale = 1.0 / scale

    for idx, cand in enumerate(candidates):
        # Map back to original image pixels with 6% safety margin around the flan
        pad = int(max(cand.w, cand.h) * 0.06)
        px_x1 = max(0, int((cand.x - pad) * inv_scale))
        px_y1 = max(0, int((cand.y - pad) * inv_scale))
        px_x2 = min(orig_w, int((cand.x + cand.w + pad) * inv_scale))
        px_y2 = min(orig_h, int((cand.y + cand.h + pad) * inv_scale))
        px_w = max(8, px_x2 - px_x1)
        px_h = max(8, px_y2 - px_y1)

        crop_pil = pil_img.crop((px_x1, px_y1, px_x1 + px_w, px_y1 + px_h))
        crop_rgb = np.array(crop_pil)
        enhanced_pil = _enhance_coin_crop(crop_rgb)

        metal_hint = _estimate_metal_hint(crop_rgb)
        sharpness = _compute_sharpness_score(crop_rgb)
        shape = _classify_shape(cand.solidity, cand.circularity, cand.w, cand.h)

        bbox = BoundingBox(
            x=round(px_x1 / orig_w, 4),
            y=round(px_y1 / orig_h, 4),
            width=round(px_w / orig_w, 4),
            height=round(px_h / orig_h, 4),
            px_x=px_x1,
            px_y=px_y1,
            px_width=px_w,
            px_height=px_h,
        )

        regions.append(
            DetectedRegion(
                region_id=f"reg-{img_id}-{idx + 1}",
                source_image_id=img_id,
                source_filename=filename,
                bbox=bbox,
                crop_data_url=encode_image_to_data_url(crop_pil, max_side=640),
                enhanced_crop_data_url=encode_image_to_data_url(enhanced_pil, max_side=640),
                guessed_role="unknown",
                role_confidence=0.5,
                role_reason="Pending triage assignment",
                coin_group_id="coin-1",
                shape_profile=shape,
                dominant_metal_hint=metal_hint,
                sharpness_score=sharpness,
                detection_method=cand.method,
            )
        )

    source_info = SourceImageInfo(
        image_id=img_id,
        filename=filename,
        width=orig_w,
        height=orig_h,
        preview_data_url=encode_image_to_data_url(pil_img, max_side=1100, quality=85),
        detected_layout=layout,
        regions_count=len(regions),
    )
    return source_info, regions


def crop_normalized_region(
    image_data_url: str,
    *,
    x: float,
    y: float,
    width: float,
    height: float,
    source_image_id: str,
    source_filename: str,
    coin_group_id: str = "coin-1",
) -> DetectedRegion:
    """Create a manual crop region from normalized [0..1] coordinates."""
    _, raw_bytes = decode_data_url(image_data_url)
    pil_img, _ = decode_image_bytes(raw_bytes)
    orig_w, orig_h = pil_img.size

    px_x1 = max(0, min(orig_w - 8, int(x * orig_w)))
    px_y1 = max(0, min(orig_h - 8, int(y * orig_h)))
    px_w = max(8, min(orig_w - px_x1, int(width * orig_w)))
    px_h = max(8, min(orig_h - px_y1, int(height * orig_h)))

    crop_pil = pil_img.crop((px_x1, px_y1, px_x1 + px_w, px_y1 + px_h))
    crop_rgb = np.array(crop_pil)
    enhanced_pil = _enhance_coin_crop(crop_rgb)

    return DetectedRegion(
        region_id=f"reg-manual-{uuid.uuid4().hex[:6]}",
        source_image_id=source_image_id,
        source_filename=source_filename,
        bbox=BoundingBox(
            x=round(px_x1 / orig_w, 4),
            y=round(px_y1 / orig_h, 4),
            width=round(px_w / orig_w, 4),
            height=round(px_h / orig_h, 4),
            px_x=px_x1,
            px_y=px_y1,
            px_width=px_w,
            px_height=px_h,
        ),
        crop_data_url=encode_image_to_data_url(crop_pil, max_side=640),
        enhanced_crop_data_url=encode_image_to_data_url(enhanced_pil, max_side=640),
        guessed_role="unknown",
        role_confidence=0.6,
        role_reason="Manually selected region",
        coin_group_id=coin_group_id,
        shape_profile="circular",
        dominant_metal_hint=_estimate_metal_hint(crop_rgb),
        sharpness_score=_compute_sharpness_score(crop_rgb),
        detection_method="manual_crop",
    )
