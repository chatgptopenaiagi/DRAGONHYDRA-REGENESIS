"""Versioned SQLite storage and lossless, read-only Observatory export."""
import math
import sqlite3
from contextlib import closing
from kernel import canonical,compare,decode,sha
from models import LABELS,MODELS

SCHEMA="""
PRAGMA user_version=1;
CREATE TABLE experiment(id TEXT PRIMARY KEY, metadata TEXT NOT NULL, summary TEXT NOT NULL);
CREATE TABLE fixture(experiment TEXT NOT NULL REFERENCES experiment(id), id TEXT NOT NULL,
    cutoff TEXT NOT NULL, gate TEXT NOT NULL CHECK(gate IN ('ISSUED','ABSTAINED')),
    truth TEXT CHECK(truth IN ('Home','Draw','Away')), body TEXT NOT NULL,
    PRIMARY KEY(experiment,id));
CREATE TABLE probability(experiment TEXT NOT NULL, fixture TEXT NOT NULL, model TEXT NOT NULL,
    label TEXT NOT NULL CHECK(label IN ('Home','Draw','Away')), p REAL NOT NULL CHECK(p>=0 AND p<=1),
    PRIMARY KEY(experiment,fixture,model,label), FOREIGN KEY(experiment,fixture) REFERENCES fixture(experiment,id));
CREATE INDEX fixture_cutoff ON fixture(experiment,cutoff);
"""
def dump(obj):return canonical(obj).decode('utf-8')

def validate_receipt(r):
    body=dict(r)
    receipt=body.pop('receipt_sha256')
    if sha(canonical(body))!=receipt:raise ValueError('receipt digest mismatch')
    forecast=body.pop('forecast_sha256')
    for key in ('truth','ft','scored_revision_eligible'):body.pop(key)
    if sha(canonical(body))!=forecast:raise ValueError('as-issued digest mismatch')

def encode(db,meta,summary,rows):
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript(SCHEMA)
    with db:
        db.execute('INSERT INTO experiment VALUES(?,?,?)',(meta['id'],dump(meta),dump(summary)))
        for r in rows:
            validate_receipt(r)
            body=dict(r)
            predictions=body.pop('probabilities')
            cols=[body.pop(key) for key in ('id','cutoff','gate','truth')]
            db.execute('INSERT INTO fixture VALUES(?,?,?,?,?,?)',(meta['id'],*cols,dump(body)))
            values=[(meta['id'],r['id'],model,label,predictions[model][label]) for model in MODELS for label in LABELS]
            db.executemany('INSERT INTO probability VALUES(?,?,?,?,?)',values)

def export(db):
    if db.execute('PRAGMA user_version').fetchone()[0]!=1: raise ValueError('unknown ledger schema')
    experiments=db.execute('SELECT id,metadata,summary FROM experiment').fetchall()
    if len(experiments)!=1:raise ValueError('expected one sealed experiment')
    eid,meta,summary=experiments[0]
    grouped={}
    for fid,model,label,p in db.execute('SELECT fixture,model,label,p FROM probability WHERE experiment=?',(eid,)):
        grouped.setdefault(fid,{}).setdefault(model,{})[label]=p
    records=[]
    for fid,cut,gate,truth,body in db.execute('SELECT id,cutoff,gate,truth,body FROM fixture WHERE experiment=?',(eid,)):
        r=dict(decode(body),id=fid,cutoff=cut,gate=gate,truth=truth,probabilities=grouped.pop(fid))
        if set(r['probabilities'])!=set(MODELS) or any(set(p)!=set(LABELS) for p in r['probabilities'].values()):
            raise ValueError('incomplete outcome-keyed probability table')
        validate_receipt(r)
        records.append(r)
    if grouped:raise ValueError('orphan probability row')
    return dict(schema=1,experiment=decode(meta),summary=decode(summary),forecasts=sorted(records,key=lambda r:(r['cutoff'],r['home'],r['away'])))

def read_index(path):
    return sqlite3.connect(path.resolve(strict=True).as_uri()+'?mode=ro&immutable=1',uri=True)

def validate_index(db,expected):
    if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or db.execute('PRAGMA foreign_key_check').fetchall():
        raise ValueError('SQLite integrity check failed')
    actual=export(db)
    if canonical(actual)!=canonical(expected): raise ValueError('SQLite export differs from independent replay')
    for reference,candidate in zip(expected['forecasts'],actual['forecasts']):
        for model in MODELS:
            source=reference['probabilities'][model]
            stored=candidate['probabilities'][model]
            pairs=lambda values:[[k,100*v] for k,v in values.items()]
            if compare(pairs(source),pairs(stored),LABELS)['status']!='REPRODUCED':
                raise ValueError('contradiction engine rejected stored labels')
    db.create_function('negative_log',1,lambda x:-math.log(x),deterministic=True)
    for pop,mask in [('all','1'),('retained',"f.gate='ISSUED'"),('rejected',"f.gate='ABSTAINED'")]:
        sql=f"""SELECT model, COUNT(*), AVG(b), AVG(l) FROM (
            SELECT p.fixture,p.model,SUM((p.p-(p.label=f.truth))*(p.p-(p.label=f.truth))) AS b,
            MAX(CASE WHEN p.label=f.truth THEN negative_log(p.p) END) AS l
            FROM probability p JOIN fixture f ON f.experiment=p.experiment AND f.id=p.fixture
            WHERE f.truth IS NOT NULL AND {mask} GROUP BY p.fixture,p.model) GROUP BY model"""
        grouped=db.execute(sql).fetchall()
        group=expected['summary']['populations'][pop]
        if len(grouped)!=(len(MODELS) if group['n'] else 0):raise ValueError('missing SQL comparison group')
        for model,n,brier,loss in grouped:
            m=group['models'][model]
            if n!=group['n'] or abs(m['brier']-brier)>1e-12 or abs(m['log_loss']-loss)>1e-12:
                raise ValueError('independent SQL score mismatch')
