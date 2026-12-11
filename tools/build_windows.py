"""Builds an isolated Windows onedir release; never reads the operational data folder."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
NAME = "QuanLyTour"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools-dir", type=Path, help="Optional directory populated by pip --target")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("Build this release on Windows with Python 3.12 and Tk.")
    output = ROOT / ".report-qa" / "windows-release" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               PYINSTALLER_CONFIG_DIR=str(output / "cache"))
    # Headless build services may omit Windows profile variables. Keep tools' caches isolated.
    profile = output / "build-profile"
    for key, folder in (("USERPROFILE", profile), ("APPDATA", profile / "Roaming"),
                        ("LOCALAPPDATA", profile / "Local")):
        folder.mkdir(parents=True, exist_ok=True)
        env[key] = str(folder)
    if args.tools_dir:
        tools_dir = args.tools_dir.resolve(strict=True)
        if not (tools_dir / "PyInstaller" / "__init__.py").is_file():
            parser.error("--tools-dir does not contain PyInstaller")
        env["PYTHONPATH"] = str(tools_dir)
    cmd = [sys.executable, "-B", "-m", "PyInstaller", "--name", NAME, "--onedir", "--windowed",
           "--noupx", "--distpath", str(output / "dist"), "--workpath", str(output / "work"),
           "--specpath", str(output), "--paths", str(ROOT), "--hidden-import", "babel.numbers",
           "--collect-data", "babel", "--collect-data", "ttkbootstrap"]
    for source, destination in (("catalog/tours.json", "catalog"), ("catalog/references.json", "catalog"),
                                ("examples/tours.json", "examples"), ("gui/assets/travel", "gui/assets/travel")):
        cmd.extend(["--add-data", f"{ROOT / source}:{destination}"])
    cmd.append(str(ROOT / "main.py"))
    print("Build:", output, flush=True)
    with (output / "build.log").open("wb") as log:
        result = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        print("Build failed; inspect", output / "build.log", file=sys.stderr)
        return result.returncode
    folder = output / "dist" / NAME
    exe = folder / (NAME + ".exe")
    internal = folder / "_internal"
    for required in ("catalog/tours.json", "catalog/references.json", "examples/tours.json",
                     "gui/assets/travel/credits.json", "gui/assets/travel/CREDITS.md"):
        if not (internal / required).is_file():
            raise RuntimeError("Missing bundled resource: " + required)
    photos = sorted((internal / "gui/assets/travel").glob("*.jpg"))
    if {p.name for p in photos} != {p.name for p in (ROOT / "gui/assets/travel").glob("*.jpg")} or not photos:
        raise RuntimeError("Bundled photo set differs from the project assets.")
    if any((internal / path).exists() for path in ("data", "accounts.json", "tours.json", ".git", ".report-qa")):
        raise RuntimeError("Unexpected operational files in bundle.")
    shutil.copyfile(ROOT / "docs/HUONG_DAN_DONG_GOI.md", folder / "HUONG_DAN.md")
    archive = output / (NAME + "-Windows.zip")
    with ZipFile(archive, "x", compression=ZIP_DEFLATED, compresslevel=6) as zip_file:
        for item in sorted(folder.rglob("*")):
            if item.is_file():
                zip_file.write(item, arcname=item.relative_to(folder.parent))
    info = {"python": sys.version, "exe": str(exe.relative_to(output)), "exe_sha256": sha256(exe),
            "archive": archive.name, "archive_bytes": archive.stat().st_size, "archive_sha256": sha256(archive),
            "bundled_photos": [p.name for p in photos]}
    (output / "build-info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(info, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
