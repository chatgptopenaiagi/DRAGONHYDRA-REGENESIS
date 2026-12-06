"""Foreground local password entry; credentials never pass through argv or the environment."""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk,messagebox
sys.path.insert(0,str(Path(__file__).resolve().parent))
from db import check
from vault import LocalVault

TITLE={"postgresql":"PostgreSQL 18","sqlserver":"SQL Server 2022"}
TEXT={"postgresql":"PostgreSQL18 · 127.0.0.1:5432 / postgres · loopback SCRAM-SHA-256",
      "sqlserver":"Local default instance / master · shared memory. Windows authentication is the default."}
class Credentials:
    def __init__(self,window,system="postgresql",vault=None,checker=check):
        self.w=window;self.vault=vault or LocalVault();self.checker=checker
        window.title("REGENESIS • Database credentials");window.geometry("590x360");window.minsize(530,340)
        box=ttk.Frame(window,padding=18);box.pack(fill="both",expand=True)
        ttk.Label(box,text="Database credentials",font=("Segoe UI",17,"bold")).pack(anchor="w")
        self.system=tk.StringVar(window,value=system);self.endpoint=tk.StringVar(window)
        bar=ttk.Frame(box);bar.pack(fill="x",pady=6)
        for key in TITLE:ttk.Radiobutton(bar,text=TITLE[key],value=key,variable=self.system,command=self.change).pack(side="left",padx=(0,12))
        ttk.Label(box,textvariable=self.endpoint,wraplength=550).pack(anchor="w")
        ttk.Label(box,text="Authorized database role").pack(anchor="w",pady=(8,0))
        self.user=ttk.Entry(box,width=48);self.user.pack(fill="x")
        ttk.Label(box,text="New or replacement password").pack(anchor="w",pady=(6,0))
        self.password=ttk.Entry(box,width=48,show="●",exportselection=False);self.password.pack(fill="x")
        for ev in ("<<Copy>>","<<Cut>>","<Control-Insert>","<Shift-Delete>"):self.password.bind(ev,lambda _:"break")
        buttons=ttk.Frame(box);buttons.pack(fill="x",pady=8)
        ttk.Button(buttons,text="Save for this Windows user",command=self.save).pack(side="left")
        ttk.Button(buttons,text="Test saved login",command=self.test).pack(side="left",padx=5)
        ttk.Button(buttons,text="Remove saved login",command=self.remove).pack(side="left")
        self.status=tk.StringVar(window);ttk.Label(box,textvariable=self.status,wraplength=550).pack(anchor="w")
        window.protocol("WM_DELETE_WINDOW",self.close)
        window.bind("<FocusOut>",lambda _:window.after_idle(self.clear_if_inactive),add="+")
        self.change()
    def clear_if_inactive(self):
        if self.w.winfo_exists() and self.w.focus_displayof() is None:self.clear()
    def clear(self):self.password.delete(0,"end")
    def change(self):
        self.clear();self.user.delete(0,"end");self.endpoint.set(TEXT[self.system.get()])
        if self.system.get()=="postgresql":self.user.insert(0,"postgres")
        self.status.set("Saved passwords stay masked and are never loaded into the form.")
    def save(self):
        try:
            self.vault.save(self.system.get(),self.user.get(),self.password.get())
            self.status.set("Saved in Windows Credential Manager for this database. You may close this window.")
        except Exception:self.status.set("Save failed. Check the role, password length or vault availability.")
        finally:self.clear()
    def test(self):
        self.clear()
        if not messagebox.askyesno("Test local login","Use the saved login for "+TEXT[self.system.get()]+" and run the fixed synthetic SELECT?",parent=self.w):return
        result=self.checker(self.system.get(),"calibration",True,self.vault,routine=False)
        self.status.set("Read-only calibration check: "+result["status"].replace("_"," "))
    def remove(self):
        self.clear()
        if not messagebox.askyesno("Remove local entry","Remove only this app’s saved login for "+TITLE[self.system.get()]+"?",parent=self.w):return
        try:self.vault.remove(self.system.get());self.status.set("Entry removed.")
        except Exception:self.status.set("Windows Credential Manager unavailable.")
    def close(self):self.clear();self.w.destroy()
if __name__=="__main__":
    root=tk.Tk();Credentials(root);root.mainloop()
