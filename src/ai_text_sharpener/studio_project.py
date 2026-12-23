"""Portable Studio projects, input adapters and vector-preserving outputs."""
from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import os
import re
import shutil
import tempfile
import time
import uuid
import zipfile
from copy import deepcopy
from html import escape
from pathlib import Path

import numpy as np
import resvg_py
from PIL import Image, ImageOps, UnidentifiedImageError

from .ppt_raster import RENDER_LONG_SIDE, render_pptx_pages
from .geometry import normalize_style
from .fidelity import erase_regions, automatic_fit_failure
from .formula import formula_layout, overlaps
from .colors import region_layout, validate_colors
from .rich_text import validate_styles
from .typography import candidate_fonts, font_catalog, svg_document
from .inline_math import region_has_inline_math, validate_text

from .retouch import retouch_background
from .notes import copy_notes
from .locations import data_root
from .ppt_vectors import add_vector_page

MAX_PIXELS = 40_000_000


class StudioStore:
    def __init__(self, root=None):
        self.root = Path(root) if root else data_root()
        (self.root / "projects").mkdir(parents=True, exist_ok=True)

    def directory(self, project_id):
        if not re.fullmatch(r"[0-9a-f]{32}", str(project_id)):
            raise ValueError("无效项目编号。")
        return self.root / "projects" / project_id

    def load(self, project_id, *, editable=False):
        project = json.loads((self.directory(project_id) / "project.json").read_text(encoding="utf-8"))
        for page in project['pages']:
            changed = [normalize_style(r) for r in page['regions']]
            if editable:
                changed.extend(unify_legacy_formula(r) for r in page['regions'])
            if any(changed):
                page['render_revision'] = -1
        return project

    def save(self, project):
        project["updated"] = time.time()
        target = self.directory(project["id"]) / "project.json"
        target.parent.mkdir(exist_ok=True)
        # Atomic replacement prevents partial JSON on interruption.
        fd, name = tempfile.mkstemp(dir=target.parent, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(project, handle, ensure_ascii=False, indent=2)
            os.replace(name, target)
        finally:
            Path(name).unlink(missing_ok=True)

    def listing(self, trashed=False):
        items = []
        for path in (self.root / ("trash" if trashed else "projects")).glob("*/project.json"):
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
                items.append({"id": doc["id"], "name": doc["name"],
                              "updated": doc["updated"], "revision": doc["revision"], "pages": len(doc["pages"])})
            except (ValueError, KeyError, OSError):
                continue
        return sorted(items, key=lambda p: p["updated"], reverse=True)

    def trash(self, project_id, revision):
        project = self.load(project_id)
        if revision != project["revision"]:
            raise RuntimeError("工作区已发生变化，请刷新管理列表后重试。")
        target = self.root / "trash" / project_id
        target.parent.mkdir(exist_ok=True)
        if target.exists():
            raise RuntimeError("回收站已有同编号工作区。")
        self.directory(project_id).rename(target)

    def restore(self, project_id):
        target = self.directory(project_id)  # Validate ID before using it as a path.
        if target.exists():
            raise RuntimeError("工作区已存在，请刷新管理列表。")
        (self.root / "trash" / project_id).rename(target)

    def create(self, name):
        result = {"version": 2, "id": uuid.uuid4().hex, "name": str(name)[:160],
                  "revision": 0, "pages": [], "updated": time.time()}
        self.save(result)
        return result

    def reorder_pages(self, project_id, page_ids, revision):
        project = self.load(project_id)
        if revision != project['revision']:
            raise RuntimeError('另一个窗口已修改项目，请刷新后继续。')
        current = [p['id'] for p in project['pages']]
        if (not isinstance(page_ids, list) or any(not isinstance(i, str) for i in page_ids)
                or len(page_ids) != len(current) or len(set(page_ids)) != len(current)
                or set(page_ids) != set(current)):
            raise ValueError('页面顺序必须包含全部页面，且不能重复。')
        if page_ids != current:
            pages = {p['id']: p for p in project['pages']}
            project['pages'] = [pages[i] for i in page_ids]
            project['revision'] += 1
            self.save(project)
        return project

    def insert_page(self, project_id, page_id, revision, *, duplicate):
        project = self.load(project_id, editable=True)
        if revision != project['revision']:
            raise RuntimeError('另一个窗口已修改项目，请刷新后继续。')
        pages = project['pages']
        index = next((i for i, p in enumerate(pages) if p['id'] == page_id), None)
        if index is None and (pages or page_id is not None or duplicate):
            raise ValueError('页面不存在。')
        source = pages[index] if pages else None
        if not duplicate:
            size = (source['width'], source['height']) if source else (1600, 900)
            return self.add_images(project, [('空白页', Image.new('RGB', size, 'white'))],
                                   after_page_id=page_id)
        # Notes reference the same immutable source slide. Edits and preview
        # assets belong to a new page, independent of the original.
        new = deepcopy(source)
        new.update(id=uuid.uuid4().hex[:12], render_revision=-1)
        folder = self.directory(project_id)
        target = folder / (new['id'] + '.png')
        pages.insert(index + 1, new)
        project['revision'] += 1
        try:
            shutil.copyfile(folder / (page_id + '.png'), target)
            self.save(project)
        except Exception:
            target.unlink(missing_ok=True)
            raise
        return project

    def set_page_deleted(self, project_id, page_id, revision, *, deleted):
        project = self.load(project_id)
        if revision != project['revision']:
            raise RuntimeError('另一个窗口已修改项目，请刷新后继续。')
        pages = project['pages']
        ids = [p['id'] for p in pages]
        removed = project.setdefault('deleted_pages', {})
        if not isinstance(page_id, str):
            raise ValueError('无效页面编号。')
        if deleted:
            if page_id not in ids:
                raise ValueError('页面不存在。')
            index = ids.index(page_id)
            removed[page_id] = {'page': pages.pop(index), 'index': index,
                                'next': ids[index + 1] if index + 1 < len(ids) else None,
                                'previous': ids[index - 1] if index else None}
        else:
            if page_id not in removed or page_id in ids:
                raise ValueError('没有可恢复的页面。')
            record = removed.pop(page_id)
            if record['next'] in ids:
                index = ids.index(record['next'])
            elif record['previous'] in ids:
                index = ids.index(record['previous']) + 1
            else:
                index = min(record['index'], len(pages))
            pages.insert(index, record['page'])
        # Keep source images, render assets and PPT notes available for undo.
        project['revision'] += 1
        self.save(project)
        return project

    def add_images(self, project, images, *, after_page_id=None):
        index = len(project['pages'])
        if after_page_id is not None:
            ids = [p['id'] for p in project['pages']]
            if after_page_id not in ids:
                raise ValueError('插入位置的页面不存在，请刷新后重试。')
            index = ids.index(after_page_id) + 1
        added, created = [], []
        try:
            for name, image in images:
                source_pptx = image.info.get("source_pptx")
                source_index = image.info.get("source_slide")
                image = ImageOps.exif_transpose(image).convert("RGBA")
                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("单张图片不得超过 4000 万像素，请先缩小图片。")
                flat = Image.new("RGBA", image.size, "white")
                flat.alpha_composite(image)
                page_id = uuid.uuid4().hex[:12]
                path = self.directory(project["id"]) / f"{page_id}.png"
                created.append(path)
                flat.convert("RGB").save(path)
                metadata = {}
                if source_pptx is not None:
                    source_name = "source-" + hashlib.sha256(source_pptx).hexdigest() + ".pptx"
                    source_path = self.directory(project["id"]) / source_name
                    if not source_path.exists():
                        created.append(source_path)
                        source_path.write_bytes(source_pptx)
                    metadata = {"source_pptx": source_name, "source_slide": source_index}
                added.append({**metadata,"id": page_id, "name": name[:160],
                                         "width": image.width, "height": image.height,
                                         "regions": [], "status": "new", "render_revision": -1})
            if not added:
                raise ValueError("文件没有可导入的页面。")
            updated = dict(project, revision=project["revision"]+1,
                           pages=project["pages"][:index]+added+project["pages"][index:])
            self.save(updated)
            project.update(updated)
        except Exception:
            # A corrupt later PDF page must not leave partial assets behind.
            for path in created:
                path.unlink(missing_ok=True)
            raise
        return project


def image_inputs(data: bytes, filename: str):
    if filename.lower().endswith(".pdf"):
        from .pdf_import import pdf_inputs
        return pdf_inputs(data, RENDER_LONG_SIDE)
    if filename.lower().endswith(".pptx"):
        return extract_image_slides(data, render_complex=True)
    with Image.open(io.BytesIO(data)) as im:
        if im.width * im.height > MAX_PIXELS:
            raise ValueError("图片超过 4000 万像素。")
        im.load()
        return [(Path(filename).stem, im.copy())]


class NeedsSlideRendering(ValueError):
    """The page is valid but cannot be imported by extracting one raster."""


def _extract_slide_image(deck, slide, number):
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    if len(slide.shapes) != 1 or slide.shapes[0].shape_type != MSO_SHAPE_TYPE.PICTURE:
        raise NeedsSlideRendering(f"第 {number} 页不是单张铺满图片，需要渲染页面。")
    shape = slide.shapes[0]
    if (shape.rotation or
        any(abs(v) > .00001 for v in (shape.crop_left, shape.crop_right, shape.crop_top, shape.crop_bottom)) or
        shape._element.xpath('.//a:xfrm[@flipH="1" or @flipV="1" or @flipH="true" or @flipV="true"]')):
        raise NeedsSlideRendering(f"第 {number} 页包含裁剪、旋转或非铺满图片，需要渲染页面。")
    if shape._element.xpath('.//*[local-name()="svgBlip"]'):
        raise NeedsSlideRendering(f"第 {number} 页是矢量图片，需要渲染页面。")
    # Image adjustments, shape masks, outlines and effects change what is seen.
    # The plain template's empty effect/style references do not alter pixels.
    if (shape._element.xpath('.//a:blip/* | .//a:effectLst/* | .//a:effectDag | .//a:custGeom | .//a:ln') or
        shape._element.xpath('.//a:effectRef[@idx!="0"] | .//a:lnRef[@idx!="0"]') or
        shape._element.xpath('.//a:prstGeom[@prst!="rect"]')):
        raise NeedsSlideRendering(f"第 {number} 页包含图片效果，需要渲染页面。")
    try:
        image = Image.open(io.BytesIO(shape.image.blob))
    except (UnidentifiedImageError, ValueError) as exc:
        # EMF/WMF and other Office pictures may have no Pillow decoder.
        raise NeedsSlideRendering(f"第 {number} 页图片需要渲染。") from exc
    with image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError(f"第 {number} 页图片过大。")
        tolerance_x = deck.slide_width / image.width
        tolerance_y = deck.slide_height / image.height
        if (abs(shape.left) > tolerance_x or abs(shape.top) > tolerance_y or
            abs(shape.left + shape.width - deck.slide_width) > tolerance_x or
            abs(shape.top + shape.height - deck.slide_height) > tolerance_y):
            raise NeedsSlideRendering(f"第 {number} 页图片未铺满（边缘偏差超过 1 像素），需要渲染页面。")
        image.load()
        if abs(image.width / image.height - deck.slide_width / deck.slide_height) > .015:
            raise NeedsSlideRendering(f"第 {number} 页图片被拉伸，需要渲染页面。")
        if (("A" in image.getbands() or "transparency" in image.info) and
            image.convert("RGBA").getextrema()[3][0] < 255):
            raise NeedsSlideRendering(f"第 {number} 页图片含透明背景，需要渲染页面。")
        return image.copy()


def extract_image_slides(data: bytes, *, render_complex=False):
    """Keep full-bleed raster pixels; optionally render other pages locally.

    Up to one source pixel of edge mismatch is allowed for aspect-fit rounding.
    The strict default remains useful to callers needing extraction only.
    """
    from pptx import Presentation
    with zipfile.ZipFile(io.BytesIO(data)) as package:
        if sum(info.file_size for info in package.infolist()) > 500_000_000:
            raise ValueError("PPTX 解压后过大。")
    deck = Presentation(io.BytesIO(data))
    results, complex_pages = [], []
    for number, slide in enumerate(deck.slides, 1):
        try:
            image = _extract_slide_image(deck, slide, number)
        except NeedsSlideRendering:
            if not render_complex:
                raise
            image = None
            complex_pages.append(number)
        results.append((f"第 {number} 页", image))
    if not results:
        raise ValueError("PPTX 没有页面。")
    if complex_pages:
        rendered = render_pptx_pages(data, len(results), complex_pages)
        for number in complex_pages:
            results[number - 1] = (f"第 {number} 页", rendered[number])
    for index, (_, image) in enumerate(results):
        image.info.update(source_pptx=data, source_slide=index)
    return results


def unify_legacy_formula(region):
    """Expose old formula projects in the unified editor without writing on open."""
    if region.get('kind') != 'formula':
        return False
    latex = region.get('latex', '')
    if latex.strip():
        region['text'] = r'\[' + latex + r'\]'
        region['text_format'] = 'inline_math'
    region['kind'] = 'text'
    # Legacy formulas own their complete source box, including overlapping OCR
    # fragments. Keep that ownership after conversion and subsequent saves.
    region['legacy_formula_bounds'] = True
    if region.get('font_id') not in font_catalog():
        fonts = candidate_fonts('中文 English', limit=1) or candidate_fonts('English', limit=1)
        region['font_id'] = fonts[0] if fonts else ''
    if not region.get('enabled', True):
        region['preserve_original'] = True
    else:
        region['score'] = None
        region['fit_status'] = 'edited'
    return True


def validate_regions(regions, width, height):
    if not isinstance(regions, list) or len(regions) > 500:
        raise ValueError("最多支持 500 个文字区域。")
    ids = set()
    for region in regions:
        if not isinstance(region.get("id"), str) or region["id"] in ids:
            raise ValueError("文字区域编号无效或重复。")
        ids.add(region["id"])
        if region.get("kind", "text") not in {"text", "formula"}:
            raise ValueError("未知区域类型。")
        if region.get("kind") == "formula":
            if not isinstance(region.get("latex", ""), str) or len(region.get("latex", "")) > 2048:
                raise ValueError("公式 LaTeX 最多 2048 个字符。")
        text = region.get('text')
        validate_text(text, inline_math=isinstance(text, str) and region_has_inline_math(region))
        if len(region.get("bbox", [])) != 4:
            raise ValueError("无效文字框。")
        values = region["bbox"] + [region.get("x"), region.get("y"), region.get("font_size"), region.get("letter_spacing", 0), region.get("stroke_width", 0)]
        if any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
            raise ValueError("坐标和字号必须是有限数值。")
        bx, by, bw, bh = region["bbox"]
        if bw < 3 or bh < 3 or bw > width * 2 or bh > height * 2:
            raise ValueError("文字框尺寸无效。")
        if not (-width <= region["x"] <= width * 2 and -height <= region["y"] <= height * 2):
            raise ValueError("文字位置超出允许范围。")
        if not 4 <= region["font_size"] <= 1000 or abs(region.get("letter_spacing", 0)) > 300:
            raise ValueError("字号或字距超出允许范围。")
        target = region.get('justify_width')
        if target is not None and (type(target) not in (float, int) or not 0 < target <= 1_000_000):
            raise ValueError("两端对齐宽度无效。")
        if not 0 <= region.get("stroke_width", 0) <= 12:
            raise ValueError("笔画加粗必须在 0–12 像素之间。")
        for key in ("rotation", "source_rotation"):
            value = region.get(key,0)
            if not isinstance(value,(int,float)) or not math.isfinite(value) or not -180 <= value <= 180:
                raise ValueError("旋转角度必须在 -180–180 度之间。")
        if "source_quad" in region:
            quad = region["source_quad"]
            if (not isinstance(quad,list) or len(quad)!=4 or any(not isinstance(p,list) or len(p)!=2 for p in quad)
                or any(not isinstance(v,(int,float)) or not math.isfinite(v) for p in quad for v in p)
                or any(not -width<=p[0]<=width*2 or not -height<=p[1]<=height*2 for p in quad)):
                raise ValueError("原字方向框无效。")
        if region.get("kind") != "formula" and region.get("enabled", True) and region.get("font_id") not in font_catalog():
            raise ValueError("所选字体在本机不可用，请重新选择。")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", region.get("color", "")):
            raise ValueError("无效文字颜色。")
        normalize_style(region)
        validate_colors(region)
        validate_styles(region)
        if region.get("erase_mode", "gradient") not in {"gradient", "inpaint", "none", "solid"}:
            raise ValueError("无效背景修复方式。")
        if region.get("erase_mode") == "solid" and not re.fullmatch(
                r"#[0-9a-fA-F]{6}", str(region.get("erase_color", "#ffffff"))):
            raise ValueError("覆盖底色必须是六位十六进制颜色。")


def _ink_group(region, layout):
    rotation = region.get("rotation", 0)
    turn = f' rotate({rotation} {layout["width"]/2} {layout["height"]/2})' if rotation else ''
    # Ink boxes omit the font's line metrics. Expose the shaped baseline to
    # the canvas without persisting derived data in the editable region.
    baseline = '' if region.get("kind") == "formula" else f' data-baseline="{layout["baseline"]:.5f}"'
    return (f'<g data-region-id="{escape(region["id"], quote=True)}"{baseline} '
            f'transform="translate({region["x"]} {region["y"]}){turn}" '
            f'fill="{region["color"]}" color="{region["color"]}">{layout["body"]}</g>')


def compose_text_region(region: dict, width: int, height: int):
    """Preview a draft change to one visible text layer without rebuilding its background."""
    if not isinstance(region, dict) or not region.get("enabled", True) or region.get("kind", "text") != "text":
        raise ValueError("请选择已启用的文字区域。")
    validate_regions([region], width, height)
    if not region["text"].strip():
        raise ValueError("请选择非空文字。")
    layout = region_layout(region)
    failure = automatic_fit_failure(region, layout)
    if failure:
        raise ValueError(failure)
    return svg_document(width, height, _ink_group(region, layout))


def compose_page(directory: Path, page: dict):
    """Build the exact export SVG in memory; preview must not write project files."""
    source = np.asarray(Image.open(directory / f"{page['id']}.png").convert("RGB"))
    validate_regions(page["regions"], page["width"], page["height"])
    formulas = [r for r in page["regions"] if r.get("kind") == "formula" or r.get('legacy_formula_bounds')]
    enabled, layouts = [], {}
    cover_ids = {r["id"] for r in page["regions"] if r.get("formula_cover") and r.get("erase_mode") == "solid"}
    for region in page["regions"]:
        if not region.get("enabled", True):
            continue
        if region.get("kind") == "formula":
            layout = formula_layout(region.get("latex", ""), region["font_size"], region.get("stroke_width", 0))
        else:
            # Old/manual OCR fragments must not erase or paint over a formula.
            if (region["id"] not in cover_ids and not region.get('legacy_formula_bounds')
                    and any(overlaps(region["bbox"], f["bbox"]) for f in formulas)):
                continue
            if not region["text"].strip():
                enabled.append(region)
                continue
            layout = region_layout(region)
            if automatic_fit_failure(region, layout):
                continue
        layouts[region["id"]] = layout
        enabled.append(region)
    repairs = [r for r in enabled if r.get("erase_mode") != "solid"]
    background = retouch_background(erase_regions(source, repairs), page.get("retouch_strokes", []))
    # Solid covers belong to the source rectangle, even when the new ink moves.
    for r in enabled:
        if r.get("erase_mode") == "solid" and r["id"] not in cover_ids:
            x, y, w, h = r["bbox"]
            left, top = max(0, math.floor(x)), max(0, math.floor(y))
            right = max(0, math.ceil(x + w))
            bottom = max(0, math.ceil(y + h))
            background[top:bottom, left:right] = tuple(bytes.fromhex(r.get("erase_color", "#ffffff")[1:]))
    buf = io.BytesIO()
    Image.fromarray(background).save(buf, format="PNG")
    body = [f'<image width="{page["width"]}" height="{page["height"]}" xlink:href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/>']
    def append_ink(region):
        if region["id"] not in layouts:
            region["ink_width"] = region["ink_height"] = 0
            return
        layout = layouts[region["id"]]
        region["ink_width"] = round(layout["width"], 2)
        region["ink_height"] = round(layout["height"], 2)
        body.append(_ink_group(region, layout))

    for region in enabled:
        if region["id"] not in cover_ids:
            append_ink(region)
    # Explicit preservation restores the complete source crop, even when
    # a neighboring erase mask or manually moved text overlaps it.
    for region in page["regions"]:
        if region.get("enabled") or not (region.get("kind") == "formula" or region.get("preserve_original")):
            continue
        x, y, w, h = region["bbox"]
        x0,y0=max(0,int(x)),max(0,int(y));x1,y1=min(source.shape[1],math.ceil(x+w)),min(source.shape[0],math.ceil(y+h))
        if x1 <= x0 or y1 <= y0:
            continue
        buffer=io.BytesIO();Image.fromarray(source[y0:y1,x0:x1]).save(buffer,format="PNG")
        body.append(f'<image x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" xlink:href="data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"/>')
    # Paint each manual replacement over existing text and protected source crops.
    for region in enabled:
        if region["id"] in cover_ids:
            x, y, w, h = region["bbox"]
            left, top = math.floor(x), math.floor(y)
            width, height = math.ceil(x + w) - left, math.ceil(y + h) - top
            color = region.get("erase_color", "#ffffff")
            body.append(f'<rect x="{left}" y="{top}" width="{width}" height="{height}" fill="{color}"/>')
            append_ink(region)
    return svg_document(page["width"], page["height"], "".join(body))


def render_page(directory: Path, page: dict, *, output_directory: Path | None = None):
    svg = compose_page(directory, page)
    png = bytes(resvg_py.svg_to_bytes(svg_string=svg))
    # Publish both after successful rendering; no half-written output files.
    for suffix, content in [("svg", svg.encode()), ("png", png)]:
        path = (output_directory or directory) / f"{page['id']}-result.{suffix}"
        temp = path.with_suffix(path.suffix + ".tmp")
        temp.write_bytes(content)
        os.replace(temp, path)
    return svg, png


def export_pages(directory: Path, project: dict, *, scope="all", format="pptx", page_id=None, progress=None, text_mode="outlines") -> Path:
    """Export the requested pages using the same renderer as the live preview."""
    if scope not in {"all", "current"} or format not in {"pptx", "svg", "png", "json"}:
        raise ValueError("无效的导出范围或格式。")
    if text_mode not in {'outlines', 'editable'}:
        raise ValueError('无效的 PPT 文字方式。')
    pages = project["pages"] if scope == "all" else [p for p in project["pages"] if p["id"] == page_id]
    if not pages:
        raise ValueError("没有可导出的页面。")
    if format == "json":
        if scope != "all":
            raise ValueError("编辑数据备份必须包含全部页面。")
        return directory / "project.json"
    if format == "pptx":
        return export_vector_pptx(directory, dict(project, pages=pages), progress,
                                  filename="export.pptx" if scope == "all" else "export-page.pptx", text_mode=text_mode)
    if scope == "current":
        if progress:
            progress("正在导出当前页…", 10)
        render_page(directory, pages[0])
        return directory / f"{pages[0]['id']}-result.{format}"
    target = directory / f"export-{format}.zip"
    temp = target.with_suffix(".tmp")
    try:
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as archive:
            for index, page in enumerate(pages, 1):
                if progress:
                    progress(f"导出第 {index}/{len(pages)} 页", (index-1) / len(pages) * 95)
                svg, png = render_page(directory, page)
                archive.writestr(f"{index:03d}.{format}", svg.encode() if format == "svg" else png)
        if progress:
            progress("正在打包 ZIP…", 98)
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return target


def export_vector_pptx(directory: Path, project: dict, progress=None, *, filename="export.pptx", text_mode="outlines") -> Path:
    """Native DrawingML text or outlines over the repaired bitmap background.

    The default retains exact outlines; editable mode uses real text boxes.
    Letterboxing preserves
    aspect ratio for mixed-size pages. All outputs are re-rendered first.
    """
    from pptx import Presentation
    from pptx.util import Inches
    from .ppt_text import add_editable_page
    if text_mode not in {'outlines', 'editable'}:
        raise ValueError('无效的 PPT 文字方式。')
    add_page = add_editable_page if text_mode == 'editable' else add_vector_page
    if not project["pages"]:
        raise ValueError("项目没有页面。")
    presentation = Presentation()
    first = project["pages"][0]
    # PowerPoint accepts 1–56 inches per edge. Preserve poster proportions
    # whenever possible and letterbox only the extreme aspect ratios.
    ratio = first["height"] / first["width"]
    width_inches = 13.333
    if width_inches * ratio > 56:
        width_inches = max(1, 56 / ratio)
    elif width_inches * ratio < 1:
        width_inches = min(56, 1 / ratio)
    presentation.slide_width = Inches(width_inches)
    presentation.slide_height = max(Inches(1), min(Inches(56), int(presentation.slide_width * ratio)))
    for index, page in enumerate(project["pages"]):
        if progress:
            progress(f"导出第 {index+1}/{len(project['pages'])} 页", index / len(project["pages"]) * 95)
        svg, _ = render_page(directory, page)
        scale = min(presentation.slide_width / page["width"], presentation.slide_height / page["height"])
        w, h = int(page["width"] * scale), int(page["height"] * scale)
        slide = presentation.slides.add_slide(presentation.slide_layouts[6])
        if page.get("source_pptx"):
            source_name = page["source_pptx"]
            if not re.fullmatch(r"source-[0-9a-f]{64}\.pptx", source_name):
                raise ValueError("原始 PPT 文件记录无效。")
            copy_notes((directory / source_name).read_bytes(), page["source_slide"], slide, str(index))
        add_page(slide, svg, page, (presentation.slide_width - w) // 2,
                        (presentation.slide_height - h) // 2, w, h)
    if progress:
        progress("正在打包 PPTX…", 98)
    target = directory / filename
    temp = target.with_suffix(".tmp")
    presentation.save(temp)
    os.replace(temp, target)
    return target
