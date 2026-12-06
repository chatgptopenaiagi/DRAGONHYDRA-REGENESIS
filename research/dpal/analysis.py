"""Risk, calibration and paired week-block inference on independently sealed forecasts."""
from collections import Counter,defaultdict
from datetime import date,timedelta
from itertools import product
from math import ceil,floor
import random
from source import LABELS,canonical,digest
from issuance import POLICIES,rank_key,score

def average(x):return sum(x)/len(x) if x else None
def sample_metrics(rows,name):
    n=len(rows)
    if not n:return dict(n=0,brier=None,log_loss=None,draw_mean=None,draw_frequency=None,draw_ece=None,draw_bins=[])
    bins=[[] for _ in range(5)]
    for r in rows:
        prob=r['probabilities'][name]['Draw'];bins[min(4,int(prob*5))].append((prob,int(r['y']==1)))
    cells=[dict(bin=i,n=len(v),forecast=average([a for a,_ in v]),observed=average([b for _,b in v])) for i,v in enumerate(bins)]
    return dict(n=n,brier=average([r['loss'][name][0] for r in rows]),log_loss=average([r['loss'][name][1] for r in rows]),
                draw_mean=average([r['probabilities'][name]['Draw'] for r in rows]),draw_frequency=sum(r['y']==1 for r in rows)/n,
                draw_ece=sum(c['n']*abs(c['forecast']-c['observed']) for c in cells if c['n'])/n,draw_bins=cells)
def group_stats(rows,models):return {m:sample_metrics(rows,m) for m in models}
def selection_stats(kept,rest):
    def risk(items):
        return dict(n=len(items),id_set_sha256=digest(canonical(sorted(r['id'] for r in items))),
                    brier=average([r['loss']['mixture'][0] for r in items]),log_loss=average([r['loss']['mixture'][1] for r in items]))
    return dict(retained=risk(kept),rejected=risk(rest))
def quantile(v,q):
    if not v:return None
    x=q*(len(v)-1);i=floor(x);j=ceil(x);return v[i]+(x-i)*(v[j]-v[i])
PAIRS=(('draw','davidson','constant'),('dynamic_dc_vs_static','dynamic_dc','static_poisson'),
       ('decay_only','dynamic_poisson','static_poisson'),('dc_only','static_dc','static_poisson'),
       ('dc_given_decay','dynamic_dc','dynamic_poisson'))
def contributions(rows,entropy_ids):
    v=[0.]*(1+2*len(PAIRS)+4)
    for r in rows:
        v[0]+=1
        for i,(_,a,b) in enumerate(PAIRS):
            for m in (0,1):v[1+2*i+m]+=r['loss'][a][m]-r['loss'][b][m]
        if r['operating_mask']['adaptive']:v[-4]+=1;v[-3]+=r['loss']['mixture'][0]
        if r['id'] in entropy_ids:v[-2]+=1;v[-1]+=r['loss']['mixture'][0]
    return v
def effects(v):
    out={name+'_'+metric:v[1+2*i+j]/v[0] if v[0] else None for i,(name,_,_) in enumerate(PAIRS) for j,metric in enumerate(('brier','log_loss'))}
    out['adaptive_vs_entropy_brier']=v[-3]/v[-4]-v[-1]/v[-2] if v[-4] and v[-2] else None
    return out
PRIMARY=('draw_log_loss','dynamic_dc_vs_static_log_loss','adaptive_vs_entropy_brier')
def uncertainty(rows,entropy_ids,cfg):
    grouped=defaultdict(list)
    for r in rows:
        day=date.fromisoformat(r['issue_date']);grouped[day-timedelta(days=day.weekday())].append(r)
    first,last=min(grouped),max(grouped);n=(last-first).days//7+1
    weeks=[contributions(grouped[first+timedelta(weeks=i)],entropy_ids) for i in range(n)]
    observed=effects(contributions(rows,entropy_ids)); draws={k:[] for k in observed}
    rng=random.Random(cfg['seed'])
    for _ in range(cfg['replicates']):
        indices=[]
        while len(indices)<n:
            start=rng.randrange(n);indices.extend((start+j)%n for j in range(cfg['block_weeks']))
        total=[sum(t) for t in zip(*(weeks[i] for i in indices[:n]))]
        for k,x in effects(total).items():
            if x is not None:draws[k].append(x)
    intervals={}
    for k,data in draws.items():
        data.sort()
        intervals[k]=dict(estimate=observed[k],nominal95=[quantile(data,.025),quantile(data,.975)],defined=len(data))
        if k in PRIMARY:intervals[k]['family_adjusted']=[quantile(data,.05/6),quantile(data,1-.05/6)]
    return dict(weeks=n,first=str(first),last=str(last),replicates=cfg['replicates'],block=cfg['block_weeks'],intervals=intervals)
def evaluate(issued,truth,selection,p):
    by_id={t['id']:t for t in truth}
    if len(by_id)!=len(truth) or {r['id'] for r in issued}!=set(by_id) or len(issued)!=len(truth):raise ValueError('fixture cohort mismatch')
    rows=[]
    for r in issued:
        t=by_id[r['id']]
        if t['truth'] is None:continue
        y=LABELS.index(t['truth']);loss={}
        for m,v in r['probabilities'].items():
            if set(v)!=set(LABELS) or abs(sum(v.values())-1)>1e-12 or min(v.values())<=0:raise ValueError('invalid keyed forecast')
            loss[m]=score(tuple(v[k] for k in LABELS),y)
        rows.append(dict(r,y=y,loss=loss))
    if not rows:raise ValueError('no scorable test outcomes')
    models=list(rows[0]['probabilities'])
    by_league=Counter(r['league'] for r in rows)
    operating={};matched={};curves={}
    k=sum(r['operating_mask']['adaptive'] for r in rows);entropy_ids=set()
    for name in POLICIES:
        ordered=sorted(rows,key=lambda r:rank_key(r,name))
        kept=[r for r in rows if r['operating_mask'][name]]
        rejected=[r for r in rows if not r['operating_mask'][name]]
        operating[name]=selection_stats(kept,rejected)
        matched[name]=selection_stats(ordered[:k],ordered[k:])
        if name=='entropy':entropy_ids={r['id'] for r in ordered[:k]}
        acc_b=acc_l=0.;curve=[]
        for n,r in enumerate(ordered,1):
            b,l=r['loss']['mixture'];acc_b+=b;acc_l+=l
            curve.append([n,n/len(rows),acc_b/n,acc_l/n])
        curves[name]=curve
    split=p['measurement']['partial_season_split']
    def period(r):return 'early' if r['issue_date']<split else 'late'
    cells={}
    for lg,per,strength in product(['all',*p['leagues']],['all','early','late'],['all','low','mid','high']):
        subset=[r for r in rows if (lg=='all' or r['league']==lg) and (per=='all' or period(r)==per) and (strength=='all' or r['strength_bin']==strength)]
        cells['/'.join((lg,per,strength))]=dict(n=len(subset),models=group_stats(subset,models))
    unc=uncertainty(rows,entropy_ids,p['measurement'])
    d=p['decision'];frac=k/len(rows);counts=Counter(r['league'] for r in rows if r['operating_mask']['adaptive'])
    gates=dict(scorable_fraction=len(rows)/len(issued)>=d['min_scorable_fraction'],
               test_per_league=all(by_league[l]>=d['min_test_per_league'] for l in p['leagues']),
               validation_halves=min(selection['model_validation_n'],selection['policy_validation_n'])>=d['min_validation_half_pooled'],
               development_per_league=all(selection['development_scored_by_league'].get(l,0)>=d['min_development_per_league'] for l in p['leagues']),
               selected_per_league=all(counts[l]>=d['min_selected_per_league'] for l in p['leagues']),
               target_coverage=d['min_operating_coverage']<=frac<=d['max_operating_coverage'])
    for key in PRIMARY:
        z=unc['intervals'][key];min_gain=d['brier_gain'] if key.endswith('brier') else d['log_gain']
        gates[key]=z['defined']==p['measurement']['replicates'] and z['estimate']<=-min_gain and z['family_adjusted'][1]<0
    return dict(scored=len(rows),scheduled=len(issued),missing=len(issued)-len(rows),by_league=dict(by_league),
                adaptive_issued=k,adaptive_rejected=len(rows)-k,coverage=frac,adaptive_by_league=dict(counts),
                full=cells['all/all/all']['models'],operating=operating,matched_coverage=matched,uncertainty=unc,
                js_gap_max_abs=max(abs(r['signals']['js']-r['signals']['entropy_gap']) for r in rows),
                gates=gates,numerical_pass=all(gates.values()),promoted=False,shadow='No separate as-issued shadow cohort'),cells,curves
