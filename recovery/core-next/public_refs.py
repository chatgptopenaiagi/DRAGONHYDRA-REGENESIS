"""Fetch only pinned public commit/tree history for the G donor comparison."""
import json,os,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'.capture/core-next-public'
NAMES=('DRAGONHYDRA','DRAGONHYDRA-OMNI-INTELLIGENCE','DRAGONHYDRACHILD','DRAGONHYDRA-SCRAPP-INTELLIGENCE')
def git(repo,args,network=False,alternate=None):
    env={k:os.environ[k] for k in ('SystemRoot','PATH','TEMP','TMP') if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='NUL',GIT_TERMINAL_PROMPT='0',GIT_OPTIONAL_LOCKS='0',GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GCM_INTERACTIVE='Never')
    if alternate:env['GIT_ALTERNATE_OBJECT_DIRECTORIES']=str(alternate)
    cmd=[r'C:\Program Files\Git\cmd\git.exe','-c','core.hooksPath=NUL','-c','credential.helper=','-c','gc.auto=0','-c','maintenance.auto=false','-c','protocol.allow=never']
    if network:cmd+=['-c','protocol.https.allow=always']
    if repo:cmd+=['-c','safe.directory='+repo.as_posix(),'--git-dir',str(repo)]
    return subprocess.check_output(cmd+args,env=env,cwd=ROOT,timeout=100,stderr=subprocess.PIPE)
def selected():
    reg=json.loads((ROOT/'DONOR-REGISTRY.json').read_bytes())
    return [r for r in reg['repositories'] if r['name'] in NAMES]
def main():
    BASE.mkdir(parents=True,exist_ok=True)
    for r in selected():
        repo=BASE/(r['name']+'.git')
        if not repo.exists():git(None,['init','--bare','--template=',str(repo)])
        refs=set([r['commit'],*r['branches'].values(),*r['tags'].values()])
        specs=['+'+oid+':refs/heads/p'+oid for oid in sorted(refs)]
        git(repo,['fetch','--no-tags','--no-write-fetch-head','--no-recurse-submodules','--filter=blob:none',r['url']+'.git',*specs],network=True)
        for oid in refs:
            if git(repo,['rev-parse','refs/heads/p'+oid+'^{commit}']).decode().strip()!=oid:raise ValueError('pin mismatch')
        print(r['name'],len(refs),'distinct pinned commits',flush=True)
if __name__=='__main__':main()
