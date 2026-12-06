"""Static local targets. No command construction from card text or network responses."""
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
ANA=r"C:\Users\Administrator\anaconda3\python.exe"
P315=r"C:\Python315\python.exe"
PG=r"C:\Program Files\PostgreSQL\18\bin"
IDE=r"C:\Program Files\Microsoft SQL Server Management Studio 22\Release\Common7\IDE"
PROG=r"C:\Program Files\Microsoft SQL Server"
PS=shutil.which("pwsh") or "pwsh"
def item(title,exe,version,capability,interface,docs,launch=None):
    return dict(title=title,exe=exe,version=version,capability=capability,interface=interface,docs=docs,launch=launch)
CAT={
 "postgresql":item("PostgreSQL 18",PG+r"\postgres.exe","18.6","Authenticated fixture exchange and loss/regression calculations","libpq / local SCRAM","https://www.postgresql.org/docs/18/libpq.html"),
 "sqlserver":item("SQL Server 2022",PROG+r"\MSSQL16.MSSQLSERVER\MSSQL\Binn\sqlservr.exe","16.0.1000.6","Integrated-authentication fixture exchange and calibration SQL","ODBC / shared memory","https://learn.microsoft.com/en-us/sql/connect/"),
 "psql":item("psql",PG+r"\psql.exe","18.6","Authenticated fixed numerical SELECT","private stdin / libpq","https://www.postgresql.org/docs/18/app-psql.html"),
 "sqlcmd":item("SQLCMD",PROG+r"\Client SDK\ODBC\170\Tools\Binn\SQLCMD.EXE","client file metadata","Windows-integrated numerical SELECT","local shared memory","https://learn.microsoft.com/en-us/sql/tools/sqlcmd/sqlcmd-utility"),
 "pgadmin":item("pgAdmin 4",r"C:\Program Files\PostgreSQL\18\pgAdmin 4\runtime\pgAdmin4.exe","client file metadata","Human database administration","desktop / manual sign-in","https://www.pgadmin.org/docs/",True),
 "ssms":item("SQL Server Management Studio",IDE+r"\SSMS.exe","22.12.1","Human SQL management and result inspection","desktop / Windows authentication","https://learn.microsoft.com/en-us/ssms/",True),
 "analysis":item("Analysis Services",PROG+r"\MSAS16.MSSQLSERVER\OLAP\bin\msmdsrv.exe","16.0.42.209","Multidimensional engine version and discovery","MSOLAP / schema rowset","https://learn.microsoft.com/en-us/analysis-services/"),
 "ssis":item("Integration Services",PROG+r"\160\DTS\Binn\DTExec.exe","16.x","In-memory synthetic package expression","ManagedDTS runtime","https://learn.microsoft.com/en-us/sql/integration-services/"),
 "ml":item("Machine Learning Services",PROG+r"\MSSQL16.MSSQLSERVER\MSSQL\Binn\Launchpad.exe","16.x","External statistical runtime policy inspection","read-only SQL metadata","https://learn.microsoft.com/en-us/sql/machine-learning/"),
 "polybase":item("PolyBase",PROG+r"\MSSQL16.MSSQLSERVER\MSSQL\Binn\Polybase\mpdwsvc.exe","16.x","External data integration policy inspection","read-only SQL metadata","https://learn.microsoft.com/en-us/sql/relational-databases/polybase/"),
 "odbc":item("ODBC drivers",r"C:\Windows\System32\odbc32.dll","driver-specific","Local ODBC parity and registrations by architecture","ODBC 17/18 and psqlODBC","https://learn.microsoft.com/en-us/sql/odbc/"),
 "oledb":item("Microsoft OLE DB",r"C:\Windows\System32\msoledbsql19.dll","provider-specific","Read-only calibration across providers","OLE DB","https://learn.microsoft.com/en-us/sql/connect/oledb/"),
 "adonet":item("ADO.NET",r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\System.Data.dll","provider-specific","Windows integrated SQL provider parity","System.Data.SqlClient","https://learn.microsoft.com/en-us/dotnet/framework/data/adonet/"),
 "mcp":item("MCP database tools",ANA,"2.3.0","Two typed synthetic calibration tools","MCP stdio / no listener","https://py.sdk.modelcontextprotocol.io/v2/"),
 "scipy":item("Anaconda · SciPy",ANA,"1.18.0","OLS, probability scores, linear algebra","Python / CSV","https://docs.scipy.org/doc/scipy/"),
 "sympy":item("SymPy",ANA,"package metadata","Exact symbolic expected loss and derivative","Python / rational algebra","https://docs.sympy.org/"),
 "r":item("R",r"C:\Program Files\R\R-4.6.2\bin\x64\Rscript.exe","4.6.2","Linear models, bootstrap and inference","Rscript / CSV","https://stat.ethz.ch/R-manual/R-patched/library/stats/html/00Index.html",r"C:\Program Files\R\R-4.6.2\bin\x64\Rgui.exe"),
 "octave":item("GNU Octave",r"C:\Users\Administrator\AppData\Local\Programs\GNU Octave\Octave-11.3.0\mingw64\bin\octave-cli.exe","11.3.0","Matrix least squares and simulation","CLI / CSV","https://docs.octave.org/latest/",r"C:\Users\Administrator\AppData\Local\Programs\GNU Octave\Octave-11.3.0\mingw64\bin\octave-gui.exe"),
 "gretl":item("gretl",r"C:\Program Files\gretl\gretlcli.exe","2026d","OLS, residuals, documented time-series models","Hansl / CSV","https://gretl.sourceforge.net/gretl-help/cmdref.html",r"C:\Program Files\gretl\gretl.exe"),
 "maxima":item("Maxima",r"C:\maxima-5.50.0\bin\maxima.bat","5.50.0 installation","Exact Brier, slope and symbolic derivative identity","batch file / rational values","https://maxima.sourceforge.io/documentation.html",r"C:\maxima-5.50.0\bin\wxmaxima.exe"),
 "labplot":item("LabPlot",r"C:\Users\Administrator\AppData\Local\Programs\LabPlot\bin\labplot.exe","2.12.1-1","Calibration and risk–coverage figures","CSV import / optional CLI export","https://docs.labplot.org/en/command_line.html",True),
 "blender":item("Blender",r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe","5.2.2 LTS","Expected Brier surface and calibrated path","background Python / PNG","https://docs.blender.org/manual/en/latest/advanced/command_line/arguments.html",True),
 "godot":item("Godot",r"C:\GODOT\Godot_v4.7.2-stable_win64.exe","4.7.2","Outcome-keyed probability controls","headless scene / CSV","https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html"),
 "cpp":item("C++ · MSVC ODBC",r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Tools\MSVC\14.52.37025\bin\Hostx64\x64\cl.exe","14.52.37025 tools","Native Windows-integrated calibration query","C++ / ODBC","https://learn.microsoft.com/en-us/sql/odbc/reference/"),
 "cuda":item("NVIDIA CUDA",r"C:\Windows\System32\nvcuda.dll","driver 621.40","Double-precision error and cross-product kernel","CUDA driver / PTX","https://docs.nvidia.com/cuda/cuda-driver-api/"),
 "rust":item("Rust",shutil.which("rustc"),None,"Potential native CPU and database adapters","compiler required","https://www.rust-lang.org/"),
 "scilab":item("Scilab",shutil.which("Scilex"),None,"Potential matrix and simulation comparison","CLI required","https://help.scilab.org/"),
 "jamovi":item("jamovi",shutil.which("jamovi"),None,"Potential independent GUI regression review","CSV import","https://docs.jamovi.org/")
}

CAT.update({
 "anaconda":item("Anaconda Python",ANA,"interpreter metadata","Local scientific and connector environment","isolated Python","https://www.anaconda.com/docs/"),
 "sqlite":item("SQLite",P315,"module metadata","In-memory parity, fixed aggregates","Python sqlite3","https://sqlite.org/lang_aggfunc.html"),
 "duckdb":item("DuckDB",shutil.which("duckdb"),None,"In-memory OLAP cross-check","Python package or CLI","https://duckdb.org/docs/stable/"),
})
