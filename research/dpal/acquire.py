"""Pin public CC0 snapshots by their Git blob IDs. Match payloads remain opaque bytes."""
import hashlib
import json
import urllib.request
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent
REV='e6744429ee395bc86f247348c6184bb08d4eb361'
RAW='https://raw.githubusercontent.com/openfootball/football.json/'+REV+'/'
def fetch(url,cap):
    req=urllib.request.Request(url,headers={'User-Agent':'DHR-DPAL-readonly'})
    with urllib.request.urlopen(req,timeout=20) as res:b=res.read(cap+1)
    if len(b)>cap:raise ValueError('byte cap exceeded')
    return b
def main():
    directory=HERE/'sources';directory.mkdir(exist_ok=True)
    tree=json.loads(fetch('https://api.github.com/repos/openfootball/football.json/git/trees/'+REV+'?recursive=1',4_000_000))
    if tree['truncated']:raise ValueError('incomplete Git tree')
    blobs={r['path']:r for r in tree['tree'] if r['type']=='blob'}
    manifest={'commit':REV,'selection':'All available common files for Netherlands and Portugal, three consecutive complete season directories. These leagues were outside the earlier five-league cohort audit. Selection used filenames and source rights. No outcome-based screen.','policy':'CC0-1.0','files':{}}
    def snapshot(path,name,role):
        b=fetch(RAW+path,500_000);obj=blobs[path]
        git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
        if git_blob!=obj['sha'] or len(b)!=obj['size']:raise ValueError('public blob mismatch')
        if role=='license' and not b.startswith(b'CC0 1.0 Universal'):raise ValueError('rights differ')
        p=directory/name
        if not p.exists():p.write_bytes(b)
        if p.read_bytes()!=b:raise ValueError('local bytes differ')
        manifest['files'][name]=dict(role=role,url=RAW+path,bytes=len(b),git_blob=git_blob,sha256=hashlib.sha256(b).hexdigest(),source_publication_at=None,
                                    local_observed_at=datetime.now(timezone.utc).isoformat())
    snapshot('LICENSE.md','LICENSE.md','license')
    for s,role in [('2023-24','development'),('2024-25','validation'),('2025-26','sealed-test')]:
        for league in ['nl','pt']:snapshot(s+'/'+league+'.1.json',league+'-'+s+'.json',role)
    with (HERE/'SOURCE-MANIFEST.json').open('x',encoding='utf-8',newline='\n') as f:json.dump(manifest,f,indent=2);f.write('\n')
    print([(k,v['bytes'],v['sha256']) for k,v in manifest['files'].items()])
if __name__=='__main__':main()
