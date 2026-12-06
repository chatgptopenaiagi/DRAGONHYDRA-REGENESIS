"""Reconcile the physical inbox offline. Source records stay in the private state directory."""
from pathlib import Path
import collections, csv, hashlib, io, json, os, re, sqlite3, sys, tempfile, zipfile
from datetime import datetime, timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import ROOT, STATE, check, mkdir, save
ARCH=Path(r"C:\xampp\DRAGONHYDRA-FOOTBALL-DATA")
INBOX=ARCH/"inbox"
BASE=STATE/"historical"
PINS={"catalog":"a076d46078271f4ac46459795a703b05de3a9eed3820fba81cf257dd4b8fa2a0","preservation":"5f6ecbeaa20e54d5f8bb259ac178a9446375499792793bb73e5dbd11c535d68f","quality":"8cb5e6d0093c7f065a79dfc7f30931339b2904eb93f1a5d8a25347ebc31699a6"}
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def utc():return datetime.now(timezone.utc).isoformat(timespec="microseconds")
for mod,h in PINS.items():
    if sha(check(ARCH/"tools"/(mod+".py"),ARCH).read_bytes())!=h:raise ValueError("Archive parser version changed")
sys.path.insert(0,str(ARCH/"tools"))
from catalog import catalog
from preservation import browser_origin,origin,csv_members
from quality import inspect_csv,iso_date
if sha(check(ARCH/"sources/publisher-listings.json",ARCH).read_bytes())!="f1594fedbdc887aa48f4e8ce79fbb64132b8820155743339e8020446613c1cc1":raise ValueError("Publisher catalogue changed; review its mappings before using it")
_,ASSETS=catalog()
URL={origin(a["source_url"]).casefold():a for a in ASSETS.values()}
DIV={a["division"]:a for a in ASSETS.values() if a["kind"]=="division_csv"}
COUNTRY={a["country"].casefold():a for a in ASSETS.values() if a["kind"]=="country_csv"}

def custody(body):
    h=sha(body);path=check(BASE/"objects"/h[:2]/h,ROOT)
    if not path.exists():save(path,body)
    if sha(path.read_bytes())!=h:raise ValueError("Custody mismatch")
    return h

def scan():
    files=[];excluded=[]
    for folder,dirs,names in os.walk(check(INBOX),followlinks=False):
        for name in list(dirs):
            try:check(Path(folder)/name,INBOX)
            except ValueError:dirs.remove(name);excluded.append([str((Path(folder)/name).relative_to(INBOX)),"redirected directory"])
        for name in names:
            p=Path(folder)/name
            if p.suffix.lower() not in (".csv",".zip"):continue
            rel=p.relative_to(INBOX).as_posix()
            try:
                check(p,INBOX);s=p.stat()
                if s.st_size>128*1024**2:raise ValueError("oversize file")
                b=p.read_bytes();u=(browser_origin(p) or "").rstrip("\x00").strip()
                ref=URL.get(origin(u).casefold()) if u else None
                if u and not ref:raise ValueError("unrecognized publisher URL")
                if p.stat().st_mtime_ns!=s.st_mtime_ns or len(b)!=s.st_size:raise ValueError("file changed while reading")
                files.append(dict(path=rel,bytes=len(b),sha256=custody(b),mtime_ns=s.st_mtime_ns,origin=ref["id"] if ref else None))
            except (OSError,ValueError) as e:excluded.append([rel,str(e)])
    return sorted(files,key=lambda f:f["path"]),excluded

def inferred(body,name):
    code=re.sub(r" \(\d+\)$","",Path(name).stem).upper()
    if code in ASSETS and ASSETS[code]["kind"]=="country_csv":return ASSETS[code]
    text=body.decode("utf-8-sig",errors="replace")
    rows=csv.DictReader(io.StringIO(text))
    days=[];codes=set()
    for r in rows:
        if r.get("Date"):
            day=iso_date(r["Date"].strip())
            if day:days.append(day)
            if r.get("Div"):codes.add(r["Div"].strip())
    if len(codes)==1 and days and code in codes:
        first,last=min(days),max(days);year=int(first[:4])
        if int(last[:4])==year and int(first[5:7])<7:year-=1
        if int(last[:4])<=year+1:return ASSETS.get(f"{year}-{year+1}-{code}")
    return None

def season(s):
    m=re.fullmatch(r"(\d{4})[/\-](\d{2}|\d{4})",s)
    if m:return m[1]+"/"+(m[1][:2]+m[2] if len(m[2])==2 else m[2])
    return s

SCHEMA="""
CREATE TABLE files(id TEXT PRIMARY KEY,path TEXT,sha TEXT,sid TEXT,doc TEXT);
CREATE TABLE datasets(id TEXT PRIMARY KEY,doc TEXT);
CREATE TABLE obs(id TEXT PRIMARY KEY,sid TEXT,line INTEGER,mkey TEXT,day TEXT,country TEXT,division TEXT,season TEXT,home TEXT,away TEXT,hg INTEGER,ag INTEGER,hh INTEGER,ha INTEGER,flags TEXT,raw TEXT);
CREATE TABLE matches(id TEXT PRIMARY KEY,mkey TEXT,day TEXT,country TEXT,division TEXT,season TEXT,home TEXT,away TEXT,hg INTEGER,ag INTEGER,hh INTEGER,ha INTEGER,oid TEXT);
CREATE TABLE views(id TEXT PRIMARY KEY,doc TEXT);
"""

def stage(files,excluded,edition,db):
    db.execute("PRAGMA temp_store=MEMORY");db.executescript(SCHEMA)
    observed=utc();errors=list(excluded);known={f["sha256"]:ASSETS[f["origin"]] for f in files if f["origin"] and f["path"].lower().endswith(".csv")}
    datasets={};members=0;count=collections.Counter()
    def add_file(f,name,body,asset,basis):
        nonlocal members
        h=custody(body);sid=sha(dump([h,asset["id"] if asset else None]).encode());members+=bool(name)
        key=sha(dump([f["path"],f["sha256"],name,h]).encode())
        doc=dict(**f,member=name,member_sha256=h,source_url=asset["source_url"] if asset and basis in ("browser origin","archive member","exact bytes") else None,
                 catalogue_candidate=asset["id"] if asset else None,provenance=basis,observed_utc=observed)
        db.execute("INSERT INTO files VALUES(?,?,?,?,?)",(key,f["path"],h,sid,dump(doc)))
        if sid in datasets:return
        if not asset:
            errors.append([f["path"]+("!"+name if name else ""),"unresolved schema or attribution"]);return
        def emit(r):
            line,day,country,div,ss,home,away,hg,ag,res,raw,results,*other=r
            flags=json.loads(other[-1]);rr=json.loads(results);vals=json.loads(raw)
            # Some publisher records omit trailing empty CSV cells. Only nonempty overflow is ambiguous.
            if "irregular_width" in flags and "unlabelled_overflow" not in flags:flags.remove("irregular_width")
            if asset["kind"]=="recent_main" and div in DIV:country=DIV[div]["country"]
            if asset["kind"]=="recent_extra" and country.casefold() in COUNTRY:div=COUNTRY[country.casefold()]["division"]
            if asset["kind"]=="country_csv":div=asset["division"]
            ss=season(ss)
            if not country or not div or not ss:flags.append("incomplete competition identity")
            def goal(x):return int(x) if x is not None and re.fullmatch(r"\d{1,2}",str(x).strip()) else None
            h1,a1=goal(hg),goal(ag);hh,ha=goal(rr.get("HTHG")),goal(rr.get("HTAG"))
            if (hh is None)!=(ha is None) or (hh is not None and h1 is not None and a1 is not None and (hh>h1 or ha>a1)):flags.append("half-time score inconsistent")
            if hh is not None and ha is not None and rr.get("HTR") and rr["HTR"]!=("H" if hh>ha else "A" if ha>hh else "D"):flags.append("half-time label inconsistent")
            ident=[country.strip().casefold(),div.strip().casefold(),ss,day,home.strip().casefold(),away.strip().casefold()]
            mk=sha(dump(ident).encode());oid=sid+":"+str(line)
            db.execute("INSERT INTO obs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(oid,sid,line,mk,day,country,div,ss,home,away,h1,a1,hh,ha,dump(sorted(flags)),dump(vals)))
        db.execute("SAVEPOINT dataset")
        try:
            alternate=body.startswith(b"Div,Date,HT,AT,FTHG,FTAG,")
            parsed=body.replace(b"Div,Date,HT,AT,",b"Div,Date,HomeTeam,AwayTeam,",1) if alternate else body
            profile=inspect_csv(parsed,asset,emit)
            if alternate:profile["header_aliases"]={"HT":"HomeTeam","AT":"AwayTeam"}
            db.execute("RELEASE dataset")
        except (ValueError,csv.Error) as exc:
            db.execute("ROLLBACK TO dataset");db.execute("RELEASE dataset");errors.append([f["path"]+"/"+(name or ""),str(exc)]);profile={"error":str(exc),"columns":[],"observations":0,"missing_cells":0}
        doc=dict(sha256=h,asset=asset["id"],family=asset["kind"],profile=profile)
        db.execute("INSERT INTO datasets VALUES(?,?)",(sid,dump(doc)));datasets[sid]=doc
    for i,f in enumerate(files):
        h=f["sha256"];b=(BASE/"objects"/h[:2]/h).read_bytes();asset=ASSETS.get(f["origin"])
        if f["path"].lower().endswith(".csv"):
            add_file(f,None,b,asset or known.get(h) or inferred(b,f["path"]),"browser origin" if asset else "exact bytes" if h in known else "content-inferred")
        else:
            try:
                if not asset:
                    asset=next((a for a in ASSETS.values() if a["kind"]=="season_zip" and a["inbox_name"].casefold()==Path(f["path"]).name.casefold()),None)
                if asset and asset["kind"]!="season_zip":raise ValueError("unexpected archive type")
                template=asset or {"kind":"season_zip","season":"unidentified","id":"unidentified"}
                for name,a,body in list(csv_members(b,template,ASSETS)):
                    child=a if asset and a["kind"]!="unlisted_csv" else inferred(body,name)
                    add_file(f,name,body,child,"archive member" if asset and f["origin"] else "content-inferred archive")
            except (ValueError,zipfile.BadZipFile) as exc:errors.append([f["path"],str(exc)])
        if i%50==0:print("Profiled",i,"of",len(files),file=sys.stderr,flush=True)
    db.execute("CREATE INDEX obs_match ON obs(mkey)")
    # Preserve competing revisions. Exclude contradictory results, then choose the most complete clean source row.
    db.executescript("""
    CREATE TABLE conflicts AS SELECT mkey FROM obs WHERE flags='[]' GROUP BY mkey
    HAVING min(hg)<>max(hg) OR min(ag)<>max(ag) OR min(hh)<>max(hh) OR min(ha)<>max(ha);
    CREATE UNIQUE INDEX conflict_key ON conflicts(mkey);
    INSERT INTO matches SELECT mkey,mkey,day,country,division,season,home,away,hg,ag,hh,ha,id FROM
    (SELECT o.*,row_number() OVER(PARTITION BY mkey ORDER BY (hh IS NOT NULL) DESC,length(raw) DESC,id) AS rank
    FROM obs o WHERE flags='[]' AND NOT EXISTS(SELECT 1 FROM conflicts c WHERE c.mkey=o.mkey)) WHERE rank=1;
    CREATE INDEX cohort ON matches(country,division,season,day);
    """)
    one=lambda q:db.execute(q).fetchone()[0]
    info=dict(edition=edition,observed_utc=observed,physical_files=len(files),physical_bytes=sum(f["bytes"] for f in files),
        unique_physical_hashes=len({f["sha256"] for f in files}),zip_members=members,distinct_datasets=len(datasets),files=files,
        rejected_files=errors,source_observations=one("select count(*) from obs"),rejected_observations=one("select count(*) from obs where flags<>'[]'"),
        conflicting_match_keys=one("select count(*) from conflicts"),conflicting_clean_observations=one("select count(*) from obs join conflicts using(mkey) where flags='[]'"),
        unique_matches=one("select count(*) from matches"),missing_cells=sum(d["profile"]["missing_cells"] for d in datasets.values()),
        missing_half_time=one("select count(*) from matches where hh is null"),countries=one("select count(distinct country) from matches"),
        competitions=one("select count(*) from (select distinct country,division from matches)"),seasons=one("select count(distinct season) from matches"))
    info["duplicate_clean_observations"]=info["source_observations"]-info["rejected_observations"]-info["conflicting_clean_observations"]-info["unique_matches"]
    db.execute("insert into views values(?,?)",("inventory",dump(info)));db.commit();db.close();return info

def prepare():
    mkdir(BASE);files,excluded=scan()
    edition=sha(dump([3,files,excluded,PINS,sha(Path(__file__).read_bytes())]).encode())
    # The initial verified CSV-only edition remains readable across the later ZIP compatibility change.
    initial="31fb92332f4df87654db4a1d633f8704a809c2332a8a8deaa7a8c6a5b6f177d4"
    first_parser="2ef3f85e2f63ccabbb6229652f962c411888ff7561e3d2e09117f5bb7670e9b9"
    old_path=check(BASE/initial/"stage.sqlite3",ROOT)
    if old_path.is_file() and sha(dump([3,files,excluded,PINS,first_parser]).encode())==initial:return old_path
    folder=mkdir(BASE/edition);path=check(folder/"stage.sqlite3",ROOT)
    if not path.exists():
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            built=Path(tmp)/"build.sqlite3"
            from contextlib import closing
            with closing(sqlite3.connect(built)) as db:stage(files,excluded,edition,db)
            os.replace(built,path)
    return path
if __name__=="__main__":print(prepare())
