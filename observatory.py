"""Read-only local interface to the frozen disagreement experiment."""
import argparse
import sys
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from experiment import run
from scheduler import select_backend
from kernel import instant, as_of, canonical, compare, decode, ledger, sha

ROOT=Path(__file__).resolve().parent
def read(name):
    return decode((ROOT/name).read_bytes())

def verify_files(root, manifest):
    for name,digest in manifest.items():
        path=(root/name).resolve(strict=True)
        if not path.is_relative_to(root) or sha(path.read_bytes()) != digest:
            raise ValueError('frozen file mismatch: '+name)

def experiment_receipts(card, screen, labels):
    chain=ledger([card])
    screenshot_chain=ledger([screen])
    pub=card['source_published_at']
    observed=max((card['observed_at'],screen['observed_at']),key=instant)
    visual=screen['forecast_pct']
    checks=[
        ('documented-reference',visual,observed,'observed','visible H/D/A row checked against release narrative'),
        ('reported-transposition',screen['displayed_claim_pct'],observed,'observed','independent visual transcription of Qwen prose'),
        ('incomplete-evidence',None,observed,'observed','synthetic omission'),
        ('reformatted-order',list(reversed(visual)),observed,'observed','synthetic reorder'),
        ('incomplete-claim',visual[:2],observed,'observed','synthetic missing label'),
        ('impossible-value',[[labels[0],110],*visual[1:]],observed,'observed','synthetic invalid numeric'),
        ('observed-at-publication',visual,pub,'observed','actual capture-clock control'),
        ('reconstructed-at-publication',visual,pub,'reconstructed-publication','retrospective availability assumption'),
        ('at-listed-kickoff',visual,screen['listed_kickoff'],'reconstructed-publication','release evidence unavailable at scheduled kickoff')]
    out=[]
    for name,value,cutoff,mode,kind in checks:
        revision=as_of(chain,cutoff,mode)
        screenshot=as_of(screenshot_chain,cutoff,mode)
        ref=revision['evidence']['expected_pct'] if revision else None
        candidate=value if screenshot else None
        result=compare(ref,candidate,labels)
        record=dict(id=name,origin=kind,clock=mode,cutoff=cutoff,source_published_at=pub,
                    local_observed_at=observed,reference_observed_at=card['observed_at'],screenshot_observed_at=screen['observed_at'],
                    evidence_sha256=chain[0]['sha256'],screenshot_evidence_sha256=screenshot_chain[0]['sha256'],
                    source_url=card['source_url'],screenshot_url=screen['source_url'],screenshot_sha256=screen['source_sha256'],
                    source_sha256=card['source_sha256'],reference_pct=ref,candidate_pct=candidate,**result)
        out.append(dict(record,receipt_sha256=sha(canonical(record))))
    return out,chain,screenshot_chain

def replay():
    recovery=read('RECOVERY-MANIFEST.json')
    verify_files(ROOT,recovery['local_sha256'])
    verify_files(ROOT,read('fixtures/FROZEN.json'))
    fixture=read('fixtures/season.json')
    receipts,chain,screens=experiment_receipts(read('evidence/historical.json'),read('evidence/screenshot.json'),fixture['labels'])
    return dict(schema=1,backend=select_backend(),receipts=receipts,evidence_ledger=chain,screenshot_ledger=screens,comparison=run(fixture))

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
        sys.stdout.buffer.write(canonical(report)+b'\n')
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
