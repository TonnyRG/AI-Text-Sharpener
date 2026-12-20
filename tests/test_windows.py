"""Exercise the Windows adapters without changing the host platform."""
from pathlib import Path
from types import SimpleNamespace

import pytest
from fontTools.ttLib import TTCollection, TTFont

from ai_text_sharpener import locations, studio_files, windows
from ai_text_sharpener.typography import candidate_fonts, font_catalog


def test_windows_catalog_reads_collections_and_skips_broken_fonts(tmp_path, monkeypatch):
    catalog = font_catalog()
    ids = candidate_fonts("Text")
    if not ids:
        pytest.skip("Needs a local test font")
    entry = catalog[ids[0]]
    collection = TTCollection()
    with TTFont(entry["path"], fontNumber=entry["index"]) as font:
        font["name"].setName("测试字体", 1, 3, 1, 0x804)
        collection.fonts = [font, font]
        collection.save(tmp_path / "测试.TTC")
    (tmp_path / "bad.ttf").write_bytes(b"broken")
    monkeypatch.setattr(windows, "system_font_dirs", lambda: [tmp_path])
    faces = list(windows.font_faces())
    assert [f[1] for f in faces] == [0, 1]
    assert all("测试字体" in aliases for _, _, aliases, _ in faces)


def test_windows_drive_roots_and_profile(tmp_path, monkeypatch):
    kernel = SimpleNamespace(GetLogicalDrives=lambda: 0b10100)
    monkeypatch.setattr(windows.ctypes, "windll", SimpleNamespace(kernel32=kernel), raising=False)
    assert [v["path"] for v in windows.volumes()] == ["C:\\", "E:\\"]
    profile = tmp_path / "我的资料"
    monkeypatch.setattr(locations, "os", SimpleNamespace(name="nt", environ={"LOCALAPPDATA": profile}))
    assert locations.data_root() == profile / "ai-text-sharpener"


@pytest.mark.parametrize("name", ["com1.txt", "a:b", "prn", "abc.", "x?", "one|two", "CON.pptx"])
def test_windows_reserved_names(name):
    with pytest.raises(ValueError):
        windows.validate_name(name)
    windows.validate_name("课件 第1版.pptx")


def test_windows_non_overwriting_export(tmp_path, monkeypatch):
    target = tmp_path / "演示.pptx"
    source = tmp_path / "source"
    source.write_bytes(b"new")
    target.write_bytes(b"existing")

    def rename(a, b):
        if b.exists():
            raise FileExistsError()
        Path(a).rename(b)

    monkeypatch.setattr(studio_files, "os", SimpleNamespace(name="nt", rename=rename,
                                                         fdopen=studio_files.os.fdopen))
    saved = studio_files.save_export(source, target)
    assert saved.name == "演示 (1).pptx"
    assert target.read_bytes() == b"existing" and saved.read_bytes() == b"new"
