"""Verify a named device's installed APK and compare its ART calculations with Python-generated vectors."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parent))
from vectors import build, ROOT


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--apk", type=Path, required=True)
    p.add_argument("--serial", required=True)
    p.add_argument("--sdk", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "Android/Sdk")
    args = p.parse_args()
    sdk = args.sdk
    jar = sdk / "platforms/android-36/android.jar"
    adb = [sdk / "platform-tools/adb.exe", "-s", args.serial]
    android = ROOT / "packaging/market/android"
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        installed = subprocess.check_output(adb + ["shell", "pm", "path", "org.dragonhydra.market"], text=True).strip()
        if not installed.startswith("package:/") or "\n" in installed:
            raise RuntimeError("Install the single release APK before running the device check")
        installed = installed.removeprefix("package:")
        subprocess.run(adb + ["pull", installed, work / "installed.apk"], check=True)
        if (work / "installed.apk").read_bytes() != args.apk.read_bytes():
            raise ValueError("Installed APK differs from the release under test")
        for folder in ("deps", "checks"):
            (work / folder).mkdir()
        subprocess.run(["javac", "-encoding", "UTF-8", "--release", "8", "-classpath", jar, "-d", work / "deps",
                        *(android / f for f in ("Observation.java","OddsImport.java","MarketMath.java"))], check=True)
        subprocess.run(["javac", "--release", "8", "-encoding", "UTF-8", "-classpath", os.pathsep.join(map(str,[work/"deps",jar])),
                        "-d", work/"checks", android/"tests/ReferenceChecks.java"], check=True)
        subprocess.run(["java", "-cp", sdk/"build-tools/36.0.0/lib/d8.jar", "com.android.tools.r8.D8", "--min-api","24",
                        "--lib",jar,"--output",work/"tests.jar",*sorted((work/"checks").rglob("*.class"))],check=True)
        matrix = json.dumps(build(), allow_nan=False, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode()
        (work/"vectors.json").write_bytes(matrix)
        label = "dhr003-" + uuid.uuid4().hex
        remote = "/data/local/tmp/" + label
        try:
            for name in ("tests.jar", "vectors.json"):
                subprocess.run(adb + ["push",work/name,remote+"-"+name],check=True)
            subprocess.run(adb+["shell","chmod","444",remote+"-tests.jar"],check=True)
            subprocess.run(adb+["shell",f"CLASSPATH={installed}:{remote}-tests.jar app_process /system/bin "
                                f"org.dragonhydra.market.ReferenceChecks {remote}-vectors.json"],check=True)
        finally:
            subprocess.run(adb+["shell","rm","-f",remote+"-tests.jar",remote+"-vectors.json"],check=False)
        print("Python vectors SHA-256",hashlib.sha256(matrix).hexdigest())

if __name__=="__main__":
    main()
