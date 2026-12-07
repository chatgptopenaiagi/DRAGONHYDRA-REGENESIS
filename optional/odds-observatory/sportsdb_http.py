"""Fixed football API requests. No redirects, retries, proxies, or caller-selected destination."""
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import http.client
import json
import re
import socket
import ssl
import time
from urllib.parse import quote, urlencode

HOST="www.thesportsdb.com"
MAX_BODY=1024*1024
ROUTES={
    "team-name":("searchteams.php","t","search/team"),
    "team-id":("lookupteam.php","id","lookup/team"),
    "event-name":("searchevents.php","e","search/event"),
    "event-id":("lookupevent.php","id","lookup/event"),
    "upcoming":("eventsnextleague.php","id","schedule/next/league"),
}
RATE_MESSAGE="Rate limit reached – TheSportsDB temporarily unavailable. Using local data only."
def destination(tier,operation,query):
    if tier not in ("V1","V2") or operation not in ROUTES:raise ValueError("Unknown route")
    if not isinstance(query,str):raise ValueError("Use a name or numeric ID")
    q=" ".join(query.split())
    if operation.endswith("name"):
        if not 1<=len(q)<=90 or not any(c.isalpha() for c in q) or not all(c.isalnum() or c in " .-'_’" for c in q):
            raise ValueError("Enter a team or event name using letters, numbers, spaces or punctuation")
    elif not re.fullmatch(r"[1-9][0-9]{0,11}",q):raise ValueError("Enter a positive numeric provider ID")
    script,param,v2=ROUTES[operation]
    path="/api/v1/json/123/"+script+"?"+urlencode({param:q}) if tier=="V1" else "/api/v2/json/"+v2+"/"+quote(q.replace(" ","_"),safe="")
    return "https://"+HOST+path

def request(url,key=None):
    prefix="https://"+HOST
    if not url.startswith(prefix+"/api/") or (key is not None)!=(url.startswith(prefix+"/api/v2/json/")):raise ValueError("Invalid request")
    headers={"Accept":"application/json","Accept-Encoding":"identity","User-Agent":"DragonHydra-Odds-Observatory/1.0"}
    if key is not None:headers["X-API-KEY"]=key
    return bounded_get(HOST,url[len(prefix):],headers)

def bounded_get(host,path,headers):
    if (host,path.split("/",4)[:3]) not in [(HOST,["","api","v1"]),(HOST,["","api","v2"]),("api.sportmonks.com",["","v3","football"])]:
        raise ValueError("Unregistered provider")
    con=http.client.HTTPSConnection(host,timeout=8,context=ssl.create_default_context())
    try:
        deadline=time.monotonic()+14
        con.request("GET",path,headers=headers)
        res=con.getresponse()
        hdr={k.lower():v.strip() for k,v in res.getheaders() if k.lower() in (
            "retry-after","x-ratelimit-remaining","ratelimit-remaining","x-ratelimit-reset","ratelimit-reset","content-type")}
        body=bytearray();complete=False
        try:
            while len(body)<=MAX_BODY and time.monotonic()<deadline:
                part=res.read1(min(65536,MAX_BODY+1-len(body)))
                if not part:complete=res.length in (0,None);break
                body.extend(part)
        except (OSError,http.client.HTTPException):pass
        return res.status,hdr,bytes(body),complete
    finally:con.close()

def utc():return datetime.now(timezone.utc)
def stamp(dt):return dt.astimezone(timezone.utc).isoformat(timespec="microseconds")
def expiry(headers,now):
    raw=headers.get("retry-after","")
    display=None
    if re.fullmatch(r"[0-9]{1,10}",raw):
        seconds=int(raw);display=raw+" seconds"
    else:
        try:
            moment=parsedate_to_datetime(raw)
            if moment.tzinfo is None:raise ValueError()
            seconds=(moment-now).total_seconds();display=moment.isoformat()
        except (ValueError,TypeError,OverflowError):seconds=0
    resets=[]
    for field in ("x-ratelimit-reset","ratelimit-reset"):
        s=headers.get(field,"")
        if re.fullmatch(r"\d{1,10}",s):
            n=int(s)
            resets.append(n-now.timestamp() if field.startswith("x-") and n>=1000000000 else n)
    wait=max([seconds,*resets]);wait=wait if wait>0 else 60
    return stamp(now+timedelta(seconds=wait)),display

def rate_body(body):
    if len(body)>32768:return False
    try:
        obj=json.loads(body)
        if isinstance(obj,dict):text=" ".join(str(obj[k])[:300] for k in ("error","errors","message","detail","status") if k in obj)
        elif isinstance(obj,str):text=obj
        else:return False
    except (ValueError,UnicodeError):text=body[:2048].decode("utf-8","ignore")
    return bool(re.search(r"\b(?:too many requests|rate[- ]?limit(?:ed| exceeded| reached)?|request (?:quota|limit) (?:reached|exceeded))\b",text,re.I))

def classify(code,headers,body,complete):
    if code==429:return "rate_limited"
    if code==401:return "authentication_denied"
    if rate_body(body) or (code==403 and (headers.get("x-ratelimit-remaining")=="0" or "retry-after" in headers)):return "rate_limited"
    if code==403:return "access_forbidden"
    if 300<=code<400:return "redirect_blocked"
    if code>=500:return "provider_unavailable"
    if code!=200:return "request_rejected"
    if not complete:return "incomplete_body"
    if "json" not in headers.get("content-type","").lower():return "unexpected_content"
    return "captured"
