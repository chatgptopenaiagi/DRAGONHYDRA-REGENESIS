"""Frozen synthetic model-development, calibration and temporal holdout experiment."""
from instruments import calibration, count, ensemble, entropy, score_model, scores, wilson
from kernel import instant, training_before

def outcome(row):
    h,a = map(count, row['goals'])
    return 0 if h>a else 2 if h<a else 1

def mean_scores(p, rows):
    pairs = [scores(p,outcome(row)) for row in rows]
    return tuple(sum(col)/len(rows) for col in zip(*pairs))

def run(fixture):
    c,h,end = (instant(fixture[k]) for k in ('calibration_at','holdout_at','score_as_of'))
    if not c < h < end:
        raise ValueError('invalid phase cutoffs')
    if fixture['domain']!='football-1x2' or fixture['labels']!=['Home','Draw','Away']:
        raise ValueError('incompatible score adapter')
    rows=fixture['matches']
    if len({r['id'] for r in rows}) != len(rows):
        raise ValueError('duplicate match id')
    train=training_before(rows,fixture['calibration_at'])
    tuning=[r for r in training_before(rows,fixture['holdout_at']) if c <= instant(r['event_at']) < h]
    hold=[r for r in training_before(rows,fixture['score_as_of']) if h <= instant(r['event_at']) < end]
    if not train or not tuning or not hold:
        raise ValueError('each phase needs observed results')
    n=len(train)
    gh,ga=(sum(count(r['goals'][i]) for r in train)/n for i in range(2))
    freq=tuple((1+sum(outcome(r)==i for r in train))/(3+n) for i in range(3))
    baseline=(1/3,)*3
    pois=score_model(gh,ga)
    dc=score_model(gh,ga,-0.07)
    grid=(0,0.25,0.5,0.75,1)
    blends={w:ensemble([dc,baseline],[w,1-w]) for w in grid}
    weight=min(grid,key=lambda w:mean_scores(blends[w],tuning)[0])
    models={'uniform':baseline,'laplace-frequency':freq,'poisson':pois,'dixon-coles':dc,'calibrated-blend':blends[weight]}
    results={}
    for name,p in models.items():
        brier,loss=mean_scores(p,hold)
        pairs=[(p[0],int(outcome(r)==0)) for r in hold]
        cells,ece=calibration(pairs)
        correct=sum(y for _,y in pairs)
        results[name]=dict(probabilities=p,brier=brier,log_loss=loss,entropy_bits=entropy(p),
                           home_reliability=cells,home_ece=ece,home_frequency_wilson95=wilson(correct,len(hold)))
    return dict(data='synthetic',clock='observed fixture timestamps', labels=fixture['labels'],
                train=[r['id'] for r in train],calibration=[r['id'] for r in tuning],holdout=[r['id'] for r in hold],
                cutoffs={k:fixture[k] for k in ('calibration_at','holdout_at','score_as_of')},
                issue_time=fixture['holdout_at'],calibrated_dc_weight=weight,models=results,
                holdout_results=[{'id':r['id'],'outcome':fixture['labels'][outcome(r)]} for r in hold],
                poisson_dc_total_variation=0.5*sum(abs(x-y) for x,y in zip(pois,dc)),
                sensitivity_home_rate_plus_0_1=score_model(gh+0.1,ga)[0]-pois[0],
                promotion='none; synthetic holdout only')
