"""Read-only replay and explicit initial publication of a versioned local experiment."""
import argparse
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT)]
from kernel import canonical,decode,sha
from observatory import read
from scheduler import select_backend
from models import archive_matches,forecast
from evaluation import evaluate
from storage import encode,export,read_index,validate_index

PREREG_HASH='ef6f738db6529315a0e009ade66261c2a0482a33585cb8eaecaaa09a9c0f3674'
PREREG_COMMIT='10c4d2a80ded36b785f758be8479846774ee731c'
PUBLISHED=HERE/'v1'

def protocol():
    b=(HERE/'protocol.json').read_bytes()
    if sha(b)!=PREREG_HASH:raise ValueError('preregistered protocol digest differs')
    return decode(b)

def verify_checkpoint():
    receipt=(ROOT/'ENGINEERING-RECEIPT.json').read_bytes()
    if sha(receipt)!='68bf63525eae2322cce2db30d124269d6996ca7c0f0881d4be89427a4a76fa64':
        raise ValueError('original engineering receipt differs')
    for name,digest in decode(receipt)['artifact_sha256'].items():
        if sha((ROOT/name).read_bytes())!=digest:raise ValueError('original checkpoint differs: '+name)

def calculate():
    verify_checkpoint()
    p=protocol()
    data=(ROOT/p['source']).read_bytes()
    if sha(data)!=p['source_sha256']:raise ValueError('source snapshot differs')
    source=read('evidence/cohort-audit.json')['retained_season']
    matches=archive_matches(decode(data))
    rows=forecast(matches,p)
    meta=dict(id=p['id'],version=1,labels=p['labels'],preregistration_commit=PREREG_COMMIT,
              protocol_sha256=PREREG_HASH,data_sha256=sha(data),source_url=source['url'],rights=source['rights'],
              actual_capture=source['actual_local_observation'],source_published_at=source['source_published_at'],
              clock=p['clock'],season_rows=len(matches),backend=select_backend(),
              holdout=[p['holdout_start'],p['holdout_end']],threshold=p['gate']['primary'])
    return dict(schema=1,experiment=meta,summary=evaluate(rows,p),forecasts=rows)

def blob(obj):return canonical(obj)+b'\n'

def frozen(directory=PUBLISHED):
    manifest=decode((directory/'SHA256.json').read_bytes())
    if set(manifest)!={'experiment.sqlite3','observatory.json'}:raise ValueError('unexpected artifact names')
    for key,h in manifest.items():
        if sha((directory/key).read_bytes())!=h:raise ValueError('frozen artifact differs: '+key)
    return decode((directory/'observatory.json').read_bytes())

def verify(directory=PUBLISHED):
    view=frozen(directory)
    expected=calculate()
    if blob(expected)!=(directory/'observatory.json').read_bytes():raise ValueError('frozen read-only view differs')
    with closing(read_index(directory/'experiment.sqlite3')) as db:validate_index(db,expected)
    return sha(blob(view))

def build():
    if PUBLISHED.exists():return verify()
    view=calculate()
    # The directory rename publishes the ledger, export and digests together after validation.
    with tempfile.TemporaryDirectory(dir=HERE,prefix='.build-') as tmp:
        stage=Path(tmp)/'v1';stage.mkdir()
        with closing(sqlite3.connect(stage/'experiment.sqlite3')) as db:
            encode(db,view['experiment'],view['summary'],view['forecasts'])
        with closing(read_index(stage/'experiment.sqlite3')) as db:
            validate_index(db,view)
            (stage/'observatory.json').write_bytes(blob(export(db)))
        hashes={n:sha((stage/n).read_bytes()) for n in ('experiment.sqlite3','observatory.json')}
        (stage/'SHA256.json').write_bytes(blob(hashes))
        frozen(stage)
        try:stage.rename(PUBLISHED)
        except FileExistsError:pass
    return verify()

def show(view):
    s=view['summary']
    print('DHR-BL-001 | Bundesliga 2018-19 | retrospective next-day clock')
    print(f"{s['scored']} scored; {s['retained']} issued; {s['rejected']} abstained; coverage {s['coverage']:.1%}")
    print('Model           Full Brier  Full log loss  Retained Brier  Retained log loss')
    for m,full in s['populations']['all']['models'].items():
        kept=s['populations']['retained']['models'][m]
        print(f"{m:14} {full['brier']:10.5f} {full['log_loss']:14.5f} {kept['brier']:15.5f} {kept['log_loss']:18.5f}")
    print('Numerical bar passed:',s['numerical_bar_passed'],'| Promotion:',s['promoted'],'| Shadow cohort:',s['shadow'])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['show','build','verify','replay'])
    action=parser.parse_args().action
    if action=='build':print('Built/verified',build())
    elif action=='verify':print('Checkpoint, replay, SQL, outcome associations and hashes verified',verify())
    elif action=='replay':sys.stdout.buffer.write(blob(calculate()))
    else:show(frozen())
if __name__=='__main__':main()
