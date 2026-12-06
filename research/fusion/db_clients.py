"""Local command and driver probes with fixed inputs and redacted outputs."""
import json,os,subprocess
from pathlib import Path
from db import MATH_SQL,PG_BIN,safe_result,odbc_escape
from vault import LocalVault,wipe
SQL_DRIVERS=("ODBC Driver 17 for SQL Server","ODBC Driver 18 for SQL Server","SQL Server","SQL Server Native Client RDA 11.0")
PG_DRIVERS=("PostgreSQL ODBC Driver(ANSI)","PostgreSQL ODBC Driver(UNICODE)")
def trace_active():
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive,r"SOFTWARE\ODBC\ODBC.INI\ODBC") as key:
                if str(winreg.QueryValueEx(key,"Trace")[0]).strip().lower() not in ("0","","no","off","false"):return True
        except FileNotFoundError:pass
    return False

def bind_pg18():
    """Choose the installed libpq 18 only in this dedicated diagnostic process."""
    import ctypes as C
    known=str(PG_BIN/"libpq.dll")
    k=C.WinDLL("kernel32",use_last_error=True);k.GetModuleHandleW.argtypes=[C.c_wchar_p];k.GetModuleHandleW.restype=C.c_void_p
    def loaded_path():
        handle=k.GetModuleHandleW("libpq.dll")
        if not handle:return None
        buf=C.create_unicode_buffer(32768)
        k.GetModuleFileNameW.argtypes=[C.c_void_p,C.c_wchar_p,C.c_uint]
        if not k.GetModuleFileNameW(handle,buf,len(buf)):raise RuntimeError("unverified client library")
        return Path(buf.value).resolve()
    if loaded_path() not in (None,Path(known).resolve()):raise RuntimeError("conflicting process library")
    with os.add_dll_directory(str(PG_BIN)):
        lib=C.CDLL(known)
    if loaded_path()!=Path(known).resolve() or lib.PQlibVersion()//10000!=18:raise RuntimeError("wrong libpq")
    return lib
def driver(name):
    import pyodbc
    pyodbc.pooling=False
    if name not in SQL_DRIVERS+PG_DRIVERS or name not in pyodbc.drivers():return {"status":"driver_unavailable"}
    login=None;stage="prepare"
    try:
        if name in PG_DRIVERS:
            if trace_active():return {"status":"odbc_tracing_enabled"}
            login=LocalVault().read("postgresql")
            if login is None:return {"status":"credential_required"}
            conn=("DRIVER="+odbc_escape(name)+";Server=127.0.0.1;Port=5432;Database=postgres;ReadOnly=1;SSLMode=disable;"
                  "Debug=0;CommLog=0;Pqopt={require_auth=scram-sha-256 gssencmode=disable connect_timeout=4 options='-c statement_timeout=4000 -c default_transaction_read_only=on'};UID="+odbc_escape(login[0])+";PWD="+odbc_escape(login[1].decode("utf-16-le"))+";")
        else: conn="DRIVER="+odbc_escape(name)+";SERVER=lpc:localhost;DATABASE=master;Trusted_Connection=Yes;Encrypt=Yes;TrustServerCertificate=Yes;"
        stage="open"
        cx=pyodbc.connect(conn,timeout=4,autocommit=True)
        try:
            stage="statement_timeout"
            if name not in PG_DRIVERS:cx.timeout=4
            stage="fixed_select"
            row=cx.cursor().execute(MATH_SQL).fetchone()
            stage="driver_version"
            return dict(safe_result("calibration",row),driver_version=cx.getinfo(pyodbc.SQL_DRIVER_VER))
        finally:cx.close()
    except Exception as e:
        import re
        message=str(e).lower()
        reason=next((k for k in ("invalid connection option","invalid connection string attribute","timeout","authentication method","password authentication failed","could not connect","could not be loaded","specified driver could not be loaded","data source name not found","could not translate","ssl","server does not support","could not open","communication link failure") if k in message),"driver rejected connection")
        state=e.args[0] if e.args and isinstance(e.args[0],str) and re.fullmatch(r"[A-Z0-9]{5}",e.args[0]) else None
        return {"status":"driver_or_login_unavailable","category":reason,"sqlstate":state,"stage":stage}
    finally:
        if login:wipe(login[1])

def psql():
    login=LocalVault().read("postgresql")
    if login is None:return {"status":"credential_required"}
    buf=None
    try:
        s=login[1].decode("utf-16-le")
        if any(c in s for c in "\r\n"):return {"status":"use_libpq_for_multiline_password"}
        buf=bytearray(s,"utf8");buf.append(10);s=None
        env={k:v for k,v in os.environ.items() if not k.startswith("PG")}
        absent=Path(__file__).resolve().parent/".tmp"/"intentionally-absent-passfile"
        if absent.exists():return {"status":"unexpected_passfile"}
        env.update(PGPASSFILE=str(absent),PGREQUIREAUTH="scram-sha-256",PGSSLMODE="disable",PGGSSENCMODE="disable",PGCONNECT_TIMEOUT="4",PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=4000",PGCLIENTENCODING="UTF8")
        # No terminal is attached. psql can consume the one-time password from an anonymous pipe.
        # Neither the role nor the password enters shell text; the password never enters argv/env.
        args=[str(PG_BIN/"psql.exe"),"-X","-W","-h","127.0.0.1","-p","5432","-d","postgres","-U",login[0],"-qAt","-F","|","-c",MATH_SQL]
        run=subprocess.run(args,input=buf,env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                           creationflags=subprocess.DETACHED_PROCESS,timeout=10)
        if run.returncode:return {"status":"psql_login_or_query_failed","exit":run.returncode}
        vals=run.stdout.strip().decode("ascii").split("|")
        return safe_result("calibration",vals)
    except subprocess.TimeoutExpired:return {"status":"psql_noninteractive_timeout"}
    except Exception as e:return {"status":"psql_unavailable","category":type(e).__name__}
    finally:wipe(buf);wipe(login[1])
