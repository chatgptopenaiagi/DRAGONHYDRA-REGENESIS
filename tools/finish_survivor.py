"""Link the private inventory to public release digests and complete two opaque tracked-file checks."""
import collections
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_survivor import ROOT, PRIVATE, DONOR, blob, sha, safe, stable_bytes, now

def main():
    inv_path=PRIVATE/'inventory.json'
    inv=json.loads(inv_path.read_bytes())
    registry=json.loads((ROOT/'DONOR-REGISTRY.json').read_bytes())
    repo=next(r for r in registry['repositories'] if r['name']=='DRAGONHYDRA-FOOTBALL-LIVE')
    assets=collections.defaultdict(list)
    for release in repo['releases']:
        for a in release['assets']:
            if a['digest']: assets[a['bytes']].append((a['digest'].removeprefix('sha256:'),release['tag'],a['name']))
    checked=[]; budget=768*1024**2
    for a in sorted(inv['archives'],key=lambda x:x['bytes']):
        rel=a['path']; size=a['bytes']
        if not (rel.startswith(('dist/','release-history/')) and size in assets and size<=budget): continue
        p=DONOR/rel; safe(p); st=p.stat()
        if st.st_size!=size: continue
        with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        if (p.stat().st_mtime_ns,p.stat().st_size)!=(st.st_mtime_ns,size): raise ValueError('package changed during hash check')
        budget-=size
        checked.append({'path':rel,'bytes':size,'sha256':digest,
                        'public_matches':[dict(tag=t,name=n) for d,t,n in assets[size] if d==digest]})
    extra=[]
    allowed={'native/windows/config_windows.go','src/dragonhydra_football_live/data/seed.json'}
    for r in inv['details']:
        if r['index_blob'] and 'working_blob' not in r and r['path'] in allowed:
            data=stable_bytes(DONOR/r['path'],3_000_000)
            oid=blob(data); lf=blob(data.replace(b'\r\n',b'\n'))
            extra.append({'path':r['path'],'sha256':sha(data),'blob':oid,'index':r['index_blob'],
                          'match':'exact' if oid==r['index_blob'] else 'line-ending-equivalent' if lf==r['index_blob'] else 'changed'})
    preserved=[r for r in inv['details'] if r.get('preservation')]
    for r in preserved:
        b=(ROOT/r['preservation']['path']).read_bytes()
        if sha(b)!=r['sha256'] or sha(stable_bytes(DONOR/r['path'],2_000_000))!=r['sha256']: raise ValueError('quarantine recheck failed')
    detail=dict(observed_at=now(),archive_hash_checks=checked,additional_tracked_hashes=extra)
    det_path=PRIVATE/'comparison.json'
    with det_path.open('xb') as f: f.write(json.dumps(detail,indent=2).encode()+b'\n')
    counts=collections.Counter()
    for cls,n in inv['classifications'].items():
        counts[cls.split('-')[0]]+=n
    working=collections.Counter(inv['working_vs_index'])
    for row in extra:
        working['unhashed']-=1; working[row['match']]+=1
        if row['match'] in ('exact','line-ending-equivalent'):
            counts['uncertain']-=1; counts['duplicate']+=1
    nmatched=sum(bool(r['public_matches']) for r in checked)
    counts['generated']-=nmatched;counts['duplicate']+=nmatched
    if sum(counts.values())!=inv['inventory_files']: raise ValueError('classification total differs')
    groups=collections.Counter(r['path'].split('/')[0] for r in preserved)
    doc=dict(observed_at=now(),source=str(DONOR),public=repo['url'],head=inv['local_head'],
        public_refs=inv['public_refs'],local_refs=inv['resolved_local_tips'],reachable_local=inv['local_commits'],
        reachable_public=inv['public_commits'],reachable_shared=inv['shared_commits'],local_only=inv['local_only_commits'],
        tracked=len([r for r in inv['details'] if r['index_blob']]),head_paths=inv['tracked_head'],staged=inv['staged_paths'],
        working_vs_index=working,untracked=inv['untracked_files'],files=inv['inventory_files'],bytes=inv['inventory_bytes'],
        dispositions=counts,unique_groups=groups,quarantine_files=len(preserved),
        quarantine_distinct_sha256=len({r['sha256'] for r in preserved}),quarantine_logical_bytes=sum(r['bytes'] for r in preserved),
        private_manifests={str(p.relative_to(ROOT).as_posix()):sha(p.read_bytes()) for p in (inv_path,det_path)},
        archive_package_files=len(inv['archives']),archive_types=collections.Counter(r['extension'] for r in inv['archives']),
        package_hash_checks=len(checked),package_hash_match=nmatched,package_hashed_bytes=sum(r['bytes'] for r in checked),
        dbs=len(inv['db_inventory']),database_types_by_suffix=collections.Counter(r['extension'] for r in inv['db_inventory']),
        registry_schema_counts=inv['scientific_registry'],empty_ambiguous_names=inv['empty_top_dirs'],
        uniqueness_scope='Relative to all reachable Football Live public Git blobs; generated release packages separately compared against available asset digests.',
        protections='Quarantine has protected Windows ACL, user and SYSTEM access, Git ignore, inert hash filenames. No working tree repair or donor Git config usage. Database metadata only; no database copied.',
        exclusions='Private runtime/browser state, credential-like paths, rights-unclear source data, binaries and third-party packages. Package byte checks limited to eligible dist and release-history sizes and 768 MiB. Other database formats inferred from suffix only. Unreachable Git objects and unrelated projects not examined.')
    path=ROOT/'evidence/survivor-summary.json'
    with path.open('xb') as f:f.write(json.dumps(doc,indent=2).encode()+b'\n')
    print(json.dumps({k:doc[k] for k in ('dispositions','working_vs_index','package_hash_checks','package_hash_match','quarantine_distinct_sha256','quarantine_logical_bytes','unique_groups')}))
if __name__=='__main__': main()
