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
        if(e.Args.FirstOrDefault()=="--sportmonks-consent"){
            int result=2;
            if(e.Args.Length==2 && System.Text.RegularExpressions.Regex.IsMatch(e.Args[1],
                @"\Ahttps://api\.sportmonks\.com/v3/football/fixtures/between/\d{4}-\d{2}-\d{2}/\d{4}-\d{2}-\d{2}/8\?(?:(?:include=(?:participants|scores|odds|predictions\.type|xGFixture\.type)(?:%3B(?:participants|scores|odds|predictions\.type|xGFixture\.type)){0,4})&)?timezone=UTC&per_page=25&page=[1-9]\d{0,4}\z")){
                ShutdownMode=ShutdownMode.OnExplicitShutdown;
                var dialog=AuthorityDialog.Create(null,"Authorize Liverpool evidence request",
                    "Sportmonks Football API V3 · Liverpool (team 8)\nGET "+e.Args[1]+
                    "\n\nOne Liverpool fixture page, with only the includes shown above. The saved Sportmonks token will be sent in the Authorization header. This uses Fixture quota. Cost unknown — charges possible.\n\nProceed with this request and save its receipt locally?");
                dialog.WindowStartupLocation=WindowStartupLocation.CenterScreen;dialog.ShowInTaskbar=true;
                if(dialog.ShowDialog()==true)result=0;
            }
            Shutdown(result);return;
        }
        Bootstrap(e.Args.Contains("--smoke"));
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private void Bootstrap(bool smoke){var w=new Shell(smoke);MainWindow=w;w.Show();}
}
