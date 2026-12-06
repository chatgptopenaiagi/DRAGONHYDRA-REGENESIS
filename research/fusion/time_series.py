"""Exploratory execution capability; no model ranking from likelihoods."""
import math,re,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import CAT
from storage import utc,HERE,write,save,sha
from measure import measured
def run(dest):
    state=191;z=0.;v=1.;e=0.;rows=["t,z"]
    for t in range(1,181):
        u=0
        for _ in range(12):
            state=16807*state%2147483647;u+=state/2147483647
        v=.15+.17*e*e+.62*v;e=math.sqrt(v)*(u-6);z=.45*z+e
        rows.append(f"{t},{z:.17g}")
    save(dest/"ar_fixture.csv",("\n".join(rows)+"\n").encode())
    with tempfile.TemporaryDirectory(dir=HERE/".tmp") as wd:
        w=Path(wd);(w/"ar_fixture.csv").write_bytes((dest/"ar_fixture.csv").read_bytes());(w/"probe.inp").write_bytes((HERE/"gretl-timeseries.inp").read_bytes())
        m,o,_=measured([CAT["gretl"]["exe"],"-b","probe.inp"],w,20,dict(APPDATA=wd,HOME=wd,GRETL_DOTDIR=wd,LOCALAPPDATA=wd))
    match=re.search(r"^TS (\d+) ([-+.\deE]+) (\d+) ([-+.\deE]+)\s*$",o,re.M)
    ok=match and m["exit"]==0 and 150<=int(match[1])<=160 and 150<=int(match[3])<=160 and all(math.isfinite(float(match[j])) for j in (2,4))
    report=dict(status="verified" if ok else "unverified",observed_utc=utc(),resources=m,fixture_sha256=sha(dest/"ar_fixture.csv"),fit_window=[1,160],reserved_window=[161,180],evaluation="Exploratory runtime and finite log-likelihood only. No predictive comparison.")
    if match:report.update(arima_n=int(match[1]),arima_loglik=float(match[2]),garch_n=int(match[3]),garch_loglik=float(match[4]))
    write(dest/"gretl-timeseries.json",report)
    return report
if __name__=="__main__":print(run(Path(sys.argv[1]))["status"])
