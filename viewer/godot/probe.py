"""Run only the optional local receipt viewer. All runtime state goes into project scratch."""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def main():
    exe=Path('C:/GODOT/Godot_v4.7.2-stable_win64.exe')
    with exe.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
    if digest!='ab1824f85bfd8e0e4128182c000c4003a3e042245b2967848d089b2a04b22424':raise ValueError('unexpected executable hash')
    source=ROOT/'research/bundesliga/v1/observatory.json'
    with tempfile.TemporaryDirectory(dir=ROOT/'.capture',prefix='godot-view-') as tmp:
        tmp=Path(tmp);project=tmp/'project';project.mkdir()
        for name in ('project.godot','main.tscn','viewer.gd'):shutil.copyfile(HERE/name,project/name)
        env=dict(os.environ)
        for key in ('APPDATA','LOCALAPPDATA','TEMP','TMP'):
            p=tmp/key;p.mkdir();env[key]=str(p)
        args=[str(exe),'--headless','--path',str(project),'--log-file',str(tmp/'viewer.log'),'--quit-after','120','--','--verify','--view='+str(source)]
        result=subprocess.run(args,cwd=project,env=env,capture_output=True,timeout=25,creationflags=subprocess.CREATE_NO_WINDOW)
        log=(tmp/'viewer.log').read_text(encoding='utf-8',errors='replace') if (tmp/'viewer.log').is_file() else ''
        expected='VERIFIED fixtures=153 issued=96 withheld=57 display_cells=1377'
        output=log+'\n'+(result.stdout+result.stderr).decode('utf-8','replace')
        if result.returncode or expected not in output or 'SCRIPT ERROR:' in output:
            raise RuntimeError(output[-2500:])
        print(expected)
        print('Godot executable SHA-256',digest)
if __name__=='__main__':main()
