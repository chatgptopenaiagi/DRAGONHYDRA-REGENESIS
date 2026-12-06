"""C-volume checks for project-controlled paths and bounded child processes."""
from pathlib import Path
import ctypes as C, hashlib, json, os, re, tempfile
from datetime import datetime,timezone
ROOT=Path(r"C:\xampp\DRAGONHYDRA-REGENESIS")
HERE=ROOT/"research/commander"
SCRATCH=HERE/"scratch"
LOCAL=Path(r"C:\LocalAI")
def utc():return datetime.now(timezone.utc).isoformat()
def device(letter):
    buf=C.create_unicode_buffer(2048)
    if not C.windll.kernel32.QueryDosDeviceW(letter,buf,len(buf)):raise OSError("drive mapping unavailable")
    return buf.value
def check(p,under=None):
    """Reject ambiguous Win32 paths, aliases and reparse components before use."""
    p=Path(p)
    if p.drive.upper()!="C:" or not p.is_absolute() or p.root!="\\" or (under and not p.is_relative_to(under)):raise ValueError("outside authorized C volume")
    if any(v in (".","..") or v.rstrip(" .")!=v or ":" in v or v.split(".")[0].upper() in {"CON","PRN","AUX","NUL",*[f"COM{i}" for i in range(1,10)],*[f"LPT{i}" for i in range(1,10)]} for v in p.parts[1:]):raise ValueError("ambiguous component")
    if device("C:")!=r"\Device\HarddiskVolume3" or device("D:")==device("C:"):raise ValueError("physical volume changed")
    for a in (*reversed(p.parents),p):
        if os.path.lexists(a):
            st=a.lstat()
            if st.st_file_attributes&1024:raise ValueError("reparse point")
            if under and a==p and a.is_file() and st.st_nlink!=1:raise ValueError("multiple hard links")
    return p
def directory(p):
    p=check(p,HERE);p.mkdir(parents=True,exist_ok=True);return check(p,HERE)
def put(p,b):
    p=check(p,HERE);directory(p.parent)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        tmp=Path(f.name);f.write(b);f.flush();os.fsync(f.fileno())
    try:os.replace(check(tmp,HERE),check(p,HERE))
    finally:tmp.unlink(missing_ok=True)
def write(p,data):put(p,(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode())
def sha(p):
    with check(p).open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def env(work):
    work=directory(work)
    system=check(Path(os.environ["SystemRoot"]))
    e={"SystemRoot":str(system),"WINDIR":str(system),"COMSPEC":str(system/"System32/cmd.exe"),"SYSTEMDRIVE":"C:",
       "PATH":os.pathsep.join(map(str,[system/"System32",system,system/"System32/Wbem"])), "PATHEXT":".COM;.EXE;.BAT;.CMD",
       "NUMBER_OF_PROCESSORS":"2","PROCESSOR_ARCHITECTURE":"AMD64","HOMEDRIVE":"C:","HOMEPATH":str(work)[2:]}
    for k in ("TEMP","TMP","HOME","USERPROFILE","LOCALAPPDATA","APPDATA","XDG_CACHE_HOME","HF_HOME","CUDA_CACHE_PATH","COPILOT_HOME","LLAMA_CACHE","GGML_CACHE","DOTNET_CLI_HOME","CODEX_HOME","NUGET_PACKAGES","MPLCONFIGDIR","XDG_CONFIG_HOME","XDG_DATA_HOME"):e[k]=str(work)
    for k in ("ProgramData","ProgramFiles","ProgramW6432","ProgramFiles(x86)","CommonProgramFiles","CommonProgramW6432","ALLUSERSPROFILE"):
        if k in os.environ:e[k]=str(check(Path(os.environ[k])))
    for k in ("OS","USERDOMAIN","USERNAME","COMPUTERNAME"):
        if k in os.environ:e[k]=os.environ[k]
    e.update(CUDA_CACHE_DISABLE="1",HF_HUB_OFFLINE="1",LLAMA_OFFLINE="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",COPILOT_OFFLINE="true",COPILOT_DISABLE_AUTOUPDATE="true",DO_NOT_TRACK="1",PYTHONDONTWRITEBYTECODE="1",OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="2",NO_COLOR="1")
    return e
def snapshot():
    return dict(observed_utc=utc(),host=os.environ.get("COMPUTERNAME"),c_device=device("C:"),d_device=device("D:"),workspace=str(check(ROOT)),write_root=str(check(HERE)),child_redirects={k:v for k,v in env(SCRATCH/"env-check").items() if v.startswith(str(SCRATCH))},scope="Project and child-process destinations only; no volume-wide tracing or unrelated process attestation.")
