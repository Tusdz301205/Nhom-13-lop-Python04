"""Smoke-test our Windows ZIP with a fresh per-run profile and no Python on PATH."""
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zipfile import ZipFile


def windows_for(pid):
    found = []
    u = ctypes.windll.user32
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.IsWindowVisible.argtypes = [wintypes.HWND]
    u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]

    @callback_type
    def visit(hwnd, _unused):
        owner = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and u.IsWindowVisible(hwnd):
            buffer = ctypes.create_unicode_buffer(500)
            u.GetWindowTextW(hwnd, buffer, len(buffer))
            if buffer.value:
                found.append(buffer.value)
        return True

    u.EnumWindows(visit, 0)
    return found


def unpack(archive, target):
    with ZipFile(archive) as z:
        for entry in z.infolist():
            if not (target / entry.filename).resolve().is_relative_to(target):
                raise ValueError("Unexpected archive entry outside the extraction folder.")
        z.extractall(target)


def run_case(exe, flags, env, cwd, store):
    with subprocess.Popen([str(exe), *flags], cwd=cwd, env=env) as proc:
        try:
            deadline = time.monotonic() + 45
            titles = []
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f"Application exited early: {proc.returncode}")
                titles = windows_for(proc.pid)
                if any("Quản lý Tour và Lịch trình Du lịch" in title for title in titles) and store.is_file():
                    break
                time.sleep(0.2)
            else:
                raise RuntimeError(f"Startup timed out. Visible windows: {titles!r}; store exists: {store.is_file()}")
            with store.open(encoding="utf-8-sig") as file:
                state = json.load(file)
            if not state.get("tours"):
                raise RuntimeError("The packaged app did not initialize its catalog.")
            return {"window": next(t for t in titles if "Quản lý Tour và Lịch trình Du lịch" in t),
                    "tours": len(state["tours"]), "departures": len(state.get("departures", {})),
                    "bookings": len(state.get("bookings", {}))}
        finally:
            # This disposable instance is idle at sign-in. Never close another window or process.
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("This smoke test requires Windows with a desktop session.")
    archive = args.archive.resolve(strict=True)
    metadata = json.loads((archive.parent / "build-info.json").read_text(encoding="utf8"))
    with archive.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != metadata["archive_sha256"]:
            raise ValueError("The archive does not match the build manifest.")
    run = archive.parent / ("smoke-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    run.mkdir(exist_ok=False)
    result = {"ok": False, "archive_sha256": metadata["archive_sha256"],
              "scope": "Same Windows host; relocated ZIP, fresh profile and working directory; no Python on PATH."}
    try:
        relocated = run / "Giải nén thử"
        relocated.mkdir()
        unpack(archive, relocated)
        exe = relocated / "QuanLyTour" / "QuanLyTour.exe"
        before = {p.relative_to(relocated) for p in relocated.rglob("*")}
        cwd = run / "empty-cwd"
        cwd.mkdir()
        win = Path(os.environ["SystemRoot"])
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "TCL_", "TK_", "_PYI", "VIRTUAL_ENV"))}
        profile = run / "profile"
        local, roaming, temp = profile / "AppData" / "Local", profile / "AppData" / "Roaming", run / "temp"
        for folder in (local, roaming, temp):
            folder.mkdir(parents=True)
        env.update(PATH=os.pathsep.join(map(str, (win / "System32", win))), LOCALAPPDATA=str(local),
                   APPDATA=str(roaming), USERPROFILE=str(profile), TEMP=str(temp), TMP=str(temp))
        apphome = local / "Nhom13" / "QuanLyTour"
        default_store = apphome / "data" / "tours.json"
        sample_store = apphome / "demo-data" / "tours.json"
        result["default"] = run_case(exe, [], env, cwd, default_store)
        if result["default"]["departures"] != 0:
            raise ValueError("First-launch catalog unexpectedly contained operational departures.")
        original = default_store.read_bytes()
        result["demo"] = run_case(exe, ["--demo"], env, cwd, sample_store)
        if not result["demo"]["departures"] or default_store.read_bytes() != original:
            raise ValueError("Demo not isolated or did not create example departures.")
        custom = run / "custom-profile"
        result["explicit_data_dir"] = run_case(exe, ["--data-dir", str(custom)], env, cwd, custom / "tours.json")
        if before != {p.relative_to(relocated) for p in relocated.rglob("*")}:
            raise ValueError("Launch created or removed files inside the distributed bundle.")
        result["ok"] = True
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        output = run / "smoke-result.json"
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
        print(output, flush=True)
        print(json.dumps(result, ensure_ascii=True), flush=True)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
