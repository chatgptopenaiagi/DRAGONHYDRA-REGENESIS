"""Validation selection and test issuance. This module never requests test scores."""
from collections import Counter
from datetime import date
import math
from pathlib import Path
from source import HERE,LABELS,PREREG,canonical,digest,frozen,previous_hashes,read_role
from models import State,config_grid,outcome,signals
POLICIES=('tv','js','entropy','entropy_gap','confidence','hash','adaptive')
def score(p,y):return sum((x-int(i==y))**2 for i,x in enumerate(p)),-math.log(p[y])
def rank_key(row,name):
    return round(row['signals'].get(name,0.),12),row['tie_sha256']
def pick_boundary(rows,name,fraction):
    ordered=sorted(rows,key=lambda r:rank_key(r,name));size=math.ceil(fraction*len(ordered))
    return size,rank_key(ordered[size-1],name),ordered[:size]
def scored(rec,limit):
    versions=[v for v in rec.revisions if v.eligible<limit]
    return outcome(max(versions,key=lambda v:v.eligible).goals) if versions else None
def forecasts(fixtures,history,p,grid,fixed=None):
    """One cached state per league/cutoff. Dates are processed in chronological order."""
    states={}
    by_league={lg:[r for r in history if r.fixture.league==lg] for lg in p['leagues']}
    for rec in fixtures:
        f=rec.fixture;day=fixed or f.day;lg=f.league
        if day>f.day:raise ValueError('fit state is after issuance')
        if lg not in states or states[lg][0]!=day:states[lg]=(day,State(by_league[lg],day,p))
        state=states[lg][1];pred,delta=state.predict(f,grid)
        yield rec,pred,delta,state
def selected_row(f,pred,delta,state,cutoff):
    probs={k:next(iter(v.values())) for k,v in pred.items()}
    mix,signal=signals(probs['davidson'],probs['dynamic_dc']);probs['mixture']=mix
    return dict(id=f.key,league=f.league,issue_date=str(f.day),fit_cutoff=str(cutoff),
        home=f.home,away=f.away,history_n=state.n,history_sha256=state.evidence,
        rating_gap=delta,strength_bin='low' if abs(delta)<75 else 'mid' if abs(delta)<200 else 'high',
        probabilities={k:dict(zip(LABELS,v)) for k,v in probs.items()},signals=signal,
        tie_sha256=digest(canonical(['DHR-DPAL-001',f.key])))
def fit(p,dev,val):
    split=date.fromisoformat(p['calendar']['policy']);boundary=date.fromisoformat(p['calendar']['test'])
    first=[r for r in val if r.fixture.day<split];second=[r for r in val if r.fixture.day>=split]
    history=dev+val;grid=config_grid(p)
    accum={g:{o:0. for o in opts} for g,opts in grid.items()}
    n=0
    for rec,pred,_,_ in forecasts(first,history,p,grid):
        y=scored(rec,split)
        if y is None:continue
        n+=1
        for g,values in pred.items():
            for opt,prob in values.items():accum[g][opt]+=-math.log(prob[y])
    if not n:raise ValueError('no eligible first-half validation results')
    means={g:{o:x/n for o,x in a.items()} for g,a in accum.items()}
    selected={g:min(grid[g],key=means[g].__getitem__) for g in grid}
    chosen_grid={k:[v] for k,v in selected.items()}
    rows=[]
    for rec,pred,delta,state in forecasts(second,history,p,chosen_grid):
        y=scored(rec,boundary)
        if y is None:continue
        row=selected_row(rec.fixture,pred,delta,state,rec.fixture.day)
        row['brier']=score([row['probabilities']['mixture'][l] for l in LABELS],y)[0]
        rows.append(row)
    if not rows:raise ValueError('no eligible second-half validation results')
    raw=list(dict.fromkeys([*p['policy']['adaptive_grid'],*POLICIES[:-1]]))
    candidates={}
    for name in raw:
        k,t,kept=pick_boundary(rows,name,p['policy']['target'])
        candidates[name]=dict(n=k,boundary=list(t),brier=sum(r['brier'] for r in kept)/k)
    winner=min(p['policy']['adaptive_grid'],key=lambda x:candidates[x]['brier'])
    return dict(model_validation_n=n,policy_validation_n=len(rows),development_scored_by_league=dict(Counter(
        r.fixture.league for r in dev if scored(r,date.fromisoformat(p['calendar']['validation'])) is not None)),
        model_grid_mean_log_loss=means,selected_models=selected,policies=candidates,adaptive=winner,
        validation_cohort_ids_sha256=digest(canonical(sorted(r['id'] for r in rows))))
def issue(p,dev,val,schedule,selection):
    limit=date.fromisoformat(p['calendar']['test'])
    if any(r.revisions for r in schedule):raise ValueError('test issuance requires outcome-free fixture objects')
    grid={k:[v] for k,v in selection['selected_models'].items()};result=[]
    for rec,pred,delta,state in forecasts(schedule,dev+val,p,grid,limit):
        row=selected_row(rec.fixture,pred,delta,state,limit)
        winner=selection['adaptive'];row['signals']['adaptive']=row['signals'][winner]
        row['operating_mask']={n:rank_key(row,n)<=tuple(selection['policies'][winner if n=='adaptive' else n]['boundary']) for n in POLICIES}
        result.append(dict(**row,forecast_sha256=digest(canonical(row))))
    return result
def rebuild():
    p,_=frozen();previous_hashes(p)
    dev=read_role('development',True);val=read_role('validation',True)
    sel=fit(p,dev,val)
    rows=issue(p,dev,val,read_role('sealed-test',False),sel)
    return sel,rows
def stage():
    sel,rows=rebuild(); files={'validation.json':canonical(sel)+b'\n','forecasts.jsonl':b''.join(canonical(r)+b'\n' for r in rows)}
    path=HERE/'issued';path.mkdir(exist_ok=True)
    for name,b in files.items():
        dest=path/name
        if dest.exists() and dest.read_bytes()!=b:raise ValueError('earlier issued artifact differs')
        if not dest.exists():
            with dest.open('xb') as f:f.write(b)
    print('Issued',len(rows),'outcome-free forecasts;',sel['model_validation_n'],sel['policy_validation_n'],'validation observations')
    print('Selection',sel['selected_models'],'adaptive',sel['adaptive'])
    print('Forecast SHA-256',digest(files['forecasts.jsonl']))
if __name__=='__main__':stage()
