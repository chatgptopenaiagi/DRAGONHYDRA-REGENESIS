using System;
using System.IO;
using System.Linq;
using System.Reflection;
using Assembly = System.Reflection.Assembly;
using Microsoft.SqlServer.Dac;
using Microsoft.SqlServer.Dac.Model;
class ModelProbe {
    const string Ide=@"C:\Program Files\Microsoft SQL Server Management Studio 22\Release\Common7\IDE";
    static Assembly Resolve(object sender,ResolveEventArgs e){
        string name=new AssemblyName(e.Name).Name;
        foreach(string root in new[]{Ide,Path.Combine(Ide,@"Extensions\Application"),Path.Combine(Ide,"PublicAssemblies"),Path.Combine(Ide,"PrivateAssemblies")}){
            string path=Path.Combine(root,name+".dll");
            if(File.Exists(path))return Assembly.LoadFrom(path);
        }
        return null;
    }
    static bool Nullable(string ddl){
        using(var model=new TSqlModel(SqlServerVersion.Sql160,new TSqlModelOptions())){
            model.AddObjects(ddl);
            var col=model.GetObjects(DacQueryScopes.UserDefined,ModelSchema.Table).Single().GetReferenced(Table.Columns).Single();
            return col.GetProperty<bool>(Column.Nullable);
        }
    }
    static int Compare(){
        bool a=Nullable("CREATE TABLE dbo.Forecast (Probability float NOT NULL);");
        bool b=Nullable("CREATE TABLE dbo.Forecast (Probability float NULL);");
        if(a||!b)return 3;
        Console.WriteLine("DacFx synthetic nullability contradiction verified");return 0;
    }
    static int Main(){
        AppDomain.CurrentDomain.AssemblyResolve+=Resolve;
        try{return Compare();}catch(Exception e){Console.WriteLine("Failure "+e.GetBaseException().GetType().Name);return 1;}
    }
}
