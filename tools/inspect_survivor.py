"""Read the surviving working tree and compare to an independently fetched public graph."""
import collections
import hashlib
import json
import os
import re
import sqlite3
import stat
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT=Path(__file__).resolve().parents[1]
DONOR=Path('J:/DRAGONHYDRA-FOOTBALL-LIVE')
META=DONOR/'.git'
PRIVATE=ROOT/'quarantine'
PUBLIC=ROOT/'.capture/public-football.git'
SHADOW=ROOT/'.capture/shadow.git'
OID=re.compile(r'[a-f0-9]{40}\Z')
SCI={'DRAGONHYDRA-REAL-FOOTBALL-VALIDATION','DRAGONHYDRA-SCIENTIFIC-INTELLIGENCE'}
ARCH={'.zip','.gz','.whl','.tar','.7z','.apk','.exe','.msi'}
DB={'.db','.sqlite','.sqlite3','.duckdb','.mdb','.accdb'}
GENERATED={'.work','runtime','build','dist','release-history','.pytest_cache','node_modules','__pycache__','site-packages','vendor','venv','.venv','target'}
SENSITIVE=re.compile(r'(?i)(^|[/_.-])(private|credentials?|secrets?|tokens?|cookies?|auth|session|profile|password|keyring|logs?|chromium|browser-data|config|settings|env)([/_.-]|$)|\.(pem|key|pfx|p12)$')
DENY_CONTENT=re.compile(rb'-----BEGIN [^-]*PRIVATE KEY|(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[A-Za-z0-9_-]{18,}|AKIA[A-Z0-9]{16}|https?://[^/\s]+:[^/\s]+@|(?i:(?:password|api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*["\x27][A-Za-z0-9_+./=-]{8,})')
def now(): return datetime.now(timezone.utc).isoformat()
def sha(b): return hashlib.sha256(b).hexdigest()
def blob(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def safe(path):
    if path.resolve(strict=True)!=path or path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError('unsafe path '+str(path))
def walk(root, exclude=()):
    for base,ds,fs in os.walk(root,followlinks=False,onerror=lambda e: (_ for _ in ()).throw(e)):
        base=Path(base)
        for d in list(ds):
            p=base/d
            if (base==root and d in exclude) or p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                ds.remove(d)
                if not (base==root and d in exclude): yield p,'link'
        for f in fs:
            p=base/f
            yield p,'link' if p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT else 'file'
def stable_bytes(p,cap):
    safe(p)
    before=p.stat()
    if before.st_size>cap: raise ValueError('size cap')
    with p.open('rb') as f: b=f.read(cap+1)
    after=p.stat()
    if len(b)!=before.st_size or (before.st_mtime_ns,before.st_ino)!=(after.st_mtime_ns,after.st_ino):
        raise ValueError('unstable file')
    return b
def metadata_snapshot():
    out={}
    for p,t in walk(META):
        rel=p.relative_to(META).as_posix()
        if t=='link': raise ValueError('reparse in Git metadata')
        if rel in ('HEAD','packed-refs','index') or rel.startswith('refs/') or re.fullmatch(r'worktrees/[^/]+/HEAD',rel):
            out[rel]=stable_bytes(p,1_000_000)
    if any((META/'objects/info'/f).exists() for f in ('alternates','http-alternates')):
        raise ValueError('nested object alternates require review')
    return out
def git(repo,args,local=False,envplus=None):
    env={k:os.environ[k] for k in ('SystemRoot','PATH','TEMP','TMP') if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='NUL',GIT_TERMINAL_PROMPT='0',GIT_NO_LAZY_FETCH='1',
               GIT_NO_REPLACE_OBJECTS='1',GIT_OPTIONAL_LOCKS='0',GIT_ALLOW_PROTOCOL='none')
    if local: env['GIT_ALTERNATE_OBJECT_DIRECTORIES']=str(META/'objects')
    if envplus: env.update(envplus)
    cmd=[r'C:\Program Files\Git\cmd\git.exe','-c','core.hooksPath=NUL','-c','credential.helper=','-c','core.fsmonitor=false']
    if repo: cmd+=['--git-dir',str(repo)]
    return subprocess.check_output(cmd+args,env=env,cwd=ROOT,timeout=60)
def trees(repo,ref,local=False):
    result={}
    for entry in git(repo,['ls-tree','-rz',ref],local).split(b'\0'):
        if entry:
            header,path=entry.split(b'\t',1)
            mode,kind,oid=header.decode().split()
            if kind=='blob': result[path.decode('utf-8')]=oid
    return result
def refs(meta):
    r={}
    for line in meta.get('packed-refs',b'').decode().splitlines():
        if line.startswith(('#','^')) or not line: continue
        oid,name=line.split(); r[name]=oid
    r.update({k:v.decode().strip() for k,v in meta.items() if k.startswith('refs/')})
    def deref(v):
        return r[v[5:]] if v.startswith('ref: ') else v
    r.update({k:deref(v.decode().strip()) for k,v in meta.items() if k=='HEAD' or k.endswith('/HEAD')})
    for oid in r.values():
        if not OID.fullmatch(oid): raise ValueError('malformed local ref')
    return r
def preserve(p,b):
    d=sha(b); out=PRIVATE/'blobs'/d
    out.parent.mkdir(exist_ok=True)
    if not out.exists():
        with out.open('xb') as f: f.write(b)
    if sha(out.read_bytes())!=d or sha(stable_bytes(p,2_000_000))!=d:
        raise ValueError('source or preservation copy changed during capture')
    return {'path':out.relative_to(ROOT).as_posix(),'source_before':d,'copy_sha256':d,'source_after':d}
def approved(rel):
    p=Path(rel)
    parts=rel.split('/')
    if p.suffix.lower() not in {'.py','.ps1','.md','.go','.rs','.ts','.js','.css','.html','.json','.sql'}:
        return False
    if {'state','datasets','notebooks','assets','fixtures','captures','screenshots','public','node_modules'}.intersection(parts):
        return False
    if parts[0] in SCI:
        return len(parts)==2 or parts[1] in {'dsi','realfootball','tests','report','verification'}
    return parts[0] in {'src','tests','docs','tools','native','cmd','engineering'} or len(parts)==1 and p.suffix=='.md'
def db_summary(p):
    # Deny concurrent writers/deletion for this optional immutable read. No record payloads selected.
    import ctypes as c
    from ctypes import wintypes as w
    k=c.WinDLL('kernel32',use_last_error=True)
    k.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
    k.CreateFileW.restype=w.HANDLE
    k.CloseHandle.argtypes=[w.HANDLE]
    handle=k.CreateFileW(str(p),0x80000000,1,None,3,0,None)
    if handle==c.c_void_p(-1).value: return {'status':'sharing denied; excluded'}
    try:
        if any(Path(str(p)+s).exists() for s in ('-wal','-shm','-journal')): return {'status':'sidecar present; excluded'}
        safe(p)
        with p.open('rb') as f: header=f.read(16)
        if header!=b'SQLite format 3\0': return {'status':'unrecognized signature'}
        conn=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
        try:
            conn.execute('PRAGMA trusted_schema=OFF')
            conn.execute('PRAGMA query_only=ON')
            rows={}
            for _,name,kind,*_ in conn.execute('pragma table_list'):
                if kind=='table' and not name.startswith('sqlite_') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',name) and not SENSITIVE.search(name):
                    rows[name]=conn.execute('SELECT count(*) FROM "'+name+'"').fetchone()[0]
            return {'status':'immutable metadata only','format':'SQLite 3','table_rows':rows}
        finally: conn.close()
    finally: k.CloseHandle(handle)

def main():
    for path in (DONOR.parent,DONOR,META,META/'objects',PRIVATE,PUBLIC): safe(path)
    meta=metadata_snapshot(); r=refs(meta)
    if not SHADOW.exists(): git(None,['init','--bare','--template=',str(SHADOW)])
    public_refs=dict(line.split() for line in git(PUBLIC,['for-each-ref','--format=%(refname) %(objectname)']).decode().splitlines())
    remote_history=set(git(PUBLIC,['rev-list','--all']).decode().split())
    remote_blobs=set()
    for tree in set(git(PUBLIC,['log','--all','--format=%T']).decode().split()):
        remote_blobs.update(trees(PUBLIC,tree).values())
    tips={ref:git(SHADOW,['rev-parse','--verify',oid+'^{commit}'],True).decode().strip() for ref,oid in r.items()}
    local_history=set(git(SHADOW,['rev-list',*sorted(set(tips.values()))],True).decode().split())
    head=trees(SHADOW,tips['HEAD'],True)
    idx=ROOT/'.capture/local-index'
    if not idx.exists(): idx.write_bytes(meta['index'])
    if idx.read_bytes()!=meta['index']: raise ValueError('local index changed between scans')
    index={}
    for z in git(SHADOW,['ls-files','--stage','-z'],True,{'GIT_INDEX_FILE':str(idx)}).split(b'\0'):
        if z:
            fields,path=z.split(b'\t',1); mode,oid,stage=fields.decode().split()
            if stage!='0': raise ValueError('unmerged index')
            index[path.decode()]=oid
    counts=collections.Counter(); working=collections.Counter()
    details=[]; dbs=[]; archives=[]; seen=set(); empty_dirs=[]; total=0
    for p in DONOR.iterdir():
        if p.is_dir() and not p.is_symlink() and not any(p.iterdir()): empty_dirs.append(p.name)
    for p,t in walk(DONOR,('.git',)):
        rel=p.relative_to(DONOR).as_posix(); parts=rel.split('/'); seen.add(rel)
        s=p.lstat(); total+=s.st_size; ext=p.suffix.lower(); tracked=rel in index
        rec={'path':rel,'bytes':s.st_size,'index_blob':index.get(rel),'head_blob':head.get(rel)}
        if t=='link': cls='uncertain-reparse'
        elif ext in DB:
            dbs.append(dict(path=rel,bytes=s.st_size,extension=ext,sidecars=[x for x in ('-wal','-shm','-journal') if Path(str(p)+x).exists()]))
            cls='uncertain-database'
        elif ext in ARCH:
            archives.append(dict(path=rel,bytes=s.st_size,extension=ext))
            cls='generated-package' if parts[0] not in SCI else 'uncertain-source-archive'
        elif SENSITIVE.search(rel) or parts[0]=='state': cls='uncertain-private-or-runtime-state'
        elif not tracked and (set(parts)&GENERATED or ext in {'.dll','.pyd','.pyc','.class','.obj'}): cls='generated-build-runtime'
        elif not tracked and not approved(rel): cls='uncertain-outside-preservation-scope'
        elif s.st_size>2_000_000: cls='uncertain-size-limit'
        else:
            try: b=stable_bytes(p,2_000_000)
            except (OSError,ValueError): cls='uncertain-unstable'
            else:
                oid=blob(b); rec.update(working_blob=oid,sha256=sha(b))
                lf=blob(b.replace(b'\r\n',b'\n')) if b'\r\n' in b and b'\0' not in b else oid
                if tracked: working['exact' if oid==index[rel] else 'line-ending-equivalent' if lf==index[rel] else 'changed']+=1
                if oid in remote_blobs: cls='duplicate-public-blob'
                elif lf in remote_blobs: cls='duplicate-public-after-LF'
                elif not approved(rel) or b'\0' in b or DENY_CONTENT.search(b): cls='uncertain-rights-or-screen'
                else:
                    try: b.decode('utf-8-sig')
                    except UnicodeError: cls='uncertain-encoding'
                    else:
                        rec['preservation']=preserve(p,b)
                        cls='unique-quarantined'
        counts[cls]+=1
        if tracked and 'working_blob' not in rec: working['unhashed']+=1
        if tracked or 'working_blob' in rec or cls=='uncertain-reparse': details.append(dict(rec,classification=cls))
    missing=sorted(index.keys()-seen)
    working['missing']=len(missing)
    science_db=DONOR/'DRAGONHYDRA-SCIENTIFIC-INTELLIGENCE/state/registry.sqlite3'
    if science_db.exists(): science_db_summary=db_summary(science_db)
    else: science_db_summary={'status':'missing'}
    if metadata_snapshot()!=meta: raise ValueError('donor Git metadata changed during inspection')
    out=dict(schema=1,observed_at=now(),source=str(DONOR),public_refs=public_refs,local_refs=r,
             resolved_local_tips=tips,local_head=tips['HEAD'],local_commits=len(local_history),
             public_commits=len(remote_history),public_distinct_blobs=len(remote_blobs),
             local_only_commits=sorted(local_history-remote_history), shared_commits=len(local_history&remote_history),
             inventory_files=sum(counts.values()),inventory_bytes=total,classifications=counts,
             tracked_head=len(head),tracked_index=len(index),working_vs_index=working,missing_tracked=missing,
             staged_paths=sorted(k for k in head.keys()|index.keys() if head.get(k)!=index.get(k)),
             untracked_files=len(seen-index.keys()),empty_top_dirs=sorted(empty_dirs),db_inventory=dbs,archives=archives,
             scientific_registry= science_db_summary,details=details,metadata_checks={k:sha(v) for k,v in meta.items()},
             boundaries='All advertised Football Live heads/tags and reachable trees. Raw and LF-normalized Git blobs checked separately. No global uniqueness claim. Database contents and generated/private caches excluded from preservation. No donor Git configuration or code executed.')
    data=json.dumps(out,indent=2,sort_keys=True).encode()+b'\n'
    path=PRIVATE/'inventory.json'
    with path.open('xb') as f: f.write(data)
    print(json.dumps({k:out[k] for k in ('local_head','local_commits','shared_commits','local_only_commits','public_commits','inventory_files','classifications','working_vs_index','tracked_head','tracked_index','untracked_files','scientific_registry')},indent=2))
    print('Inventory SHA-256',sha(data),'DBs',len(dbs),'archives/packages',len(archives))
if __name__=='__main__': main()
