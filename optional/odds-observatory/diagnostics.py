"""Post-issue numerical receipts. Each replay uses the original immutable capture and cutoff."""
from common import *
from collections import Counter,defaultdict
from itertools import groupby
import math,random
from forecast import poisson_sample
from models import pmf
from projection import eligible_history,snapshot
def score_grid(h,a,rho,c):
    from scipy.stats import poisson,skellam
    import numpy as np
    n=c["max_goals"]+1
    if not all(math.isfinite(x) for x in (h,a,rho)) or min(h,a)<0:raise ValueError("Invalid score-model parameters")
    tau=[1-h*a*rho,1+h*rho,1+a*rho,1-rho]
    if min(tau)<0:raise ValueError("Negative Dixon–Coles correction")
    base=np.outer(pmf(h,n-1),pmf(a,n-1))
    independent=np.outer(poisson.pmf(np.arange(n),h),poisson.pmf(np.arange(n),a))
    for m in (base,independent):
        m[:2,:2]*=np.array(tau).reshape(2,2)
        if abs(float(m.sum())-1)>c["tail_tolerance"]:raise ValueError("Score grid tail outside tolerance")
        m/=m.sum()
    err=float(np.max(np.abs(base-independent)))
    if err>TOL or not np.isfinite(base).all() or np.any(base<0):raise ValueError("Score cell witness failed")
    dx=math.exp(-h-a)*h*a*rho
    if h==0 or a==0:
        draw=math.exp(-h-a)
        return base.tolist(),[1-draw if h else 0.0,draw,1-draw if a else 0.0],tau,err
    witness=[float(skellam.sf(0,h,a)+dx),float(skellam.pmf(0,h,a)-2*dx),float(skellam.cdf(0,h,a)-skellam.pmf(0,h,a)+dx)]
    return base.tolist(),witness,tau,err
def ranking(grid):
    return [dict(home=i,away=j,p=p) for p,i,j in sorted(((v,i,j) for i,row in enumerate(grid) for j,v in enumerate(row)),key=lambda t:(-t[0],t[1],t[2]))[:3]]
def elo_history(hist,f,c):
    rating=defaultdict(lambda:float(c["elo_initial"]));series=[]
    for day,rows in groupby(hist,key=lambda r:r[0]):
        changes=Counter()
        for _,_,home,away,h,a in rows:
            r=10**((rating[home]+c["elo_home_adv"]-rating[away])/c["elo_scale"])
            delta=c["elo_k"]*((1 if h>a else 0 if h<a else .5)-r/(1+r));changes[home]+=delta;changes[away]-=delta
        for team,d in changes.items():rating[team]+=d
        if f["home"] in changes or f["away"] in changes:series.append([day,rating[f["home"]],rating[f["away"]]])
    return dict(home=rating[f["home"]],away=rating[f["away"]],points=series)
def residuals(p,values):
    if set(p)!=set(LABELS) or len(values)!=3:raise ValueError("Wrong outcome keys")
    d={k:float(x-p[k]) for k,x in zip(LABELS,values)}
    if not all(math.isfinite(x) and abs(x)<=TOL for x in d.values()):raise ValueError("Outcome association or numerical discrepancy")
    return d
def diagnostic(db,h):
    f=fixture(db,h);c=protocol()["model"]
    cap=next(e for e in events(db,"capture") if e["hash"]==f["capture_hash"])
    if not instant(f["source_acquired_utc"])<instant(f["cutoff_utc"])<instant(f["generated_utc"])<instant(f["scheduled_utc"]):raise ValueError("Invalid temporal evidence")
    hist=eligible_history(snapshot(db,cap),instant(f["source_acquired_utc"]))
    if digest(canonical(hist))!=f["dataset_sha256"]:raise ValueError("History fingerprint mismatch")
    out={};elo=elo_history(hist,f,c)
    r=10**((elo["home"]+c["elo_home_adv"]-elo["away"])/c["elo_scale"])
    for key in ("elo","davidson"):
        draw=c["draw"] if key=="elo" else (2*c["draw"]/(1-c["draw"])*math.sqrt(r))/(1+r+2*c["draw"]/(1-c["draw"])*math.sqrt(r))
        out[key]={"engine":"Rating replay","diff":residuals(f["models"][key]["p"],[(1-draw)*r/(1+r),draw,(1-draw)/(1+r)])}
    for key in GAMES:
        home,away=f["rates"]["dynamic_poisson" if key=="dynamic_dc" else key]
        grid,w,tau,err=score_grid(home,away,c["rho"] if key=="dynamic_dc" else 0,c)
        out[key]=dict(grid=grid,top=ranking(grid),rates=[home,away],tau=tau,cell_difference=err,diff=residuals(f["models"][key]["p"],w),engine="SciPy · Skellam / PMF")
    rng=random.Random(f["mc_seed"]);counts=Counter()
    hrate,arate=f["rates"]["dynamic_poisson"]
    for _ in range(c["mc_draws"]):counts[poisson_sample(rng,hrate),poisson_sample(rng,arate)]+=1
    totals=[sum(v for (i,j),v in counts.items() if ((i>j)-(i<j))==sign) for sign in (1,0,-1)]
    diff=residuals(f["models"]["monte_carlo"]["p"],[(n+.5)/(c["mc_draws"]+1.5) for n in totals])
    side=max(6,1+max(max(k) for k in counts))
    g=[[counts[i,j]/c["mc_draws"] for j in range(side)] for i in range(side)]
    out["monte_carlo"]=dict(grid=g,top=ranking(g),engine="Seeded sample replay",diff=diff)
    return dict(schema=1,parent=h,fixture=f["fixture"],config=f["configuration_sha256"],cutoff=f["cutoff_utc"],diagnostic_utc=stamp(clock()),elo=elo,models=out,
        scope="Post-issue replay of fixed inputs. Score cells describe regular-time final scores. Monte Carlo cells are empirical frequencies.")
def seal():
    import sqlite3
    # Serialize receipt publication across concurrent foreground runs.
    state=mkdir(STATE); lock=check(state/"seal-lock.sqlite3",ROOT)
    with closing(sqlite3.connect(lock,timeout=60)) as guard:
        guard.execute("BEGIN IMMEDIATE")
        with ledger() as (db,tip):
            from workflow import verify
            verify(db);p=HERE/"SEALED.json";index=json.loads(p.read_bytes()) if p.exists() else {}
            for e in events(db,"forecast"):
                h=e["hash"]
                if h in index:load_supp(h);continue
                path=HERE/"sealed"/(h+".json");body=canonical(diagnostic(db,h))
                save(path,body);index[h]=digest(body)
            save(p,canonical(index));return {"supplements":len(index),"head":tip["head"]}
