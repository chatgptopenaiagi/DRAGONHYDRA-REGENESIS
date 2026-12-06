from pathlib import Path
import re
from attached import api,identity
from assets import RUNTIME
from children import run
from guard import HERE,SCRATCH,directory,sha,utc
def inspect_runtime():
    p=RUNTIME/"llama-server.exe"
    job,o,e=run([p,"--help"],directory(SCRATCH/"runtime-help"),15)
    version,v,ve=run([p,"--version"],directory(SCRATCH/"runtime-help"),15)
    names=("--agent","--tools","--tools-runtime","--mcp-servers-config","--mcp-servers-json","--cors-origins")
    lines=(o+"\n"+e).splitlines();flags={}
    for name in names:
        pos=next(i for i,t in enumerate(lines) if t.lstrip().startswith("-") and re.search(r"(?<![\w-])"+name+r"(?![\w-])",t))
        desc=[lines[pos].strip()]
        for t in lines[pos+1:]:
            if not t.startswith(" ") or t.lstrip().startswith("-"):break
            desc.append(t.strip())
        flags[name]=desc
    proc,ident=identity();args=proc.cmdline();props=api("/props")
    return dict(observed_utc=utc(),argv=[str(p),"--help"],exe_sha256=sha(p),exit=job["exit"],flags=flags,
                version_exit=version["exit"],version_lines=[t[:150] for t in (v+"\n"+ve).splitlines() if "version:" in t.lower() or "built with" in t.lower()],
                pid=proc.pid,explicit_cli_switches={k:any(a==k or a.startswith(k+"=") for a in args) for k in (*names,"-ag")},
                cors_proxy_enabled=props.get("cors_proxy_enabled"),source="Installed executable informational flags and read-only /props. Environment-based launch settings not independently audited.")
