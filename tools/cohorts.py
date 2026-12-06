"""Audit the source cohorts from pinned donor manifests. Retain one CC0 season."""
import sys
import json
import re
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recover import ROOT, digest, get, now, put, verified_blob

def main():
    reg=json.loads((ROOT/'DONOR-REGISTRY.json').read_bytes())
    repo=next(r for r in reg['repositories'] if r['name']=='DRAGONHYDRA-OMNI-INTELLIGENCE')
    tree={f['path']:{'sha':f['blob']} for f in repo['components']}
    inputs={}
    def donor(path):
        b=verified_blob(repo['name'],repo['commit'],path,tree)
        inputs[path]={'blob':tree[path]['sha'],'sha256':digest(b)}
        return json.loads(b)
    catalog=donor('dragonhydra/assets/strategies.json')['instruments']
    sources=donor('data/sources.json')
    extra=donor('data/strategy-sources.json')
    rev='e6744429ee395bc86f247348c6184bb08d4eb361'
    base='https://raw.githubusercontent.com/openfootball/football.json/'+rev+'/'
    license_url=base+'LICENSE.md'
    license_text=get(license_url,100_000)
    if sources['revision']!=rev or sources['license']!='CC0-1.0' or not license_text.startswith(b'CC0 1.0 Universal'):
        raise ValueError('rights or upstream pin differs')
    facts=[]; fixtures={}; pending=None
    for s in sources['sources']+extra:
        if not s['url'].startswith(base): continue
        if not re.fullmatch(r'\d{4}-\d{2}/[a-z.0-9]+\.json',s['path']) or s['url']!=base+s['path']:
            raise ValueError('unexpected upstream path')
        b=get(s['url'],400_000)
        if digest(b)!=s['sha256'] or len(b)!=s['bytes']: raise ValueError('upstream season hash mismatch')
        observed=now()
        rows=json.loads(b)['matches']; n=0
        counts=Counter()
        for r in rows:
            ft=r.get('score',{}).get('ft')
            if ft is None: continue
            if len(ft)!=2 or any(type(x) is not int or x<0 for x in ft): raise ValueError('invalid score')
            key=(s['league'],s['season'],r['date'],r['team1'],r['team2'])
            if key in fixtures and fixtures[key]!=ft: raise ValueError('conflicting duplicate score')
            if key not in fixtures:
                n+=1
                counts['Home' if ft[0]>ft[1] else 'Away' if ft[0]<ft[1] else 'Draw']+=1
                fixtures[key]=ft
        row=dict(url=s['url'],source_commit=rev,source_published_at=None,donor_reported_capture=s['collected_at'],
                 actual_local_observation=observed,sha256=digest(b),expected_sha256=s['sha256'],bytes=len(b),
                 league=s['league'],season=s['season'],raw_rows=len(rows),unique_scored=n,outcomes=counts,rights='CC0-1.0')
        facts.append(row)
        if s['path']=='2018-19/de.1.json': pending=(b,row)
    tournament_url='https://raw.githubusercontent.com/statsbomb/open-data/4b73468fc5b0f1950f9f66fada70ad3a4f9327cb/data/matches/72/30.json'
    s=next(s for s in extra if s['url']==tournament_url)
    b=get(tournament_url,400_000)
    if digest(b)!=s['sha256'] or len(b)!=s['bytes']: raise ValueError('StatsBomb match catalog hash mismatch')
    tournament=json.loads(b)
    ids={r['match_id'] for r in tournament}
    if not all(type(r['home_score']) is int and type(r['away_score']) is int for r in tournament):
        raise ValueError('unscored tournament entry')
    sb=dict(url=tournament_url,sha256=digest(b),expected_sha256=s['sha256'],bytes=len(b),distinct_match_ids=len(ids),
            rows=len(tournament),actual_local_observation=now(),source_published_at=None,
            rights='StatsBomb Open Data; referenced for aggregate counts only, no raw snapshot retained.')
    if pending is None: raise ValueError('CC0 exemplar missing')
    season,season_meta=pending
    frozen={}
    for path,data in [('evidence/openfootball-2018-19-de.1.json',season),('evidence/OpenFootball-CC0.txt',license_text)]:
        p=ROOT/path
        if not p.exists():
            with p.open('xb') as f: f.write(data)
        if p.read_bytes()!=data: raise ValueError('existing upstream snapshot differs')
        frozen[path]=digest(data)
    report=dict(omni_commit=repo['commit'],source_inputs=inputs,observed_at=now(),
                instrument_ids=[r['id'] for r in catalog],distinct_catalog_instruments=len({r['id'] for r in catalog}),
                league_source_files=len(facts),league_fixtures=len(fixtures),tournament=sb,
                total_across_distinct_competitions=len(fixtures)+len(ids),league_sources=facts,
                cc0_license_source=license_url,retained_season=season_meta,local_sha256=frozen,
                interpretation='Archive scores verified as source data. Source availability at historical forecast time is unknown.')
    put('evidence/cohort-audit.json',report)
    print('OMNI instrument IDs',report['distinct_catalog_instruments'],'league fixtures',len(fixtures),
          'tournament',len(ids),'total',report['total_across_distinct_competitions'])
if __name__=='__main__': main()
