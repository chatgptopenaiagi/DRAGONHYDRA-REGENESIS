"""Frozen source boundary. The projection scanner skips unwanted JSON values lexically."""
from dataclasses import dataclass
from datetime import date,timedelta
from hashlib import sha256
import json
from pathlib import Path
import re
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LABELS=('Home','Draw','Away')
PREREG='3b640aaaa68fd8c9b947365a75dc71ed4aeccf71'
def digest(b):return sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def frozen():
    paths={'protocol.json':'6e6e5b9564ba10502bfe3b9051137779d3c815f2610e3415135b1ea7f8906ee0',
           'SOURCE-MANIFEST.json':'cd12ddfcd2e3885fcdb3c20ff6ab8d20bd0d460156e353c3eea7e1c8014c6d9f'}
    result=[]
    for name,expected in paths.items():
        b=(HERE/name).read_bytes()
        if digest(b)!=expected:raise ValueError('preregistration anchor differs: '+name)
        result.append(json.loads(b))
    return result
def previous_hashes(p):
    files={'original':'results/observed.json','bundesliga':'research/bundesliga/v1/observatory.json',
           'bundesliga_sqlite':'research/bundesliga/v1/experiment.sqlite3'}
    found={k:digest((ROOT/v).read_bytes()) for k,v in files.items()}
    if found!=p['before']:raise ValueError('earlier checkpoint changed')
    return found
@dataclass(frozen=True)
class Fixture:
    league:str
    season:str
    day:date
    home:str
    away:str
    @property
    def key(self):return digest(canonical([self.league,self.season,str(self.day),self.home,self.away]))
@dataclass(frozen=True)
class Revision:
    eligible:date
    goals:tuple
@dataclass(frozen=True)
class Record:
    fixture:Fixture
    revisions:tuple

STRING=re.compile(r'"(?:[^"\\]|\\.)*"')
def space(s,i):
    while i<len(s) and s[i].isspace():i+=1
    return i
def end_value(s,i):
    """Skip a complete JSON token without interpreting primitive values."""
    i=space(s,i)
    if s[i]=='"':return STRING.match(s,i).end()
    if s[i] not in '[{':
        j=i
        while j<len(s) and s[j] not in ',}] \t\r\n':j+=1
        return j
    depth=1;i+=1
    while depth:
        if s[i]=='"':i=STRING.match(s,i).end();continue
        if s[i] in '[{':depth+=1
        if s[i] in ']}':depth-=1
        i+=1
    return i
def fields(s,i):
    i=space(s,i)
    if s[i]!='{':raise ValueError('expected JSON object')
    i=space(s,i+1)
    while s[i]!='}':
        key=STRING.match(s,i)
        name=json.loads(key.group())
        i=space(s,key.end())
        if s[i]!=':':raise ValueError('missing separator')
        start=space(s,i+1);stop=end_value(s,start)
        yield name,start,stop
        i=space(s,stop)
        if s[i]==',':i=space(s,i+1)
        elif s[i]!='}':raise ValueError('invalid member')
def schedule_projection(b):
    s=b.decode('utf-8-sig')
    entries=[i for name,i,_ in fields(s,0) if name=='matches']
    if len(entries)!=1 or s[entries[0]]!='[':raise ValueError('invalid match list')
    i=space(s,entries[0]+1)
    while s[i]!=']':
        selected={k:json.loads(s[a:z]) for k,a,z in fields(s,i) if k in ('date','team1','team2')}
        yield selected
        i=space(s,end_value(s,i))
        if s[i]==',':i=space(s,i+1)

def explicit_ft(score):
    if score is None:return None
    if isinstance(score,list):
        if len(score)!=2 or any(type(g) is not int or g<0 for g in score):
            raise ValueError('invalid reported score')
        # Upstream serializes @reported as a flat array, separately from explicit @ft.
        return None
    if not isinstance(score,dict):raise ValueError('unsupported score representation')
    ft=score.get('ft')
    if ft is not None and (not isinstance(ft,list) or len(ft)!=2 or any(type(g) is not int or g<0 for g in ft)):
        raise ValueError('invalid FT score')
    return ft

def read_role(role,with_scores=False):
    p,manifest=frozen();all_rows=[]
    for name,meta in manifest['files'].items():
        if meta['role']!=role:continue
        b=(HERE/'sources'/name).read_bytes()
        if digest(b)!=meta['sha256']:raise ValueError('source checksum differs')
        league=name[:2];season=name[3:10]
        start=date(int(season[:4]),7,1);stop=date(start.year+1,7,1)
        rows=json.loads(b)['matches'] if with_scores else schedule_projection(b)
        for row in rows:
            day=date.fromisoformat(row['date'])
            if not start<=day<stop:continue
            f=Fixture(league,season,day,row['team1'],row['team2'])
            if not f.home or not f.away or f.home==f.away:raise ValueError('invalid team keys')
            ft=explicit_ft(row.get('score')) if with_scores else None
            if ft is not None and (len(ft)!=2 or any(type(g) is not int or g<0 for g in ft)):raise ValueError('invalid FT score')
            all_rows.append(Record(f,() if ft is None else (Revision(day+timedelta(days=1),tuple(ft)),)))
    if len({r.fixture.key for r in all_rows})!=len(all_rows):raise ValueError('duplicate fixture identity')
    return sorted(all_rows,key=lambda r:(r.fixture.day,r.fixture.league,r.fixture.home,r.fixture.away))

def available(records,cutoff):
    rows=[]
    for rec in records:
        f=rec.fixture
        if f.day>=cutoff:continue
        dates=set()
        for rev in rec.revisions:
            if rev.eligible<=f.day or rev.eligible in dates:raise ValueError('impossible or ambiguous revision date')
            dates.add(rev.eligible)
        versions=[v for v in rec.revisions if v.eligible<cutoff]
        if versions:rows.append((f,max(versions,key=lambda v:v.eligible)))
    return sorted(rows,key=lambda t:(t[0].day,t[0].home,t[0].away))
