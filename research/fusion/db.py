"""Bounded local adapters. Applications can request named operations only."""
import ctypes as C
import math
import os
from pathlib import Path
from vault import LocalVault, wipe

PG_BIN=Path(r"C:\Program Files\PostgreSQL\18\bin")
LOCAL_SQL="lpc:."
QUERIES=("calibration", "version", "fixture", "descriptive")
VALUES="(0.1,0),(0.2,0),(0.3,1),(0.4,0),(0.6,1),(0.7,1),(0.8,0),(0.9,1)"
MATH_SQL=("SELECT COUNT(*), AVG((p-y)*(p-y)), "
          "(SUM(p*y)-SUM(p)*SUM(y)/COUNT(*))/(SUM(p*p)-SUM(p)*SUM(p)/COUNT(*)) "
          "FROM (SELECT CAST(px AS float) AS p, CAST(yx AS float) AS y FROM (VALUES "+VALUES+") AS obs(px,yx)) AS f")
ROW_SQL="SELECT CAST(px AS float),CAST(yx AS integer) FROM (VALUES "+VALUES+") AS obs(px,yx) ORDER BY px"
STATS_KEYS=("n","mean","var_sample","var_pop","sd_sample","sd_pop")
def descriptive_sql(system):
    funcs=("var_samp","var_pop","stddev_samp","stddev_pop") if system=="postgresql" else ("var","varp","stdev","stdevp")
    cols=["count(*)","avg(x)"]+[name+"(x)" for name in funcs]
    return "SELECT "+",".join(cols)+" FROM (SELECT CAST(n AS float) AS x FROM (VALUES(1),(2),(3),(4),(5)) a(n)) b"
def safe_fixture(rows):
    observed=[(float(x),float(y)) for x,y in rows]
    expected=list(zip((.1,.2,.3,.4,.6,.7,.8,.9),(0,0,1,0,1,1,0,1)))
    if observed!=expected:return {"status":"numerical_mismatch"}
    return {"status":"verified","rows":observed}
PG_VERSION="SELECT current_setting('server_version')"
MS_VERSION="SELECT CONVERT(varchar(32),SERVERPROPERTY('ProductVersion'))"
def safe_result(op,values):
    if op=="descriptive":
        data=dict(zip(STATS_KEYS,map(float,values),strict=True))
        ref=(5,3,2.5,2,math.sqrt(2.5),math.sqrt(2))
        ok=all(math.isfinite(v) and abs(v-r)<=1e-10 for v,r in zip(data.values(),ref))
        return {"status":"verified" if ok else "numerical_mismatch","values":data}
    if op=="version":
        import re
        val=str(values[0]).strip()
        if not re.fullmatch(r"[0-9][0-9A-Za-z.() \-]{0,60}",val):return {"status":"unexpected_metadata"}
        return {"status":"verified","version":val}
    n,b,s=int(values[0]),float(values[1]),float(values[2])
    if float(values[0])!=8 or not all(math.isfinite(x) for x in (b,s)) or abs(b-.2)>1e-9 or abs(s-5/6)>1e-9:
        return {"status":"numerical_mismatch"}
    return {"status":"verified","n":n,"brier":b,"ols_slope":s}

def pg_connect(op,login,routine=False):
    # The adapter never accepts a caller-provided DSN, role options, host or SQL text.
    if op not in QUERIES:raise ValueError("unknown operation")
    # Connection-related defaults must not import existing service/password files.
    if any(k.startswith("PG") and k not in ("PGDATA",) for k in os.environ):
        return {"status":"ambient_pg_options_present","detail":"Use a clean bridge process."}
    with os.add_dll_directory(str(PG_BIN)):
        lib=C.CDLL(str(PG_BIN/"libpq.dll"))
    char=C.c_char_p;ptr=C.c_void_p
    def api(name,ret,*args):
        f=getattr(lib,name);f.argtypes=list(args);f.restype=ret;return f
    connfn=api("PQconnectdbParams",ptr,C.POINTER(char),C.POINTER(char),C.c_int)
    status=api("PQstatus",C.c_int,ptr);finish=api("PQfinish",None,ptr)
    needs=api("PQconnectionNeedsPassword",C.c_int,ptr);err=api("PQerrorMessage",char,ptr)
    execute=api("PQexec",ptr,ptr,char);clear=api("PQclear",None,ptr);rs=api("PQresultStatus",C.c_int,ptr)
    nr=api("PQntuples",C.c_int,ptr);nc=api("PQnfields",C.c_int,ptr);field=api("PQgetvalue",char,ptr,C.c_int,C.c_int)
    absent=Path(__file__).resolve().parent/".tmp"/"intentionally-absent-passfile"
    if absent.exists():return {"status":"unexpected_passfile"}
    opts={"host":"127.0.0.1","hostaddr":"127.0.0.1","port":"5432","dbname":"postgres","user":login[0] if login else "postgres",
          "passfile":str(absent),"sslmode":"disable","gssencmode":"disable","require_auth":"scram-sha-256",
          "connect_timeout":"4","application_name":"DHR_Scientific_ReadOnly","options":"-c default_transaction_read_only=on -c statement_timeout=4000"}
    keys=list(k.encode() for k in opts);values=list(v.encode() for v in opts.values());pw=None
    if login:
        pw=bytearray(login[1].decode("utf-16-le"),"utf8");pw.append(0)
        keys.append(b"password");values.append(C.cast((C.c_char*len(pw)).from_buffer(pw),char))
    try:conn=connfn((char*(len(keys)+1))(*keys,None),(char*(len(values)+1))(*values,None),0)
    finally:wipe(pw)
    if not conn:return {"status":"client_failure"}
    try:
        if status(conn)!=0:
            # Classify internally. A server message can contain a role or other private text.
            message=(err(conn) or b"").lower()
            if needs(conn) or b"no password supplied" in message:return {"status":"credential_required"}
            if b"password authentication failed" in message:return {"status":"authentication_denied"}
            if b"authentication method" in message:return {"status":"authentication_policy_mismatch"}
            return {"status":"postgres_connection_failed"}
        if routine:
            flags=execute(conn,b"SELECT (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls) FROM pg_roles WHERE rolname=current_user")
            try:
                if not flags or rs(flags)!=2 or nr(flags)!=1 or field(flags,0,0)!=b"f":return {"status":"dedicated_read_role_required"}
            finally:
                if flags:clear(flags)
        res=execute(conn,{"calibration":MATH_SQL,"version":PG_VERSION,"fixture":ROW_SQL,"descriptive":descriptive_sql("postgresql")}[op].encode())
        try:
            if op=="fixture" and res and rs(res)==2 and nr(res)==8 and nc(res)==2:
                return safe_fixture([(field(res,i,0),field(res,i,1)) for i in range(8)])
            if not res or rs(res)!=2 or nr(res)!=1 or nc(res)!={"calibration":3,"descriptive":6,"version":1}.get(op,0):return {"status":"query_failed"}
            return safe_result(op,[field(res,0,i).decode("utf8") for i in range(nc(res))])
        finally:
            if res:clear(res)
    finally:finish(conn)

def odbc_escape(s):
    if s and s==s.strip() and not any(ch in s for ch in ";{}\r\n\x00"):
        return s
    return "{"+s.replace("}","}}")+"}"

def sql_connect(op,login=None,routine=False):
    if op not in QUERIES:raise ValueError("unknown operation")
    import pyodbc
    if login is not None:
        from db_clients import trace_active
        if trace_active():return {"status":"odbc_tracing_enabled"}
    pyodbc.pooling=False
    base="DRIVER={ODBC Driver 18 for SQL Server};SERVER=lpc:.;DATABASE=master;APP=DHR_Scientific_ReadOnly;Encrypt=yes;TrustServerCertificate=yes;"
    auth="Trusted_Connection=yes;" if login is None else "UID="+odbc_escape(login[0])+";PWD="+odbc_escape(login[1].decode("utf-16-le"))+";"
    try:
        cx=pyodbc.connect(base+auth,timeout=4,autocommit=True)
        try:
            cx.timeout=4
            if routine:
                priv=cx.cursor().execute("SELECT IS_SRVROLEMEMBER('sysadmin'),IS_MEMBER('db_owner'),HAS_PERMS_BY_NAME(NULL,NULL,'CONTROL SERVER')").fetchone()
                if not priv or any(x!=0 for x in priv):return {"status":"dedicated_read_role_required"}
            if op=="fixture":return safe_fixture(cx.cursor().execute(ROW_SQL).fetchall())
            row=cx.cursor().execute({"calibration":MATH_SQL,"version":MS_VERSION,"descriptive":descriptive_sql("sqlserver")}[op]).fetchone()
            return safe_result(op,row)
        finally:cx.close()
    except pyodbc.Error as e:
        state=e.args[0] if e.args else ""
        return {"status":{"28000":"authentication_denied","HYT00":"timeout","42000":"permission_or_query_error"}.get(state,"sql_connection_or_query_failed")}
    finally:auth=None

def check(system,op="calibration",saved=False,vault=None,routine=True):
    if system not in ("postgresql","sqlserver") or op not in QUERIES:raise ValueError("unknown operation")
    login=None
    try:
        if saved:
            login=(vault or LocalVault()).read(system)
            if login is None:return {"status":"credential_required"}
        return pg_connect(op,login,routine) if system=="postgresql" else sql_connect(op,login,routine)
    except Exception:return {"status":"adapter_unavailable"}
    finally:
        if login:wipe(login[1])
