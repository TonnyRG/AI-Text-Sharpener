"""Explicit local exports of reviewed OCR samples. No network or auto-training."""
from collections import Counter
from copy import deepcopy
import json
import math
import zipfile

from PIL import Image

from .typography import font_catalog


def snapshot(region):
    """Limit the export to visible style/content, not paths or project metadata."""
    fields = ("text", "font_size", "letter_spacing", "stroke_width", "color",
              "x", "y", "rotation", "bbox", "enabled", "justify_width")
    result = {k: deepcopy(region[k]) for k in fields if k in region}
    result["font"] = font_catalog().get(region.get("font_id"), {}).get("label")
    if region.get("style_text") == region.get("text"):
        runs = []
        for run in region.get("style_runs", []):
            style = {k: run[k] for k in ("start", "end", "font_size", "letter_spacing", "stroke_width")
                     if k in run}
            if "font_id" in run:
                style["font"] = font_catalog().get(run["font_id"], {}).get("label")
            runs.append(style)
        if runs:
            result["styles"] = runs
    if region.get("color_mode") == "multi" and region.get("color_text") == region.get("text"):
        result["colors"] = [{k: r[k] for k in ("start", "end", "color")}
                            for r in region.get("color_runs", [])]
    return result


def capture(regions):
    for region in regions:
        if region.get("original_text") and region.get("kind") != "formula":
            region["initial_fit"] = snapshot(region)


def export_samples(directory, pages, target, progress, *, page_offset=0):
    """Only changed, still-present lines. A rewrite is not necessarily an OCR error."""
    records = []
    counts = Counter()
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for number, page in enumerate(pages, 1):
            if progress:
                progress(f"整理校正样本 {number}/{len(pages)}", (number-1)*95/len(pages))
            with Image.open(directory / (page["id"]+".png")) as source:
                for r in page["regions"]:
                    before = r.get("initial_fit")
                    if not before:
                        continue
                    after = snapshot(r)
                    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
                    if not changed:
                        continue
                    x, y, w, h = before["bbox"]
                    box = (max(0, math.floor(x)), max(0, math.floor(y)),
                           min(source.width, math.ceil(x+w)), min(source.height, math.ceil(y+h)))
                    if box[0] >= box[2] or box[1] >= box[3]:
                        continue
                    name = f"crops/{len(records)+1:06}.png"
                    crop = source.crop(box)
                    crop.info.clear()
                    with archive.open(name, "w") as stream:
                        crop.save(stream, "PNG")
                    records.append(dict(page=number+page_offset, image=name, origin=box[:2],
                                        before=before, after=after, changed=changed))
                    counts.update(changed)
        if not records:
            raise ValueError("没有可导出的校正样本。请先识别文字并修改识别结果。")
        archive.writestr("samples.json", json.dumps(
            dict(schema=1, units="px", changes=dict(counts), samples=records),
            ensure_ascii=False, indent=2))
    return len(records)
