"""Local, image-evidenced font/size/spacing/position fitting.

Scores rank candidate renderings; they are not calibrated OCR probabilities.
Complex artwork and multiple styles in one box should be reviewed/split.
"""
from __future__ import annotations

import math
from copy import deepcopy

import cv2
import numpy as np

from .inline_math import plain_characters, region_has_inline_math
from .typography import candidate_fonts, family_weight_fonts, font_catalog, outline_layout, render_mask, supports
from .geometry import round_style, rotated_bounds, source_frame, source_position


def _single_line_mask(binary):
    """Discard small, detached fragments clipped by the top/bottom crop edge.

    OCR line boxes can include the descenders of the preceding line. Keep
    interior islands (accents, i-dots and punctuation), and require a generous
    gap before removing an edge band. This is deliberately not a general
    largest-component filter: Chinese glyphs often have disconnected strokes.
    """
    rows = np.flatnonzero(binary.any(axis=1))
    if not len(rows):
        return binary
    bands = np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1)
    main = max(bands, key=lambda band: np.count_nonzero(binary[band]))
    mass = np.count_nonzero(binary[main])
    height = len(main)
    clean = binary.copy()
    for band in bands:
        if band[0] > 1 and band[-1] < len(binary) - 2:
            continue
        gap = max(main[0] - band[-1] - 1, band[0] - main[-1] - 1)
        area = np.count_nonzero(binary[band])
        # In closely spaced paragraphs the previous line's descenders can
        # touch the very first row. Only relax the gap for sparse, clipped
        # fragments in long lines, not detached accents inside the crop.
        sparse_tail = (height >= 24 and binary.shape[1] >= height * 8
                       and (band[0] == 0 or band[-1] == len(binary) - 1)
                       and area < mass * .035)
        if (len(band) < height * .35 and gap >= max(3, height * (.12 if sparse_tail else .18))
                and area < mass * .15):
            clean[band] = 0
    return clean


def _single_glyph_mask(binary):
    """Exclude disconnected corner background around a digit in a round badge.

    Only peripheral components separated from an interior glyph are eligible;
    never discard arbitrary small components such as dots or Chinese strokes.
    """
    count, labels, stats, centers = cv2.connectedComponentsWithStats(binary, 8)
    height, width = binary.shape
    def at_edge(s):
        x, y, w, h, _ = s
        return x <= 1 or y <= 1 or x+w >= width-1 or y+h >= height-1
    interior = [i for i in range(1, count) if not at_edge(stats[i])
                and width*.2 < centers[i][0] < width*.8
                and height*.2 < centers[i][1] < height*.8]
    if not interior:
        return binary
    main = max(interior, key=lambda i: stats[i, cv2.CC_STAT_AREA])
    mx, my, mw, mh, area = stats[main]
    clean = binary.copy()
    for i in range(1, count):
        x, y, w, h, a = stats[i]
        cx, _ = centers[i]
        separated = (max(mx-cx, cx-mx-mw) > max(2, mw*.1)
                     or max(my-y-h, y-my-mh) > max(3, mh*.18))
        if at_edge(stats[i]) and a < area and separated:
            clean[labels == i] = 0
    return clean


def crop_evidence(image: np.ndarray, bbox: list[float], *, single_line=False, single_glyph=False):
    height, width = image.shape[:2]
    x, y, w, h = bbox
    x0, y0 = max(0, int(x)), max(0, int(y))
    x1, y1 = min(width, int(math.ceil(x + w))), min(height, int(math.ceil(y + h)))
    if x1 - x0 < 3 or y1 - y0 < 3:
        raise ValueError("文字框太小或超出图片范围。")
    patch = image[y0:y1, x0:x1].astype(np.float32)
    ph, pw = patch.shape[:2]
    yy, xx = np.mgrid[:ph, :pw]
    ring = (xx < 2) | (xx >= pw - 2) | (yy < 2) | (yy >= ph - 2)
    design = np.stack([np.ones_like(xx), xx / max(1, pw), yy / max(1, ph)], -1).astype(np.float32)
    # Robust plane fit preserves a simple gradient instead of flattening it.
    # A single digit's crop can straddle a circular badge: the outer ring then
    # samples the page, not the digit's actual background. Use the dominant
    # crop color for these small regions, with a stricter outlier rejection.
    samples = patch.reshape(-1, 3) if single_glyph else patch[ring]
    sample_design = design.reshape(-1, 3) if single_glyph else design[ring]
    med = np.median(samples, axis=0)
    distances = np.linalg.norm(samples - med, axis=1)
    keep = distances <= max(15, float(np.percentile(distances, 50 if single_glyph else 85)))
    coeff = np.linalg.lstsq(sample_design[keep], samples[keep], rcond=None)[0]
    background = np.clip(design @ coeff, 0, 255)
    residual = np.linalg.norm(patch - background, axis=2)
    strength = float(np.percentile(residual, 99))
    if strength < 12:
        raise ValueError("区域内文字对比度太低，请调整文字框或手动设置。")
    normalized = np.clip(residual / strength, 0, 1)
    _, binary = cv2.threshold((normalized * 255).astype(np.uint8), 0, 255,
                              cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(binary, 8)
    clean = np.zeros_like(binary)
    for label in range(1, count):
        if stats[label, cv2.CC_STAT_AREA] >= max(2, ph * pw * 0.000015):
            clean[labels == label] = 255
    if single_line:
        clean = _single_line_mask(clean)
    if single_glyph:
        clean = _single_glyph_mask(clean)
    points = cv2.findNonZero(clean)
    if points is None:
        raise ValueError("未找到稳定的文字笔画，请手动画框。")
    ix, iy, iw, ih = cv2.boundingRect(points)
    strong = (clean > 0) & (residual >= np.percentile(residual[clean > 0], 65))
    color = np.median(patch[strong], axis=0).round().astype(int).tolist()
    # Remove weak background variation without hard-thresholding anti-aliasing.
    ink = np.where(cv2.dilate(clean, np.ones((3, 3), np.uint8)) > 0, normalized, 0)
    return {"x": x0, "y": y0, "patch": patch, "background": background,
            "mask": ink.astype(np.float32), "binary": clean,
            "ink_box": (ix, iy, iw, ih), "color": color}


def _match(target: np.ndarray, candidate: np.ndarray, target_energy: float | None = None):
    # Compare softened masks at a common scale; final export stays sharp.
    if candidate.shape[0] > target.shape[0] or candidate.shape[1] > target.shape[1]:
        return 0.0, (0, 0)
    if target_energy is None:
        target = cv2.GaussianBlur(target, (0, 0), .65)
        target_energy = float((target * target).sum())
    c = cv2.GaussianBlur(candidate, (0, 0), 0.65)
    correlation = cv2.matchTemplate(target, c, cv2.TM_CCORR)
    _, best, _, loc = cv2.minMaxLoc(correlation)
    score = 2 * best / (target_energy + float((c * c).sum()) + 1e-8)
    return float(np.clip(score, 0, 1)), loc


def fit_region(image: np.ndarray, region: dict, font_ids=None, progress=None) -> dict:
    """Verify isolated-character orientation instead of trusting its OCR box."""
    angle = float(region.get("source_rotation", 0))
    if len(region["text"].strip()) != 1 or abs(angle) < .01:
        return _fit_at_angle(image, region, font_ids, progress)
    # A narrow upright digit can acquire either a small tilt or a quarter-turn
    # from OCR. Compare the original angle with upright, retaining real rotated
    # glyphs when their image fit is materially better.
    results = []
    for candidate_angle in (0, angle):
        candidate = dict(region, source_rotation=candidate_angle)
        try:
            results.append(_fit_at_angle(image, candidate, font_ids, progress))
        except ValueError:
            continue
    if not results:
        raise ValueError("单字拟合失败，请调整原字范围。")
    upright = next((r for r in results if not r["source_rotation"]), None)
    best = max(results, key=lambda r: r["score"])
    if upright is not None and upright["score"] >= best["score"] - .015:
        best = upright
    best["ocr_rotation"] = region.get("ocr_rotation", angle)
    return best


def fit_region_at_size(image: np.ndarray, region: dict, size: int) -> dict:
    """Refit spacing/position at one exact size, retaining the current font face."""
    if not 4 <= size <= 1000 or size != round_style(size):
        raise ValueError("字号必须为 4–1000 之间的整数。")
    return _fit_at_angle(image, region, [region['font_id']], fixed_size=size)


def _refine_candidates(source, text, candidates, evidence, transform, pad, fixed_size):
    """Recheck close faces at native resolution, including a blurred source.

    Compare blurred versions of the same outlines before changing weight. Pad
    the glyph on all sides so blur neither clips nor reflects the outer strokes.
    Only the final few candidates pay this cost. Never resize the source crop.
    """
    if source.size > 1_500_000:
        return candidates
    target = cv2.GaussianBlur(source, (0, 0), .6)
    energy = float((target * target).sum())
    # Relative ink coverage (L1/L2) is independent of foreground contrast.
    # Faint, blurred Regular text otherwise looks heavier after normalization.
    norm = math.sqrt(max(energy, 1e-8))
    ink = max(float(target.sum()) / norm, 1e-6)
    width = evidence['ink_box'][2]
    finalists = []
    for rank, item in enumerate(candidates[:5]):
        fid, size, spacing, stroke = (item[k] for k in ('font_id', 'font_size', 'letter_spacing', 'stroke_width'))
        if item['score'] < .35:
            finalists.append(item)
            continue
        best = None
        trials = [(size, spacing)]
        if rank < 3 and len(text) > 1 and item['score'] >= candidates[0]['score'] - .15:
            # A one-pixel error in the detected ink width can round short
            # strings to the wrong tracking. Stay within the coarse fit limits.
            for delta in (-1, 1, -2, 2):
                if (len(text) <= 8 and -size*.12 <= spacing+delta <= size*.35
                        and abs(outline_layout(fid, text, size, spacing+delta, stroke)['width'] - width) <= 3):
                    trials.append((size, spacing+delta))
                if fixed_size is None and 4 <= size+delta <= 1000:
                    if len(text) <= 3:
                        trials.extend((size+delta, spacing+d) for d in (-1,0,1)
                                      if -.12*(size+delta) <= spacing+d <= .35*(size+delta))
                    natural = outline_layout(fid, text, size+delta, 0, stroke)
                    slots = max(1, natural.get('cluster_count', len(text))-1)
                    gap = round_style((width-natural['width']) / slots)
                    if abs(gap-spacing) <= 2 and -.12*(size+delta) <= gap <= .35*(size+delta):
                        trials.append((size+delta, gap))
        for px, gap in dict.fromkeys(trials):
            try:
                mask, layout = render_mask(fid, text, px, gap, stroke)
            except (ValueError, RuntimeError):
                continue
            if mask.shape[0]+6 > source.shape[0] or mask.shape[1]+6 > source.shape[1]:
                continue
            padded = np.pad(mask, 3)
            for sigma in (.8, 1.5):
                kernel = cv2.GaussianBlur(padded, (0, 0), sigma, borderType=cv2.BORDER_CONSTANT)
                _, peak, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(target, kernel, cv2.TM_CCORR))
                kernel_norm = math.sqrt(max(float((kernel*kernel).sum()), 1e-8))
                score = peak / (norm * kernel_norm)
                mass_error = abs(math.log(max(float(kernel.sum()), 1e-6) / (kernel_norm * ink)))
                score = round(max(0., min(1., score) - .18 * min(mass_error, 1.)), 4)
                if best is None or score > best['score']:
                    pos = source_position(evidence['x']-pad+x+3, evidence['y']-pad+y+3,
                                          layout['width'], layout['height'], transform)
                    best = dict(item, font_size=px, letter_spacing=gap, score=score, **pos)
        if best is None:
            return candidates  # Compare like with like on clipped crops.
        finalists.append(best)
    return sorted(finalists, key=lambda item: item['score'], reverse=True)


def _fit_at_angle(image: np.ndarray, region: dict, font_ids=None, progress=None, *, fixed_size=None) -> dict:
    result = deepcopy(region)
    text = region["text"].strip()
    if not text:
        raise ValueError("请先输入正确的文字。")
    frame, source_box, transform = source_frame(image, region)
    evidence = crop_evidence(frame, source_box, single_line=True, single_glyph=len(text) == 1)
    ix, iy, iw, ih = evidence["ink_box"]
    inline_math = region_has_inline_math(region)
    font_text = plain_characters(text) if inline_math else text
    ids = font_ids or candidate_fonts(font_text)
    ids = [fid for fid in ids if fid in font_catalog() and supports(fid, font_text)]
    if not ids:
        raise ValueError("没有找到覆盖这些字符的字体，请先在系统安装字体。")
    scale = min(1.0, 64 / max(1, ih), 1000 / max(1, iw))
    # Padding permits small OCR-box errors while preserving original coordinates.
    pad = max(5, int(ih * .22))
    source = np.pad(evidence["mask"], pad)
    target = cv2.resize(source, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    target_ink = float(target.sum())
    target = cv2.GaussianBlur(target, (0, 0), 0.65)
    target_energy = float((target * target).sum())
    candidates = []
    stroke_width = float(region.get("stroke_width", 0))
    # After coarse family selection, evaluate ALL weights of the strongest
    # families. The initial font budget must not exclude Regular or Medium.
    initial_count = len(ids)
    for index, fid in enumerate(ids):
        if progress:
            progress(f"匹配字体 {index + 1}/{len(ids)} · {font_catalog()[fid]['label']}")
        try:
            base = outline_layout(fid, text, 64.0, 0.0, inline_math=inline_math)
            estimated_size = max(4, min(1000, (ih-stroke_width) * 64 / max(1, base["height"])))
            best = None
            # Estimate spacing from the actual glyph geometry, then refine size.
            sizes = ({fixed_size} if fixed_size is not None else
                     {max(4,min(1000,round_style(estimated_size*factor)+offset))
                      for factor in (.92,.97,1.0,1.035,1.08) for offset in (-1,0,1)})
            for size in sorted(sizes):
                natural = outline_layout(fid, text, round(size, 3), 0.0, stroke_width, inline_math=inline_math)
                slots = natural.get("spacing_slots", len(text) - 1)
                spacing = float(np.clip((iw - natural["width"]) / slots, -size * .12, size * .35)) if slots else 0.0
                size, spacing = round_style(size), round_style(spacing)
                mask, _ = render_mask(fid, text, size * scale, spacing * scale, stroke_width * scale, inline_math=inline_math)
                score, (dx, dy) = _match(target, mask, target_energy)
                # Overlap alone can prefer a smaller bold face over a regular
                # face with slightly different glyph proportions. Compare soft
                # ink coverage too, symmetrically penalizing heavier AND lighter
                # strokes; no hard-coded preference for Regular or thin fonts.
                ink_error = abs(math.log(max(float(mask.sum()), 1e-6) / max(target_ink, 1e-6)))
                score = max(0.0, score - .18 * min(ink_error, 1.0))
                layout = outline_layout(fid, text, size, spacing, stroke_width, inline_math=inline_math)
                item = {"font_id": fid, "font_label": font_catalog()[fid]["label"],
                        "font_size": round(size, 2), "letter_spacing": round(spacing, 2), "stroke_width": stroke_width,
                        **source_position(evidence["x"]-pad+dx/scale, evidence["y"]-pad+dy/scale,
                                          layout["width"], layout["height"], transform),
                        "score": round(score, 4)}
                if best is None or item["score"] > best["score"]:
                    best = item
            if best:
                candidates.append(best)
        except (ValueError, KeyError, RuntimeError):
            pass
        if index + 1 == initial_count and not font_ids:
            leaders = sorted(candidates, key=lambda c: c["score"], reverse=True)
            families, shortlisted = set(), []
            for item in leaders:
                family = font_catalog()[item["font_id"]]["family"]
                if family not in families:
                    families.add(family)
                    shortlisted.append(item["font_id"])
                if len(shortlisted) == 3:
                    break
            ids.extend(fid for fid in family_weight_fonts(shortlisted, font_text) if fid not in ids)
    if not candidates:
        raise ValueError("候选字体渲染失败，请尝试另一种字体。")
    candidates.sort(key=lambda c: c["score"], reverse=True)
    if not inline_math and candidates[0]['score'] >= .35:
        candidates = _refine_candidates(source, text, candidates, evidence, transform, pad, fixed_size)
    result.update(candidates[0])
    result["color"] = "#" + "".join(f"{c:02x}" for c in evidence["color"])
    result["alternatives"] = candidates[:5]
    result["fit_status"] = "review" if candidates[0]["score"] < .65 else "fitted"
    result["fit_note"] = "拟合分数衡量候选与原图的接近程度，不代表文字识别正确率。"
    layout = outline_layout(result["font_id"], text, result["font_size"], result["letter_spacing"], stroke_width, inline_math=inline_math)
    reason = automatic_fit_failure(result, layout)
    if reason:
        result.update(enabled=False, fit_status="preserved", fit_note=reason)
    return result


def automatic_fit_failure(region, layout):
    """Reject broken automatic fits, including results saved by older versions.

    Manual edits intentionally may move or enlarge text outside the source box.
    The score is a visual ranking, not a calibrated recognition probability.
    """
    if region.get("fit_status") not in {"fitted", "review", "preserved"}:
        return None
    score = region.get("score")
    if score is not None and score < .35:
        return "拟合与原图差异过大，已保留原图。可校正内容或改为公式区域。"
    x, y, w, h = region["bbox"]
    tolerance = max(5, h * .22)
    rx, ry, rw, rh = rotated_bounds(region["x"], region["y"], layout["width"], layout["height"], region.get("rotation", 0))
    if (rx < x-tolerance or ry < y-tolerance or rx+rw > x+w+tolerance or ry+rh > y+h+tolerance):
        return "自动拟合超出原字范围，已保留原图。"
    return None


def _erasure_mask(evidence, radius):
    """Cover faint blur attached to text without widening every erased stroke.

    Fitting needs the strong glyph shape; erasure also needs its soft fringe.
    Estimate the noise away from the glyphs and grow only connected, weak
    residuals within a small distance. Keep excluded neighboring glyphs out.
    """
    binary = evidence['binary']
    base = cv2.dilate(binary, np.ones((radius*2+1, radius*2+1), np.uint8))
    reach = radius + max(3, min(5, radius*2+1))
    nearby = cv2.dilate(binary, np.ones((reach*2+1, reach*2+1), np.uint8))
    residual = np.linalg.norm(evidence['patch']-evidence['background'], axis=2)
    quiet = residual[nearby == 0]
    # A tight crop or a poor plane fit provides no reliable fringe evidence.
    if quiet.size < max(20, binary.size*.05):
        return base
    noise = float(np.percentile(quiet, 90))
    strength = float(np.percentile(residual, 99))
    if noise > max(6., strength*.08):
        return base
    threshold = max(3.5, noise*1.5)
    weak = (nearby > 0) & (residual > threshold) & (residual < strength*.6)
    # Reconstruct the unfiltered mask only to protect components deliberately
    # removed by the single-line / badge filters, never to add new text seeds.
    normalized = np.clip(residual/max(strength, 1e-6), 0, 1)
    _, raw = cv2.threshold((normalized*255).astype(np.uint8), 0, 255,
                           cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    excluded = np.uint8((raw > 0) & (binary == 0))*255
    protected = cv2.dilate(excluded, np.ones((radius*2+1, radius*2+1), np.uint8))
    weak &= protected == 0
    _, labels = cv2.connectedComponents(np.uint8(weak | (base > 0)), connectivity=8)
    attached = np.unique(labels[base > 0])
    attached = attached[attached != 0]
    # A blur fringe should fade out before the distance limit. Residuals that
    # continue across it may be a curved gradient or texture missed by the
    # border plane; do not flatten that connected area into the fitted color.
    inner = cv2.erode(nearby, np.ones((3, 3), np.uint8),
                      borderType=cv2.BORDER_CONSTANT, borderValue=0)
    uncertain = np.unique(labels[weak & (nearby > 0) & (inner == 0)])
    attached = np.setdiff1d(attached, uncertain)
    result = base.copy()
    result[np.isin(labels, attached)] = 255
    return result


def erase_regions(image: np.ndarray, regions: list[dict]) -> np.ndarray:
    output = image.copy()
    for region in regions:
        if not region.get("enabled", True):
            continue
        mode = region.get("erase_mode", "gradient")
        if mode == "none":
            continue
        try:
            frame, source_box, transform = source_frame(image, region)
            ordinary = region.get("kind") != "formula"
            ev = crop_evidence(frame, source_box, single_line=ordinary,
                               single_glyph=ordinary and len(region.get("original_text", region.get("text", "")).strip()) == 1)
        except ValueError:
            continue
        ph, pw = ev["patch"].shape[:2]
        x, y = ev["x"], ev["y"]
        radius = max(1, int(round(ph * .045)))
        mask = _erasure_mask(ev, radius)
        background = ev["background"].round().astype(np.uint8)
        if transform is not None:
            rotation, origin, _ = transform
            origin = origin + rotation @ np.array([x,y])
            corners = np.array([[0,0],[pw,0],[pw,ph],[0,ph]]) @ rotation.T + origin
            low = np.maximum(0, np.floor(corners.min(axis=0)).astype(int))
            high = np.minimum([image.shape[1],image.shape[0]], np.ceil(corners.max(axis=0)).astype(int))
            x,y = map(int,low);pw,ph = map(int,high-low)
            if pw<=0 or ph<=0:
                continue
            matrix = np.column_stack((rotation,origin-low))
            mask = cv2.warpAffine(mask,matrix,(pw,ph),flags=cv2.INTER_NEAREST)
            background = cv2.warpAffine(background,matrix,(pw,ph),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if mode == "inpaint":
            # Include context outside the OCR box to reconstruct strokes near edges.
            margin = max(8, radius * 3)
            ax, ay = max(0, x - margin), max(0, y - margin)
            bx, by = min(image.shape[1], x + pw + margin), min(image.shape[0], y + ph + margin)
            local_mask = np.zeros((by - ay, bx - ax), np.uint8)
            local_mask[y-ay:y-ay+ph, x-ax:x-ax+pw] = mask
            repaired = cv2.inpaint(image[ay:by, ax:bx], local_mask, max(3, radius), cv2.INPAINT_TELEA)
            roi = output[ay:by, ax:bx]
            roi[local_mask > 0] = repaired[local_mask > 0]
        else:
            roi = output[y:y+ph, x:x+pw]
            repaired = background
            roi[mask > 0] = repaired[mask > 0]
    return output
