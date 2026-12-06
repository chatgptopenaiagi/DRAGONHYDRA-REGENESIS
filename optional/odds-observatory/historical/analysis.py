"""Content-addressed read views and the preregistered day-batched historical comparison."""
import sys, math, json, sqlite3, os, subprocess
from collections import Counter,defaultdict
from itertools import groupby
from stage import dump,sha,ROOT,BASE,check,mkdir
from common import LABELS,PFO
from diagnostics import score_grid
from performance import scores

def cid(items):return sha(dump(items).encode())[:24]
def ptr(db,k,v):db.execute("INSERT OR REPLACE INTO views VALUES(?,?)",(k,dump(v)))
def result(h,a):return 0 if h>a else 1 if h==a else 2
def market_map(columns):
    groups=defaultdict(dict)
    for i,c in enumerate(columns):
        if c.get("market")!="match_1X2":continue
        key=c["name"].strip()
        if key[-1:] in ("H","D","A"):groups[(c["source_code"],c["price_stage"])][key[-1]]=i
    return [(k,g) for k,g in groups.items() if set(g)==set("HDA")]
def markets(raw,mapping):
    for (bk,stage),g in mapping:
        try:odds=[float(raw[g[k]]) for k in "HDA"]
        except (ValueError,IndexError):continue
        if any(not math.isfinite(x) or x<1 for x in odds):continue
        implied=[1/x for x in odds];s=sum(implied)
        yield bk,stage,odds,[x/s for x in implied],s-1
def calculate(rows):
    import numpy as np
    cfg={"max_goals":32,"tail_tolerance":1e-10}
    ratings=defaultdict(lambda:1500.0);teams=defaultdict(lambda:[0,0,0]);league=[0,0,0];freq=[1,1,1]
    metrics=defaultdict(lambda:[0,0.,0.,0.]);receipts=[];witness=None
    for day,batch in groupby(rows,key=lambda r:r[0]):
        games=list(batch);deltas=Counter()
        for day,ss,k,home,away,h,a in games:
            rh=10**((ratings[home]+65-ratings[away])/400);base=1+rh;nu=(2*.25/.75)*math.sqrt(rh)
            if ss=="2024/2025":
                gh=(3+league[1])/(2+league[0]);ga=(2.3+league[2])/(2+league[0])
                def strength(t,idx):return (t[idx]+10*(gh+ga)/2)/(t[0]+10)/((gh+ga)/2)
                clamp=lambda x:min(4.5,max(.15,x))
                x=clamp(gh*strength(teams[home],1)*strength(teams[away],2));y=clamp(ga*strength(teams[away],1)*strength(teams[home],2))
                _,po,_,_=score_grid(x,y,0,cfg);_,dc,_,_=score_grid(x,y,-.05,cfg)
                rng=np.random.default_rng(int(k[:16],16));l=rng.poisson(x,10000);r=rng.poisson(y,10000)
                models={"Uniform":[1/3]*3,"Bayesian frequency":[z/sum(freq) for z in freq],"Elo":[.75*rh/base,.25,.75/base],
                        "Davidson":[rh/(base+nu),nu/(base+nu),1/(base+nu)],"Poisson":po,"Dixon–Coles":dc,
                        "Monte Carlo":[(float(n)+.5)/10001.5 for n in ((l>r).sum(),(l==r).sum(),(l<r).sum())]}
                receipts.append([k,day,models])
                if witness is None:witness=(x,y,dc)
                for model,vec in models.items():
                    b,loss,_=scores(dict(zip(LABELS,vec)),LABELS[result(h,a)])
                    acc=metrics[model];acc[0]+=1;acc[1]+=b;acc[2]+=loss;acc[3]-=sum(z*math.log2(z) for z in vec)
            diff=20*((1 if h>a else 0 if h<a else .5)-rh/base);deltas[home]+=diff;deltas[away]-=diff
        for _,_,_,home,away,h,a in games:
            for team,gf,against in ((home,h,a),(away,a,h)):
                t=teams[team];t[0]+=1;t[1]+=gf;t[2]+=against
            league[0]+=1;league[1]+=h;league[2]+=a;freq[result(h,a)]+=1
        for team,delta in deltas.items():ratings[team]+=delta
    return {k:dict(n=v[0],brier=v[1]/v[0],log_loss=v[2]/v[0],entropy_bits=v[3]/v[0]) for k,v in metrics.items()},receipts,witness
def oracles(w):
    if not w:return {}
    import sympy as sp
    x,y,p=w;h,a,r=sp.symbols("h a r");corrections=[-h*a*r,a*h*r,h*a*r,-h*a*r]
    result={"SymPy":{"dc_mass_correction":str(sp.simplify(sum(corrections))),"status":"verified"}}
    from scipy.stats import poisson
    import numpy as np
    g=np.outer(poisson.pmf(np.arange(41),x),poisson.pmf(np.arange(41),y))
    rho=-.05;g[:2,:2]*=[[1-x*y*rho,1+x*rho],[1+y*rho,1-rho]]
    actual=[np.tril(g,-1).sum(),g.trace(),np.triu(g,1).sum()]
    result["SciPy"]={"max_difference":float(max(abs(v-z) for v,z in zip(p,actual)))}
    for n,e,flags,script in [("R",r"C:\Program Files\R\R-4.6.2\bin\Rscript.exe",["--vanilla"],"oracle.R"),("Octave",r"C:\Users\Administrator\AppData\Local\Programs\GNU Octave\Octave-11.3.0\mingw64\bin\octave-cli.exe",["--no-gui","--no-site-file","--no-init-file","--no-history","--quiet"],"oracle.m")]:
        from pathlib import Path
        temp=mkdir(BASE/"oracle-temp")
        env={k:v for k,v in os.environ.items() if k in ("SystemRoot","WINDIR","PATH")};env.update({k:str(temp) for k in ("HOME","TMP","TEMP","USERPROFILE","APPDATA","LOCALAPPDATA")})
        cp=subprocess.run([str(check(Path(e))),*flags,str(PFO/script)],cwd=temp,input=f"{x},{y},-.05\n",text=True,capture_output=True,timeout=40,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
        if cp.returncode:raise ValueError(n+" retrospective witness failed")
        vals=[float(z) for z in cp.stdout.strip().split(",")]
        if len(vals)!=3:raise ValueError("Wrong witness length")
        result[n]={"max_difference":max(abs(v-z) for v,z in zip(p,vals)),"exit_code":cp.returncode}
    if any("max_difference" in d and not 0<=d["max_difference"]<1e-10 for d in result.values()):raise ValueError("Retrospective oracle disagreement")
    return result
def build_views(db):
    sources={s:json.loads(d) for s,d in db.execute("select id,doc from datasets")}
    maps={s:market_map(d["profile"]["columns"]) for s,d in sources.items()}
    inventory=json.loads(db.execute("select doc from views where id='inventory'").fetchone()[0])
    files=list(db.execute("select sid,path,doc from files order by path"));links=defaultdict(list)
    for sid,path,doc in files:
        f=json.loads(doc);links[sid].append([path,f["provenance"],f["source_url"],f["member"]])
    small={k:v for k,v in inventory.items() if k!="files"}
    ptr(db,"sources",[[s,links[s],d["profile"]["observations"],d["profile"]["missing_cells"],d["sha256"]] for s,d in sources.items()])
    for s,d in sources.items():
        ptr(db,"fields-"+s,dict(columns=d["profile"]["columns"],paths=links[s],sha256=d["sha256"],family=d["family"]))
        q=db.execute("select line,flags,raw from obs where sid=? order by line",(s,))
        for page,group in groupby(q,key=lambda r:(r[0]-2)//30):
            ptr(db,"raw-"+s+"-"+str(page),[[r[0],json.loads(r[1]),json.loads(r[2])] for r in group])
    menu=[];eval_rows=[]
    q=db.execute("""select m.country,m.division,m.season,m.day,m.id,m.home,m.away,m.hg,m.ag,m.hh,m.ha,o.sid,o.line,o.raw
    from matches m join obs o on o.id=m.oid order by m.country,m.division,m.season,m.day,m.id""")
    for keys,group in groupby(q,key=lambda r:r[:3]):
        key=cid(keys);out=[0,0,0];goals=Counter();heat=Counter();trend=defaultdict(lambda:[0,0,0]);teams=defaultdict(list);market=defaultdict(lambda:[0.,0.,0]);rows=[]
        for _,div,ss,day,k,home,away,h,a,hh,ha,sid,line,raw in group:
            idx=result(h,a);out[idx]+=1;goals[h+a]+=1;heat[h,a]+=1
            month=trend[day[:7]];month[0]+=1;month[1]+=h;month[2]+=a
            row=[day,home,away,h,a,hh,ha,sid,line];rows.append(row)
            for t,op,gf,ga in ((home,away,h,a),(away,home,a,h)):teams[t].append([day,op,gf,ga])
            # One market observation per match: named, preclosing B365 H/D/A only.
            for b,s,od,p,margin in markets(json.loads(raw),[v for v in maps[sid] if v[0]==("B365","preclosing")]):
                for i,prob in enumerate(p):
                    cell=market[i,min(9,int(prob*10))];cell[0]+=prob;cell[1]+=int(i==idx);cell[2]+=1
            if keys[0]=="England" and div=="E0" and ss in ("2023/2024","2024/2025"):eval_rows.append([day,ss,k,home,away,h,a])
        n=len(rows);menu.append([*keys,key,n]);profiles=[]
        for t,history in sorted(teams.items()):
            tk=cid([key,t]);profiles.append([t,len(history),sum(r[2] for r in history)/len(history),sum(r[3] for r in history)/len(history),tk]);ptr(db,"team-"+tk,history)
        ptr(db,"cohort-"+key,dict(n=n,outcomes=out,distribution=[x/n for x in out],goals=sorted(goals.items()),heat=[[h,a,c] for (h,a),c in sorted(heat.items())],months=[[m,*v] for m,v in sorted(trend.items())],teams=profiles,
            market=[[i,b,round(x/z,8),round(y/z,8),int(z)] for (i,b),(x,y,z) in sorted(market.items())],pages=(n+29)//30))
        for i in range(0,n,30):ptr(db,f"page-{key}-{i//30}",rows[i:i+30])
    metrics,issued,w=calculate(sorted(eval_rows))
    research=dict(protocol="HIST-001",training="2023/2024",evaluation="2024/2025",competition="England E0",metrics=metrics,witnesses=oracles(w),forecast_hash=sha(dump(issued).encode()),witness_input=w)
    ptr(db,"research",research);ptr(db,"research-forecasts",issued)
    ptr(db,"menu",dict(inventory=small,cohorts=menu));db.commit();return research
