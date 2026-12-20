"""Local PDF rasterization. Yield detached RGB pages to bound peak memory."""
from contextlib import closing
import math
import threading

# PDFium is not thread-safe, even for independent documents.
_lock = threading.Lock()
MAX_PDF_PAGES = 200


def pdf_pages(data, long_side, *, selected=None, expected_count=None):
    import pypdfium2 as pdf

    try:
        with _lock, pdf.PdfDocument(data) as document:
            count = len(document)
            if expected_count is not None and count != expected_count:
                raise ValueError("PPT 转换后页数不一致，已停止导入。")
            if not count or (selected is None and count > MAX_PDF_PAGES):
                raise ValueError(f"PDF 需包含 1 到 {MAX_PDF_PAGES} 页，过长请先拆分。")
            for number in range(1, count+1) if selected is None else selected:
                with closing(document[number-1]) as page:
                    size = page.get_size()
                    if not all(0 < v <= 1e6 and math.isfinite(v) for v in size) or max(size) > 50*min(size):
                        raise ValueError(f"第 {number} 页尺寸异常。")
                    with closing(page.render(scale=long_side / max(size), draw_annots=True)) as bitmap:
                        # to_pil can share the PDFium allocation.
                        image = bitmap.to_pil().convert("RGB")
                yield number, image
    except pdf.PdfiumError as exc:
        raise ValueError("无法读取 PDF，请检查文件是否损坏或有密码保护。") from exc


def pdf_inputs(data, long_side):
    for number, image in pdf_pages(data, long_side):
        yield f"第 {number} 页", image
