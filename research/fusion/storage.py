from pathlib import Path
import hashlib,json,os,tempfile
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
def utc():return datetime.now(timezone.utc).isoformat()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,data):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        name=f.name;f.write(data)
    try:os.replace(name,p)
    finally:Path(name).unlink(missing_ok=True)
def write(p,data):save(p,(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())
