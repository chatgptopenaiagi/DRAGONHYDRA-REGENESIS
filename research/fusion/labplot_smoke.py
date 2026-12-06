"""Observe the installed GUI opening an authorized synthetic CSV. Inspect only this child window."""
import ctypes as C,json,os,subprocess,sys,tempfile,time
from ctypes import wintypes as W
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage import HERE,write,utc
from catalog import CAT
def observe(dest):
    u=C.windll.user32;windows=[];cb=C.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
    with tempfile.TemporaryDirectory(dir=HERE/".tmp",ignore_cleanup_errors=True) as wd:
        w=Path(wd);p=w/"Synthetic Risk Coverage.csv";p.write_bytes((dest/"risk.csv").read_bytes())
        proc=subprocess.Popen([CAT["labplot"]["exe"],str(p)],cwd=w,env=dict(os.environ,APPDATA=wd,LOCALAPPDATA=wd,HOME=wd,TEMP=wd,TMP=wd),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        def each(h,_):
            pid=W.DWORD();u.GetWindowThreadProcessId(h,C.byref(pid))
            if pid.value==proc.pid and u.IsWindowVisible(h):
                title=C.create_unicode_buffer(512);u.GetWindowTextW(h,title,512)
                if title.value:windows.append((h,title.value))
            return True
        status="no_confirmed_csv_window";elapsed=time.monotonic();observed=False
        try:
            while time.monotonic()-elapsed<10 and proc.poll() is None:
                windows.clear();u.EnumWindows(cb(each),0)
                hit=next(((h,t) for h,t in windows if "synthetic risk coverage" in t.lower()),None)
                if hit:
                    status="csv_named_window_observed";observed=True;break
                time.sleep(.2)
        finally:
            windows.clear();u.EnumWindows(cb(each),0)
            for h,_ in windows:u.PostMessageW(h,16,0,0)
            try:proc.wait(3)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:proc.wait(8)
                except subprocess.TimeoutExpired:status += "_exit_unobserved"
        info=dict(status=status,observation_utc=utc(),owned_window_visible=bool(windows),fixture_named_window=observed,elapsed_s=round(time.monotonic()-elapsed,3),
            detail="A matching title proves a named document opened. Worksheet cells and automated plot export need separate evidence.")
        write(dest/"labplot-window.json",info);return info
if __name__=="__main__":print(json.dumps(observe(Path(sys.argv[1]))))
