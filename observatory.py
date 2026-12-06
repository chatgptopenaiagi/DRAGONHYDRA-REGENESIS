"""Read-only local interface to the frozen disagreement experiment."""
import argparse
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from experiment import run
from kernel import as_of, canonical, compare, decode, ledger, sha

ROOT=Path(__file__).resolve().parent
def read(name):
    return decode((ROOT/name).read_bytes())

def verify_files(root, manifest):
    for name,digest in manifest.items():
        path=(root/name).resolve(strict=True)
        if not path.is_relative_to(root) or sha(path.read_bytes()) != digest:
            raise ValueError('frozen file mismatch: '+name)

def experiment_receipts(card, labels):
    chain=ledger([card])
    pub,obs=card['source_published_at'],card['observed_at']
    expected,claim=card['expected_pct'],card['reported_claim_pct']
    checks=[
        ('documented-reference',expected,obs,'observed','reference transcription control'),
        ('reported-transposition',claim,obs,'observed','labeled claim reconstructed from pinned narrative'),
        ('incomplete-evidence',None,obs,'observed','synthetic omission'),
        ('reformatted-order',list(reversed(expected)),obs,'observed','synthetic reorder'),
        ('incomplete-claim',expected[:2],obs,'observed','synthetic missing label'),
        ('impossible-value',[[labels[0],110],*expected[1:]],obs,'observed','synthetic invalid numeric'),
        ('observed-at-publication',expected,pub,'observed','actual capture-clock control'),
        ('reconstructed-at-publication',expected,pub,'reconstructed-publication','retrospective availability assumption')]
    out=[]
    for name,candidate,cutoff,mode,kind in checks:
        rev=as_of(chain,cutoff,mode)
        ref=rev['evidence']['expected_pct'] if rev else None
        result=compare(ref,candidate,labels)
        record=dict(id=name,origin=kind,clock=mode,cutoff=cutoff,source_published_at=pub,
                    local_observed_at=obs,evidence_sha256=chain[0]['sha256'],source_url=card['source_url'],
                    source_sha256=card['source_sha256'],reference_pct=ref,candidate_pct=candidate,**result)
        out.append(dict(record,receipt_sha256=sha(canonical(record))))
    return out,chain

def replay():
    recovery=read('RECOVERY-MANIFEST.json')
    verify_files(ROOT,recovery['local_sha256'])
    verify_files(ROOT,read('fixtures/FROZEN.json'))
    fixture=read('fixtures/season.json')
    receipts,chain=experiment_receipts(read('evidence/historical.json'),fixture['labels'])
    return dict(schema=1,receipts=receipts,evidence_ledger=chain,comparison=run(fixture))

def check(report):
    expected=read('fixtures/expectations.json')['cases']
    statuses={r['id']:r['status'] for r in report['receipts']}
    if statuses != expected:
        raise ValueError('acceptance expectations differ from observed receipts')
    if canonical(report)+b'\n' != (ROOT/'results/observed.json').read_bytes():
        raise ValueError('replay differs from frozen observations')
    return sha(canonical(report)+b'\n')

def main():
    parser=argparse.ArgumentParser(description='DRAGONHYDRA Disagreement Observatory')
    parser.add_argument('action',choices=['show','replay','verify','compare'],nargs='?',default='show')
    parser.add_argument('--input',type=Path,help='local labeled comparison JSON')
    args=parser.parse_args()
    action=args.action
    if action=='compare':
        if args.input is None:
            parser.error('compare requires --input')
        data=decode(args.input.read_bytes())
        labels=data['labels']
        result=compare(data.get('reference_pct'),data.get('candidate_pct'),labels)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    if args.input is not None:
        parser.error('--input applies to compare')
    report=replay()
    if action=='replay':
        print(canonical(report).decode())
    elif action=='verify':
        print('Verified offline replay SHA-256',check(report))
    else:
        print('DRAGONHYDRA DISAGREEMENT OBSERVATORY')
        print('Leyton Orient / Peterboro | document-level comparison')
        evidence=report['evidence_ledger'][0]['evidence']
        print('Published',evidence['source_published_at'],'| locally observed',evidence['observed_at'])
        print(evidence['source_url'])
        for r in report['receipts']:
            print(f"{r['status']:13} {r['id']:31} {r['reason']}")
            for label,delta in r.get('differences_pct',{}).items():
                print(f"  {label}: reference {delta['reference']}%, claim {delta['claim']}%")
        print('\nSynthetic chronological holdout | mean scores (lower is better)')
        for name,m in report['comparison']['models'].items():
            print(f"{name:20} Brier {m['brier']:.6f}  Log loss {m['log_loss']:.6f}")
        print('\nCPU | pure Python | provenance and telemetry in the project registries')
        print('Fixtures:',len(report['comparison']['train']),'training,',len(report['comparison']['calibration']),
              'calibration,',len(report['comparison']['holdout']),'holdout.')
        print('Synthetic results provide no prospective performance estimate.')
    return 0

if __name__=='__main__':
    try:
        raise SystemExit(main())
    except (ValueError,KeyError,OSError) as exc:
        sys.exit('Verification failed: '+str(exc))
