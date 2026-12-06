"""Bounded read-only donor inspection. Candidate bytes originate solely in explicit first-party paths."""
import ast
import collections
import hashlib
import json
import os
import re
import stat
import sys
import time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from public_refs import BASE,ROOT,git,selected

G=Path('G:/New folder (5)/DRAGONHYDRA-CORE-NEXT-LAB')
Q=ROOT/'quarantine/core-next'
PUB=ROOT/'recovery/core-next'
GEN=['GENESIS-6-REALTIME-INTELLIGENCE','GENESIS-6.1-FUTURE-RELEVANCE','GENESIS-6.2-COGNITIVE-LOGISTICS']
ODDS='DRAGONHYDRA-ODDS-MIRROR'
OMNI='DRAGONHYDRA-OMNI'
SCR='DRAGONHYDRA-SCRAPP-INTELLIGENCE'
SQL='sqlserver-integration-20261104'
SECRET=re.compile(r'(?i)secret|admin|hosting|access[-_ ]?code|coduri|parol|backup[-_ ]?codes|credenti|credential|parol|passwd|password|passphrase|api[-_ ]?key|private[-_ ]?key|token|keyring|keychain|cookie|login|account|auth|connection[-_ ]?string|personal|private|browser|chromium|session|profile|\.env(?:[._-]|$)|(?:^|[-_. ])pwd(?:$|[-_. ])|\.pem$|\.pfx$|\.kdbx$|\.key$')
CONTENT=re.compile(rb'-----BEGIN [^-]*PRIVATE KEY|(?:gh[pousr]_|github_pat_|sk-(?:proj-)?)[a-zA-Z0-9_-]{18,}|AKIA[A-Z0-9]{16}|https?://[^/\s]+:[^/\s]+@|(?i:(?:password|pwd|api[_-]?key|access[_-]?token|client[_-]?secret)\s*[:=]\s*["\x27]?[a-zA-Z0-9_+./=-]{8,})|(?i:[A-Z]:[\\/]+Users[\\/]+(?!Public\b))')
DB={'.db','.sqlite','.sqlite3','.duckdb','.mdf','.ldf','.bak','.parquet','.csv'}
ALLOWED_PY={'models','evaluation','adaptation','scenario','forecast','learning','analytics','computation','costs','metrics','relevance','world','worlds','replay','events','experiments','contracts','domain','mission_stats','season_models','football_comparison','football_contracts','temporal','sentiment','benchmark_history','verify_distribution_math','api_contracts'}
SCI_DOC=re.compile(r'(?i)calibrat|dynamic-probability|uncertainty|virtual-universe|simulation-engine|statistical-algorithms|replay-and-backtest|predictive-relevance|module-contracts|realtime-architecture|football-database-schema|dataset-quality|historical-data-quality|performance-report|event-contracts')
BENCH=re.compile(r'(?i)^(?:benchmark|case-(?:100|1000|10000)|unchanged-mathematics|math-workflow(?:-r2)?|a9-mathematics)\.json$')
CAP={'files':1800,'candidate_bytes':80*1024**2,'file_bytes':512*1024,'blobs':128,'preserve_bytes':20*1024**2}
def utc():return datetime.now(timezone.utc).isoformat()
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def guard(p):
    if p.resolve(strict=True)!=p or p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError('reparse path excluded')
def stable(p,limit=CAP['file_bytes']):
    guard(p); s=p.stat()
    if s.st_size>limit:raise ValueError('size_limit')
    with p.open('rb') as f:b=f.read(limit+1)
    guard(p);t=p.stat()
    if (s.st_ino,s.st_size,s.st_mtime_ns)!=(t.st_ino,len(b),t.st_mtime_ns) or t.st_size!=len(b):
        raise ValueError('unstable_file')
    return b,s
def write(p,obj):
    data=json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False).encode()+b'\n'
    with p.open('xb') as f:f.write(data)
    return sha(data)
def tree_blobs(repo,ref):
    return {entry.split(b'\t',1)[0].split()[2].decode() for entry in git(repo,['ls-tree','-rz',ref]).split(b'\0') if entry and b' blob ' in entry.split(b'\t',1)[0]}
def compare_sources():
    lookup=collections.defaultdict(set); graphs={};refs={}
    for r in selected():
        name=r['name'];repo=BASE/(name+'.git')
        graphs[name]=set(git(repo,['rev-list','--all']).decode().split())
        for tree in set(git(repo,['log','--all','--format=%T']).decode().split()):
            for oid in tree_blobs(repo,tree):lookup[oid].add(name)
        refs[name]=dict(commit=r['commit'],branches=r['branches'],tags=r['tags'],reachable_commits=len(graphs[name]))
    for oid in tree_blobs(ROOT/'.git','9e955c726a847ec2d06ffa40de8a97ce0fb295fa'):lookup[oid].add('REGENESIS@9e955c7')
    jp=ROOT/'quarantine/inventory.json'
    if sha(jp.read_bytes())!='57de19478db81debdc85b4dcee7f523d34cd118e62401d46da353f1ce7fbc43e':raise ValueError('J inventory changed')
    jnorm=set()
    for r in json.loads(jp.read_bytes())['details']:
        if r.get('preservation'):
            p=ROOT/r['preservation']['path'];b=p.read_bytes()
            if sha(b)!=r['sha256']:raise ValueError('J reference changed')
            lookup[blob(b)].add('J-quarantine');jnorm.add(blob(b.replace(b'\r\n',b'\n')))
    return lookup,jnorm,graphs,refs
def explicit_dirs():
    # Visit immediate children only. No recursive traversal of runtime, state, browser profiles, archives or payloads.
    families=[(g+'/source',g) for g in GEN]+[('baseline-source','baseline'),('frozen-source','frozen'),(SQL,'SQL integration')]
    release=G/'release-source';guard(release)
    for d in sorted(release.iterdir()):
        if d.is_dir() and not SECRET.search(d.name) and not d.is_junction() and not d.is_symlink():families.append((d.relative_to(G).as_posix(),'release source'))
    dirs=[('.', 'lab root'),('forensics','forensics'),('evidence','evidence'),('evidence/backend-workflow-20261102-r1','evidence')]
    roots=[]
    for base,family in families:
        roots.append(base)
        for sub in ('','src/dragonhydra','src/dragonhydra/cognition','src/dragonhydra/kernel','src/dragonhydra/realtime','src/dragonhydra/future_relevance','src/dragonhydra/cognitive_logistics','src/dragonhydra/research_storage','docs/architecture','docs/realtime','tests/core_next/fixtures'):
            dirs.append((base+'/'+sub if sub else base,family))
    for g in GEN:
        for sub in ('evidence','evidence/benchmark-r2','evidence/benchmark-preliminary-r1'):
            dirs.append((g+'/'+sub,g))
            if 'benchmark' in sub:
                for n in ('100','1000','10000'):
                    for mode in ('forced','incremental'):dirs.append((g+'/'+sub+'/'+n+'-'+mode,g))
    for top in (ODDS,OMNI,SCR):
        roots.append(top)
        for sub in ('','docs','integrations','application/intelligence','application/living','application/mirror','scrapp_lab','tools','research/reports','evidence/anaconda-toolchain'):
            dirs.append((top+'/'+sub if sub else top,top))
    for sub in ('','application/football','data','datasets','docs'):
        base=ODDS+'/FOOTBALL-DATA-UNIVERSE'
        dirs.append((base+'/'+sub if sub else base,ODDS))
    dr=G/'characterization';guard(dr)
    for d in sorted(dr.iterdir()):
        if d.is_dir() and not d.is_junction() and not d.is_symlink() and not SECRET.search(d.name):
            dirs.append((d.relative_to(G).as_posix(),'characterization'))
    roots+=['.',SCR+'/evidence/mission-004/public-source',SCR+'/evidence/mission-005/public-source']
    return dirs,roots
def candidate(p,rel):
    if p.suffix.lower()=='.py':
        if p.stem=='postgres_mcp':return 'MCP interface · metadata and static inspection only'
        if p.stem in ('sqlserver','sqlite') and '/research_storage/' in rel:return 'storage adapter · static inspection only'
        if p.stem in ALLOWED_PY:return 'scientific reference'
    if p.name=='schema_sqlserver.sql':return 'SQL schema · static inspection only'
    if p.suffix.lower()=='.md' and SCI_DOC.search(p.stem):return 'scientific documentation'
    if BENCH.fullmatch(p.name):return 'reported benchmark or fixture'
    if p.name=='BASELINE-LOCK.json':return 'declared provenance'
    return None
def commits_in_lock(content):
    result=set()
    def visit(x):
        if isinstance(x,dict):
            for k,v in x.items():
                if isinstance(v,str) and re.search('commit|revision|sha',k,re.I) and re.fullmatch('[a-fA-F0-9]{40}',v):result.add(v.lower())
                elif isinstance(v,(dict,list)):visit(v)
        elif isinstance(x,list):
            for v in x:visit(v)
    visit(json.loads(content));return sorted(result)
def declared_features(p,b,kind):
    if kind=='declared provenance':return {'declared_commits':commits_in_lock(b)}
    if p.suffix=='.py':
        tree=ast.parse(b.decode('utf-8-sig'))
        return {'functions':[n.name for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))][:100]}
    if kind=='reported benchmark or fixture':
        d=json.loads(b);out={'top_level_keys':list(d)[:45] if isinstance(d,dict) else []}
        if isinstance(d,dict):
            out['reported_numbers']={k:v for k,v in d.items() if isinstance(v,(int,float)) and not isinstance(v,bool) and re.fullmatch('[a-zA-Z0-9_ -]{1,60}',k)}
        return out
    return {}
def local_git(roots,graphs):
    found=[]
    for root in roots:
        p=G/root/'.git'
        if not p.exists():continue
        try:guard(p)
        except (ValueError,OSError):found.append(dict(root=root,kind='unresolved reparse'));continue
        if p.is_file():
            # Never follow a worktree pointer as authority to inspect another checkout.
            b,_=stable(p,4096); pointer=b.decode('utf-8-sig','replace').strip()
            found.append(dict(root=root,kind='gitfile; not followed',recognized=pointer.startswith('gitdir: ')));continue
        for sub in ('objects','HEAD'):guard(p/sub)
        if any((p/'objects/info'/f).exists() for f in ('alternates','http-alternates')):
            found.append(dict(root=root,kind='nested alternates excluded'));continue
        links=False
        for base,ds,fs in os.walk(p/'objects',followlinks=False):
            if any((Path(base)/n).lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT for n in ds+fs):links=True;break
        if links:found.append(dict(root=root,kind='object reparse excluded'));continue
        refs={}
        if (p/'packed-refs').exists():
            for line in stable(p/'packed-refs',200000)[0].decode().splitlines():
                if line and not line.startswith(('#','^')):
                    oid,n=line.split()
                    if not SECRET.search(n):refs[n]=oid
        for base,ds,fs in os.walk(p/'refs',followlinks=False):
            ds[:]=[d for d in ds if not SECRET.search(d) and not (Path(base)/d).lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT]
            for f in fs:
                if not SECRET.search(f):
                    q=Path(base)/f;refs[q.relative_to(p).as_posix()]=stable(q,4096)[0].decode().strip()
        head_bytes,_=stable(p/'HEAD',4096);hs=head_bytes.decode().strip()
        head=refs.get(hs[5:]) if hs.startswith('ref: ') else hs
        tips=sorted({x for x in [head,*refs.values()] if x and re.fullmatch(r'[0-9a-f]{40}',x)})
        if not tips:found.append(dict(root=root,kind='no readable commit tip'));continue
        shadow=ROOT/'.capture/core-next-shadow.git'
        if not shadow.exists():git(None,['init','--bare','--template=',str(shadow)])
        history=set(git(shadow,['rev-list',*tips],alternate=p/'objects').decode().split())
        union=set().union(*graphs.values())
        if stable(p/'HEAD',4096)[0]!=head_bytes:raise ValueError('Git HEAD changed')
        found.append(dict(root=root,kind='Git directory',head=head,refs=refs,reachable=len(history),
                          shared={k:len(history&v) for k,v in graphs.items()},outside_scoped_public=sorted(history-union)))
    return found

def main():
    for path in (G.parent.parent,G.parent,G,ROOT/'quarantine'):guard(path)
    lookup,jnorm,graphs,refs=compare_sources()
    dirs,roots=explicit_dirs()
    local=local_git(roots,graphs)
    Q.mkdir(exist_ok=True);guard(Q)
    blobs=Q/'blobs';blobs.mkdir(exist_ok=True);guard(blobs)
    if (Q/'inventory.json').exists():raise FileExistsError('sealed private inventory already exists')
    rows=[];databases=[];seen=set();scanned_dirs=set();family_files=collections.Counter();excluded=collections.Counter()
    unique={};normalized_local={};bytes_read=0;stored_bytes=0;credential_exclusions=0
    for relative,family in dirs:
        d=G/relative
        if d in scanned_dirs or not d.is_dir():continue
        try:guard(d)
        except (ValueError,OSError):excluded['reparse_or_unstable_directory']+=1;continue
        scanned_dirs.add(d)
        for p in sorted(d.iterdir(),key=lambda x:x.name):
            if SECRET.search(p.name):
                credential_exclusions+=1;continue
            if p in seen:continue
            seen.add(p)
            st=p.lstat()
            if st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                excluded['reparse']+=1;continue
            if not p.is_file():continue
            rel=p.relative_to(G).as_posix()
            if SECRET.search(rel):
                credential_exclusions+=1;continue
            family_files[family]+=1
            if p.suffix.lower() in DB:
                databases.append(dict(path=rel,bytes=st.st_size,extension=p.suffix.lower(),
                  sidecars=[s for s in ('-wal','-shm','-journal') if Path(str(p)+s).exists()]))
                continue
            kind=candidate(p,rel)
            if not kind:excluded['outside_candidate_allowlist']+=1;continue
            row=dict(path=rel,family=family,kind=kind,bytes=st.st_size)
            if len(rows)>=CAP['files'] or st.st_size>CAP['file_bytes'] or bytes_read+st.st_size>CAP['candidate_bytes']:
                rows.append(dict(row,classification='excluded-bound'));continue
            try:b,st=stable(p)
            except (OSError,ValueError):
                rows.append(dict(row,classification='unstable'));continue
            bytes_read+=len(b)
            if b'\0' in b or CONTENT.search(b):
                excluded['content_screen']+=1;continue
            try:features=declared_features(p,b,kind); b.decode('utf-8-sig')
            except (UnicodeError,ValueError,SyntaxError):
                rows.append(dict(row,classification='uncertain-format'));continue
            exact=blob(b);digest=sha(b);lf=b.replace(b'\r\n',b'\n');nl=blob(lf)
            known=sorted(lookup.get(exact,set()))
            conventional=lookup.get(nl,set())|lookup.get(blob(lf.replace(b'\n',b'\r\n')),set())
            if nl in jnorm:conventional.add('J-quarantine')
            row.update(sha256=digest,git_blob=exact,lf_git_blob=nl,mtime_ns=st.st_mtime_ns,
                       source_modified_utc=datetime.fromtimestamp(st.st_mtime,timezone.utc).isoformat(),observed_at=utc(),
                       exact_sources=known,newline_sources=sorted(conventional-set(known)),features=features)
            if known:classification='exact-reference'
            elif conventional:classification='line-ending-reference'
            elif digest in unique:classification='within-donor-exact';row['first_path']=unique[digest]
            elif nl in normalized_local:classification='within-donor-line-ending';row['first_path']=normalized_local[nl]
            elif kind in ('declared provenance','MCP interface · metadata and static inspection only','SQL schema · static inspection only','storage adapter · static inspection only'):
                classification='unmatched-reference-only'
            elif len(unique)>=CAP['blobs'] or stored_bytes+len(b)>CAP['preserve_bytes']:
                classification='unmatched-preservation-cap'
            else:
                dst=blobs/digest
                if not dst.exists():
                    with dst.open('xb') as f:f.write(b)
                checked,after=stable(p)
                if sha(checked)!=digest or sha(dst.read_bytes())!=digest or after.st_mtime_ns!=st.st_mtime_ns:
                    raise ValueError('copy verification failed')
                classification='unique-preserved';unique[digest]=rel;normalized_local[nl]=rel;stored_bytes+=len(b)
                row['preservation']=dict(copy=dst.relative_to(ROOT).as_posix(),source_before=digest,copy_sha256=digest,
                    source_after=sha(checked),verified_at=utc(),rights='Private preservation authorized. Public redistribution and code reuse rights unresolved.')
            row['classification']=classification;rows.append(row)
    for r in rows:
        for oid in r.get('features',{}).get('declared_commits',[]):
            r.setdefault('declared_commit_membership',{})[oid]=[k for k,h in graphs.items() if oid in h]
    inv=dict(schema=1,observed_at=utc(),root=str(G),selected_directories=sorted(d.relative_to(G).as_posix() for d in scanned_dirs),
        caps=CAP,files_by_family=family_files,candidate_bytes_read=bytes_read,credential_like_entries_skipped_without_opening=credential_exclusions,
        exclusions=excluded,public_baselines=refs,regenesis_baseline='9e955c726a847ec2d06ffa40de8a97ce0fb295fa',
        prior_J_quarantine_blobs=45,local_git=local,db_data_metadata=databases,rows=rows)
    manifest=Q/'inventory.json';digest=write(manifest,inv)
    totals=collections.Counter(r['classification'] for r in rows)
    summary=dict(schema=1,id='DHR-G-001',source=str(G),observed_at=inv['observed_at'],directory_count=len(scanned_dirs),
        family_files=family_files,public_refs=refs,local_git=local,private_inventory={'path':manifest.relative_to(ROOT).as_posix(),'sha256':digest},
        candidate_paths_classified=len(rows),candidate_bytes_read=bytes_read,dispositions=totals,source_files_preserved=len(unique),
        preserved_bytes=stored_bytes,db_data_extensions=collections.Counter(x['extension'] for x in databases),
        dbs_with_sidecars=sum(bool(x['sidecars']) for x in databases),credential_like_exclusions=credential_exclusions,other_exclusions=excluded,
        family_dispositions={k:dict(collections.Counter(r['classification'] for r in rows if r['family']==k)) for k in family_files},
        declared_locks=[{'path':r['path'],'sha256':r['sha256'],'membership':r.get('declared_commit_membership',{})} for r in rows if r['kind']=='declared provenance' and 'sha256' in r],
        source_comparison_coverage={name:{'exact':sum(name in r.get('exact_sources',[]) for r in rows),'newline':sum(name in r.get('newline_sources',[]) for r in rows)} for name in [*refs,'REGENESIS@9e955c7','J-quarantine']},
        scientific_scope='Byte identity is scoped to the pinned public trees, current Regenesis checkpoint, 45 prior private blobs, and selected G paths. Independent behavior not established. No donor program, database or benchmark executed.')
    write(PUB/'SURVIVOR-SUMMARY.json',summary)
    print(json.dumps({k:summary[k] for k in ('directory_count','candidate_paths_classified','dispositions','preserved_bytes','db_data_extensions','dbs_with_sidecars','credential_like_exclusions','private_inventory')}))
if __name__=='__main__':main()
