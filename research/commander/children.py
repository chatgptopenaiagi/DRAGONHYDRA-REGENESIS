"""Supervised Windows child process groups, with bounded output and no inherited credentials."""
import os,subprocess,threading,time
from pathlib import Path
import psutil,win32api,win32con,win32job
from guard import check,env
SMI=Path(r"C:\Windows\System32\nvidia-smi.exe")
class Child:
    def __init__(self,args,w,extra=None,gpu=False):
        self.w=check(w);self.env=env(w);self.env.update(extra or {});self.args=list(map(str,args));check(Path(self.args[0]))
        self.gpu=gpu;self.max_gpu=None;self.first_gpu=None;self.max_rss=0;self.cpu=0.;self.samples=0;self.begin=time.monotonic();self.stop=threading.Event()
    def __enter__(self):
        self.job=win32job.CreateJobObject(None,"DHR-"+__import__("uuid").uuid4().hex)
        info=win32job.QueryInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation)
        info["BasicLimitInformation"]["LimitFlags"]|=win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(self.job,win32job.JobObjectExtendedLimitInformation,info)
        self.p=subprocess.Popen(self.args,cwd=self.w,env=self.env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW|4)
        try:
            self.proc=psutil.Process(self.p.pid)
            handle=win32api.OpenProcess(win32con.PROCESS_SET_QUOTA|win32con.PROCESS_TERMINATE,False,self.p.pid)
            try:win32job.AssignProcessToJobObject(self.job,handle)
            finally:handle.Close()
            self.proc.resume()
        except BaseException:
            self.p.kill();self.p.wait(5);self.job.Close();raise
        self.buffers=[bytearray(),bytearray()];self.overflow=False
        def read(stream,buf):
            for chunk in iter(lambda:stream.read(4096),b""):
                if len(buf)+len(chunk)>2097152:self.overflow=True
                else:buf.extend(chunk)
        self.threads=[threading.Thread(target=read,args=(s,b),daemon=True) for s,b in zip((self.p.stdout,self.p.stderr),self.buffers)]
        def sample():
            last=0;times={}
            while not self.stop.is_set():
                try:group=[self.proc]+self.proc.children(recursive=True)
                except psutil.Error:group=[]
                rss=0
                for p in group:
                    try:
                        t=p.cpu_times();times[(p.pid,p.create_time())]=t.user+t.system;rss+=p.memory_info().rss
                    except psutil.Error:pass
                self.samples+=bool(group);self.max_rss=max(self.max_rss,rss);self.cpu=sum(times.values())
                if self.gpu and time.monotonic()-last>.8 and SMI.is_file():
                    try:
                        n=int(subprocess.check_output([SMI,"--query-gpu=memory.used","--format=csv,noheader,nounits"],cwd=self.w,env=self.env,timeout=2,creationflags=subprocess.CREATE_NO_WINDOW).strip().splitlines()[0])
                        if self.first_gpu is None:self.first_gpu=n
                        self.max_gpu=max(n,self.max_gpu or 0)
                    except (OSError,ValueError,subprocess.SubprocessError):pass
                    last=time.monotonic()
                self.stop.wait(.07)
        self.threads.append(threading.Thread(target=sample,daemon=True))
        for t in self.threads:t.start()
        self.timeout=False
        return self
    def wait(self,seconds):
        try:return self.p.wait(seconds)
        except subprocess.TimeoutExpired:self.timeout=True;return None
    def __exit__(self,*_):
        self.job.Close();self.p.wait(timeout=8);self.stop.set()
        for t in self.threads:t.join(timeout=3)
        self.p.stdout.close();self.p.stderr.close()
    def result(self):
        return dict(exit=self.p.returncode,timed_out=self.timeout,elapsed_s=round(time.monotonic()-self.begin,3),cpu_s=round(self.cpu,3),peak_sampled_rss_bytes=self.max_rss,samples=self.samples,device_first_used_mib=self.first_gpu,device_peak_used_mib=self.max_gpu,output_bound_exceeded=self.overflow)
def run(args,w,timeout,extra=None,gpu=False):
    with Child(args,w,extra,gpu) as c:c.wait(timeout)
    return c.result(),*[b.decode("utf-8","replace") for b in c.buffers]
