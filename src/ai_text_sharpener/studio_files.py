"""Local directory selection and explicit, non-overwriting export copies."""
import errno
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import windows


def default_export_directory(root):
    try:
        saved = json.loads((root / "preferences.json").read_text(encoding="utf-8"))["export_directory"]
        if Path(saved).is_dir():
            return str(Path(saved))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return downloads_directory()


def downloads_directory():
    if os.name == "nt":
        return windows.downloads()
    try:
        selected = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True,
                                  text=True, timeout=2, check=True).stdout.strip()
        if selected and Path(selected).is_dir():
            return selected
    except (OSError, subprocess.SubprocessError):
        pass
    return str(next((p for p in [Path.home()/"下载", Path.home()/"Downloads"] if p.is_dir()), Path.home()))


def _desktop_volumes(*args):
    # The Studio venv need not have GNOME's system Python bindings installed.
    command = ["/usr/bin/python3", "-I", str(Path(__file__).with_name("desktop_volumes.py")), *args]
    result = subprocess.run(command, check=True, capture_output=True, text=True,
                            timeout=60 if args else 3)
    return json.loads(result.stdout)


def _mounted_paths():
    try:
        mounts = Path("/proc/self/mounts").read_text().splitlines()
    except OSError:
        return
    for line in mounts:
        target = line.split()[1]
        if target.startswith(("/run/media/", "/media/", "/mnt/")) or target == "/mnt":
            yield re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), target)


def folder_locations():
    if os.name == "nt":
        return {"home": str(Path.home()), "downloads": downloads_directory(),
                "root": Path.home().anchor, "volumes": windows.volumes()}
    try:
        volumes = _desktop_volumes()
    except (OSError, subprocess.SubprocessError, ValueError):
        volumes = []
    known = {v["path"] for v in volumes}
    for path in _mounted_paths():
        if path not in known and os.access(path, os.R_OK | os.X_OK):
            volumes.append({"name": Path(path).name, "path": path, "id": None})
            known.add(path)
    volumes.sort(key=lambda v: (not v["path"], v["name"].casefold()))
    return {"home": str(Path.home()), "downloads": downloads_directory(), "volumes": volumes}


def mount_folder_volume(volume_id):
    if os.name == "nt":
        raise ValueError("请先在文件资源管理器中连接磁盘。")
    if not isinstance(volume_id, str) or not volume_id or len(volume_id) > 256 or "\0" in volume_id:
        raise ValueError("请选择有效磁盘。")
    try:
        result = _desktop_volumes(volume_id)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise ValueError("无法挂载，请在系统文件管理器中打开该磁盘后刷新。") from exc
    if "error" in result:
        raise ValueError(result["error"])
    return result


def directory_contents(path):
    try:
        directory = Path(path).expanduser().resolve(strict=True)
    except FileNotFoundError as exc:
        raise ValueError("文件夹不存在，请检查路径。") from exc
    if not directory.is_dir():
        raise ValueError("请选择文件夹。")
    folders = []
    with os.scandir(directory) as entries:
        for entry in entries:
            if not entry.name.startswith(".") and entry.is_dir():
                folders.append(entry.name)
    return {"path": str(directory), "separator": os.sep, "parent": str(directory.parent), "home": str(Path.home()),
            "writable": os.access(directory, os.W_OK | os.X_OK),
            "folders": sorted(folders, key=str.casefold)}


def _export_directory(path, protected_root):
    if not isinstance(path, str):
        raise ValueError("请选择保存文件夹。")
    directory = Path(path).expanduser()
    if not directory.is_absolute():
        raise ValueError("保存文件夹需要使用完整路径。")
    try:
        directory = directory.resolve(strict=True)
    except FileNotFoundError as exc:
        raise ValueError("保存文件夹不存在，请重新选择。") from exc
    if not directory.is_dir():
        raise ValueError("保存位置不是文件夹。")
    if directory.is_relative_to(protected_root.resolve()):
        raise ValueError("请选择工作区数据目录以外的文件夹。")
    return directory


def create_export_folder(path, name, protected_root):
    parent = _export_directory(path, protected_root)
    if not isinstance(name, str) or not name.strip():
        raise ValueError("请输入文件夹名称。")
    name = name.strip()
    if name in {".", ".."} or any(c in name for c in "/\\\x00\r\n"):
        raise ValueError("请输入单个文件夹名称，不能包含路径分隔符。")
    if os.name == "nt":
        windows.validate_name(name)
    directory = parent / name
    try:
        directory.mkdir()
    except FileExistsError as exc:
        raise ValueError("已存在同名文件或文件夹，请换个名称。") from exc
    except OSError as exc:
        if exc.errno == errno.ENAMETOOLONG:
            raise ValueError("文件夹名称过长，请缩短后重试。") from exc
        raise
    return directory


def export_destination(data, extension, protected_root):
    directory = _export_directory(data.get("directory") if isinstance(data, dict) else None, protected_root)
    name = data.get("filename", "")
    if (not isinstance(name, str) or not name.strip() or name in {".", ".."}
            or any(c in name for c in '/\\\x00\r\n') or len(name.encode()) > 200):
        raise ValueError("文件名不能为空、超过 200 字节或包含路径分隔符。")
    if not name.lower().endswith("." + extension):
        raise ValueError(f"文件名需要以 .{extension} 结尾。")
    if os.name == "nt":
        windows.validate_name(name)
    return directory / name


def save_export(source, requested, progress=None):
    """Publish a complete copy, adding a number rather than replacing any file."""
    fd, temp = tempfile.mkstemp(prefix=".sharpener-", suffix=".tmp", dir=requested.parent)
    temp = Path(temp)
    try:
        with os.fdopen(fd, "wb") as output, source.open("rb") as input_file:
            shutil.copyfileobj(input_file, output)
        if progress:
            progress("正在保存导出文件…", 99)
        for number in range(10000):
            candidate = requested if number == 0 else requested.with_name(f"{requested.stem} ({number}){requested.suffix}")
            try:
                # Atomic no-clobber publication on the same filesystem.
                if os.name == "nt":
                    # Unlike POSIX rename, Windows rename never replaces an existing file.
                    os.rename(temp, candidate)
                else:
                    os.link(temp, candidate)
                return candidate
            except FileExistsError:
                continue
            except OSError as exc:
                if exc.errno not in {errno.EPERM, errno.EOPNOTSUPP, errno.EXDEV, errno.ENOSYS}:
                    raise
                # FAT/exFAT volumes do not offer hard links. Exclusive creation
                # still prevents overwrites; remove an incomplete copy on error.
                try:
                    output = candidate.open("xb")
                except FileExistsError:
                    continue
                try:
                    with output, temp.open("rb") as input_file:
                        shutil.copyfileobj(input_file, output)
                    return candidate
                except BaseException:
                    candidate.unlink(missing_ok=True)
                    raise
        raise ValueError("同名文件过多，请更改文件名。")
    finally:
        temp.unlink(missing_ok=True)


def remember_directory(root, directory):
    fd, temp = tempfile.mkstemp(dir=root, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump({"export_directory": str(directory)}, output, ensure_ascii=False)
        os.replace(temp, root / "preferences.json")
    finally:
        Path(temp).unlink(missing_ok=True)
