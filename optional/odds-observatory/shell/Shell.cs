using System.Diagnostics;
using System.IO;
using System.Security.Cryptography;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.Wpf;
namespace DragonHydra.Odds;
internal sealed partial class Shell : Window {
    const string Root=@"C:\xampp\DRAGONHYDRA-REGENESIS";
    static readonly string Here=Path.Combine(Root,@"optional\odds-observatory");
    const string Python=@"C:\Users\Administrator\anaconda3\python.exe",Address="http://127.0.0.1/dragonhydra-odds/";
    readonly string session=Convert.ToHexString(RandomNumberGenerator.GetBytes(32)).ToLowerInvariant();
    readonly bool smoke; readonly WebView2 web=new();Process? server;bool busy,closing;
    readonly CancellationTokenSource lifetime=new();
    static ProcessStartInfo PythonCall(string file,params string[] args){
        var p=new ProcessStartInfo(Python){WorkingDirectory=Here,UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true};
        foreach(var s in new[]{"-I","-B","-X","utf8",Path.Combine(Here,file)}.Concat(args))p.ArgumentList.Add(s);return p;
    }
    public Shell(bool smoke){
        this.smoke=smoke || ApiTest || ScienceTest || WindowTest;Title="DragonHydra Odds Observatory";Background=new SolidColorBrush(Color.FromRgb(11,18,25));
        Width=smoke?1920:Math.Min(1920,SystemParameters.WorkArea.Width*.98);Height=smoke?1080:Math.Min(1080,SystemParameters.WorkArea.Height*.96);MinWidth=880;MinHeight=650;
        WindowStartupLocation=WindowStartupLocation.CenterScreen;BuildMainFrame();body.Content=new TextBlock{Text="Opening local scientific workspace…",Foreground=Brushes.White,Margin=new Thickness(24)};
        Loaded+=async(_,_)=>{try{if(WindowTest)await LiverpoolSmoke();else await Start();}catch(Exception e){Fail(e);}};
        Closing+=(_,_)=>{closing=true;lifetime.Cancel();web.Dispose();if(server!=null){server.StandardInput.Close();server.WaitForExit(4000);server.Dispose();}};
    }
    void Fail(Exception e){if(closing)return;if(smoke){File.WriteAllText(Path.Combine(Here,@"state\smoke-error.txt"),e.ToString());Application.Current.Shutdown(1);}else {body.Content=new TextBox{IsReadOnly=true,Text="The local Observatory could not start.\n"+e.Message,Margin=new Thickness(24),TextWrapping=TextWrapping.Wrap};body.Visibility=Visibility.Collapsed;workspace.Visibility=Visibility.Visible;workspace.OfflineLedger();if(Environment.GetCommandLineArgs().Contains("--liverpool"))OpenLiverpool();}}
    static bool Allowed(string? u)=>Uri.TryCreate(u,UriKind.Absolute,out var x)&&x.Scheme=="http"&&x.Host=="127.0.0.1"&&x.Port==80&&x.AbsolutePath=="/dragonhydra-odds/"&&x.UserInfo.Length==0;
    async Task Start(){
        server=Process.Start(PythonCall("serve.py"))??throw new IOException("Apache supervisor unavailable");await server.StandardInput.WriteLineAsync(session);await server.StandardInput.FlushAsync();
        var ready=await server.StandardOutput.ReadLineAsync().WaitAsync(TimeSpan.FromSeconds(25));if(ready!="READY")throw new IOException(ready??"Loopback server unavailable");
        CoreWebView2Environment.SetLoaderDllFolderPath(Path.Combine(App.Sdk,@"runtimes\win-x64\native"));
        var profile=Path.Combine(Here,@"state\webview");Directory.CreateDirectory(profile);
        var env=await CoreWebView2Environment.CreateAsync(null,profile);
        body.Content=web;await web.EnsureCoreWebView2Async(env);var core=web.CoreWebView2;
        core.Settings.AreDevToolsEnabled=false;core.Settings.AreDefaultContextMenusEnabled=false;core.Settings.AreHostObjectsAllowed=false;core.Settings.IsStatusBarEnabled=false;
        core.Settings.IsGeneralAutofillEnabled=false;core.Settings.IsPasswordAutosaveEnabled=false;
        core.AddWebResourceRequestedFilter("*",CoreWebView2WebResourceContext.All);
        core.WebResourceRequested+=(_,e)=>{if(Allowed(e.Request.Uri))e.Request.Headers.SetHeader("X-DHR-Session",session);
            else e.Response=env.CreateWebResourceResponse(new MemoryStream(),403,"Unavailable","Content-Type: text/plain");};
        core.NavigationStarting+=(_,e)=>e.Cancel=!Allowed(e.Uri);
        core.NewWindowRequested+=(_,e)=>e.Handled=true;
        core.PermissionRequested+=(_,e)=>e.State=CoreWebView2PermissionState.Deny;
        core.DownloadStarting+=(_,e)=>e.Cancel=true;
        core.WebMessageReceived+=async(_,e)=>{if(!Allowed(e.Source)||closing)return;await Message(e.WebMessageAsJson);};
        core.Navigate(Environment.GetCommandLineArgs().Contains("--history")?Address+"?api=history-home":Address);if(Environment.GetCommandLineArgs().Contains("--findings"))openScience.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));if(Environment.GetCommandLineArgs().Contains("--liverpool"))OpenLiverpool();if(MonksTest)await MonksSmoke();else if(SportsTest)await SportsSmoke();else if(ScienceTest)await ScientificSmoke();else if(ApiTest)await SettingsSmoke();else if(smoke)await Smoke();
    }
}
