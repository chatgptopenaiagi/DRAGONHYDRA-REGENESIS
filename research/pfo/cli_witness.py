"""Exercise the actual PowerShell manual-import path on a disposable copy of the first seal."""
from pathlib import Path
import tempfile,hashlib,subprocess,sys,shutil,json
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ledger import HERE,DB,open_db,events,raw,digest

def run():
    root=HERE.parents[1];scratch=HERE/".tmp";scratch.mkdir(exist_ok=True)
    physical=digest(DB.read_bytes());seal=json.loads((HERE/"FIRST-SEAL.json").read_bytes())
    dbbytes=subprocess.check_output(["git","show","19a945b2b1ff53bef8c53000e6caa21d49ed0004:research/pfo/live/observatory.sqlite3"],cwd=root)
    assert digest(dbbytes)==seal["sqlite_at_seal_sha256"]
    with tempfile.TemporaryDirectory(dir=scratch) as name:
        tmp=Path(name);p=tmp/"research"/"pfo";p.mkdir(parents=True);(p/"live").mkdir()
        for f in [*HERE.glob("*.py"),HERE/"protocol.json",HERE/"FIRST-SEAL.json"]:shutil.copyfile(f,p/f.name)
        dep=p.parent/"dpal";dep.mkdir()
        for n in ("models.py","source.py"):shutil.copyfile(HERE.parent/"dpal"/n,dep/n)
        (p/"live"/"observatory.sqlite3").write_bytes(dbbytes)
        shutil.copyfile(root/"Prospective.ps1",tmp/"Prospective.ps1")
        with closing(open_db(p/"live"/"observatory.sqlite3")) as db:
            c=events(db,"capture")[0];manual=tmp/"season.json";manual.write_bytes(raw(db,c["payload"]["sha256"]))
        args=[shutil.which("pwsh"),"-NoProfile","-File",str(tmp/"Prospective.ps1")]
        def invoke(*opts):
            return subprocess.run(args+list(opts),cwd=tmp,capture_output=True,timeout=30)
        good=invoke("import","-League","bl1","-InputFile",str(manual))
        wrong=invoke("import","-League","bl2","-InputFile",str(manual))
        verified=invoke("verify")
        assert good.returncode==0 and wrong.returncode!=0 and verified.returncode==0
        data=json.loads(verified.stdout);assert data["captures"]==3 and data["forecasts"]==18
        with closing(open_db(p/"live"/"observatory.sqlite3")) as db:
            last=events(db)[-1];assert last["kind"]=="capture" and last["payload"]["mode"]=="manual-shadow"
            assert last["payload"]["published_utc"] is None and last["payload"]["previous_capture"] is None
        assert digest(DB.read_bytes())==physical
        return dict(import_exit=good.returncode,wrong_competition_expected_exit=wrong.returncode,
                    replay_exit=verified.returncode,copied_live_seal_unchanged=True,study_forecast_count=data["forecasts"])
if __name__=="__main__":
    print(json.dumps(run()))
