"""Exercise the documented PowerShell surface and record actual results independently of fixtures."""
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from kernel import decode,canonical,sha
from observatory import ROOT,read

def main():
    cli=read('CAPABILITY-REGISTRY.json')['cli_path_only']['pwsh']
    prefix=[cli,'-NoProfile','-File',str(ROOT/'Observatory.ps1')]
    rows=[]
    ref=(ROOT/'results/observed.json').read_bytes()
    repeats=[]
    for args in ([],['compare','-InputFile',str(ROOT/'fixtures/swap-example.json')],['test'],['verify'],['replay'],['replay']):
        cmd=prefix+args
        start=time.perf_counter_ns()
        sub=subprocess.run(cmd,cwd=ROOT,capture_output=True,timeout=45)
        elapsed=time.perf_counter_ns()-start
        action=args[0] if args else 'show'
        out=sub.stdout; err=sub.stderr
        row=dict(action=action,argv=cmd,exit=sub.returncode,elapsed_ns=elapsed,
                 stdout_sha256=sha(out),stderr_sha256=sha(err),stdout_bytes=len(out))
        if sub.returncode:
            print((out+err).decode('utf-8','replace')[-3500:])
            raise RuntimeError('failed '+action)
        if action=='compare':
            verdict=decode(out)
            assert verdict['status']=='CONTRADICTED' and set(verdict['differences_pct'])=={'Draw','Away'}
        elif action=='test':
            log=(out+err).decode('utf-8','replace').replace('\r\n','\n')
            count=re.search(r'Ran (\d+) tests?',log)
            if not count or not re.search(r'^OK\s*$',log,re.M): raise RuntimeError('unexpected suite outcome')
            row.update(tests=int(count[1]),failed=0,errors=0,skipped=0)
            (ROOT/'results/test-run.txt').write_bytes(log.encode())
        elif action=='show':
            if not all(word in out for word in (b'CONTRADICTED',b'REPRODUCED',b'ABSTAINED',b'Synthetic')):
                raise ValueError('incomplete default display')
        elif action=='verify':
            if sha(ref).encode() not in out: raise ValueError('verification digest missing')
        elif action=='replay':
            canonical_out=canonical(decode(out))+b'\n'
            if canonical_out!=ref: raise ValueError('PowerShell replay payload mismatch')
            row.update(canonical_sha256=sha(canonical_out),raw_matches_frozen=out==ref)
            repeats.append(out)
        rows.append(row)
    if repeats[0]!=repeats[1]: raise ValueError('stdout replay differs between PowerShell processes')
    data=dict(observed_at=datetime.now(timezone.utc).isoformat(),cwd=str(ROOT),runs=rows,
              repeat_stdout_identical=True,canonical_replay_sha256=sha(ref))
    (ROOT/'results/powershell-runs.json').write_bytes(json.dumps(data,indent=2).encode()+b'\n')
    print('PowerShell entry points:',len(rows),'passed;',rows[2]['tests'],'tests; canonical SHA-256',sha(ref))
    print('Raw versus frozen:',rows[-1]['raw_matches_frozen'])
if __name__=='__main__': main()
