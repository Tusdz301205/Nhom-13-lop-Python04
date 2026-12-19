"""Build a Windows folder or standalone executable from source and bundled resources."""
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
RESOURCES = {
    "catalog/tours.json": "catalog",
    "catalog/references.json": "catalog",
    "examples/tours.json": "examples",
    "gui/assets/travel": "gui/assets/travel",
}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def standalone_manifest(exe, output, env):
    # Use the build interpreter and the same PyInstaller version that wrote the EXE.
    inspect_archive = (
        "import json,sys; from PyInstaller.archive.readers import CArchiveReader; "
        "print(json.dumps(list(CArchiveReader(sys.argv[1]).toc)))"
    )
    members = subprocess.check_output([sys.executable, "-B", "-c", inspect_archive, str(exe)],
                                      cwd=ROOT, env=env, encoding="utf8")
    bundled = {name.replace("\\", "/") for name in json.loads(members)}
    travel = ROOT / "gui/assets/travel"
    assets = {path.relative_to(ROOT).as_posix() for path in travel.rglob("*") if path.is_file()}
    required = (set(RESOURCES) - {"gui/assets/travel"}) | assets
    if missing := required - bundled:
        raise RuntimeError(f"Missing standalone resources: {sorted(missing)}")
    if any(name.partition("/")[0] in {"data", ".git", ".report-qa", "accounts.json", "tours.json"}
           for name in bundled):
        raise RuntimeError("Unexpected operational files in the standalone executable.")
    return {"python": sys.version, "format": "onefile", "exe": str(exe.relative_to(output)),
            "exe_bytes": exe.stat().st_size, "exe_sha256": sha256(exe),
            "bundled_assets": sorted(assets)}


def write_manifest(output, info):
    (output / "build-info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(info, ensure_ascii=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tools-dir", type=Path, help="Optional directory populated by pip --target")
    parser.add_argument("--onefile", action="store_true", help="Build a single EXE with the resources embedded")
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
    mode = "--onefile" if args.onefile else "--onedir"
    cmd = [sys.executable, "-B", "-m", "PyInstaller", "--name", NAME, mode, "--windowed",
           "--noupx", "--distpath", str(output / "dist"), "--workpath", str(output / "work"),
           "--specpath", str(output), "--paths", str(ROOT), "--hidden-import", "babel.numbers",
           "--collect-data", "babel", "--collect-data", "ttkbootstrap"]
    for source, destination in RESOURCES.items():
        cmd.extend(["--add-data", f"{ROOT / source}:{destination}"])
    cmd.append(str(ROOT / "main.py"))
    print("Build:", output, flush=True)
    with (output / "build.log").open("wb") as log:
        result = subprocess.run(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        print("Build failed; inspect", output / "build.log", file=sys.stderr)
        return result.returncode
    if args.onefile:
        exe = output / "dist" / (NAME + ".exe")
        write_manifest(output, standalone_manifest(exe, output, env))
        return 0
    folder = output / "dist" / NAME
    exe = folder / (NAME + ".exe")
    internal = folder / "_internal"
    for required in ("catalog/tours.json", "catalog/references.json", "examples/tours.json",
                     "gui/assets/travel/credits.json", "gui/assets/travel/CREDITS.md",
                     "gui/assets/travel/halong-poster.png"):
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
    write_manifest(output, info)
    return 0


if __name__ == "__main__":
    sys.exit(main())
