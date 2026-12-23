"""Live selection changes must match export without rendering the entire slide."""
from copy import deepcopy
import json
import threading
import urllib.error
import urllib.request
from xml.etree import ElementTree as ET

import pytest
from PIL import Image

from ai_text_sharpener.studio import create_server
from ai_text_sharpener.studio_project import compose_page
from ai_text_sharpener.typography import candidate_fonts


def test_draft_region_matches_page_ink_without_using_background_or_saving(tmp_path):
    fonts = candidate_fonts("Alpha Beta", limit=2)
    if not fonts:
        pytest.skip("No suitable fonts")
    server = create_server(tmp_path, 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        store = server.app.store
        project = store.create("draft")
        store.add_images(project, [("slide", Image.new("RGB", (640, 200), "white"))])
        page = project["pages"][0]
        region = dict(id="r&1", text="Alpha Beta", enabled=True, bbox=[10, 10, 300, 50],
                      font_id=fonts[0], font_size=32, letter_spacing=1, color="#123456",
                      x=21, y=20, rotation=13, fit_status="edited")
        page["regions"] = [region]
        store.save(project)
        directory = store.directory(project["id"])
        before = (directory / "project.json").read_bytes()
        draft = dict(region, style_text=region["text"], color_mode="multi", color_text=region["text"],
                     color_runs=[dict(start=6, end=10, color="#bb3311")],
                     style_runs=[dict(start=6, end=10, font_size=56, font_id=fonts[-1],
                                      stroke_width=.6, letter_spacing=3)])
        full = ET.fromstring(compose_page(directory, dict(page, regions=[deepcopy(draft)])))
        expected = full.find("*[@data-region-id]")
        assert expected is not None and "#bb3311" in ET.tostring(expected, encoding="unicode")
        # No background image is needed for a single text group.
        (directory / f"{page['id']}.png").unlink()
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def preview(candidate, page_id=page["id"]):
            body = dict(project_id=project["id"], page_id=page_id, region=candidate)
            request = urllib.request.Request(
                f"http://127.0.0.1:{server.server_port}/api/preview-region",
                data=json.dumps(body).encode(), headers={"X-Studio-Token": server.app.token})
            with opener.open(request, timeout=10) as response:
                return ET.fromstring(json.load(response)["svg"])

        result = preview(draft)
        assert len(result) == 1 and ET.tostring(result[0]) == ET.tostring(expected)
        for invalid in (dict(draft, enabled=False), dict(draft, kind="formula"),
                        dict(draft, style_runs=[dict(start=0, end=4, font_size=0)]),
                        dict(draft, style_runs=[dict(start=0, end=4, font_id="missing")])):
            with pytest.raises(urllib.error.HTTPError) as error:
                preview(invalid)
            assert error.value.code == 400
        with pytest.raises(urllib.error.HTTPError) as error:
            preview(draft, page_id="missing")
        assert error.value.code == 400
        assert (directory / "project.json").read_bytes() == before
        assert not list(directory.glob("*-result.*"))
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
        server.app.executor.shutdown()
