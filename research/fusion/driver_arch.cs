using System;
using System.Data.Common;
using System.Data.Odbc;
using System.Data.OleDb;
using System.Globalization;
class DriverArch {
    static int Main(string[] args) {
        if(args.Length!=1)return 2;
        DbConnection cx;
        switch(args[0]) {
          case "m17":case "m18":
            string n=args[0]=="m17" ? "17":"18";
            cx=new OdbcConnection("Driver={ODBC Driver "+n+" for SQL Server};Server=lpc:localhost;Database=master;Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;Connection Timeout=4;");
            break;
          case "old":case "rda":
            string d=args[0]=="old" ? "SQL Server":"SQL Server Native Client RDA 11.0";
            cx=new OdbcConnection("Driver={"+d+"};Network=dbmslpcn;Server=(local);Database=master;Trusted_Connection=yes;Connection Timeout=4;");
            break;
          case "sqloledb":case "ole18":case "ole19":
            string prov=args[0]=="ole18" ? "MSOLEDBSQL" : args[0]=="ole19" ? "MSOLEDBSQL19":"SQLOLEDB";
            string endpoint=args[0]=="sqloledb" ? "Network Library=dbmslpcn;Data Source=(local);" : "Data Source=lpc:localhost;Trust Server Certificate=True;";
            cx=new OleDbConnection("Provider="+prov+";"+endpoint+"Initial Catalog=master;Integrated Security=SSPI;Connect Timeout=4;");
            break;
          default:return 2;
        }
        try {
            using(cx) { cx.Open(); using(DbCommand cmd=cx.CreateCommand()) {
                cmd.CommandTimeout=4;cmd.CommandText="SELECT VAR(CAST(x AS float)),CONVERT(varchar(20),CONNECTIONPROPERTY('net_transport')) FROM (VALUES(1),(2),(3),(4),(5)) a(x)";
                using(var row=cmd.ExecuteReader()) {
                    if(!row.Read() || Math.Abs(Convert.ToDouble(row[0])-2.5)>1e-10 || Convert.ToString(row[1])!="Shared memory")return 3;
                    Console.WriteLine("{\"status\":\"verified\",\"var_sample\":2.5,\"transport\":\"Shared memory\"}");
                }
            }}
            return 0;
        }catch(Exception e){Console.WriteLine("{\"status\":\"failed\",\"exception\":\""+e.GetType().Name+"\",\"hresult\":"+e.HResult.ToString(CultureInfo.InvariantCulture)+"}");return 1;}
    }
}
