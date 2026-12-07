"""Synthetic fixtures only. This entry point has no provider network transport or production SQL writer."""
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from sportsdb_action import start
from sportmonks_action import run
from sportsdb_capture import packed,read_capture,digest
from common import STATE
import psutil
BASE=STATE/"sportmonks-smoke"/(str(os.getppid())+"-"+str(int(psutil.Process(os.getppid()).create_time())))
def fixture():
    return {"id":99120001,"name":"Synthetic North vs Synthetic South","sport_id":1,"league_id":999999,"starting_at":"2040-01-03 14:00:00",
            "state_id":1,"participants":[{"id":99101,"name":"Synthetic South","meta":{"location":"away"}},{"id":99102,"name":"Synthetic North","meta":{"location":"home"}}],
            "scores":[]}
def simulated(url,key):
    if key!="fixture-monks-only":return 401,{},b"denied",True
    ent="League" if "/leagues?" in url else "Odd" if "/odds/" in url else "Fixture"
    q={"requested_entity":ent,"remaining":117,"resets_in_seconds":4}
    rows=fixture();code=200
    if ent=="League":rows=[{"id":999999,"name":"Synthetic League","sport_id":1,"country_id":1}]
    if ent=="Odd":rows=[]
    if "/fixtures/99120002?" in url:code=429;q["remaining"]=0;rows=[]
    if "/fixtures/99120003?" in url:raise OSError()
    return code,{"content-type":"application/json"},packed({"data":rows,"rate_limit":q,"subscription":[{"plans":[{"plan":"Football Free Plan"}]}]}).encode(),True
def handle(r):
    if r.get("action")=="append":
        # Smoke acceptance can verify dispatch; the permitted SQL acceptance is a separate, hash-bound action.
        m,b=read_capture(r["receipt"],BASE)
        if r["confirmation"]!="append/"+r["receipt"] or not b:raise ValueError()
        return {k:{"receipt_sha256":r["receipt"],"simulated_writer":True,"raw_sha256":digest(b)} for k in ("pg","ms")}
    return run(r,BASE,send=simulated,refs=lambda _:([],[]),mode="synthetic acceptance · simulated Sportmonks V3")
if __name__=="__main__":start(handle)
