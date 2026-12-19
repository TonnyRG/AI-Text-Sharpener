"""Query GNOME's file-manager volumes with the system Python (optional PyGObject)."""
import json
import sys


def local_volumes(monitor):
    for volume in monitor.get_volumes():
        if volume.get_identifier("class") != "device":
            continue
        mount = volume.get_mount()
        path = mount.get_root().get_path() if mount else None
        if path or (not mount and volume.can_mount() and volume.get_uuid()):
            yield volume, {"name": volume.get_name(), "path": path, "id": volume.get_uuid()}


def open_volume(monitor, volume_id, glib):
    # Resolve only an ID offered by the desktop, never a client-supplied device path.
    for volume, entry in local_volumes(monitor):
        if not volume_id or entry["id"] != volume_id:
            continue
        if entry["path"]:
            return entry
        loop = glib.MainLoop()
        errors = []

        def finished(source, result, *_):
            try:
                source.mount_finish(result)
            except glib.Error as exc:
                errors.append(exc.message)
            finally:
                loop.quit()

        volume.mount(0, None, None, finished)
        loop.run()
        mount = volume.get_mount()
        if mount:
            entry["path"] = mount.get_root().get_path()
            if entry["path"]:
                return entry
        return {"error": errors[0] if errors else "无法挂载，请在系统文件管理器中打开该磁盘。"}
    return {"error": "磁盘已断开或不可用，请刷新磁盘列表。"}


if __name__ == "__main__":
    from gi.repository import Gio, GLib

    monitor = Gio.VolumeMonitor.get()
    if len(sys.argv) == 1:
        print(json.dumps([entry for _, entry in local_volumes(monitor)]))
    else:
        print(json.dumps(open_volume(monitor, sys.argv[1], GLib)))
