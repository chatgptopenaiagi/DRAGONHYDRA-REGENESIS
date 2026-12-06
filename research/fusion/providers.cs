using System;
using System.Data;
using System.Data.Common;
using System.Data.OleDb;
using System.Runtime.InteropServices;
class Providers {
    static int Main(string[] args) {
        if(args.Length!=1)return 2;
        if(args[0]=="list") {
            using(var t=new OleDbEnumerator().GetElements()){
                foreach(DataRow r in t.Rows)Console.WriteLine("OLE "+r["SOURCES_NAME"]);
            }
            using(var t=DbProviderFactories.GetFactoryClasses()){
                foreach(DataRow r in t.Rows)Console.WriteLine("ADO "+r["InvariantName"]);
            }
            return 0;
        }
        string spec;
        if(args[0]=="bridge")spec="Provider=MSDASQL;Extended Properties=\"Driver={ODBC Driver 18 for SQL Server};Server=lpc:localhost;Database=master;Trusted_Connection=Yes;Encrypt=Yes;TrustServerCertificate=Yes;\";";
        else if(args[0]=="rda")spec="Provider=SQLNCLIRDA11;Data Source=lpc:localhost;Initial Catalog=master;Integrated Security=SSPI;";
        else return 2;
        object raw=null,records=null;
        try{
            raw=Activator.CreateInstance(Type.GetTypeFromProgID("ADODB.Connection",true));
            dynamic cx=raw;cx.ConnectionTimeout=4;cx.CommandTimeout=4;cx.Open(spec);
            object affected;records=cx.Execute("SELECT VAR(CAST(x AS float)),CONVERT(varchar(20),CONNECTIONPROPERTY('net_transport')) FROM (VALUES(1),(2),(3),(4),(5)) a(x)",out affected,1);
            dynamic rs=records;
            if(Convert.ToDouble(rs.Fields[0].Value)!=2.5 || Convert.ToString(rs.Fields[1].Value)!="Shared memory")return 3;
            rs.Close();cx.Close();Console.WriteLine("FIXED shared-memory sample variance 2.5");return 0;
        }catch(Exception e){Console.WriteLine("Failure "+e.GetBaseException().GetType().Name);return 1;}
        finally{if(records!=null)Marshal.FinalReleaseComObject(records);if(raw!=null)Marshal.FinalReleaseComObject(raw);}
    }
}
