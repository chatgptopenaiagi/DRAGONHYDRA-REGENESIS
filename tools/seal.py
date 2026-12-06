"""Seal verified inputs, run the predeclared experiment, and store its canonical observation."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from kernel import canonical,sha
from observatory import ROOT,read,replay,check

def write_new(p,b):
    if p.exists():
        if p.read_bytes()!=b: raise ValueError('existing sealed file differs: '+str(p))
        return
    with p.open('xb') as f:f.write(b)
def main():
    m=read('RECOVERY-MANIFEST.json')
    cohort=read('evidence/cohort-audit.json')
    survivor=read('evidence/survivor-summary.json')
    m['local_survivor']=dict(source=survivor['source'],head=survivor['head'],summary='evidence/survivor-summary.json',
                             private_manifests=survivor['private_manifests'],dispositions=survivor['dispositions'])
    m['public_cohort_audit']='evidence/cohort-audit.json'
    for name in ['evidence/cohort-audit.json','evidence/survivor-summary.json','evidence/screenshot.json',*cohort['local_sha256']]:
        m['local_sha256'][name]=sha((ROOT/name).read_bytes())
    # Acquisition and survivor manifests stay separate; the tracked summary anchors the private inventory.
    manifest=ROOT/'RECOVERY-MANIFEST.json'
    encoded=json.dumps(m,indent=2,ensure_ascii=False).encode()+b'\n'
    if manifest.read_bytes()!=encoded:
        tmp=manifest.with_suffix('.partial')
        write_new(tmp,encoded);tmp.replace(manifest)
    frozen_inputs=['fixtures/season.json','fixtures/expectations.json','fixtures/swap-example.json','RECOVERY-MANIFEST.json',
                   'kernel.py','experiment.py','instruments.py','observatory.py','scheduler.py']
    freeze={name:sha((ROOT/name).read_bytes()) for name in frozen_inputs}
    write_new(ROOT/'fixtures/FROZEN.json',json.dumps(freeze,indent=2).encode()+b'\n')
    observed=replay()
    expected=read('fixtures/expectations.json')['cases']
    if {r['id']:r['status'] for r in observed['receipts']}!=expected: raise ValueError('acceptance failed')
    (ROOT/'results').mkdir(exist_ok=True)
    write_new(ROOT/'results/observed.json',canonical(observed)+b'\n')
    print('Observed SHA-256',check(observed))
if __name__=='__main__': main()
