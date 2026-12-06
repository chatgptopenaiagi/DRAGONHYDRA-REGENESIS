"""Prospective fit on one observed source state. Home/Draw/Away stay keyed."""
from collections import Counter, defaultdict
from datetime import timedelta
from itertools import groupby
import math
from pathlib import Path
import random
import sys
from types import SimpleNamespace
from ledger import HERE, canonical, digest, instant, protocol
sys.path.append(str(HERE.parent/"dpal"))
from models import RateState, correct, draw_model, entropy, independent_grid, signals

LABELS=("Home","Draw","Away")

def outcome(h,a):
    return 0 if h>a else 2 if h<a else 1

def vector(values):
    if len(values)!=3 or any(not math.isfinite(x) or not 0<x<1 for x in values) or abs(sum(values)-1)>1e-10:
        raise ValueError("invalid outcome probabilities")
    return dict(zip(LABELS,values))

def poisson_sample(rng,rate):
    prod=1.;n=0;limit=math.exp(-rate)
    while prod>limit:
        n+=1;prod*=rng.random()
    return n-1

def version():
    return digest(canonical({path.name+":"+path.parent.name:digest(path.read_bytes()) for path in
        [HERE/"forecast.py",HERE/"projection.py",HERE/"workflow.py",HERE/"ledger.py",HERE/"protocol.json",HERE.parent/"dpal/models.py",HERE.parent/"dpal/source.py"]}))

def predictions(hist,f,cutoff):
    c=protocol()["model"]; n=len(hist)
    if n<30: raise ValueError("insufficient observed history")
    dataset=digest(canonical(hist))
    freq=Counter(outcome(h,a) for _,_,_,_,h,a in hist)
    base=[(freq[i]+1)/(n+3) for i in range(3)]
    ratings=defaultdict(lambda:float(c["elo_initial"]))
    for _,group in groupby(hist,key=lambda r:r[0]):
        increments=Counter()
        for _,_,home,away,h,a in group:
            odds=10**((ratings[home]+c["elo_home_adv"]-ratings[away])/c["elo_scale"])
            actual=(1,.5,0)[outcome(h,a)]
            delta=c["elo_k"]*(actual-odds/(1+odds))
            increments[home]+=delta;increments[away]-=delta
        for tm,dx in increments.items(): ratings[tm]+=dx
    odds=10**((ratings[f["home"]]+c["elo_home_adv"]-ratings[f["away"]])/c["elo_scale"])
    ps={"uniform":(1/3,)*3,"frequency":base,"elo":draw_model(odds,c["draw"],"constant"),
        "davidson":draw_model(odds,c["draw"],"davidson")}
    history=[(SimpleNamespace(day=instant(t).date(),home=h,away=a),SimpleNamespace(goals=(hg,ag))) for t,_,h,a,hg,ag in hist]
    target=SimpleNamespace(home=f["home"],away=f["away"]); rates={}
    for label,half in [("static_poisson",0),("dynamic_poisson",c["half_life_days"])]:
        h,a=RateState(history,cutoff.date(),half,c).rates(target)
        grid=independent_grid(h,a,c)
        ps[label]=correct(h,a,0,grid);rates[label]=[h,a]
        if half: ps["dynamic_dc"]=correct(h,a,c["rho"],grid)
    team=Counter(outcome(h,a) for _,_,home,away,h,a in hist if home==f["home"] or away==f["away"])
    ps["bayes_team"]=[(team[i]+6*base[i])/(sum(team.values())+6) for i in range(3)]
    seed=int(digest(canonical([dataset,f["league"],f["id"]]))[:16],16)
    rng=random.Random(seed);h,a=rates["dynamic_poisson"]
    sample=Counter(outcome(poisson_sample(rng,h),poisson_sample(rng,a)) for _ in range(c["mc_draws"]))
    ps["monte_carlo"]=[(sample[i]+.5)/(c["mc_draws"]+1.5) for i in range(3)]
    ps["ensemble"],sg=signals(ps["davidson"],ps["dynamic_dc"])
    abstain=sg["entropy"]>.965 or sg["tv"]>.12
    return {"dataset_sha256":dataset,"history_n":n,"rates":rates,"mc_seed":seed,
            "disagreement":{"tv":sg["tv"],"js_bits":sg["js"]},"decision":"abstain" if abstain else "predict",
            "models":{k:{"p":vector(v),"entropy_bits":entropy(v),"version":c["version"],
                          "decision":"abstain" if k=="ensemble" and abstain else "predict"} for k,v in ps.items()}}
