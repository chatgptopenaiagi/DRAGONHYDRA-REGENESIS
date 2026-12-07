using System.IO;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Regenesis.Center;

namespace DragonHydra.Odds;
internal sealed partial class Shell {
    readonly bool SportsTest=Environment.GetCommandLineArgs().Contains("--sports-smoke");
    SportsEvidence sports=null!;
    bool sportsProceed;
    SportmonksEvidence monks=null!;
    readonly TabControl sources=new();
    readonly bool WindowTest=Environment.GetCommandLineArgs().Contains("--liverpool-smoke");
    LiverpoolPanel liverpool=null!;
    int testRequests;
    readonly bool MonksTest=Environment.GetCommandLineArgs().Contains("--monks-smoke");
    readonly bool ScienceTest=Environment.GetCommandLineArgs().Contains("--science-smoke");
    readonly bool ApiTest=Environment.GetCommandLineArgs().Contains("--api-smoke") || Environment.GetCommandLineArgs().Contains("--monks-smoke") || Environment.GetCommandLineArgs().Contains("--sports-smoke") || Environment.GetCommandLineArgs().Contains("--science-smoke");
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
        Task<JsonNode> SportsCall(JsonObject request)=>Operation([SportsTest?"sports-fixture":"sports"],request.ToJsonString(),lifetime.Token);
        sports=new SportsEvidence(this,isolatedVault??new WindowsVault(),SportsCall,()=>apiMenu.RaiseEvent(new RoutedEventArgs(MenuItem.ClickEvent)),SportsTest?(title,msg)=>{Choice(this,sportsProceed);return AuthorityDialog.Ask(this,title,msg);}:null);
        Task<JsonNode> MonksCall(JsonObject request)=>Operation([MonksTest?"monks-fixture":"monks"],request.ToJsonString(),lifetime.Token);
        monks=new SportmonksEvidence(isolatedVault??new WindowsVault(),MonksCall,(title,msg)=>{if(MonksTest)Choice(this,sportsProceed);return AuthorityDialog.Ask(this,title,msg);},()=>apiMenu.RaiseEvent(new RoutedEventArgs(MenuItem.ClickEvent)));
        sources.Items.Add(new TabItem{Header="TheSportsDB",Content=sports});
        sources.Items.Add(new TabItem{Header="Sportmonks V3",Content=monks});
        async Task<JsonNode> WindowCall(JsonObject req){
            if(WindowTest && req["action"]?.ToString()=="request"){
                var selected=req["categories"]!.AsArray();testRequests++;
                // Isolated UI smoke. Only the local fake can answer after this dialog.
                Choice(this,testRequests==1);
                if(!AuthorityDialog.Ask(this,"Authorize simulated Liverpool page",
                    "Synthetic acceptance request. Selected categories: "+string.Join(", ",selected.Select(c=>c!.ToString()))))
                    return new JsonObject{["status"]="declined",["categories"]=selected.DeepClone()};
                if(selected.Any(n=>n?.ToString()=="predictions"))
                    return new JsonObject{["status"]="access_forbidden",["restriction"]=new JsonObject{["candidates"]=new JsonArray("predictions"),["basis"]="named in provider response"}};
                return new JsonObject{["status"]="unexpected_test_input"};
            }
            return await Operation(["liverpool"],req.ToJsonString(),lifetime.Token);
        }
        liverpool=new LiverpoolPanel(WindowCall,async receipt=>{sources.SelectedIndex=1;await monks.ReviewReceipt(receipt);});
        sources.Items.Add(new TabItem{Header="Odds & Predictions",Content=liverpool});
        var sourceTab=new TabItem{Header="External data sources",Content=sources};
        workspace.Pages.Items.Add(sourceTab);
        workspace.AttachExternalRows(SportsCall,MonksCall);
        var sourceMenu=new MenuItem{Header="_External data sources"};settings.Items.Add(sourceMenu);
        sourceMenu.Click+=(_,_)=>{openScience.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));workspace.Pages.SelectedItem=sourceTab;};
        stage.Children.Add(body);stage.Children.Add(workspace);workspace.Visibility=Visibility.Collapsed;
        openScience.Click+=(_,_)=>{body.Visibility=Visibility.Collapsed;workspace.Visibility=Visibility.Visible;workspace.Activate();};
        openForecasts.Click+=(_,_)=>{workspace.Visibility=Visibility.Collapsed;body.Visibility=Visibility.Visible;};
        DockPanel.SetDock(top,Dock.Top);frame.Children.Add(top);frame.Children.Add(stage);Content=frame;
        apiMenu.Click+=(_,_)=>{var view=new ProviderSettings(this,providers);view.ShowDialog();UpdateRoute();};
        SourceInitialized+=(_,_)=>{
            var src=System.Windows.Interop.HwndSource.FromHwnd(new System.Windows.Interop.WindowInteropHelper(this).Handle);
            src?.AddHook((IntPtr hwnd,int message,IntPtr page,IntPtr reserved,ref bool handled)=>{
                if(message==0x8061 && reserved==IntPtr.Zero && IsEnabled){
                    if(page==(IntPtr)3)OpenLiverpool();
                    if(page==(IntPtr)1)openScience.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
                    if(page==(IntPtr)2 && web.CoreWebView2!=null){openForecasts.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));web.CoreWebView2.Navigate(Address+"?api=history-home");}
                    handled=true;
                }return IntPtr.Zero;
            });
        };
        UpdateRoute();
    }
    void OpenLiverpool(){
        openScience.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        workspace.Pages.SelectedItem=workspace.Pages.Items.Cast<TabItem>().Single(t=>Equals(t.Header,"External data sources"));
        sources.SelectedItem=sources.Items.Cast<TabItem>().Single(t=>Equals(t.Header,"Odds & Predictions"));
    }
    void UpdateRoute()=>mode.Text=providers.Active is {} p ? "Cloud by confirmation · "+p.Name+" / "+providers.Selections[p.Id] : "Local mode · Cloud interpretation disabled";
    void LogDecision(CloudRequest call,string decision){
        if(decision is not ("approved" or "declined"))throw new InvalidOperationException();
        foreach(var path in new[]{Path.GetDirectoryName(auditFile)!,auditFile})
            if((File.Exists(path)||Directory.Exists(path)) && (File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException();
        File.AppendAllText(auditFile,JsonSerializer.Serialize(new{utc=DateTime.UtcNow,provider=call.Provider.Id,operation=call.Operation.ToString(),decision})+"\n",new UTF8Encoding(false));
    }
}
