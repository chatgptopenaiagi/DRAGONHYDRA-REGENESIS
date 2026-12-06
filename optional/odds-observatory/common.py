from pathlib import Path
import hashlib, json, os, re, sys, tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PFO=ROOT/"research/pfo"
sys.path.insert(0,str(ROOT/"research/commander"))
from guard import check
sys.path.insert(0,str(PFO))
from ledger import canonical, digest, DB, events, protocol, open_db, instant, clock, stamp
from anchors import validate
from contextlib import contextmanager, closing
LABELS=("Home","Draw","Away")
GAMES=("static_poisson","dynamic_poisson","dynamic_dc")
TOL=1e-10
MISSING="Not sealed – awaiting laboratory run"
TITLES={"static_poisson":"Poisson · static","dynamic_poisson":"Poisson · dynamic","dynamic_dc":"Dynamic Dixon–Coles","davidson":"Davidson","elo":"Elo","ensemble":"Ensemble","monte_carlo":"Monte Carlo","bayes_team":"Bayesian team","frequency":"League frequency","uniform":"Uniform","policy":"Adaptive policy"}
ABILITIES=["Elo trajectories","Poisson goal rates","Dixon–Coles correction","Davidson draw","Monte Carlo ensemble","Calibration","Brier and log loss","Information entropy","Model disagreement","Temporal integrity","Cross-engine verification","Numerical stability","MCP results","Exact-score policy"]
STATE=HERE/"state"
def mkdir(p):
    p=check(p,ROOT);p.mkdir(parents=True,exist_ok=True);return check(p,ROOT)
def save(p,data):
    p=check(p,ROOT);mkdir(p.parent)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        tmp=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
    try:os.replace(check(tmp,ROOT),check(p,ROOT))
    finally:tmp.unlink(missing_ok=True)
def fixed_hash(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-f0-9]{64}",value):raise ValueError("Invalid receipt hash")
    return value
@contextmanager
def ledger():
    check(DB,ROOT)
    with closing(open_db()) as db:
        db.execute("BEGIN")
        from ledger import verify_chain
        from anchors import first
        tip=verify_chain(db,first())
        if validate(db)!=tip["seq"]:raise ValueError("The ledger tip has no local checkpoint")
        yield db,tip
def fixture(db,h):
    fixed_hash(h)
    row=db.execute("SELECT payload FROM events WHERE kind='forecast' AND hash=?",(h,)).fetchone()
    if row is None:raise ValueError("Unknown fixture receipt")
    return json.loads(row[0])
def load_supp(h):
    fixed_hash(h);p=HERE/"SEALED.json"
    idx=json.loads(check(p,ROOT).read_bytes()) if p.exists() else {}
    if h not in idx:return None
    b=check(HERE/"sealed"/(h+".json"),ROOT).read_bytes()
    if digest(b)!=idx[h]:raise ValueError("Supplement digest mismatch")
    v=json.loads(b)
    if v["parent"]!=h or v["schema"]!=1:raise ValueError("Supplement parent or schema mismatch")
    v["sha256"]=idx[h];return v
