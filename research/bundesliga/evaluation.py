"""Preregistered scores, conditional masks and paired calendar-block uncertainty."""
from datetime import date,timedelta
from math import floor,ceil
from random import Random
from instruments import calibration,scores
from kernel import canonical,sha
from models import LABELS,MODELS

def losses(row,model):
    values=row['probabilities'][model]
    return scores([values[l] for l in LABELS],LABELS.index(row['truth']))

def metrics(rows):
    if not rows:
        return None
    result={}
    for model in MODELS:
        vals=[losses(r,model) for r in rows]
        bins={}
        for label in LABELS:
            pairs=[(r['probabilities'][model][label],int(r['truth']==label)) for r in rows]
            cells,ece=calibration(pairs)
            bins[label]=dict(ece=ece,bins=cells)
        result[model]=dict(brier=sum(b for b,_ in vals)/len(vals),log_loss=sum(l for _,l in vals)/len(vals),
                           calibration=bins,macro_ece=sum(b['ece'] for b in bins.values())/3)
    return result

def partition(rows,threshold):
    kept=[r for r in rows if r['total_variation']<=threshold]
    rejected=[r for r in rows if r['total_variation']>threshold]
    return kept,rejected

def population(rows):
    return dict(n=len(rows),fixture_set_sha256=sha(canonical(sorted(r['id'] for r in rows))),models=metrics(rows))

def contributions(rows):
    # All and retained numerators share the very same fixtures in each bootstrap draw.
    acc=[0.0]*10
    for r in rows:
        b,l=losses(r,'ensemble')
        acc[0]+=1
        acc[2]+=b
        acc[3]+=l
        if r['gate']=='ISSUED':
            acc[1]+=1
            ub,ul=losses(r,'uniform')
            fb,fl=losses(r,'frequency')
            for i,v in enumerate((b,l,ub,ul,fb,fl),4): acc[i]+=v
    return acc

def contrasts(v):
    n,k,ab,al,kb,kl,ub,ul,fb,fl=v
    ans={'coverage':k/n if n else None}
    for name,value in [('uniform_brier',kb-ub),('uniform_log_loss',kl-ul),
                       ('frequency_brier',kb-fb),('frequency_log_loss',kl-fl)]:
        ans[name]=value/k if k else None
    ans['selection_brier']=kb/k-ab/n if k else None
    ans['selection_log_loss']=kl/k-al/n if k else None
    return ans

def percentile(values,q):
    if not values:return None
    p=q*(len(values)-1)
    lo,hi=floor(p),ceil(p)
    return values[lo]+(p-lo)*(values[hi]-values[lo])

def monday(s):
    d=date.fromisoformat(s)
    return d-timedelta(days=d.weekday())

def resample_blocks(rows,cfg):
    grouped={}
    for r in rows:grouped.setdefault(monday(r['cutoff']),[]).append(r)
    first,last=min(grouped),max(grouped)
    weeks=(last-first).days//7+1
    week_sums=[contributions(grouped.get(first+timedelta(weeks=i),[])) for i in range(weeks)]
    observed=contrasts(contributions(rows))
    draws={k:[] for k in observed}
    rng=Random(cfg['seed'])
    for _ in range(cfg['replicates']):
        indices=[]
        while len(indices)<weeks:
            start=rng.randrange(weeks)
            indices.extend((start+j)%weeks for j in range(cfg['block_weeks']))
        total=[sum(items) for items in zip(*(week_sums[i] for i in indices[:weeks]))]
        for name,value in contrasts(total).items():
            if value is not None:draws[name].append(value)
    intervals={}
    for key,vals in draws.items():
        vals.sort()
        intervals[key]=dict(estimate=observed[key],low=percentile(vals,.025),high=percentile(vals,.975),defined=len(vals))
    return dict(weeks=weeks,first_week=str(first),last_week=str(last),block_weeks=cfg['block_weeks'],
                seed=cfg['seed'],replicates=cfg['replicates'],intervals=intervals)

def evaluate(records,p):
    rows=[r for r in records if r['truth'] is not None]
    if not rows: raise ValueError('no scorable holdout fixtures')
    retained,rejected=partition(rows,p['gate']['primary'])
    pops={'all':population(rows),'retained':population(retained),'rejected':population(rejected)}
    boot=resample_blocks(rows,p['uncertainty'])
    criteria=p['decision']
    gates={'size':len(rows)>=criteria['min_scored'],'complete':len(rows)==len(records),
           'coverage':len(retained)/len(rows)>=criteria['min_coverage']}
    for name,interval in boot['intervals'].items():
        if name=='coverage':continue
        margin=criteria['min_brier_gain'] if name.endswith('brier') else criteria['min_log_gain']
        gates[name]=(interval['defined']==p['uncertainty']['replicates'] and interval['estimate'] is not None
                     and interval['estimate']<=-margin and interval['high'] is not None and interval['high']<0)
    exploratory=[]
    for threshold in p['gate']['exploratory']:
        kept,_=partition(rows,threshold)
        # Shared mask for every model, with the same IDs available in the forecast ledger.
        result=population(kept)
        compact={k:{m:v[m] for m in ('brier','log_loss')} for k,v in (result['models'] or {}).items()}
        exploratory.append(dict(threshold=threshold,n=len(kept),coverage=len(kept)/len(rows),
                                fixture_set_sha256=result['fixture_set_sha256'],models=compact))
    return dict(scheduled=len(records),scored=len(rows),missing=len(records)-len(rows),
                issued_scheduled=sum(r['gate']=='ISSUED' for r in records),retained=len(retained),rejected=len(rejected),
                coverage=len(retained)/len(rows),populations=pops,bootstrap=boot,exploratory=exploratory,
                gates=gates,numerical_bar_passed=all(gates.values()),promoted=False,shadow='absent')
