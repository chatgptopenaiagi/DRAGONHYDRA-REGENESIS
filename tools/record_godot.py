"""Record the optional viewer capability without running the editor or rendering a frame."""
import hashlib
import json
import os
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    exe=Path('C:/GODOT/Godot_v4.7.2-stable_win64.exe')
    with exe.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    expected='ab1824f85bfd8e0e4128182c000c4003a3e042245b2967848d089b2a04b22424'
    if digest!=expected: raise ValueError('Godot executable differs from coordinator receipt')
    locations=[]
    for parent in (Path(os.environ['APPDATA'])/'Godot/export_templates',exe.parent/'editor_data/export_templates'):
        versions=[]
        if parent.is_dir():
            for d in parent.iterdir():
                if d.is_dir() and not d.is_junction() and not d.is_symlink():
                    versions.append({'directory':d.name,'package_names':[f.name for f in d.iterdir() if f.is_file() and ('windows' in f.name.lower() or 'android' in f.name.lower())]})
        locations.append(dict(path=str(parent),exists=parent.is_dir(),installed_versions=versions))
    path=ROOT/'CAPABILITY-REGISTRY.json'
    reg=json.loads(path.read_bytes())
    reg['godot']=dict(role='optional downstream viewer',path=str(exe),bytes=exe.stat().st_size,sha256=digest,
        observed_at=datetime.now(timezone.utc).isoformat(),directly_verified=['file type, byte count and hash','export template directory metadata'],
        coordinator_verified={'version_stdout':'4.7.2.stable.official.ed1daf0bf','version_exit':0,
        'help_flags':['vulkan','d3d12','opengl3','opengl3_angle','dummy','headless','export'],
        'separate_vulkaninfo':'Vulkan 1.4.357 on NVIDIA GeForce RTX 3050; driver 621.40, 6144 MiB'},
        templates=locations,proposed=['receipt lanes','as-of timeline','synthetic seeded heatmap and pitch replay'],
        unverified=['rendered frame','Windows export','Android export','application integration','performance advantage'])
    path.write_bytes(json.dumps(reg,indent=2).encode()+b'\n')
    print(json.dumps(locations))
if __name__=='__main__': main()
