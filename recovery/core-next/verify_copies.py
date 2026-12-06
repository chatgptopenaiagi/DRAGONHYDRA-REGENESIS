"""Verify isolated G artifacts without requiring the original volume to be mounted."""
import argparse
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def check():
    s=json.loads((ROOT/'recovery/core-next/SURVIVOR-SUMMARY.json').read_bytes())
    private=s['private_inventory']
    b=(ROOT/private['path']).read_bytes()
    if hashlib.sha256(b).hexdigest()!=private['sha256']:raise ValueError('private inventory digest mismatch')
    rows=[r for r in json.loads(b)['rows'] if r.get('preservation')]
    allowed=(ROOT/'quarantine/core-next/blobs').resolve(strict=True)
    total=0
    for r in rows:
        rec=r['preservation']
        p=(ROOT/rec['copy']).resolve(strict=True)
        if p.parent!=allowed:raise ValueError('unrecognized copy path')
        b=p.read_bytes()
        digest=hashlib.sha256(b).hexdigest()
        if len(b)!=r['bytes'] or any(d!=digest for d in (r['sha256'],rec['source_before'],rec['copy_sha256'],rec['source_after'])):
            raise ValueError('copy differs from preserved capture record')
        total+=len(b)
    if (len(rows),total)!=(s['source_files_preserved'],s['preserved_bytes']):raise ValueError('coverage differs')
    return len(rows),total
if __name__=='__main__':
    n,total=check()
    print(f'{n} isolated copies, {total} bytes, matched the anchored capture manifest.')
