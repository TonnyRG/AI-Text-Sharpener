"""Run with the extracted ZIP's interpreter, receiving a public sample PNG."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import urllib.request

from pptx import Presentation
from PIL import Image

from ai_text_sharpener.formula import formula_layout
from ai_text_sharpener.studio import create_server, existing_studio


def exercise(root, source):
    server = create_server(root / "本地工作区", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"

    def request(path, data=None, **headers):
        if data is not None:
            headers["X-Studio-Token"] = boot["token"]
            if not isinstance(data, bytes):
                data = json.dumps(data).encode()
        req = urllib.request.Request(base + "/api/" + path, data, headers)
        with urllib.request.urlopen(req, timeout=90) as response:
            return json.load(response)

    def run(project, kind, **options):
        request("job", dict(project_id=project["id"], page_id=project["pages"][0]["id"],
                            revision=project["revision"], kind=kind, **options))
        server.app.executor.submit(lambda: None).result(timeout=400)
        job = request("job")
        assert job["status"] == "done", job
        return request("project?id=" + project["id"]), job

    try:
        with urllib.request.urlopen(base + "/") as page:
            assert b"app.js" in page.read()
        boot = request("boot")
        assert boot["fonts"]
        assert existing_studio(server.server_port)
        pdf = io.BytesIO()
        Image.new("RGB", (160, 90), "white").save(pdf, "PDF", save_all=True,
            append_images=[Image.new("RGB", (90, 160), "blue")])
        imported = request("import", pdf.getvalue(), **{"X-Filename": "poster.pdf"})
        assert [(p["width"], p["height"]) for p in imported["pages"]] == [(3200, 1800), (1800, 3200)]
        places = request("folders/locations", {})
        if os.name == "nt":
            assert places["volumes"] and places["root"].endswith(":\\")
        assert "path" in formula_layout(r"\frac{a}{b}", 32)["body"]
        ppt = Presentation()
        slide = ppt.slides.add_slide(ppt.slide_layouts[6])
        ppt.slide_height = int(ppt.slide_width * 9 / 16)
        slide.shapes.add_picture(str(source), 0, 0, ppt.slide_width, ppt.slide_height)
        buf = io.BytesIO()
        ppt.save(buf)
        project = request("import", buf.getvalue(), **{"X-Filename": "DNA.pptx"})
        project, _ = run(project, "analyze")
        regions = project["pages"][0]["regions"]
        line = next(r for r in regions if r["enabled"] and "NMR" in r["text"])
        line.update(text="Editable NMR", fit_status="edited", color_mode="single")
        project = request("save", project)
        export = request("folders/create", {"path": str(root), "name": "导出 文件"})
        dest = dict(directory=export["path"], filename="测试.pptx")
        original = Path(dest["directory"]) / dest["filename"]
        original.write_bytes(b"keep")
        project, job = run(project, "export", text_mode="editable", destination=dest)
        saved = Path(job["saved_path"])
        assert saved.name == "测试 (1).pptx" and original.read_bytes() == b"keep"
        assert saved.parent == Path(job["saved_directory"])
        texts = [s.text for s in Presentation(saved).slides[0].shapes if s.has_text_frame]
        assert "Editable NMR" in texts, texts
        assert job["editable"]["textboxes"] == len([t for t in texts if t])
        assert job["editable"]["fonts"]
        _, samples = run(project, "export", format="samples", destination=dict(
            directory=export["path"], filename="samples.zip"))
        assert samples["samples"] >= 1 and Path(samples["saved_path"]).is_file()
        print(f"Fonts: {len(boot['fonts'])}, OCR regions: {len(regions)}, native boxes: {len(texts)}")
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
        server.app.executor.shutdown()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        exercise(Path(temp), Path(sys.argv[1]))
