"""Independent instruments for the preregistered centered Gaussian square experiment."""
from pathlib import Path
import json,math
from guard import HERE,sha
def moments(sigma):
    if type(sigma) not in (int,float) or not math.isfinite(sigma) or not 0<=sigma<=100:raise ValueError("invalid scale")
    return sigma**2, 2*sigma**4
def box_muller(u,v):
    if not 0<u<1 or not 0<=v<1:raise ValueError("invalid uniform inputs")
    return math.sqrt(-2*math.log(u))*math.cos(2*math.pi*v)
def simulation_bounds(n,sigma):
    from scipy.stats import chi2
    if type(n)!=int or n<2 or sigma<=0:raise ValueError("invalid sampling design")
    m,var=moments(sigma)
    lo,hi=chi2.ppf([.0005,.9995],n)*m/n
    se=math.sqrt((60*sigma**8-((n-3)/(n-1))*var*var)/n)
    return dict(mean_lower=float(lo),mean_upper=float(hi),variance_se=se,variance_lower=var-4*se,variance_upper=var+4*se)
def calculate():
    import numpy as np, sympy as sy
    from scipy.integrate import quad
    import scipy
    protocol=json.loads((HERE/"gaussian-protocol.json").read_bytes());sim=protocol["simulation"];n=sim["n"];tol=protocol["absolute_tolerance"]
    x=sy.symbols("x",real=True);s=sy.symbols("s",positive=True)
    density=sy.exp(-x**2/(2*s*s))/(s*sy.sqrt(2*sy.pi))
    m2,m4=[sy.simplify(sy.integrate(x**k*density,(x,-sy.oo,sy.oo))) for k in (2,4)]
    symbolic=sy.simplify(m2-s**2)==0 and sy.simplify(m4-m2**2-2*s**4)==0
    z=np.random.Generator(np.random.PCG64(sim["seed"])).standard_normal(n)
    rows=[]
    for scale in protocol["scales"]:
        m,v=moments(scale)
        def integrate(k):
            return quad(lambda t:t**k*math.exp(-t*t/(2*scale**2))/(scale*math.sqrt(2*math.pi)),
                        -math.inf,math.inf,epsabs=1e-12,epsrel=1e-12,limit=120)
        i2,e2=integrate(2);i4,e4=integrate(4);iv=i4-i2*i2
        y=(scale*z)**2;sm=float(np.mean(y));sv=float(np.var(y,ddof=1));b=simulation_bounds(n,scale)
        rows.append(dict(sigma=scale,mean=m,variance=v,population_sd=math.sqrt(v),quadrature_mean=i2,quadrature_variance=iv,
            integration_error_estimates=[e2,e4],quadrature_agrees=abs(i2-m)<=tol and abs(iv-v)<=tol,
            n=n,simulation_mean=sm,simulation_sample_variance=sv,sampling_bounds=b,
            simulation_within_bounds=b["mean_lower"]<=sm<=b["mean_upper"] and b["variance_lower"]<=sv<=b["variance_upper"]))
    return dict(protocol_sha256=sha(HERE/"gaussian-protocol.json"),symbolic={"mean":str(m2),"variance":str(sy.simplify(m4-m2**2))},
                versions=dict(numpy=np.__version__,scipy=scipy.__version__,sympy=sy.__version__),rows=rows,
                analytic_status="verified" if symbolic and all(r["quadrature_agrees"] for r in rows) else "contradicted",
                simulation_status="within_preregistered_bounds" if all(r["simulation_within_bounds"] for r in rows) else "outside_preregistered_bounds")
SQL_MOMENTS="""WITH scales(s) AS (SELECT * FROM (VALUES(1e0),(2e0)) s(v)),
 nodes(x,w) AS (SELECT * FROM (VALUES (-SQRT(3e0),1e0/6),(0e0,4e0/6),(SQRT(3e0),1e0/6)) q(x,w)),
 raw(s,m2,m4) AS (SELECT s,SUM(w*POWER(s*x,2)),SUM(w*POWER(s*x,4)) FROM scales CROSS JOIN nodes GROUP BY s)
 SELECT s,m2,m4-m2*m2 FROM raw ORDER BY s"""
SQL_UNIFORMS="""WITH uniforms(id,u,v) AS (SELECT * FROM (VALUES (1,.17e0,.26e0),(2,.43e0,.61e0),(3,.78e0,.88e0),(4,.93e0,.12e0)) q(i,a,b))
 SELECT id,SQRT(-2e0*LOG(u))*COS(2e0*PI()*v) FROM uniforms ORDER BY id"""
def sql_fixture():
    import pyodbc
    limits=1e-10
    try:
        cx=pyodbc.connect("DRIVER={ODBC Driver 18 for SQL Server};SERVER=lpc:localhost;DATABASE=master;Trusted_Connection=Yes;Encrypt=Yes;TrustServerCertificate=Yes;",timeout=4,autocommit=True)
        try:
            cx.timeout=4
            rows=[list(r) for r in cx.execute(SQL_MOMENTS)]
            vec=[list(r) for r in cx.execute(SQL_UNIFORMS)]
        finally:cx.close()
    except Exception as e:return dict(status="unavailable",category=type(e).__name__)
    expected=[box_muller(u,v) for u,v in ((.17,.26),(.43,.61),(.78,.88),(.93,.12))]
    ok=len(rows)==2 and len(vec)==4 and all(s==i and abs(m-i*i)<limits and abs(v-2*i**4)<limits for (s,m,v),i in zip(rows,[1,2]))
    ok=ok and all(r[0]==i and abs(r[1]-v)<limits for i,(r,v) in enumerate(zip(vec,expected),1))
    return dict(status="verified" if ok else "contradicted",quadrature=rows,box_muller=vec,
                scope="Two fixed SELECT statements, synthetic rows only. Uniform pairs are deterministic function fixtures; no claim about SQL random-number generation.")
