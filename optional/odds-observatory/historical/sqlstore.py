"""Append immutable content and verify complete typed rows in the two Observatory databases."""
import ctypes as C
import ctypes.util, os, sys, base64, json, itertools, hashlib, sqlite3
from contextlib import closing, contextmanager
from stage import BASE, ROOT, check, dump, sha, mkdir
import pyodbc
COL={
 "files":"id path sha sid doc","datasets":"id doc",
 "obs":"id sid line mkey day country division season home away hg ag hh ha flags raw",
 "matches":"id mkey day country division season home away hg ag hh ha oid","views":"id doc"}
NUM={"line","hg","ag","hh","ha"}
LONG={"doc","flags","raw","path","home","away"}
def sqltype(k,pg):
    return "int" if k in NUM else ("text" if pg else "nvarchar(max)") if k in LONG else ("varchar(200)" if k in ("id","oid","sid","mkey","sha") else "nvarchar(200)" if not pg else "varchar(200)")
class Pg:
    def __init__(self):
        path=check(__import__('pathlib').Path(r"C:\Program Files\PostgreSQL\18\bin\libpq.dll"))
        self.dll=os.add_dll_directory(str(path.parent));lib=C.CDLL(str(path));self.lib=lib
        p=C.c_void_p;ss=C.POINTER(C.c_char_p);i=C.c_int;c=C.c_char_p
        for n,t,args in [('PQconnectdbParams',p,[ss,ss,i]),('PQstatus',i,[p]),('PQfinish',None,[p]),('PQexecParams',p,[p,c,i,p,ss,p,p,i]),('PQresultStatus',i,[p]),('PQntuples',i,[p]),('PQnfields',i,[p]),('PQgetvalue',c,[p,i,i]),('PQgetisnull',i,[p,i,i]),('PQclear',None,[p]),('PQresultErrorField',c,[p,i])]:
            fn=getattr(lib,n);fn.restype=t;fn.argtypes=args
        sys.path.insert(0,str(ROOT/'research/fusion'))
        from vault import LocalVault,wipe
        login=LocalVault().read("postgresql")
        if not login:raise RuntimeError("PostgreSQL18 credential unavailable")
        try:
            keys=[b'hostaddr',b'port',b'dbname',b'user',b'password',b'connect_timeout',b'sslmode',b'client_encoding',b'gssencmode',b'require_auth']
            values=[b'127.0.0.1',b'5432',b'dragonhydra_odds',login[0].encode(),login[1].decode('utf-16-le').encode(),b'5',b'disable',b'UTF8',b'disable',b'scram-sha-256']
            arr=lambda a:(c*(len(a)+1))(*a,None)
            self.conn=lib.PQconnectdbParams(arr(keys),arr(values),0)
        finally:wipe(login[1])
        if lib.PQstatus(self.conn):self.close();raise RuntimeError("PostgreSQL connection failed")
    def run(self,sql,args=()):
        lib=self.lib;vs=[str(v).encode() for v in args];a=(C.c_char_p*len(vs))(*vs)
        r=lib.PQexecParams(self.conn,sql.encode(),len(vs),None,a,None,None,0)
        try:
            if lib.PQresultStatus(r) not in (1,2):raise RuntimeError("PostgreSQL SQLSTATE "+str(lib.PQresultErrorField(r,ord("C"))))
            return [tuple(None if lib.PQgetisnull(r,i,j) else lib.PQgetvalue(r,i,j).decode() for j in range(lib.PQnfields(r))) for i in range(lib.PQntuples(r))]
        finally:lib.PQclear(r)
    def close(self):self.lib.PQfinish(self.conn);self.dll.close()
class Ms:
    def __init__(self):
        self.conn=pyodbc.connect("Driver={ODBC Driver 18 for SQL Server};Server=lpc:localhost;Database=DragonHydraOdds;Trusted_Connection=Yes;Encrypt=Yes;TrustServerCertificate=Yes;LongAsMax=Yes",timeout=6,autocommit=True)
        self.conn.timeout=90
    def run(self,sql,args=()):
        with closing(self.conn.cursor()) as cur:
            cur.execute(sql,*args)
            return [tuple(row) for row in cur.fetchall()] if cur.description else []
    def close(self):self.conn.close()
def name(k,pg):return ("public." if pg else "dbo.")+"gfh_"+k
def setup(db,pg):
    def table(k,ddl):
        n=name(k,pg)
        db.run(("CREATE TABLE IF NOT EXISTS " if pg else "IF OBJECT_ID('"+n+"','U') IS NULL CREATE TABLE ")+n+" ("+ddl+")")
    for k,s in COL.items():
        table(k,"rid char(64) PRIMARY KEY,"+",".join(c+" "+sqltype(c,pg) for c in s.split()))
    table("members","edition char(64),kind varchar(12),seq int,rid char(64),PRIMARY KEY(edition,kind,seq)")
    table("ready","edition char(64) PRIMARY KEY,digest char(64),rows_total int")
def blocks(q,size):
    while rows:=q.fetchmany(size):yield rows
def values_source(pg,cols,types,param):
    return ("jsonb_to_recordset(CAST("+param+" AS jsonb)) AS v("+",".join(c+" "+t for c,t in zip(cols,types))+")" if pg else
      "OPENJSON(CAST("+param+" AS nvarchar(max))) WITH ("+",".join(c+" "+t for c,t in zip(cols,types))+") AS v")
def sync(path,edition,engine):
    pg=engine=="pg";param="$1" if pg else "?"
    digest_all=hashlib.sha256();counts={};total=0
    with closing(Pg() if pg else Ms()) as remote, closing(sqlite3.connect(path)) as local:
        remote.run("BEGIN" if pg else "BEGIN TRANSACTION")
        try:
            if pg:
                remote.run("SET LOCAL lock_timeout='10s'");remote.run("SELECT pg_advisory_xact_lock(67331593)")
            else:
                remote.run("SET XACT_ABORT ON");remote.run("SET LOCK_TIMEOUT 10000")
                remote.run("DECLARE @r int; EXEC @r=sys.sp_getapplock @Resource='DHR_HIST_001',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=10000; IF @r<0 THROW 51000,'Historical writer busy',1")
            setup(remote,pg)
            ready=remote.run("SELECT digest,rows_total FROM "+name("ready",pg)+" WHERE edition="+param,[edition])
            for kind,fieldstring in COL.items():
                fields=fieldstring.split();cols=["rid"]+fields
                src=values_source(pg,cols,["char(64)"]+[sqltype(k,pg) for k in fields],param)
                dest=name(kind,pg);members=name("members",pg);offset=0
                ordered=local.execute("SELECT "+",".join(fields)+" FROM "+kind+" ORDER BY id")
                for batch in blocks(ordered,500 if kind in ("obs","matches") else 30):
                    ids=[sha(dump(row).encode()) for row in batch]
                    if not ready:
                        payload=dump([dict(zip(cols,(rid,*row))) for rid,row in zip(ids,batch)])
                        remote.run("INSERT INTO "+dest+" ("+",".join(cols)+") SELECT "+",".join("v."+k for k in cols)+" FROM "+src+" WHERE NOT EXISTS(SELECT 1 FROM "+dest+" d WHERE d.rid=v.rid)",[payload])
                        seqrows=dump([dict(rid=rid,seq=offset+i) for i,rid in enumerate(ids)])
                        srcmap=values_source(pg,["rid","seq"],["char(64)","int"],param)
                        if pg:remote.run("INSERT INTO "+members+" SELECT $2,$3,seq,rid FROM "+srcmap,[seqrows,edition,kind])
                        else:remote.run("INSERT INTO "+members+" SELECT ?,?,seq,rid FROM "+srcmap,[edition,kind,seqrows])
                    query="SELECT m.seq,m.rid,"+",".join("d."+k for k in fields)+" FROM "+members+" m JOIN "+dest+" d ON d.rid=m.rid WHERE m.edition={} AND m.kind={} AND m.seq>={} AND m.seq<{} ORDER BY m.seq"
                    query=query.format(*(["$1","$2","CAST($3 AS int)","CAST($4 AS int)"] if pg else ["?"]*4))
                    actual=remote.run(query,[edition,kind,offset,offset+len(batch)])
                    if len(actual)!=len(batch):raise ValueError(engine+" missing "+kind)
                    for i,(a,row,rid) in enumerate(zip(actual,batch,ids)):
                        vals=tuple(int(x) if k in NUM and x is not None else x for k,x in zip(fields,a[2:]))
                        if int(a[0])!=offset+i or a[1]!=rid or vals!=row:raise ValueError(engine+" typed row mismatch in "+kind)
                        digest_all.update(bytes.fromhex(rid))
                    offset+=len(batch)
                counts[kind]=offset;total+=offset
                print(engine,kind,offset,file=sys.stderr,flush=True)
            h=digest_all.hexdigest()
            if ready and (ready[0][0]!=h or int(ready[0][1])!=total):raise ValueError("Edition fingerprint mismatch")
            if not ready:remote.run("INSERT INTO "+name("ready",pg)+" VALUES("+(",".join(["$1","$2","CAST($3 AS int)"]) if pg else "?,?,?")+")",[edition,h,total])
            actual=remote.run("SELECT count(*),sum(d.hg),sum(d.ag) FROM "+name("members",pg)+" m JOIN "+name("matches",pg)+" d ON d.rid=m.rid WHERE m.kind='matches' AND m.edition="+param,[edition])[0]
            goals=list(map(int,actual)) if actual[0] and int(actual[0]) else [0,0,0]
            if goals!=list(local.execute("select count(*),coalesce(sum(hg),0),coalesce(sum(ag),0) from matches").fetchone()):raise ValueError("Goal aggregate mismatch")
            remote.run("COMMIT");return dict(counts=counts,sha256=h,match_home_away_goals=goals,previously_verified=bool(ready))
        except BaseException:
            try:remote.run("ROLLBACK")
            except Exception:pass
            raise
