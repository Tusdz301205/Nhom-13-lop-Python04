"""Smoke-test the Windows release with a fresh profile and no Python on PATH."""
import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from zipfile import ZipFile


def windows_for(pid, exe):
    found = []
    u = ctypes.windll.user32
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    u.IsWindowVisible.argtypes = [wintypes.HWND]
    u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    u.EnumWindows.argtypes = [callback_type, wintypes.LPARAM]
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD),
    ]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]

    def has_expected_path(owner):
        # Onefile starts a child process from the same copied executable.
        handle = kernel.OpenProcess(0x1000, False, owner)
        if not handle:
            return False
        try:
            buffer = ctypes.create_unicode_buffer(32768)
            size = wintypes.DWORD(len(buffer))
            return (kernel.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size))
                    and Path(buffer.value) == exe)
        finally:
            kernel.CloseHandle(handle)

    @callback_type
    def visit(hwnd, _unused):
        owner = wintypes.DWORD()
        u.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if u.IsWindowVisible(hwnd) and (owner.value == pid or has_expected_path(owner.value)):
            buffer = ctypes.create_unicode_buffer(500)
            u.GetWindowTextW(hwnd, buffer, len(buffer))
            if buffer.value:
                found.append((owner.value, buffer.value))
        return True

    u.EnumWindows(visit, 0)
    return found


def unpack(archive, target):
    with ZipFile(archive) as z:
        for entry in z.infolist():
            if not (target / entry.filename).resolve().is_relative_to(target):
                raise ValueError("Unexpected archive entry outside the extraction folder.")
        z.extractall(target)


def stop_window_process(pid):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x0001, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not kernel.TerminateProcess(handle, 0):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        kernel.CloseHandle(handle)


def run_case(exe, flags, env, cwd, store):
    with subprocess.Popen([str(exe), *flags], cwd=cwd, env=env) as proc:
        app_pid = None
        try:
            deadline = time.monotonic() + 45
            windows = []
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError(f"Application exited early: {proc.returncode}")
                windows = windows_for(proc.pid, exe)
                match = next(((pid, title) for pid, title in windows if title.startswith("TourDesk")), None)
                if match and store.is_file():
                    app_pid, title = match
                    break
                time.sleep(0.2)
            else:
                raise RuntimeError(f"Startup timed out. Visible windows: {windows!r}; store exists: {store.is_file()}")
            with store.open(encoding="utf-8-sig") as file:
                state = json.load(file)
            if not state.get("tours"):
                raise RuntimeError("The packaged app did not initialize its catalog.")
            return {"window": title,
                    "tours": len(state["tours"]), "departures": len(state.get("departures", {})),
                    "bookings": len(state.get("bookings", {}))}
        finally:
            if proc.poll() is None:
                try:
                    if app_pid is not None and app_pid != proc.pid:
                        # Let the onefile launcher remove its temporary resources.
                        stop_window_process(app_pid)
                        proc.wait(timeout=15)
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path, help="Path to the release ZIP or standalone EXE")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("This smoke test requires Windows with a desktop session.")
    package = args.package.resolve(strict=True)
    standalone = package.suffix.lower() == ".exe"
    release = package.parent.parent if standalone else package.parent
    metadata = json.loads((release / "build-info.json").read_text(encoding="utf8"))
    digest_key = "exe_sha256" if standalone else "archive_sha256"
    with package.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != metadata[digest_key]:
            raise ValueError("The package does not match the build manifest.")
    run = release / ("smoke-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    run.mkdir(exist_ok=False)
    result = {"ok": False, digest_key: metadata[digest_key],
              "scope": "Same Windows host, relocated package, fresh profile and working directory, no Python on PATH."}
    try:
        relocated = run / "Giải nén thử"
        relocated.mkdir()
        if standalone:
            exe = relocated / package.name
            shutil.copy2(package, exe)
        else:
            unpack(package, relocated)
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
