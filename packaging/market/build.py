"""Build the three market beta artifacts from an explicit set of committed inputs."""
import argparse
import hashlib
from importlib.metadata import distribution
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
TAG = "v0.2.0-beta.1"
ANDROID_TAG = "v0.3.0-beta.1"
NAME = "DragonHydra-Market-" + TAG
MODULES = ("cli.py", "calculations.py", "movement.py", "evidence.py", "viewer.py",
           "viewer.css", "viewer.js", "fixtures/market-day.csv")


def run(*args, cwd=None):
    subprocess.run(list(map(str, args)), cwd=cwd, check=True)


def stage(commit, work, workspace=False):
    def copy(rel, dest):
        body = subprocess.check_output(["git", "show", f"{commit}:{rel}"], cwd=ROOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(body)

    package = work / "dragonhydra_market"
    runtime = package / "runtime"
    for name in MODULES:
        copy("research/markets/" + name, runtime / name)
    for name in ("instruments.py", "kernel.py"):
        copy(name, runtime / name)
    (runtime / "DISTRIBUTION.json").write_text(json.dumps(dict(commit=commit, tag=ANDROID_TAG if workspace else TAG)), encoding="utf-8")
    copy("packaging/market/package_entry.py", package / "__init__.py")
    (package / "__main__.py").write_bytes(b"from . import run\nraise SystemExit(run())\n")
    copy("packaging/market/pyproject.toml", work / "pyproject.toml")
    for name in ("MarketActivity.java", "AndroidManifest.xml", "Sign-Beta.ps1"):
        copy("packaging/market/android/" + name, work / "android" / name)
    if workspace:
        android = work / "android"
        for name in ("WorkspaceActivity.java", "WorkspaceHtml.java", "MarketReport.java", "MarketMath.java",
                     "Observation.java", "OddsImport.java", "MarketStore.java"):
            copy("packaging/market/android/" + name, android / name)
        for locale in ("values", "values-ro", "values-de"):
            rel = f"res/{locale}/strings.xml"
            copy("packaging/market/android/" + rel, android / rel)
        copy("packaging/market/android/WorkspaceManifest.xml", android / "AndroidManifest.xml")
    return runtime


def windows(runtime, work, out):
    if sys.maxsize <= 2**32:
        raise ValueError("use an x64 CPython build environment for the Windows x64 artifact")
    pyinstaller = distribution("pyinstaller")
    license_path = next(f for f in pyinstaller.files if str(f).endswith("/licenses/COPYING.txt"))
    assets = [(runtime / name, ".") for name in ("DISTRIBUTION.json", "viewer.css", "viewer.js")]
    assets.extend([(runtime / "fixtures/market-day.csv", "fixtures"),
                   (Path(sys.base_prefix) / "LICENSE.txt", "licenses/CPython"),
                   (pyinstaller.locate_file(license_path), "licenses/PyInstaller")])
    opts = [v for path, dest in assets for v in ("--add-data", f"{path}:{dest}")]
    run(sys.executable, "-I", "-m", "PyInstaller", "--onefile", "--noupx", "--log-level", "WARN",
        "--python-option", "X utf8", "--name", NAME + "-windows-x64", "--distpath", out,
        "--paths", runtime, *opts, runtime / "cli.py", cwd=work)


def android(runtime, work, out, sdk, workspace=False):
    tools = sdk / "build-tools/36.0.0"
    platform = sdk / "platforms/android-36/android.jar"
    src = work / "android"
    assets = src / "assets"
    assets.mkdir()
    panels = {"overview": [], "early": ["--match", "harbour-vale", "--as-of", "2026-03-14T10:00:00Z"],
              "scenario": ["--match", "harbour-vale", "--rates", "1.4", "1.1", "--rho", "-0.05",
                           "--entry-at", "2026-03-14T10:00:00Z"]}
    for name, options in panels.items():
        run(sys.executable, "-I", "-B", "-X", "utf8", runtime / "cli.py", "explore", *options,
            "--output", assets / (name + ".html"))
    shutil.copyfile(runtime / "DISTRIBUTION.json", assets / "DISTRIBUTION.json")
    resource_args = []
    if workspace:
        shutil.copyfile(runtime / "fixtures/market-day.csv", assets / "market-day.csv")
        generated = src / "generated"
        generated.mkdir()
        run(tools / "aapt2.exe", "compile", "--dir", src / "res", "-o", src / "resources.zip")
        resource_args = ["--java", generated, src / "resources.zip"]
    run(tools / "aapt2.exe", "link", "-I", platform, "--manifest", src / "AndroidManifest.xml",
        "-A", assets, "-o", src / "base.apk", *resource_args)
    classes = src / "classes"
    classes.mkdir()
    run("javac", "-encoding", "UTF-8", "--release", "8", "-classpath", platform,
        "-d", classes, *sorted(src.rglob("*.java")))
    dex = src / "dex"
    dex.mkdir()
    run("java", "-cp", tools / "lib/d8.jar", "com.android.tools.r8.D8", "--min-api", "24",
        "--lib", platform, "--output", dex, *sorted(classes.rglob("*.class")))
    with ZipFile(src / "base.apk", "a", compression=ZIP_DEFLATED) as apk:
        apk.write(dex / "classes.dex", "classes.dex")
    run(tools / "zipalign.exe", "4", src / "base.apk", src / "aligned.apk")
    name = "DragonHydra-Market-" + ANDROID_TAG + "-android-universal.apk" if workspace else NAME + "-android-universal.apk"
    run("pwsh", "-NoProfile", "-File", src / "Sign-Beta.ps1", "-InputApk", src / "aligned.apk",
        "-OutputApk", out / name, "-SignerJar", tools / "lib/apksigner.jar")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--android-only", action="store_true", help="build the v0.3.0-beta.1 computational workspace")
    parser.add_argument("--sdk", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "Android/Sdk")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("use an empty release output directory")
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    run("git", "diff", "--quiet", "HEAD", "--", "packaging/market", cwd=ROOT)
    with tempfile.TemporaryDirectory(prefix="dragonhydra-build-") as name:
        work = Path(name)
        runtime = stage(commit, work, args.android_only)
        if not args.android_only:
            run(sys.executable, "-I", "-m", "pip", "--disable-pip-version-check", "wheel", "--no-build-isolation",
                "--no-index", "--no-deps", "--wheel-dir", out, work)
            windows(runtime, work, out)
        android(runtime, work, out, args.sdk, args.android_only)
    files = sorted(out.iterdir())
    if sorted(p.suffix for p in files) != ([".apk"] if args.android_only else [".apk", ".exe", ".whl"]):
        raise ValueError("unexpected release output set")
    lines = [hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name for p in files]
    (out / "SHA256SUMS.txt").write_bytes(("\n".join(lines) + "\n").encode())


if __name__ == "__main__":
    main()
