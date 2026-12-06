"""Read-only local capability inventory. Uses isolated Python and a bounded CPU probe."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import ctypes
import importlib.metadata
import json
import os
import platform
import shutil
import sqlite3
import subprocess
from datetime import datetime,timezone
from scheduler import measure
from observatory import ROOT

def command(args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=10)
    return {'exit':p.returncode,'stdout':p.stdout.strip()}

def main():
    names=['python','git','pwsh','conda','docker','wsl','dotnet','rustc','cargo','cl','nvcc','nvidia-smi','duckdb','psql']
    paths={n:shutil.which(n) for n in names}
    packages={}
    for name in ('numpy','scipy','sympy','duckdb','polars','pyarrow'):
        try: packages[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: packages[name]=None
    m=(ctypes.c_uint64*8)()
    ctypes.cast(m,ctypes.POINTER(ctypes.c_uint32))[0]=64
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)): raise OSError('memory query failed')
    with sqlite3.connect(':memory:') as db:
        sqlite_version=db.execute('SELECT sqlite_version()').fetchone()[0]
    doc=dict(observed_at=datetime.now(timezone.utc).isoformat(),host=platform.node(),os=platform.platform(),
             python=sys.version,python_path=sys.executable,powershell=command([paths['pwsh'],'-NoProfile','-Command','$PSVersionTable.PSVersion.ToString()']),
             git=command([paths['git'],'--version']),logical_processors=os.cpu_count(),physical_bytes=m[1],
             available_physical_bytes=m[2],disk_free_bytes=shutil.disk_usage(ROOT).free,cli_path_only=paths,
             isolated_python_distribution_metadata=packages,sqlite_memory_query=sqlite_version,
             gpu=command([paths['nvidia-smi'],'--query-gpu=name,memory.total,memory.free,driver_version','--format=csv,noheader']),
             cuda_compiler=command([paths['nvcc'],'--version']) if paths['nvcc'] else None,benchmark=measure(),
             unchecked=['GPU kernels and speedup','WSL/Docker services','Anaconda base packages','Visual Studio workloads',
                        'database servers','MCP/ACP and remote models','mobile packaging','prospective prediction performance'])
    with (ROOT/'CAPABILITY-REGISTRY.json').open('x',encoding='utf-8',newline='\n') as f:
        json.dump(doc,f,indent=2);f.write('\n')
    print(doc['benchmark'])
if __name__=='__main__': main()
