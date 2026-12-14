"""Portable CPU verification. Each group runs in a fresh isolated Python process."""
from datetime import datetime, timezone
import importlib
import io
import json
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GROUPS = {
    "Disagreement experiment": ("tests", ("test_science",)),
    "Bundesliga holdout": ("research/bundesliga", ("test_research",)),
    "Dynamic Probability Lab": ("research/dpal", ("test_lab", "test_analysis")),
    "Prospective ledger": ("research/pfo", ("test_pfo",)),
    "Market editions and comparisons": ("research/markets", ("test_markets",)),
}


def offline_guard(scratch):
    protected = { (ROOT / p).resolve().as_uri() for p in
                  ("research/pfo/live/observatory.sqlite3", "research/bundesliga/v1/experiment.sqlite3") }

    def audit(event, args):
        if event.startswith("socket.") or event in ("subprocess.Popen", "os.system", "os.posix_spawn"):
            raise PermissionError("offline verification worker cannot use network or launch processes")
        if event == "sqlite3.connect":
            target = str(args[0])
            if target == ":memory:":
                return
            if target.startswith("file:"):
                base, _, query = target.partition("?")
                if query in ("mode=ro", "mode=ro&immutable=1") and (
                        base in protected or base.startswith(scratch.as_uri() + "/")):
                    return
            elif Path(target).resolve().is_relative_to(scratch):
                return
            raise PermissionError("SQLite access outside the verification scratch or frozen read-only inputs")
    sys.addaudithook(audit)


def check_replay(group):
    from kernel import decode, sha
    if group == "Disagreement experiment":
        from observatory import check, replay
        return "Canonical observation " + check(replay())
    if group == "Bundesliga holdout":
        from run import verify
        return "Recomputed holdout and SQLite index " + verify()
    if group == "Dynamic Probability Lab":
        from scoring import verify
        return "Recomputed selection, issued forecasts, scores and risk curves " + verify()
    if group == "Prospective ledger":
        from prospective import read_forecasts
        tip, forecasts = read_forecasts()
        seal = decode((ROOT / "research/pfo/FIRST-SEAL.json").read_bytes())
        db_hash = sha((ROOT / "research/pfo/live/observatory.sqlite3").read_bytes())
        if db_hash != seal["sqlite_at_seal_sha256"] or tip["head"] != seal["head"]:
            raise ValueError("ledger differs from the named first-issue checkpoint")
        base = ROOT / "optional/odds-observatory"
        index_bytes = (base / "SEALED.json").read_bytes()
        if sha(index_bytes) != "ea223fa7a004a94924886e309f7ceb3fba700bfa379203e92e30b03c300dce72":
            raise ValueError("sealed supplement index differs from checkpoint")
        index = decode(index_bytes)
        if set(index) != {f["hash"] for f in forecasts}:
            raise ValueError("supplement coverage differs")
        for parent, digest in index.items():
            body = (base / "sealed" / (parent + ".json")).read_bytes()
            if sha(body) != digest or decode(body)["parent"] != parent:
                raise ValueError("supplement differs from its forecast")
        return (f'{tip["captures"]} captures, {tip["forecasts"]} fixtures, {tip["model_records"]} forecasts, '
                f'{tip["reconciliations"]} reconciliations, {len(index)} supplements. Head {tip["head"]}')
    from cli import main
    data = main(["replay"])
    return f'{data["observations"]} synthetic observations. Edition {data["receipt"]}'


def worker(group):
    folder, modules = GROUPS[group]
    sys.path[:0] = [str(ROOT / folder), str(HERE), str(ROOT)]
    with tempfile.TemporaryDirectory() as name:
        scratch = Path(name).resolve()
        tempfile.tempdir = str(scratch)
        offline_guard(scratch)
        tests = unittest.TestSuite()
        for module in modules:
            loaded = importlib.import_module(module)
            if module == "test_pfo":
                loaded.HERE = scratch  # Original tests create their temporary databases below HERE/.tmp.
            tests.addTests(unittest.defaultTestLoader.loadTestsFromModule(loaded))
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream).run(tests)
        if not result.wasSuccessful() or result.skipped or not result.testsRun:
            raise ValueError(stream.getvalue())
        detail = check_replay(group)
        print(json.dumps(dict(tests=result.testsRun, detail=detail)))


def run(report_dir=None):
    from kernel import canonical, sha
    now = datetime.now(timezone.utc)
    sources = [ROOT / "MarketObservatory.ps1", *(HERE / name for name in (
        "cli.py", "calculations.py", "movement.py", "evidence.py", "prospective.py", "test_markets.py",
        "verification.py", "viewer.py", "viewer.css", "viewer.js"))]
    implementation = sha(canonical({p.relative_to(ROOT).as_posix(): sha(p.read_bytes()) for p in sources}))
    lines = ["# DragonHydra offline verification", "",
             f"Run {now.isoformat(timespec='seconds')} · Python {platform.python_version()} · "
             f"SQLite {sqlite3.sqlite_version} · {platform.system()}", "",
             f"Market implementation and test files SHA-256 `{implementation}`", ""]
    passed, total = True, 0
    for group in GROUPS:
        try:
            proc = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__)), group],
                                  cwd=ROOT, capture_output=True, encoding="utf-8", timeout=300)
            if proc.returncode:
                raise ValueError(proc.stderr.strip() or f"worker exited {proc.returncode}")
            result = json.loads(proc.stdout)
            total += result["tests"]
            lines.append(f'- **PASS · {group}** — {result["tests"]} tests. {result["detail"]}.')
        except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
            passed = False
            lines.extend([f"- **FAIL · {group}**", "", "```text", str(exc), "```", ""])
    lines.extend(["", f"**{'PASS' if passed else 'FAIL'}** · {total} tests in passing groups.",
                  "", "Workers reject Python socket operations and child processes. SQLite uses disposable "
                  "test databases or the two named read-only checkpoints.",
                  "", "This run covers the portable CPU path. Live provider access, private historical data, "
                  "SQL publication, native UI, independent external engines and deployment require separate verification.", ""])
    report = "\n".join(lines)
    print(report)
    if report_dir:
        report_dir.mkdir(parents=True, exist_ok=True)
        path = report_dir / now.strftime("market-verification-%Y%m%dT%H%M%S%fZ.md")
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(report)
        print(f"Saved {path.resolve()}")
    return 0 if passed else 1


if __name__ == "__main__":
    worker(sys.argv[1])
