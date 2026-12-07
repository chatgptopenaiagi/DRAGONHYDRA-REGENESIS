"""Read the inbox and edition markers before offering a historical database write."""
import json
import sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).with_name("historical")))
import stage
from sqlstore import Pg,Ms,closing,name

def preview():
    marker=stage.check(stage.BASE/"active.json",stage.ROOT)
    if not marker.is_file():return {"current":False}
    old=json.loads(marker.read_bytes())
    # The importer normally preserves bytes during its scan. Preview uses the same scan with a pure hash.
    with patch.object(stage,"custody",stage.sha):
        files,excluded=stage.scan()
    codes=[stage.sha(Path(stage.__file__).read_bytes()),"2ef3f85e2f63ccabbb6229652f962c411888ff7561e3d2e09117f5bb7670e9b9"]
    if old["stage"] not in [stage.sha(stage.dump([3,files,excluded,stage.PINS,c]).encode()) for c in codes]:return {"current":False}
    code=stage.sha(b"".join((Path(stage.__file__).parent/n).read_bytes() for n in ("analysis.py","sqlstore.py","importer.py")))
    if stage.sha((old["stage"]+code).encode())!=old["edition"]:return {"current":False}
    for pg,k in ((True,"pg"),(False,"ms")):
        with closing(Pg() if pg else Ms()) as db:
            rows=db.run("SELECT digest,rows_total FROM "+name("ready",pg)+" WHERE edition="+("$1" if pg else "?"),[old["edition"]])
            expected=old["stores"][k]
            if not rows or rows[0][0]!=expected["sha256"] or int(rows[0][1])!=sum(expected["counts"].values()):return {"current":False}
    return {"current":True,"matches":old["inventory"]["unique_matches"]}
