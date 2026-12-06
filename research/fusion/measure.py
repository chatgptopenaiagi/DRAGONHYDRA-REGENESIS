"""Bounded subprocess observation. No connection strings or supplied SQL in receipts."""
from pathlib import Path
import math,os,subprocess,threading,time
try:
    import psutil
except ImportError:
    psutil=None

def measured(args,cwd,timeout=25,extras=None):
    env=dict(os.environ)
    env.update(TEMP=str(cwd),TMP=str(cwd),OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",
               PYTHONDONTWRITEBYTECODE="1")
    if extras:env.update(extras)
    t=time.perf_counter();cpu={};peak=0;samples=0;stop=threading.Event()
    p=subprocess.Popen([str(a) for a in args],cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
    if psutil is None:
        timed_out=False
        try:out,err=p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out=True
            subprocess.run(["taskkill","/PID",str(p.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
            out,err=p.communicate(timeout=5)
        return dict(exit=p.returncode,timed_out=timed_out,elapsed_s=round(time.perf_counter()-t,5),sampled_peak_working_set_bytes=None,sampled_cpu_s=None,samples=0),out.decode("utf8","replace"),err.decode("utf8","replace")
    proc=psutil.Process(p.pid)
    def sample():
        nonlocal peak,samples
        while not stop.is_set():
            try:group=[proc]+proc.children(recursive=True)
            except psutil.Error:group=[proc]
            ws=0;observed=False
            for child in group:
                try:
                    with child.oneshot():
                        key=(child.pid,child.create_time());times=child.cpu_times();cpu[key]=max(cpu.get(key,0),times.user+times.system)
                        ws+=child.memory_info().rss;observed=True
                except psutil.Error:pass
            peak=max(peak,ws);samples+=int(observed);stop.wait(.025)
    watcher=threading.Thread(target=sample,daemon=True);watcher.start();timed_out=False
    try:
        try:out,err=p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out=True
            try:owned=proc.children(recursive=True)
            except psutil.Error:owned=[]
            for child in reversed(owned):
                try:child.kill()
                except psutil.Error:pass
            p.kill();out,err=p.communicate(timeout=5)
    finally:stop.set();watcher.join(2)
    return dict(exit=p.returncode,timed_out=timed_out,elapsed_s=round(time.perf_counter()-t,5),
                sampled_peak_working_set_bytes=peak if samples else None,sampled_cpu_s=round(sum(cpu.values()),5) if samples else None,
                samples=samples),out.decode("utf8","replace"),err.decode("utf8","replace")
