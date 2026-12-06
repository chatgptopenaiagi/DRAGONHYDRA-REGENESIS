"""Verify the frozen public supplements and, optionally, the private G preservation evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inspect_source import G,ROOT,Q,PUB,SECRET,stable,sha

def read(p):return json.loads(p.read_bytes())
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--private',action='store_true',help='recheck the 17 isolated copies and selected original source bytes')
    args=parser.parse_args()
    m=read(PUB/'RECOVERY-MANIFEST.json')
    for rel,h in m['file_sha256'].items():
        if sha((ROOT/rel).read_bytes())!=h:raise ValueError('artifact mismatch: '+rel)
    s=read(PUB/'SURVIVOR-SUMMARY.json'); c=s['dispositions']
    if sum(c.values())!=s['candidate_paths_classified'] or c['unique-preserved']!=s['source_files_preserved']:
        raise ValueError('classification count mismatch')
    if args.private:
        path=Q/'inventory.json'
        if sha(path.read_bytes())!=s['private_inventory']['sha256']:raise ValueError('private inventory mismatch')
        i=read(path);count=0;total=0
        for r in i['rows']:
            if r.get('preservation'):
                record=r['preservation'];p=G/r['path'];q=ROOT/record['copy']
                if SECRET.search(r['path']) or not q.resolve(strict=True).is_relative_to((Q/'blobs').resolve(strict=True)):
                    raise ValueError('scope mismatch')
                data,st=stable(p);digest=sha(data)
                if digest!=r['sha256'] or digest!=sha(q.read_bytes()) or digest!=record['source_before'] or digest!=record['source_after']:
                    raise ValueError('private before/after/copy mismatch')
                if st.st_size!=r['bytes'] or st.st_mtime_ns!=r['mtime_ns']:raise ValueError('source metadata changed')
                count+=1;total+=len(data)
        if (count,total)!=(s['source_files_preserved'],s['preserved_bytes']):raise ValueError('preservation coverage differs')
        print('Private source and copy checks:',count,'files,',total,'bytes')
    print('G recovery supplement hashes verified:',len(m['file_sha256']))
if __name__=='__main__':main()
