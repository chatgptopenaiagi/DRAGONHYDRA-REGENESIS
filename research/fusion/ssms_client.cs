using System;
using System.Data.Common;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
class SsmsProbe {
    const string Ide=@"C:\Program Files\Microsoft SQL Server Management Studio 22\Release\Common7\IDE";
    static readonly string[] Roots={Ide,Path.Combine(Ide,@"Extensions\Application"),Path.Combine(Ide,"PublicAssemblies"),Path.Combine(Ide,"PrivateAssemblies")};
    [DllImport("kernel32",CharSet=CharSet.Unicode)] static extern bool SetDllDirectory(string dir);
    static Assembly Resolve(object sender,ResolveEventArgs args){
        var name=new AssemblyName(args.Name).Name;
        if(name!=Path.GetFileName(name))return null;
        foreach(var root in Roots){
            var file=Path.Combine(root,name+".dll");
            if(File.Exists(file))return Assembly.LoadFrom(file);
        }
        return null;
    }
    static int Main(string[] args){
        AppDomain.CurrentDomain.AssemblyResolve+=Resolve; SetDllDirectory(Ide);
        string step="load_client";
        try {
            var a=Assembly.LoadFrom(Path.Combine(Ide,"Microsoft.Data.SqlClient.dll"));
            using(var cx=(DbConnection)Activator.CreateInstance(a.GetType("Microsoft.Data.SqlClient.SqlConnection",true))){
                cx.ConnectionString="Server=lpc:localhost;Database=master;Integrated Security=true;Encrypt=true;TrustServerCertificate=true;Connect Timeout=4;Pooling=false;Application Name=DHR Fixed Readonly;";
                step="open";cx.Open();
                step="synthetic_select";
                using(var cmd=cx.CreateCommand()){
                    cmd.CommandTimeout=4;cmd.CommandText="SELECT VAR(CAST(x AS float)) FROM (VALUES(1),(2),(3),(4),(5)) a(x)";
                    if(Convert.ToDouble(cmd.ExecuteScalar())!=2.5)return 2;
                }
                Console.WriteLine("Microsoft.Data.SqlClient verified variance=2.5");
                step="smo";
                var c=Assembly.LoadFrom(Path.Combine(Ide,"Microsoft.SqlServer.ConnectionInfo.dll")).GetType("Microsoft.SqlServer.Management.Common.ServerConnection",true);
                var sc=Activator.CreateInstance(c,new object[]{cx});
                var server=Assembly.LoadFrom(Path.Combine(Ide,"Microsoft.SqlServer.Smo.dll")).GetType("Microsoft.SqlServer.Management.Smo.Server",true);
                var instance=Activator.CreateInstance(server,new object[]{sc});
                var ver=(Version)server.GetProperty("Version").GetValue(instance,null);
                if(ver.Major!=16)return 3;
                Console.WriteLine("SMO verified major=16");
            }
            return 0;
        }catch(Exception e){Console.WriteLine("Failure "+step+" "+e.GetBaseException().GetType().Name);return 1;}
    }
}
