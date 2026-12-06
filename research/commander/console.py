from pathlib import Path
import json,queue,sys,threading,uuid
import tkinter as tk
from tkinter import ttk
from guard import HERE,ROOT,SCRATCH,check,directory
from state import recent
def read(name):return json.loads(check(HERE/name,HERE).read_bytes())
class Console:
    def __init__(self,root):
        self.root=root;self.busy=False;self.messages=queue.Queue()
        root.title("MiauMiau Engineering Commander");root.geometry("1060x700");root.minsize(890,575)
        top=tk.Frame(root,bg="#163842",padx=20,pady=14);top.pack(fill="x")
        tk.Label(top,text="MiauMiau Engineering Commander",bg="#163842",fg="white",font=("Segoe UI",21,"bold")).pack(side="left")
        tk.Label(top,text="DHR-CMD-001",bg="#163842",fg="#b7e5df",font=("Consolas",12)).pack(side="right")
        body=ttk.Frame(root,padding=14);body.pack(fill="both",expand=True)
        self.book=ttk.Notebook(body);self.book.pack(fill="both",expand=True)
        records=read("CAPABILITY-REGISTRY.json")
        self.table("Instruments",["Instrument","Evidence","Observation"],[(x["title"],x["status"],x["detail"]) for x in records["instruments"]],[190,140,600])
        exp=read("observed/experiment.json");human=read("human-evidence.json")
        samples=[read("observed/attached-"+k+".json") for k in ("descriptive","brier")]
        self.table("Inference",["Observation","Result","Tokens/s","Wall or generation","Scope"],
                   [("Pavel · five values","mean 3, variance 2",round(human["generation_tokens_s"],2),str(human["generation_seconds"])+" s generation","Human observation")]+
                   [(r["experiment"],str(r["answer"]),round(r["timing"]["predicted_per_second"],2),str(r["resources"]["wall_s"])+" s wall",
                    "PID "+str(r["identity"]["pid"])) for r in samples],[140,350,85,170,170])
        self.table("Resources",["Probe","CPU seconds","Peak RSS GiB","GPU memory MiB","Peak GPU utilization"],
                   [(r["experiment"],r["resources"]["server_cpu_delta_s"],round(r["resources"]["rss_peak_bytes"]/2**30,3),
                     " – ".join(str(int(x)) for x in r["resources"]["device_memory_observed_mib"]),str(r["resources"]["device_utilization_peak_pct"])+"% (device)") for r in samples],
                   [150,130,140,180,230])
        self.table("Action history",["Sequence","Action","State","Before SHA-256","After SHA-256"],
                   [(r["seq"],r["action"],r["state"],r["before_sha256"][:24],r["after_sha256"][:24]) for r in exp["history"]],[80,135,125,235,235])
        self.table("Authority",["Operation","Decision","Condition"],[("READ_ONLY","Allowed","Registered synthetic reference"),("SAFE_WRITE","Allowed","Fixed project artifact with expected hash")]+
                   [(x,"Denied","No executor or human approval in this mission") for x in ("PRIVILEGED","NETWORK","DESTRUCTIVE","RELEASE","UNKNOWN")],
                   [200,150,500])
        self.runs=self.table("Runs",["Completed UTC","Operation","Status","Receipt SHA-256"],recent(),[230,130,100,430])
        panel=ttk.Frame(self.book,padding=16);self.book.add(panel,text="Experiment")
        ttk.Label(panel,text="Same mean forecast and event rate, different Brier loss",font=("Segoe UI",16,"bold")).pack(anchor="w")
        ttk.Label(panel,text="Four synthetic fixtures per case. Lower loss indicates closer agreement with the outcomes.").pack(anchor="w",pady=8)
        chart=tk.Canvas(panel,height=190,bg="#f6f7f5",highlightthickness=0);chart.pack(fill="x")
        for i,(label,v) in enumerate([("Case A",.1875),("Case B",.4375),("Mean-only shortcut",.0625)]):
            y=26+i*48;chart.create_text(15,y,anchor="w",text=label);chart.create_rectangle(150,y-10,150+v*850,y+10,fill=["#297a72","#465879","#aa7858"][i],width=0)
            chart.create_text(160+v*850,y,anchor="w",text=str(v))
        ttk.Label(panel,text="The shortcut loses the pairing between forecasts and outcomes. It fails on both cases.").pack(anchor="w",pady=6)
        g=read("observed/gaussian.json")["instrument"]
        ttk.Separator(panel).pack(fill="x",pady=8)
        ttk.Label(panel,text="Centered Gaussian square",font=("Segoe UI",15,"bold")).pack(anchor="w")
        for r in g["rows"]:
            ttk.Label(panel,text=f"σ = {r['sigma']}     Expected mean {r['mean']} and variance {r['variance']}     Simulation mean {r['simulation_mean']:.4f} and variance {r['simulation_sample_variance']:.4f}").pack(anchor="w")
        tools=ttk.Frame(body);tools.pack(fill="x",pady=(12,0));self.buttons=[]
        for title,fn in [("Scientific Instrument Center",self.center),("Run C++ comparison",lambda:self.start("experiment")),("Verify Gaussian square",lambda:self.start("gaussian")),("Probe existing Qwen",lambda:self.start("live"))]:
            b=ttk.Button(tools,text=title,command=fn);b.pack(side="left",padx=(0,8));self.buttons.append(b)
        self.status=tk.StringVar(value="Recorded observations loaded. Live probes run on request.")
        ttk.Label(body,textvariable=self.status).pack(anchor="w",pady=(8,0))
    def table(self,title,headers,rows,widths):
        frame=ttk.Frame(self.book,padding=8);self.book.add(frame,text=title)
        t=ttk.Treeview(frame,columns=headers,show="headings")
        bar=ttk.Scrollbar(frame,orient="vertical",command=t.yview);t.configure(yscrollcommand=bar.set);bar.pack(side="right",fill="y");t.pack(fill="both",expand=True)
        for h,w in zip(headers,widths):t.heading(h,text=h);t.column(h,width=w,minwidth=60)
        for row in rows:t.insert("","end",values=row)
        return t
    def center(self):
        sys.path.insert(0,str(ROOT/"research/fusion"))
        from center import Center
        self.original=Center(tk.Toplevel(self.root))
        return self.original
    def start(self,action):
        if self.busy:return
        self.busy=True
        for b in self.buttons:b.state(["disabled"])
        self.status.set("Running "+action+" …")
        def worker():
            from command import perform
            try:r,p=perform(action);self.messages.put((r["status"],str(p)))
            except Exception as e:self.messages.put(("Unavailable",type(e).__name__))
        threading.Thread(target=worker,daemon=True).start();self.root.after(150,self.poll)
    def poll(self):
        try:status,path=self.messages.get_nowait()
        except queue.Empty:self.root.after(150,self.poll);return
        self.status.set(status+"   "+path);self.busy=False
        for b in self.buttons:b.state(["!disabled"])
        self.runs.delete(*self.runs.get_children())
        for row in recent():self.runs.insert("","end",values=row)
def show(smoke=False):
    root=tk.Tk();ui=Console(root)
    if not smoke:root.mainloop();return
    try:
        labels=[ui.book.tab(t,"text") for t in ui.book.tabs()]
        for t in ui.book.tabs():ui.book.select(t);root.update()
        parent=ui.center();root.update();count=len(parent.registry);parent.root.destroy()
        root.update();sys.path.insert(0,str(ROOT/"research/pfo"))
        from window_capture import render_window
        dest=directory(SCRATCH/("gui-"+uuid.uuid4().hex))/"commander.png";render_window(root,check(dest,SCRATCH))
        if count!=43 or len(labels)!=7:raise ValueError("GUI linkage differs")
        return {"sections":labels,"existing_cards":count,"capture":str(dest),"status":"verified"}
    finally:root.destroy()
