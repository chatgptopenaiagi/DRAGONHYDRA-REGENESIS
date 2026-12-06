"""Read-only native viewer. All inputs are verified local receipt data."""
import sqlite3
import tkinter as tk
from tkinter import ttk
from ledger import HERE, instant, protocol
from workflow import fid

MODELS=protocol()["models"]
NAMES={"uniform":"Uniform","frequency":"League frequency","elo":"Elo","davidson":"Davidson",
       "static_poisson":"Static Poisson","dynamic_poisson":"Dynamic Poisson","dynamic_dc":"Dynamic Dixon–Coles",
       "bayes_team":"Bayesian team frequency","monte_carlo":"Monte Carlo","ensemble":"Ensemble"}
LEAGUES={"bl1":"Bundesliga","bl2":"2. Bundesliga"}
INK="#172e39";MUTED="#506573";PAPER="#ffffff";CANVAS="#f1f5f4";TEAL="#126851"
COLORS=["#126851","#9b651c","#3b638b"]

def utc(s):return instant(s).strftime("%d %b %Y  %H:%M UTC")
def fmt(x):return "—" if x is None else f"{x:.4f}"

def tree(parent, columns, widths, height=10):
    frame=ttk.Frame(parent);frame.pack(fill="both",expand=True)
    t=ttk.Treeview(frame,columns=columns,show="headings",height=height,selectmode="browse")
    scroll=ttk.Scrollbar(frame,orient="vertical",command=t.yview);t.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right",fill="y");t.pack(side="left",fill="both",expand=True)
    for name,w in zip(columns,widths):
        t.heading(name,text=name);t.column(name,width=w,minwidth=38,stretch=True)
    return t

def label(parent,text="",heading=False):
    w=ttk.Label(parent,text=text,style="Title.TLabel" if heading else "TLabel",wraplength=920,justify="left")
    w.pack(anchor="w",fill="x",pady=(4,4));return w

class Viewer:
    def __init__(self,root,view):
        self.v=view;self.root=root;self.by={f["fixture"]:f for f in view["forecasts"]}
        root.title("DRAGONHYDRA • Prospective Forecast Observatory")
        root.geometry("1160x790");root.minsize(910,650);root.configure(bg=CANVAS)
        style=ttk.Style(root);style.theme_use("clam")
        style.configure(".",font=("Segoe UI",10),background=CANVAS,foreground=INK)
        style.configure("Treeview",rowheight=27,background=PAPER,fieldbackground=PAPER)
        style.configure("Treeview.Heading",font=("Segoe UI",9,"bold"))
        style.map("Treeview",background=[("selected",TEAL)],foreground=[("selected","white")])
        style.configure("Title.TLabel",font=("Segoe UI",13,"bold"))
        hdr=tk.Frame(root,bg=INK,padx=19,pady=12);hdr.pack(fill="x")
        tk.Label(hdr,text="Prospective Forecast Observatory",font=("Segoe UI",19,"bold"),bg=INK,fg="white").pack(side="left")
        tk.Label(hdr,text="DHR-PFO-001   /   "+utc(view["as_of_utc"]),font=("Segoe UI",10),bg=INK,fg="#d6e8df").pack(side="right")
        from tkinter import messagebox
        def reload_receipts():
            from anchors import validate
            from ledger import open_db
            from workflow import verify
            from performance import report
            from contextlib import closing
            try:
                with closing(open_db()) as db:
                    db.execute("BEGIN");validate(db);integrity=verify(db);next_view=report(db)
                    next_view["integrity"]=integrity
            except (OSError,ValueError,RuntimeError,sqlite3.Error) as error:
                messagebox.showerror("Could not verify local receipts",str(error));return
            old=self.tabs.index(self.tabs.select())
            for child in root.winfo_children():child.destroy()
            updated=Viewer(root,next_view);updated.tabs.select(old);return updated
        self.reload=reload_receipts
        tk.Button(hdr,text="Refresh local receipts",command=reload_receipts,bg=INK,fg="white",
                  activebackground=TEAL,activeforeground="white",relief="flat").pack(side="right",padx=15)
        body=ttk.Frame(root,padding=(16,8));body.pack(fill="both",expand=True)
        a=sum(f["decision"]=="abstain" for f in self.by.values())
        self.summary=label(body,f'{len(self.by)} sealed fixtures     •     {a} ensemble abstentions     •     {view["scored"]} scored     •     {view["status"]}',True)
        self.tabs=ttk.Notebook(body);self.tabs.pack(fill="both",expand=True,pady=(5,4))
        self.pages=[]
        for title in ("Upcoming fixtures","Sealed history","Performance","Outcomes & alerts","Sources"):
            tab=ttk.Frame(self.tabs,padding=10);self.tabs.add(tab,text=title);self.pages.append(tab)
        self.model=tk.StringVar(value="ensemble")
        self.fixture_page();self.history_page();self.performance_page();self.outcome_page();self.source_page()
        label(body,"Data from OpenLigaDB (www.openligadb.de), licensed under ODbL 1.0. All displayed times in UTC unless marked local.")
    def fixture_page(self):
        tab=self.pages[0];pane=ttk.Panedwindow(tab,orient="horizontal");pane.pack(fill="both",expand=True)
        left=ttk.Frame(pane);right=ttk.Frame(pane,padding=(14,4));pane.add(left,weight=5);pane.add(right,weight=4)
        self.fixtures=tree(left,("Kickoff UTC","Fixture","Seal"),(95,240,64),12)
        self.upcoming={}
        for f in self.v["upcoming"]:
            key=fid(f);self.upcoming[key]=f
            self.fixtures.insert("","end",iid=key,values=(instant(f["kickoff"]).strftime("%d %b %H:%M")," – ".join(f["names"]),"Sealed" if key in self.by else "Upcoming"))
        self.fixture_title=label(right,"",True);self.fixture_meta=label(right)
        bar=ttk.Frame(right);bar.pack(fill="x",pady=6);ttk.Label(bar,text="Instrument").pack(side="left")
        menu=ttk.Combobox(bar,textvariable=self.model,values=MODELS,state="readonly",width=18);menu.pack(side="left",padx=8)
        menu.bind("<<ComboboxSelected>>",lambda _:self.select_fixture())
        self.chart=tk.Canvas(right,height=146,bg=PAPER,highlightthickness=0);self.chart.pack(fill="x",pady=6)
        self.detail=label(right);self.detail.configure(wraplength=390)
        self.fixture_title.configure(wraplength=390);self.fixture_meta.configure(wraplength=390)
        self.fixtures.bind("<<TreeviewSelect>>",lambda _:self.select_fixture());self.chart.bind("<Configure>",lambda _:self.select_fixture())
        if self.upcoming:self.fixtures.selection_set(next(iter(self.upcoming)));self.select_fixture()
    def select_fixture(self):
        sel=self.fixtures.selection()
        if not sel:return
        key=sel[0];f=self.upcoming[key];self.fixture_title.configure(text="  –  ".join(f["names"]))
        self.fixture_meta.configure(text=LEAGUES[f["league"]]+"   •   "+utc(f["kickoff"])+"\nLocal kickoff  "+instant(f["kickoff"]).astimezone().strftime("%d %b %H:%M %z"))
        c=self.chart;c.delete("all");g=self.by.get(key)
        if not g:self.detail.configure(text="This fixture has no sealed forecast.");return
        model=g["models"][self.model.get()];p=model["p"];w=max(210,c.winfo_width()-117)
        for i,k in enumerate(("Home","Draw","Away")):
            y=22+i*45;c.create_text(8,y,text=k,anchor="w",fill=INK);c.create_rectangle(54,y-7,54+w,y+7,fill=CANVAS,outline="")
            c.create_rectangle(54,y-7,54+w*p[k],y+7,fill=COLORS[i],outline="");c.create_text(63+w,y,text=f"{p[k]:.1%}",anchor="w",fill=INK)
        self.detail.configure(text=f'{NAMES[self.model.get()]}   •   {model["decision"].upper()}\nEntropy {model["entropy_bits"]:.3f} bits   •   TV {g["disagreement"]["tv"]:.3f}\n\nIssued  {g["generated_utc"]}\nCutoff  {g["cutoff_utc"]}\nAcquired  {g["source_acquired_utc"]}\nSource publication time unavailable\n\n{g["history_n"]} prior regular-time results\nSource  {g["source_sha256"][:24]}…\nReceipt  {g["receipt"][:24]}…')
    def history_page(self):
        t=tree(self.pages[1],("Issued UTC","Competition","Fixture","Decision","Receipt prefix"),(175,115,300,90,160))
        for f in reversed(self.v["forecasts"]):
            t.insert("","end",iid=f["fixture"],values=(f["generated_utc"],LEAGUES[f["league"]]," – ".join(f["names"]),f["decision"],f["receipt"][:18]))
        detail=label(self.pages[1],"Select a sealed fixture for all model probabilities.")
        def inspect_history(_event):
            selected=t.selection()
            if not selected:return
            f=self.by[selected[0]]
            detail.configure(text="Home / Draw / Away    •    "+f["fixture"]+"    •    cutoff "+f["cutoff_utc"]+"\n"+
                "     ".join(NAMES[k]+"  "+"/".join(f'{v["p"][z]:.1%}' for z in ("Home","Draw","Away")) for k,v in f["models"].items()))
        t.bind("<<TreeviewSelect>>",inspect_history)
        label(self.pages[1],"The full receipt, source hashes and model-specific forecast IDs are available through Prospective.ps1 export.")
    def performance_page(self):
        tab=self.pages[2];filters=ttk.Frame(tab);filters.pack(fill="x")
        self.lg=tk.StringVar(value="bl1");self.metric_model=tk.StringVar(value="ensemble")
        for name,var,opts in [("Competition",self.lg,("bl1","bl2")),("Calibration model",self.metric_model,MODELS)]:
            ttk.Label(filters,text=name).pack(side="left");b=ttk.Combobox(filters,textvariable=var,values=opts,width=18,state="readonly");b.pack(side="left",padx=(4,12))
            b.bind("<<ComboboxSelected>>",lambda _:self.performance())
        self.perf_meta=label(tab);panel=ttk.Panedwindow(tab,orient="horizontal");panel.pack(fill="both",expand=True)
        left=ttk.Frame(panel);right=ttk.Frame(panel);panel.add(left,weight=3);panel.add(right,weight=2)
        self.mt=tree(left,("Instrument","N","Brier","Log loss","Accuracy"),(165,36,64,70,75))
        label(right,"Draw calibration",True);self.cal=tk.Canvas(right,width=245,height=190,bg=PAPER,highlightthickness=0);self.cal.pack(fill="x")
        self.risk_info=label(right);self.risk_info.configure(wraplength=352);self.performance()
    def performance(self):
        c=self.v["cohorts"][self.lg.get()];m=c["metrics"][self.metric_model.get()]
        self.perf_meta.configure(text=f'Issued {c["issued"]} / {c["due_or_issued"]} due or issued    •    Scored {c["scored"]}    •    Paired Δ log loss {fmt(c["primary"]["delta"])}    •    Adjusted interval {c["primary"]["ci975"] or "pending"}')
        for k in self.mt.get_children():self.mt.delete(k)
        for k,s in c["metrics"].items():self.mt.insert("","end",values=(NAMES[k],s["n"],fmt(s["brier"]),fmt(s["log_loss"]),fmt(s["accuracy"])))
        g=self.cal;g.delete("all");g.create_line(32,152,230,152,fill=INK);g.create_line(32,152,32,12,fill=INK);g.create_line(32,152,230,12,dash=(3,3),fill=MUTED)
        g.create_text(132,172,text="Predicted draw probability",fill=MUTED);g.create_text(19,81,text="Observed",angle=90,fill=MUTED)
        for b in m["calibration"]:
            if b["outcome"]=="Draw":
                x=32+198*b["forecast"];y=152-140*b["observed"];g.create_oval(x-4,y-4,x+4,y+4,fill=TEAL)
        if not m["n"]:g.create_text(131,60,text="Awaiting scored outcomes",fill=INK)
        accepted=c["risk"]["gate"]["predict"];rejected=c["risk"]["gate"]["abstain"]
        self.risk_info.configure(text=f'Gate-selected scored fixtures  {accepted["n"]}\nAbstained scored fixtures  {rejected["n"]}\nAccepted Brier  {fmt(accepted["ensemble"]["brier"])}\nRejected Brier  {fmt(rejected["ensemble"]["brier"])}\nRegistered minimum  100 per competition and 12 scored weeks')
    def outcome_page(self):
        tab=self.pages[3];label(tab,"Outcome revisions",True)
        t=tree(tab,("Fixture","State","Score","Observed UTC","Revision prefix"),(150,90,70,220,170),5)
        for k,revs in self.v["revisions"].items():
            for r in revs:t.insert("","end",values=(k,r["state"]["status"],str(r["state"]["score"] or "—"),r["acquired_utc"],r["receipt"][:20]))
        if not self.v["revisions"]:label(tab,"No prospective result has been reconciled.")
        label(tab,"Contradiction alerts",True)
        for a in self.v["alerts"][:30]:label(tab,a["fixture"]+"   "+a["reason"])
        if not self.v["alerts"]:label(tab,"No active source or reconciliation alerts.")
    def source_page(self):
        tab=self.pages[4]
        for k,c in self.v["sources"].items():
            label(tab,LEAGUES[k],True)
            label(tab,f'{c["url"]}\nAcquired {c["acquired_utc"]}   •   {c["rows"]} fixtures   •   {c["bytes"]:,} bytes\nSHA-256  {c["sha256"]}\nSource publication time unavailable. Community-entered match revisions are preserved in the raw snapshots.')
        for c in self.v["manual_shadow"][-4:]:
            label(tab,f'Manual shadow · {c["league"]} · {c["rows"]} fixtures · {c["confirmed_results"]} finals · {c["acquired"]}')
        label(tab,"Integrity",True)
        label(tab,f'Local chain head  {self.v["integrity"]["head"]}\n{len(self.v["manual_shadow"])} manual shadow captures   •   Independent timestamp witness unavailable.')
def display(view,smoke=False):
    root=tk.Tk();viewer=Viewer(root,view)
    if not smoke:root.mainloop();return
    try:
        root.update()
        assert len(viewer.tabs.tabs())==5 and viewer.fixtures.get_children()
        for tab in viewer.tabs.tabs():viewer.tabs.select(tab);root.update()
        viewer.tabs.select(2);viewer.lg.set("bl2");viewer.performance()
        assert len(viewer.mt.get_children())==10
        viewer.tabs.select(0);viewer.model.set("davidson");viewer.select_fixture();root.update()
        assert "Davidson" in viewer.detail.cget("text") and len(viewer.chart.find_all())==12
        viewer.model.set("ensemble");viewer.select_fixture();root.update()
        viewer=viewer.reload();root.update()
        assert len(viewer.by)==len(view["forecasts"])
        from window_capture import render_window
        out=HERE/".tmp"/"observatory.png";out.parent.mkdir(exist_ok=True)
        render_window(root,out)
        print(f"Native UI verified: five tabs, ten models, both cohorts, interactive probabilities; {out}")
    finally:root.destroy()
