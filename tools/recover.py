"""Public, anonymous acquisition. Run once in a new project. No donor code is executed."""
import base64
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ORG = 'chatgptopenaiagi'
API = 'https://api.github.com'
PRIMARY = ['DRAGONHYDRA', 'DRAGONHYDRACHILD', 'DRAGONHYDRA-OMNI-INTELLIGENCE',
           'DRAGONHYDRA-FOOTBALL-LIVE', 'DRAGONHYDRA-SCRAPP-INTELLIGENCE', 'DRAGON']
EXTRA = ['GENESIS-RELAY', 'FOX-ENGINE', 'Field-Intelligence-Console', 'DOT-CODEX-MIAUMIAU']
LEADS = {'DRAGONHYDRA': 'a773d9fe14313f0af3bef3f0aec89f3391d81fa6',
         'DRAGONHYDRA-OMNI-INTELLIGENCE': '54eb75740b2df26ac6efbde0d475460f8ec6674c',
         'DRAGONHYDRA-FOOTBALL-LIVE': 'd25605e38e79305c094bcf9371edd49547122d7e',
         'DRAGON': '1d044992d36962359dfe46b4caedef750a3c0043'}
TAGS = {PRIMARY[2]: 'v0.6.0-beta.1', PRIMARY[3]: 'v0.1.0-beta.5', PRIMARY[4]: 'v0.3.0-beta.1'}
KEY = re.compile(r'poisson|dixon|calibrat|backtest|contradict|scientific|brier|entropy|forecast|probabilit|cognitive-browser|benchmark|observability|replay|ledger|dataset|match.*csv', re.I)

def now():
    return datetime.now(timezone.utc).isoformat()

def digest(b):
    return hashlib.sha256(b).hexdigest()

def get(url, cap=6_000_000):
    host = urlsplit(url).hostname
    assert host in ('api.github.com', 'github.com', 'raw.githubusercontent.com')
    req = urllib.request.Request(url, headers={'User-Agent':'DHR-001-public-metadata'})
    with urllib.request.urlopen(req, timeout=22) as response:
        b = response.read(cap + 1)
        if len(b) > cap:
            raise ValueError('response exceeds byte budget')
        return b

def api(path):
    return json.loads(get(API + path))

def put(path, data):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    b = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False).encode() + b'\n'
    with p.open('xb') as f:
        f.write(b)
    return digest(b)

def blob_id(b):
    return hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()

def verified_blob(name, commit, path, tree):
    b = get(f'https://raw.githubusercontent.com/{ORG}/{name}/{commit}/{quote(path)}', 400_000)
    if blob_id(b) != tree[path]['sha']:
        raise ValueError('Git blob mismatch ' + path)
    return b

def main():
    if (ROOT / 'RECOVERY-MANIFEST.json').exists():
        raise FileExistsError('Acquisition already sealed; use offline replay')
    repos = api(f'/users/{ORG}/repos?per_page=100')
    assert len(repos) < 100 and all(not r['private'] for r in repos)
    catalog = {r['name']: r for r in repos}
    registered, archives, frozen = [], [], {}
    card = None
    for name in PRIMARY + EXTRA:
        checkpoint = ROOT / '.capture' / (name + '.json')
        if checkpoint.is_file():
            saved = json.loads(checkpoint.read_bytes())
            registered.append(saved['row'])
            archives.extend(saved['archives'])
            card = saved['card'] or card
            frozen.update(saved['frozen'])
            continue
        r = catalog[name]
        base = f'/repos/{ORG}/{name}'
        branches = api(base + '/branches?per_page=100')
        branch_map = {x['name']:x['commit']['sha'] for x in branches}
        assert len(branches) < 100
        releases = api(base + '/releases?per_page=100') if name in PRIMARY else []
        tags = api(base + '/tags?per_page=100') if name in PRIMARY else []
        assert len(releases) < 100 and len(tags) < 100
        tag_map = {x['name']:x['commit']['sha'] for x in tags}
        pin = LEADS.get(name, tag_map.get(TAGS.get(name), branch_map[r['default_branch']]))
        commit = api(base + '/commits/' + pin)
        assert commit['sha'] == pin
        tree_id = commit['commit']['tree']['sha']
        tree = api(base + '/git/trees/' + tree_id + '?recursive=1')
        assert not tree['truncated'] and tree['sha'] == tree_id
        files = {x['path']:x for x in tree['tree'] if x['type']=='blob'}
        license_path = next((p for p in files if p.upper() in ('LICENSE','LICENSE.MD','LICENSE.TXT','COPYING')), None)
        scope = 'read-only reference; no code or datasets imported'
        license_meta = {'api_default_branch_spdx':(r['license'] or {}).get('spdx_id'), 'pinned_file':license_path}
        if license_path:
            license_bytes = verified_blob(name, pin, license_path, files)
            license_meta.update(blob=blob_id(license_bytes), sha256=digest(license_bytes))
        row = dict(description=r['description'], name=name, url=r['html_url'], commit=pin, tree=tree_id,
                   source_commit_time=commit['commit']['committer']['date'], observed_at=now(),
                   default_branch=r['default_branch'], branches=branch_map, tags=tag_map,
                   pin_at_branches=[k for k,v in branch_map.items() if v==pin],
                   pin_at_tags=[k for k,v in tag_map.items() if v==pin],
                   tag_lead=TAGS.get(name), tag_lead_commit=tag_map.get(TAGS.get(name)),
                   rights=license_meta, disposition=scope,
                   components=[{'path':p, 'blob':x['sha'], 'bytes':x['size']}
                               for p,x in files.items() if KEY.search(p) or p.lower().endswith(('.py','.rs','.md','.sql','.csv','.db','.sqlite','.sqlite3','.parquet')) or p in ('data/sources.json','data/strategy-sources.json','dragonhydra/assets/strategies.json')],
                   releases=[{'tag':x['tag_name'],'published_at':x['published_at'],'url':x['html_url'],
                              'assets':[{'name':a['name'],'bytes':a['size'],'digest':a['digest']}
                                        for a in x['assets']]} for x in releases])
        if name == PRIMARY[3]:
            tag = TAGS[name]
            assert tag_map[tag] == pin
            rel = next(x for x in releases if x['tag_name']==tag)
            path = 'docs/COGNITIVE-BROWSER.md'
            b = verified_blob(name, pin, path, files)
            s = b.decode('utf-8')
            pattern = r'For (Leyton Orient) and (Peterboro), DragonHydra ordered the probabilities as home ([\d.]+)%, draw ([\d.]+)% and away ([\d.]+)%\. Qwen transposed the last two labels'
            m = re.search(pattern,s)
            if not m:
                raise ValueError('Historical association requires manual review')
            h,d,a = m.group(3,4,5)
            card = dict(id='football-live-documented-transposition', domain='football-1x2',
                        teams=list(m.group(1,2)), engine='DragonHydra', narrator='Qwen',
                        expected_pct=[['Home',h],['Draw',d],['Away',a]],
                        reported_claim_pct=[['Home',h],['Draw',a],['Away',d]],
                        source_url=f'https://github.com/{ORG}/{name}/blob/{pin}/{path}',
                        commit=pin, git_blob=blob_id(b), source_sha256=digest(b),
                        source_published_at=rel['published_at'], publication_basis='tagged GitHub release',
                        observed_at=now(), interpretation='Derived from pinned narrative; original model transcript and event outcome unavailable.')
            for asset in rel['assets']:
                if asset['name'].endswith(('public-web.zip','python-offline.zip')):
                    b = get(asset['browser_download_url'], 1_000_000)
                    if len(b) != asset['size'] or 'sha256:'+digest(b) != asset['digest']:
                        raise ValueError('release integrity mismatch')
                    archives.append(dict(name=asset['name'], url=asset['browser_download_url'], tag=tag,commit=pin,
                                         expected_sha256=asset['digest'][7:],observed_sha256=digest(b),bytes=len(b),
                                         published_at=rel['published_at'],observed_at=now(),
                                         rights='uncleared; hashed opaque stream, no retained copy or execution'))
        if name == 'DRAGON' and license_path:
            if b'Apache License' not in license_bytes or b'Version 2.0' not in license_bytes:
                raise ValueError('DRAGON pinned license changed')
            # Preserve a small, rights-cleared original text as a deterministic local archive.
            member = zipfile.ZipInfo(license_path, date_time=(1980,1,1,0,0,0))
            archive = io.BytesIO()
            with zipfile.ZipFile(archive, 'w') as z:
                z.writestr(member, license_bytes)
            archive_path = 'evidence/DRAGON-license.zip'
            (ROOT/'evidence').mkdir(exist_ok=True)
            if (ROOT/archive_path).exists():
                if (ROOT/archive_path).read_bytes() != archive.getvalue():
                    raise ValueError('existing license archive differs')
            else:
                with (ROOT/archive_path).open('xb') as out:
                    out.write(archive.getvalue())
            frozen[archive_path] = digest(archive.getvalue())
            row['retained'] = {'path':archive_path,'member':license_path,'blob':blob_id(license_bytes),'sha256':digest(license_bytes)}
        put('.capture/'+name+'.json', dict(row=row, archives=archives if name==PRIMARY[3] else [],
            card=card if name==PRIMARY[3] else None, frozen=dict(frozen) if name=='DRAGON' else {}))
        registered.append(row)
        print(name, pin, len(branches), len(tags), len(releases), len(row['components']), flush=True)
    assert card and len(archives)==2
    frozen['evidence/historical.json'] = put('evidence/historical.json',card)
    frozen['DONOR-REGISTRY.json'] = put('DONOR-REGISTRY.json',dict(public_catalog=sorted(catalog),
        source=f'{API}/users/{ORG}/repos?per_page=100', observed_at=now(), primary=PRIMARY, repositories=registered))
    put('RECOVERY-MANIFEST.json', dict(schema=1, recorded_at=now(), local_sha256=frozen,
        release_archives=archives, upstream_trust='GitHub HTTPS, Git object identities and GitHub asset digests; no independent signer attestation.'))
if __name__ == '__main__':
    main()
