"""Windows adapters. Kept importable on Linux for font and path tests."""
from __future__ import annotations

import ctypes
import logging
import os
from pathlib import Path, PureWindowsPath
import re

from fontTools.ttLib import TTCollection, TTFont

from .fonts import system_font_dirs


def _metadata(font):
    if "name" not in font or not any(table in font for table in ("glyf", "CFF ", "CFF2")):
        return None
    names = font["name"]
    family = names.getBestFamilyName()
    if not family:
        return None
    aliases = [family]
    for entry in names.names:
        if entry.nameID in (1, 16, 21):
            try:
                alias = entry.toUnicode().strip()
            except UnicodeError:
                continue
            if alias and alias not in aliases:
                aliases.append(alias)
    return aliases, names.getBestSubFamilyName() or "Regular"


def font_faces():
    """Read system and per-user fonts, preserving each TTC face and localized family."""
    for directory in system_font_dirs():
        try:
            paths = sorted(directory.iterdir())
        except OSError:
            continue
        for path in paths:
            ext = path.suffix.lower()
            if ext not in {".ttf", ".otf", ".ttc", ".otc"}:
                continue
            try:
                with path.open("rb") as stream:
                    faces = (TTCollection(stream, lazy=True).fonts if ext in {".ttc", ".otc"}
                             else [TTFont(stream, lazy=True)])
                    for index, face in enumerate(faces):
                        info = _metadata(face)
                        if info:
                            yield str(path), index, *info
            except Exception:
                # A damaged third-party font must not block the entire boot response.
                logging.warning("Cannot read installed font %s", path, exc_info=True)


def volumes():
    mask = ctypes.windll.kernel32.GetLogicalDrives()
    return [{"name": f"{letter}:", "path": f"{letter}:\\", "id": None}
            for i, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ") if mask & (1 << i)]


def downloads():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
            value, _ = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")
        path = Path(os.path.expandvars(value))
        if path.is_dir():
            return str(path)
    except OSError:
        pass
    return str(Path.home() / "Downloads" if (Path.home() / "Downloads").is_dir() else Path.home())


def validate_name(name):
    if (re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or name.endswith((" ", "."))
            or (os.path.isreserved(name) if hasattr(os.path, "isreserved")
                else PureWindowsPath(name).is_reserved())):
        raise ValueError("名称包含 Windows 不允许的字符或保留名。")
