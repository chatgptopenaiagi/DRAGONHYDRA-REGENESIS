using System.IO;
using System.Reflection;
using System.Runtime.Loader;
using System.Windows;
namespace DragonHydra.Odds;
public partial class App : Application {
    internal const string Sdk=@"C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\ModelBuilder";
    protected override void OnStartup(StartupEventArgs e){
        base.OnStartup(e);
        AssemblyLoadContext.Default.Resolving+=(_,name)=>{
            if(name.Name is not ("Microsoft.Web.WebView2.Core" or "Microsoft.Web.WebView2.Wpf"))return null;
            return AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(Sdk,name.Name+".dll"));
        };
        Bootstrap(e.Args.Contains("--smoke"));
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private void Bootstrap(bool smoke){var w=new Shell(smoke);MainWindow=w;w.Show();}
}
