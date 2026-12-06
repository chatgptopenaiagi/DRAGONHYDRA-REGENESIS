"""App-lifetime loopback Apache; subprocess descendants are terminated when the owner closes."""
import sys,os,re,time,subprocess,ctypes as C
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import win32api,win32con,win32job,psutil,http.client
APACHE=Path(r"C:\xampp\apache\bin\httpd.exe")
WEB=Path(r"C:\xampp\htdocs\dragonhydra-odds")
def deploy():
    check(WEB,Path(r"C:\xampp\htdocs"));state=mkdir(STATE);marker=check(state/"deployment.json",ROOT);source=check(HERE/"web/index.php",ROOT);body=source.read_bytes()
    owned=json.loads(marker.read_bytes()) if marker.exists() else {}
    if WEB.exists() and not owned and any(WEB.iterdir()):raise ValueError("Unowned web directory")
    WEB.mkdir(exist_ok=True);p=check(WEB/"index.php",WEB)
    if p.exists() and digest(p.read_bytes()) not in (owned.get("sha256"),digest(body)):raise ValueError("Deployed handler has external changes")
    if not p.exists() or p.read_bytes()!=body:
        with tempfile.NamedTemporaryFile(dir=WEB,delete=False) as f:f.write(body);name=f.name
        os.replace(check(Path(name),WEB),check(p,WEB))
    save(marker,canonical(dict(sha256=digest(body),target=str(p))));return str(p)
class Group:
    def __init__(self):
        self.job=win32job.CreateJobObject(None,"DHR-Odds-"+__import__("uuid").uuid4().hex)
        i=win32job.QueryInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation)
        i["BasicLimitInformation"]["LimitFlags"]|=win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation,i)
    def start(self,args,env):
        proc=subprocess.Popen(args,cwd=HERE,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW|4)
        try:
            handle=win32api.OpenProcess(win32con.PROCESS_SET_QUOTA|win32con.PROCESS_TERMINATE,False,proc.pid)
            try:win32job.AssignProcessToJobObject(self.job,handle)
            finally:handle.Close()
            psutil.Process(proc.pid).resume()
        except BaseException:proc.kill();proc.wait();raise
        return proc
    def close(self):self.job.Close()
def server(token,pipe):
    if not re.fullmatch(r"[a-f0-9]{64}",token):raise ValueError("Invalid session")
    deploy();mkdir(STATE/"empty-www");tmp=mkdir(STATE/"temp")
    if any(x.status=="LISTEN" and x.laddr.port==80 for x in psutil.net_connections("tcp")):raise ValueError("Port 80 in use. Existing process preserved.")
    env={k:os.environ[k] for k in ("SystemRoot","WINDIR","COMPUTERNAME","NUMBER_OF_PROCESSORS","ProgramFiles","ProgramData") if k in os.environ}
    env.update(DHR_WEB_SESSION=token,DHR_CACHE_MODE="Direct SQL",TEMP=str(tmp),TMP=str(tmp),PATH=r"C:\xampp\php;C:\xampp\apache\bin;C:\Windows\System32;C:\Windows")
    args=[str(check(APACHE)),"-f",str(check(HERE/"httpd-odds.conf",HERE))]
    test=subprocess.run(args+["-t"],env=env,cwd=HERE,capture_output=True,timeout=8)
    if test.returncode:raise RuntimeError("Apache configuration check failed: "+test.stderr.decode(errors="replace")[:400])
    g=Group()
    try:
        p=g.start(args+["-X"],env)
        for _ in range(100):
            if p.poll() is not None:raise RuntimeError("Apache exited "+str(p.returncode))
            try:
                listeners=[x for x in psutil.net_connections("tcp") if x.status=="LISTEN" and x.laddr.port==80]
                owned={p.pid,*[c.pid for c in psutil.Process(p.pid).children(recursive=True)]}
                if any(x.pid not in owned or x.laddr.ip!="127.0.0.1" for x in listeners):raise RuntimeError("Unexpected listener ownership")
                if not listeners:time.sleep(.12);continue
                con=http.client.HTTPConnection("127.0.0.1",80,timeout=1);con.request("GET","/dragonhydra-odds/",headers={"X-DHR-Session":token});r=con.getresponse();ok=r.status==200 and b"Odds Observatory" in r.read(10000);con.close()
                if ok:break
            except OSError:pass
            time.sleep(.12)
        else:raise RuntimeError("Loopback application unavailable")
        print("READY",flush=True);pipe.readline()
    finally:g.close()
if __name__=="__main__":
    try:server(sys.stdin.readline().strip(),sys.stdin)
    except Exception as e:print("FAILED "+str(e)[:480],flush=True);sys.exit(1)
