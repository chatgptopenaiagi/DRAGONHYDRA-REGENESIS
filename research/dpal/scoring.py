"""A separate scoring boundary opens test outcomes only after verifying the issue seal."""
from datetime import date
import json
import sys
import tempfile
from pathlib import Path
from source import HERE,LABELS,PREREG,canonical,digest,frozen,previous_hashes,read_role
from issuance import rebuild,scored
from analysis import evaluate
ISSUED_COMMIT='2be9d372d2c5c393397ffc4e04d019a15983fdcd'
ANCHORS={'validation.json':'61169da5d4bc5c1b3ea886def89405fc35d755d48eb7698a377668b441108326','forecasts.jsonl':'f2220eb030127f4eb9185d961690334083515d127c1b37ea8589dab1093f7c43'}
OUT=HERE/'results'
def encoded(x):return canonical(x)+b'\n'
def receipt_lines(rows):return b''.join(encoded(r) for r in rows)
def sealed(path=HERE/'issued'):
    contents={}
    for name,h in ANCHORS.items():
        b=(path/name).read_bytes()
        if digest(b)!=h:raise ValueError('forecast issuance seal differs: '+name)
        contents[name]=b
    sel=json.loads(contents['validation.json']);rows=[json.loads(line) for line in contents['forecasts.jsonl'].splitlines()]
    for row in rows:
        body=dict(row);h=body.pop('forecast_sha256')
        if digest(canonical(body))!=h or any(k in body for k in ('truth','goals','ft','y','score')):raise ValueError('invalid issue receipt')
    return sel,rows
def calculate():
    p,_=frozen();previous_hashes(p)
    sel,issued=sealed()
    cutoff=date.fromisoformat(p['calendar']['score_cutoff']);truth=[]
    for rec in read_role('sealed-test',True):
        y=scored(rec,cutoff)
        versions=[v for v in rec.revisions if v.eligible<cutoff]
        v=max(versions,key=lambda z:z.eligible) if versions else None
        row=dict(id=rec.fixture.key,ft=list(v.goals) if v else None,truth=LABELS[y] if y is not None else None,
                 eligible_at_reconstructed=str(v.eligible) if v else None,scored_as_of=str(cutoff),
                 publication_time=None)
        truth.append(dict(row,truth_sha256=digest(canonical(row))))
    s,strata,curves=evaluate(issued,truth,sel,p)
    s.update(id=p['id'],preregistration_commit=PREREG,issuance_commit=ISSUED_COMMIT,issue_sha256=ANCHORS['forecasts.jsonl'],
             selected_models=sel['selected_models'],adaptive_rule=sel['adaptive'])
    return {'summary.json':encoded(s),'truth.jsonl':receipt_lines(truth),'strata.json':encoded(strata),
            'risk-coverage.json':encoded({'columns':['retained_n','coverage','mean_brier','mean_log_loss'],'curves':curves})}
def verify():
    hashes=json.loads((OUT/'SHA256.json').read_bytes());sel,issued=rebuild()
    if digest(encoded(sel))!=ANCHORS['validation.json'] or digest(receipt_lines(issued))!=ANCHORS['forecasts.jsonl']:
        raise ValueError('validation or outcome-free issuance replay mismatch')
    values=calculate()
    if set(hashes)!=set(values):raise ValueError('artifact set differs')
    for name,b in values.items():
        if (OUT/name).read_bytes()!=b or hashes[name]!=digest(b):raise ValueError('scoring replay mismatch: '+name)
    return hashes['summary.json']
def main(action):
    if action=='score':
        if not OUT.exists():
            values=calculate()
            with tempfile.TemporaryDirectory(dir=HERE,prefix='.score-') as tmp:
                stage=Path(tmp)/'results';stage.mkdir()
                for n,b in values.items():(stage/n).write_bytes(b)
                (stage/'SHA256.json').write_bytes(encoded({n:digest(b) for n,b in values.items()}))
                try:stage.rename(OUT)
                except FileExistsError:pass
        print('Scored and verified',verify())
    elif action=='verify':print('Verified selection, issuance, scoring, strata and all risk curves',verify())
    elif action=='replay':sys.stdout.buffer.write(calculate()['summary.json'])
    elif action=='show':
        b=(OUT/'summary.json').read_bytes()
        if digest(b)!=json.loads((OUT/'SHA256.json').read_bytes())['summary.json']:raise ValueError('summary digest mismatch')
        s=json.loads(b);print('DHR-DPAL-001 | Netherlands + Portugal | fixed test states | retrospective clock')
        print('Scored',s['scored'],'coverage',f"{s['coverage']:.2%}",'selected rule',s['adaptive_rule'])
        for k in ('draw_log_loss','dynamic_dc_vs_static_log_loss','adaptive_vs_entropy_brier'):
            i=s['uncertainty']['intervals'][k];print(k,f"{i['estimate']:+.6f}",[round(x,6) for x in i['family_adjusted']])
        print('Numerical bar passed',s['numerical_pass'],'promoted',s['promoted'])
    else:raise ValueError('unknown action')
