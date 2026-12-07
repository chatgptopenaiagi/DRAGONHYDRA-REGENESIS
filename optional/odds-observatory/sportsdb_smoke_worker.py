"""Isolated native UI fixture. No implementation here can contact a provider or a SQL writer."""
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
import psutil
from sportsdb_action import run,start
from common import STATE
base=STATE/"sportsdb-smoke"/(str(os.getppid())+"-"+str(int(psutil.Process(os.getppid()).create_time())))
def fixture(url,key):
    if "Limited" in url:return 429,{"retry-after":"4"},b'{"error":"Too Many Requests"}',True
    if "Offline" in url:raise OSError()
    if "/v2/" in url:
        if key!="fixture-sports-only":return 401,{},b"denied",True
        data=b'{"search":[{"idTeam":"42","strTeam":"Example United","strSport":"Soccer"}]}'
    else:data=b'{"teams":[{"idTeam":"42","strTeam":"Example United","strSport":"Soccer"}]}'
    return 200,{"content-type":"application/json"},data,True
def handle(r):
    if r.get("action")=="append":raise ValueError("Isolated smoke has no SQL writer")
    return run(r,base,wire=fixture,refs=lambda items:([],[]))
if __name__=="__main__":start(handle)
