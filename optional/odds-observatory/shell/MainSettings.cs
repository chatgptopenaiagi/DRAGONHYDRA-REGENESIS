using System.IO;
using System.Text;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Regenesis.Center;

namespace DragonHydra.Odds;
internal sealed partial class Shell {
    readonly bool ScienceTest=Environment.GetCommandLineArgs().Contains("--science-smoke");
    readonly bool ApiTest=Environment.GetCommandLineArgs().Contains("--api-smoke") || Environment.GetCommandLineArgs().Contains("--science-smoke");
    readonly ContentControl body=new();
    readonly TextBlock mode=new(){Foreground=Brushes.White,VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(16,3,16,3)};
    readonly MenuItem apiMenu=new(){Header="_API Integration Center"};
    ProviderRouting providers=null!;
    WindowsVault? isolatedVault;
    ApiFakes? fixtureWire;
    string auditFile="";
    ScienceWorkspace workspace=null!;
    readonly Button openScience=new(){Content="Cognitive & findings",Padding=new Thickness(14,3,14,3)};
    readonly Button openForecasts=new(){Content="Prospective forecasts",Padding=new Thickness(14,3,14,3)};
    readonly Grid stage=new();
    void BuildMainFrame(){
        auditFile=Path.Combine(Here,"state",ApiTest?"provider-consent-smoke.jsonl":"provider-consent.jsonl");
        if(ApiTest){isolatedVault=new WindowsVault(Guid.NewGuid());fixtureWire=new ApiFakes();providers=new(isolatedVault,fixtureWire,new ProviderWire(()=>fixtureWire.NewHandler()),LogDecision);}
        else providers=new(new WindowsVault(),new StatusTransport(),new ProviderWire(),LogDecision);
        var frame=new DockPanel();var top=new DockPanel{Background=new SolidColorBrush(Color.FromRgb(32,55,67))};
        var menu=new Menu{Background=Brushes.White,VerticalAlignment=VerticalAlignment.Stretch};
        var settings=new MenuItem{Header="_Settings",Padding=new Thickness(12,5,12,5)};
        settings.Items.Add(apiMenu);menu.Items.Add(settings);top.Children.Add(menu);top.Children.Add(openForecasts);top.Children.Add(openScience);top.Children.Add(mode);
        workspace=new ScienceWorkspace(this,(request)=>Operation(["workspace"],request.ToJsonString(),lifetime.Token));
        stage.Children.Add(body);stage.Children.Add(workspace);workspace.Visibility=Visibility.Collapsed;
        openScience.Click+=(_,_)=>{body.Visibility=Visibility.Collapsed;workspace.Visibility=Visibility.Visible;workspace.Activate();};
        openForecasts.Click+=(_,_)=>{workspace.Visibility=Visibility.Collapsed;body.Visibility=Visibility.Visible;};
        DockPanel.SetDock(top,Dock.Top);frame.Children.Add(top);frame.Children.Add(stage);Content=frame;
        apiMenu.Click+=(_,_)=>{var view=new ProviderSettings(this,providers);view.ShowDialog();UpdateRoute();};
        SourceInitialized+=(_,_)=>{
            var src=System.Windows.Interop.HwndSource.FromHwnd(new System.Windows.Interop.WindowInteropHelper(this).Handle);
            src?.AddHook((IntPtr hwnd,int message,IntPtr page,IntPtr reserved,ref bool handled)=>{
                if(message==0x8061 && reserved==IntPtr.Zero && IsEnabled){
                    if(page==(IntPtr)1)openScience.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
                    if(page==(IntPtr)2 && web.CoreWebView2!=null){openForecasts.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));web.CoreWebView2.Navigate(Address+"?api=history-home");}
                    handled=true;
                }return IntPtr.Zero;
            });
        };
        UpdateRoute();
    }
    void UpdateRoute()=>mode.Text=providers.Active is {} p ? "Cloud by confirmation · "+p.Name+" / "+providers.Selections[p.Id] : "Local mode · Cloud interpretation disabled";
    void LogDecision(CloudRequest call,string decision){
        if(decision is not ("approved" or "declined"))throw new InvalidOperationException();
        foreach(var path in new[]{Path.GetDirectoryName(auditFile)!,auditFile})
            if((File.Exists(path)||Directory.Exists(path)) && (File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException();
        File.AppendAllText(auditFile,JsonSerializer.Serialize(new{utc=DateTime.UtcNow,provider=call.Provider.Id,operation=call.Operation.ToString(),decision})+"\n",new UTF8Encoding(false));
    }
}
