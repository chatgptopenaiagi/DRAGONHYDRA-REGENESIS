"""Native offline instrument cards. No network or DB connection on startup."""
from pathlib import Path
import json,os,queue,subprocess,sys,threading,tkinter as tk,uuid
from tkinter import ttk,messagebox
sys.path.insert(0,str(Path(__file__).resolve().parent))
from catalog import CAT,ANA,PS
from storage import HERE
GROUPS={"Mathematics":["scipy","sympy","r","octave","gretl","maxima","anaconda","cuda","cpp","rust","jamovi","scilab"],
        "Databases":["postgresql","sqlserver","sqlite","duckdb","odbc","oledb","adonet","mcp","psql","sqlcmd","analysis","ssis","pgadmin","ssms","ml","polybase"],
        "Visualization":["blender","godot","labplot"]}
from ssms_cards import SQLCARDS
GROUPS["SQL research"]=list(SQLCARDS)
EDGE=Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
def read(p):return json.loads(Path(p).read_bytes())
class Center:
    def __init__(self,root):
        self.root=root;self.registry=read(HERE/"CAPABILITY-REGISTRY.json")["instruments"];self.queue=queue.SimpleQueue()
        root.title("DRAGONHYDRA · Human Scientific Instrument Center");root.geometry("1060x700");root.minsize(890,600)
        root.configure(bg="#102d36");bar=tk.Frame(root,bg="#102d36",padx=20,pady=14);bar.pack(fill="x")
        tk.Label(bar,text="Scientific Instrument Center",font=("Segoe UI",21,"bold"),fg="white",bg="#102d36").pack(side="left")
        tk.Label(bar,text="DHR-001   /   Synthetic verification",font=("Segoe UI",10),fg="#ade0d6",bg="#102d36").pack(side="right")
        body=ttk.Frame(root,padding=14);body.pack(fill="both",expand=True)
        self.tabs=ttk.Notebook(body);self.tabs.pack(side="left",fill="both",expand=True)
        for group,keys in GROUPS.items():
            f=ttk.Frame(self.tabs,padding=6);self.tabs.add(f,text=group)
            for i,k in enumerate(keys):
                rec=self.registry[k];b=tk.Button(f,text=rec["title"]+"\n"+rec["status"].replace("_"," "),anchor="w",justify="left",
                    bg="#e5f1ed" if rec["status"]=="verified" else "#eeeae3",activebackground="#ccdfdc",fg="#173b44",relief="flat",
                    font=("Segoe UI",10),command=lambda key=k:self.select(key),padx=10,pady=6,takefocus=True)
                b.grid(row=i//2,column=i%2,sticky="nsew",padx=3,pady=3)
            for col in (0,1):f.columnconfigure(col,weight=1)
        toolbar=ttk.Frame(root,padding=(14,3));toolbar.pack(side="bottom",fill="x")
        for title,rel in (("Numerical comparison","comparison.csv"),("Scientific figures","verification.png"),("Brier surface","brier-surface.png")):
            ttk.Button(toolbar,text=title,command=lambda x=rel:self.artifact("observed/"+x)).pack(side="left",padx=3)
        self.panel=ttk.Frame(body,padding=(20,4,0,4),width=380);self.panel.pack(side="right",fill="y");self.panel.pack_propagate(False)
        self.key=None;self.feedback=tk.StringVar(root)
        self.tabs.bind("<<NotebookTabChanged>>",lambda _:self.select(GROUPS[self.tabs.tab(self.tabs.select(),"text")][0]))
        self.select("scipy");root.after(125,self.poll)
    def select(self,k):
        self.key=k;self.feedback.set("")
        for w in self.panel.winfo_children():w.destroy()
        rec=self.registry[k];label=lambda text,**kw:ttk.Label(self.panel,text=text,wraplength=346,justify="left",**kw).pack(anchor="w",pady=3)
        label(rec["title"],font=("Segoe UI",16,"bold"))
        label(rec["capability"]);label("Interface   "+rec["interface"]);label("Version   "+str(rec["version"] or "unverified"))
        label(rec["exe"] or "No supported executable located",foreground="#466269")
        label("Verification   "+rec["status"].replace("_"," ")+"   "+(rec.get("last_verified_utc") or "")[:19].replace("T"," "))
        m=rec.get("resources") or {}
        if m:label("Elapsed %.3f s   ·   sampled working set %.1f MiB"%(m["elapsed_s"],(m.get("sampled_peak_working_set_bytes") or 0)/1048576))
        if rec.get("max_abs_error") is not None:label("Maximum absolute endpoint error   %.3g"%rec["max_abs_error"])
        if rec.get("limitation"):label(rec["limitation"])
        def btn(text,fn,enabled=True):
            b=ttk.Button(self.panel,text=text,command=fn);b.pack(fill="x",pady=2)
            if not enabled:b.state(["disabled"])
        btn("Check installed path",lambda:self.feedback.set("Executable exists" if rec["exe"] and Path(rec["exe"]).is_file() else "No executable at this registered path"))
        from catalog import CAT
        eligible=k in ("postgresql","sqlserver","psql","sqlcmd","analysis","ssis","adonet","oledb","odbc","ml","polybase","mcp","anaconda","sqlite","scipy","sympy","r","octave","gretl","maxima","cpp","cuda","godot","blender","labplot")
        eligible=eligible or k in ("sqltools","msclient","smo","dacfx","xe","querystore","activity")
        btn("Run fixed experiment" if k not in ("ml","polybase") else "Inspect engine policy",lambda:self.execute(k),eligible)
        launch=rec.get("launch");path=rec["exe"] if launch is True else launch
        def start():
            if k=="godot":subprocess.Popen([sys.executable,"-I","-B",str(HERE/"viewer.py")],creationflags=subprocess.CREATE_NO_WINDOW)
            else:subprocess.Popen([path])
        btn("Open interactive viewer" if k=="godot" else "Launch application",start,k=="godot" or bool(path and Path(path).is_file()))
        if k in ("postgresql","sqlserver"):
            from credentials import Credentials
            btn("Manage Windows credential",lambda:Credentials(tk.Toplevel(self.root),k))
        btn("Official documentation",lambda:subprocess.Popen([str(EDGE),rec["docs"]]),EDGE.is_file())
        btn("Official website",lambda:subprocess.Popen([str(EDGE),rec["home"]]),EDGE.is_file())
        arts=rec.get("artifacts",[])
        if arts:
            rel=next((x for x in arts if x.endswith(".png")),arts[0])
            btn("Open recorded artifact",lambda:self.artifact(rel))
        ttk.Label(self.panel,textvariable=self.feedback,wraplength=345,foreground="#1c5964").pack(anchor="w",pady=5)
    def artifact(self,rel):
        p=(HERE/rel).resolve()
        if not p.is_relative_to((HERE/"observed").resolve()) or not p.is_file():return
        if p.suffix==".png":os.startfile(p)
        elif p.suffix in (".csv",".json"):subprocess.Popen(["notepad.exe",str(p)])
    def execute(self,k):
        if getattr(self,"busy",False):self.feedback.set("A diagnostic is running.");return
        if k in GROUPS["Databases"] or k in ("cpp","msclient","smo","dacfx","xe","querystore","activity"):
            if not messagebox.askyesno("Local diagnostic","Run the fixed synthetic or metadata check for "+self.registry[k]["title"]+"? PostgreSQL uses its scoped credential. SQL Server uses Windows authentication.",parent=self.root):return
        self.busy=True;self.feedback.set("Running the bounded local experiment…")
        def work():
            try:
                from diagnose import run
                dest=HERE/".tmp"/"runs"/uuid.uuid4().hex;dest.mkdir(parents=True)
                result=run(k,dest)
                from storage import write
                write(dest/"result.json",result);msg=str(result.get("status","completed"))+" · "+str(dest.relative_to(HERE))
            except Exception as e:msg="Unavailable · "+type(e).__name__
            self.queue.put((k,msg))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        while not self.queue.empty():
            k,msg=self.queue.get();self.busy=False
            if self.key==k:self.feedback.set(msg)
        self.root.after(125,self.poll)
if __name__=="__main__":
    root=tk.Tk();app=Center(root)
    if len(sys.argv)>1 and sys.argv[1]=="--smoke":
        for keys in GROUPS.values():
            for k in keys:app.select(k);assert app.key==k
        app.tabs.select(0);app.select("scipy");root.update()
        sys.path.insert(0,str(HERE.parent/"pfo"))
        from window_capture import render_window
        out=Path(sys.argv[2]);out.parent.mkdir(parents=True,exist_ok=True);render_window(root,out)
        print("Native card selection verified:",sum(map(len,GROUPS.values())));root.destroy()
    else:root.mainloop()
