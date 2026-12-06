"""Independent numerical paths; observed results only."""
import csv,json,math,sqlite3,sys
from pathlib import Path
import importlib.metadata
def scipy_suite(cfg,rows):
    import numpy as np
    from scipy import stats,optimize
    x=np.array(cfg["x"],dtype=float);y=np.array(cfg["y"],dtype=float)
    p=np.array([float(r["p"]) for r in rows]);truth=np.array([int(r["y"]) for r in rows])
    z=x+1e9;t=np.arange(5.)
    coeff,_=optimize.curve_fit(lambda v,a,k:a*np.exp(v*k),t,2*np.exp(t/4),p0=(1,.1))
    state=1729;hits=0
    for _ in range(4096):
        state=state*16807%2147483647;hits+=8*state<=3*2147483647
    opt=optimize.minimize_scalar(lambda v:3/8*(1-v)**2+5/8*v*v,bounds=(0,1),method="bounded")
    if not opt.success:raise RuntimeError("optimizer failed")
    return dict(n=len(x),mean=x.mean(),var_sample=x.var(ddof=1),var_pop=x.var(),sd_sample=x.std(ddof=1),sd_pop=x.std(),
        cov_sample=np.cov(x,y)[0,1],correlation=stats.pearsonr(x,y).statistic,slope=stats.linregress(x,y).slope,
        binom_p2=stats.binom.pmf(2,4,.25),beta_mean=stats.beta.mean(6,7),entropy_nats=stats.entropy([.5,.5]),
        optimal_p=opt.x,mc_hits=hits,brier=np.mean((p-truth)**2),ols_slope=stats.linregress(p,truth).slope,
        raw_var=np.mean(z*z)-np.mean(z)**2,centered_var=z.var(),amplitude=coeff[0],rate=coeff[1],
        beta_var=stats.beta.var(6,7),logloss=-np.log(np.where(truth,p,1-p)).mean())
def local_sql(name):
    if name=="duckdb":
        import duckdb
        conn=duckdb.connect(":memory:",config={"threads":1,"enable_external_access":"false"})
    else:conn=sqlite3.connect(":memory:")
    try:
        # Fixed in-memory expressions only. SQLite uses centered two-pass variance.
        n,avg,ss=conn.execute("WITH t(x) AS (VALUES(1),(2),(3),(4),(5)), m(a) AS (SELECT AVG(x) FROM t) SELECT COUNT(*),AVG(x),SUM((x-a)*(x-a)) FROM t,m").fetchone()
        with open("fixture.csv") as f:rows=[(float(v["p"]),float(v["y"])) for v in csv.DictReader(f)]
        inputs=",".join(["(?,?)"]*len(rows))
        b,s=conn.execute("WITH t(p,y) AS (VALUES "+inputs+"),m(a,c) AS (SELECT AVG(p),AVG(y) FROM t) SELECT AVG((p-y)*(p-y)),SUM((p-a)*(y-c))/SUM((p-a)*(p-a)) FROM t,m",sum((list(row) for row in rows),[])).fetchone()
        return dict(n=n,mean=avg,var_sample=ss/(n-1),var_pop=ss/n,sd_sample=math.sqrt(ss/(n-1)),sd_pop=math.sqrt(ss/n),brier=b,ols_slope=s)
    finally:conn.close()
if __name__=="__main__":
    key=sys.argv[1]
    if key=="scipy":
        with open("fixture.csv") as f:out=scipy_suite(json.loads(Path("definitions.json").read_bytes()),list(csv.DictReader(f)))
    else:out=local_sql(key)
    print(json.dumps(out))
