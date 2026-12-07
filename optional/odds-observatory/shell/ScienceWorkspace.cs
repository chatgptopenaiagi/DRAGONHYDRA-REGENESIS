using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;

namespace DragonHydra.Odds;
internal sealed class ScienceWorkspace : DockPanel {
    internal readonly TabControl Pages=new();
    readonly Window owner;
    readonly Func<JsonObject,Task<JsonNode>> invoke;
    readonly TextBlock status=Label("",13),gate=Label("",13),summary=Label("",16);
    internal readonly ListBox Findings=new(){MaxHeight=165},Fixtures=new(){Height=178};
    readonly ComboBox source=Combo("SQL Server","PostgreSQL","Local receipts"),league=Combo("All leagues");
    readonly TextBox lookup=new(){MaxLength=64,MinWidth=260};
    internal readonly ComboBox Engine=Combo("scipy","sympy","r","octave","maxima","gretl","cpp","cuda","sqlite","rust"),Model=Combo("30B","4B");
    internal readonly CheckBox Calibration=new(){Content="Use the registered eight-row calibration question",IsChecked=true,Margin=new Thickness(4)};
    internal readonly TextBox Question=new(){MaxLength=4096,AcceptsReturn=true,MinHeight=58,TextWrapping=TextWrapping.Wrap,Margin=new Thickness(3)};
    readonly TextBlock findingHash=Label("",13);
    readonly WrapPanel measurements=new();
    readonly TextBox ai=Output(105),math=Output(225),engineResult=Output(235),gpuResult=Output(145),stores=Output(225),details=Output(235);
    readonly TextBlock aiState=Label("Check the existing listener to see the served model.",14),accel=Label("",15),paired=Label("",14);
    readonly Dictionary<string,Button> actions=new();
    internal Task Pending{get;private set;}=Task.CompletedTask;
    internal JsonNode? Last,Claim,Knowledge,ForecastData,LatestReceipt;
    bool started,running;
    string after="";
    static readonly Brush Ink=new SolidColorBrush(Color.FromRgb(28,57,66)),Teal=new SolidColorBrush(Color.FromRgb(0,104,96));
    static TextBlock Label(string text,double size)=>new(){Text=text,FontSize=size,Foreground=Ink,Margin=new Thickness(4),TextWrapping=TextWrapping.Wrap};
    static ComboBox Combo(params string[] values){var c=new ComboBox{MinWidth=92,Padding=new Thickness(5,3,5,3),Margin=new Thickness(3)};foreach(var s in values)c.Items.Add(s);c.SelectedIndex=0;return c;}
    static TextBox Output(int height)=>new(){IsReadOnly=true,MinHeight=height,MaxHeight=height+80,FontFamily=new FontFamily("Consolas"),FontSize=13.5,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,HorizontalScrollBarVisibility=ScrollBarVisibility.Auto,Padding=new Thickness(10),Margin=new Thickness(3),BorderBrush=Brushes.LightGray,Background=new SolidColorBrush(Color.FromRgb(247,250,250))};
    static WrapPanel Row(params UIElement[] elements){var r=new WrapPanel{Margin=new Thickness(0,3,0,3)};foreach(var e in elements)r.Children.Add(e);return r;}
    static void AccessibleName(UIElement e,string s)=>AutomationProperties.SetName(e,s);
    static string Print(JsonNode? n)=>n?.ToJsonString(new JsonSerializerOptions{WriteIndented=true})??"Unavailable";
    internal ScienceWorkspace(Window owner,Func<JsonObject,Task<JsonNode>> invoke){
        this.owner=owner;this.invoke=invoke;Background=Brushes.White;
        var title=Label("Cognitive & findings",27);title.FontWeight=FontWeights.SemiBold;
        var header=new StackPanel{Margin=new Thickness(16,8,16,2)};header.Children.Add(title);header.Children.Add(gate);SetGate(null);
        SetDock(header,Dock.Top);Children.Add(header);
        var foot=new Border{Background=new SolidColorBrush(Color.FromRgb(228,241,239)),Padding=new Thickness(12,4,12,4),Child=status};
        SetDock(foot,Dock.Bottom);Children.Add(foot);status.Text="Local workspace ready.";Children.Add(Pages);
        Pages.Margin=new Thickness(16,4,16,6);
        var findings=Page("Findings","Scientific findings");
        findings.Children.Add(summary);findings.Children.Add(Row(Label("Source",14),source,Action("read","Refresh findings",async()=>{after="";await Read();}),Action("next","Next page",Next)));
        AccessibleName(lookup,"Exact receipt SHA-256");findings.Children.Add(Row(Label("Receipt SHA-256",14),lookup,Action("lookup","Find receipt",async()=>{after="";await Read();})));
        AccessibleName(Findings,"Stored observations");findings.Children.Add(Findings);findings.Children.Add(findingHash);findings.Children.Add(measurements);
        findings.Children.Add(new Expander{Header="Receipt contents",Content=details,Margin=new Thickness(4),IsExpanded=false});
        findings.Children.Add(Row(Action("save-local","Append selected local receipt…",async()=>{
            if(source.SelectedIndex!=2 || Findings.SelectedItem is not ListBoxItem {Tag:JsonNode row}){status.Text="Select a local receipt to append.";return;}
            await Persist(row);await Read();
        })));
        Findings.SelectionChanged+=(_,_)=>{if(Findings.SelectedItem is ListBoxItem {Tag:JsonNode row})RenderFinding(row);};
        source.SelectionChanged+=(_,_)=>ShowFindings();

        var local=Page("Local Qwen","Local model proposal");AccessibleName(Model,"Local Qwen model");
        local.Children.Add(Row(Label("Model size",14),Model,Action("models","Check listener",Models)));local.Children.Add(aiState);
        local.Children.Add(Calibration);local.Children.Add(Question);Question.IsEnabled=false;AccessibleName(Question,"Scientific or engineering question");
        Calibration.Click+=(_,_)=>{Claim=null;Question.IsEnabled=Calibration.IsChecked!=true;ai.Clear();};
        Model.SelectionChanged+=(_,_)=>{Claim=null;ai.Clear();};
        local.Children.Add(Row(Action("ask","Ask local Qwen",Ask),Action("check-claim","Verify proposal with SciPy",async()=>{await RunInstrument("scipy",true);Pages.SelectedIndex=3;})));local.Children.Add(ai);

        var kernel=Page("Sealed ledger & kernel","Forecast replay and calibration");
        kernel.Children.Add(Row(Action("fixtures","Read sealed ledger",LoadFixtures),Label("League",14),league));
        AccessibleName(Fixtures,"Sealed fixtures");kernel.Children.Add(Fixtures);league.SelectionChanged+=(_,_)=>ShowFixtures();
        kernel.Children.Add(Row(Action("kernel","Run mathematical kernel",Kernel)));kernel.Children.Add(math);

        var lab=Page("Instruments","Independent calibration instruments");AccessibleName(Engine,"Independent engine");
        lab.Children.Add(Row(Engine,Action("engine","Run through MCP",async()=>await RunInstrument((string)Engine.SelectedItem,false))));
        lab.Children.Add(paired);lab.Children.Add(engineResult);lab.Children.Add(Row(Action("append","Append reviewed receipt…",Append)));
        var gpu=Page("CUDA","GPU telemetry and numerical witness");gpu.Children.Add(Row(Action("gpu","Read GPU sensors",Sensors),Action("accelerate","Run CUDA with CPU fallback",Accelerate)));gpu.Children.Add(accel);gpu.Children.Add(gpuResult);
        var db=Page("Databases","Scientific stores");db.Children.Add(Row(Action("stores","Verify connectivity and sealed rows",Stores)));db.Children.Add(stores);
        AccessibleName(source,"Finding source");AccessibleName(league,"Sealed ledger league");
    }
    StackPanel Page(string name,string heading){
        var s=new StackPanel{Margin=new Thickness(14,9,14,9)};var h=Label(heading,20);h.Foreground=Teal;h.FontWeight=FontWeights.SemiBold;s.Children.Add(h);
        Pages.Items.Add(new TabItem{Header=name,Padding=new Thickness(11,5,11,5),Content=new ScrollViewer{Content=s,VerticalScrollBarVisibility=ScrollBarVisibility.Auto}});return s;
    }
    Button Action(string id,string label,Func<Task> run){
        var b=new Button{Content=label,Padding=new Thickness(10,4,10,4),Margin=new Thickness(3)};actions.Add(id,b);
        b.Click+=(_,_)=>{if(!running)Pending=Execute(run,label);};return b;
    }
    internal Button Control(string key)=>actions[key];
    async Task Execute(Func<Task> run,string label){
        running=true;Pages.IsEnabled=false;status.Text=label+"…";
        try{await run();if(status.Text==label+"…")status.Text="Completed locally.";}
        catch(Exception){status.Text="Operation unavailable. Local receipts and the sealed ledger can still be opened.";}
        finally{running=false;Pages.IsEnabled=true;}
    }
    internal void AttachExternalRows(Func<JsonObject,Task<JsonNode>> sportsReader,Func<JsonObject,Task<JsonNode>> monksReader){
        var page=(TabItem)Pages.Items[2];var panel=(StackPanel)((ScrollViewer)page.Content).Content;
        var list=new ListBox{MaxHeight=150};AccessibleName(list,"TheSportsDB observations outside the sealed ledger");
        var inlet=Combo("TheSportsDB","Sportmonks V3");AccessibleName(inlet,"External observation source");panel.Children.Add(Row(Label("External observations",16),inlet));
        int offset=0;
        async Task ReadExternal(int start){
            var reader=inlet.SelectedIndex==1?monksReader:sportsReader;var v=await reader(new(){["action"]="view",["offset"]=start});
            if(v["rows"] is not JsonArray observations){status.Text="External evidence unavailable.";return;}
            offset=start;list.Items.Clear();
            foreach(var r in observations){if(r!=null)list.Items.Add(new ListBoxItem{Content=SportsEvidence.DescribeRow(r),ToolTip=r["source_url"]?.ToString()});}
            status.Text="External observations   "+observations.Count+" shown / "+v["total_rows"]+" total";
        }
        inlet.SelectionChanged+=(_,_)=>{offset=0;list.Items.Clear();};
        panel.Children.Add(Row(Action("read-external","Read external observations",()=>ReadExternal(0)),
            Action("previous-external","Previous observations",()=>ReadExternal(Math.Max(0,offset-25))),
            Action("next-external","Next observations",async()=>{if(list.Items.Count==25)await ReadExternal(offset+25);})));
        panel.Children.Add(list);
    }
    internal void OfflineLedger(){
        Pages.SelectedIndex=2;
        if(!running)Pending=Execute(LoadFixtures,"Reading local sealed ledger");
    }
    internal void Activate(){if(!started){started=true;Pending=Execute(Read,"Reading scientific findings");}}
    internal void SetGate(string? text)=>gate.Text=text??"Forecast interpretation · No gate explanation requested this session";
    async Task<JsonNode> Call(string op,params (string,JsonNode?)[] fields){
        var r=new JsonObject{["operation"]=op};foreach(var (k,v) in fields)r[k]=v?.DeepClone();return Last=await invoke(r);
    }
    async Task Read(){
        string key=lookup.Text.Trim();if(key!="" && (key.Length!=64||key.Any(c=>!char.IsAsciiHexDigit(c)))){status.Text="Enter a 64-character receipt hash.";return;}
        Knowledge=await Call("knowledge",("id",key),("after",after));ShowFindings();
    }
    string SourceKey=>source.SelectedIndex switch{0=>"ms",1=>"pg",_=>"local"};
    void ShowFindings(){
        if(Knowledge==null)return;
        string Count(string e)=>Knowledge[e]?["count"]?.ToString()??"offline";
        summary.Text="PostgreSQL   "+Count("pg")+"     ·     SQL Server   "+Count("ms")+"     ·     Local receipts   "+Count("local");
        Findings.Items.Clear();details.Clear();findingHash.Text="";measurements.Children.Clear();
        var rows=Knowledge[SourceKey]?["items"] as JsonArray;
        if(rows==null){findingHash.Text="Store unavailable. Select Local receipts to read this workstation’s verified observations.";return;}
        foreach(var row in rows){if(row==null)continue;var f=row["finding"]!;Findings.Items.Add(new ListBoxItem{Content=f["observed_utc"]+"     "+f["engine"]+"    ·    "+f["classification"]+"    ·    "+f["experiment"],Tag=row});}
        if(Findings.Items.Count>0)Findings.SelectedIndex=0;else findingHash.Text="No matching findings in this store.";
    }
    void RenderFinding(JsonNode row){
        var f=row["finding"]!;findingHash.Text="SHA-256   "+row["id"];findingHash.FontFamily=new FontFamily("Consolas");details.Text=Print(f);measurements.Children.Clear();
        foreach(var (key,name) in new[]{("brier","Brier score"),("ols_slope","OLS slope"),("logloss","Log loss"),("centered_var","Centered variance")}){
            if(f["values"]?[key] is not JsonNode value)continue;
            var panel=new StackPanel();panel.Children.Add(Label(name,14));var number=Label(value.GetValue<double>().ToString("G9",System.Globalization.CultureInfo.InvariantCulture),24);number.Foreground=Teal;panel.Children.Add(number);
            measurements.Children.Add(new Border{Child=panel,Padding=new Thickness(10,6,14,6),Margin=new Thickness(3),MinWidth=155,Background=new SolidColorBrush(Color.FromRgb(234,244,242))});
        }
        if(f["translation_probe"]?["status"]?.ToString()=="contradicted"){
            var t=Label("Translation probe · numerical contradiction",14);t.Foreground=Brushes.DarkRed;measurements.Children.Add(t);
        }
    }
    static string DisplayFinding(JsonNode row){
        var f=row["finding"]!;var v=f["values"];return "SHA-256   "+row["id"]+"\n\nBrier score      "+v?["brier"]+"\nOLS slope        "+v?["ols_slope"]+"\n\n"+Print(f);
    }
    async Task Next(){
        if(lookup.Text.Length>0){status.Text="Clear the exact hash to browse pages.";return;}
        if(Findings.Items.Count<25){status.Text="End of findings.";return;}
        after=((JsonNode)((ListBoxItem)Findings.Items[Findings.Items.Count-1]).Tag)["id"]!.ToString();await Read();
    }
    async Task Models(){var d=await Call("local-models");aiState.Text=d["endpoint"]+"    ·    30B: "+d["30B"]+"    ·    4B: "+d["4B"];}
    async Task Ask(){Claim=null;var r=await Call("local-ai",("model",(string)Model.SelectedItem),("question",Question.Text),("fixture",Calibration.IsChecked==true));
        ai.Text=r["status"]+" · "+Model.SelectedItem+"\n\n"+(r["reply"]??r["fallback"]);Claim=r["claim"]?.DeepClone();}
    async Task LoadFixtures(){ForecastData=await Call("forecasts");var chosen=league.SelectedItem as string;league.Items.Clear();league.Items.Add("All leagues");
        foreach(var l in ForecastData["fixtures"]!.AsArray().Select(r=>r!["league"]!.ToString()).Distinct())league.Items.Add(l);
        league.SelectedItem=league.Items.Contains(chosen) ? chosen : "All leagues";ShowFixtures();status.Text=ForecastData["ledger"]!["model_records"]+" sealed model records · ledger verified";}
    void ShowFixtures(){
        Fixtures.Items.Clear();if(ForecastData==null)return;
        foreach(var row in ForecastData["fixtures"]!.AsArray()){if(row==null || league.SelectedIndex>0&&row["league"]!.ToString()!=(string)league.SelectedItem)continue;
            Fixtures.Items.Add(new ListBoxItem{Content=row["league"]+"    "+string.Join(" – ",row["names"]!.AsArray().Select(n=>n!.ToString()))+"    ·    "+row["cutoff"],Tag=row["receipt"]!.ToString()});}
        if(Fixtures.Items.Count>0)Fixtures.SelectedIndex=0;
    }
    async Task Kernel(){
        if(Fixtures.SelectedItem is not ListBoxItem {Tag:string id}){status.Text="Read the ledger and select a fixture.";return;}
        var r=await Call("kernel",("receipt",id));math.Text="Sealed receipt   "+id+"\nTolerance   "+r["numerical_tolerance"]+"\n\n"+Print(r);
    }
    async Task RunInstrument(string name,bool compare){
        var claim=compare?Claim:null;LatestReceipt=null;

        var r=await Call("instrument",("engine",name),("claim",claim));
        var effective=r["cpu_fallback"]??r;LatestReceipt=effective["receipt"];
        paired.Text=compare && claim==null?"Unverified proposal · No two-field calibration claim. Independent reference below.":compare?"Qwen proposal   "+claim+"     ·     Independent verdict   "+r["proposal_status"]:"Fixed eight-row calibration fixture · "+r["measurement"]?["observation"]?["status"];
        engineResult.Text=(LatestReceipt!=null?DisplayFinding(LatestReceipt):Print(effective))+"\n\n"+Print(r["measurement"]?["observation"]?["resources"]);
    }
    async Task Append(){
        if(LatestReceipt==null){status.Text="Run and review an eligible instrument first.";return;}
        await Persist(LatestReceipt);
    }
    async Task Persist(JsonNode receipt){
        string id=receipt["id"]!.ToString();
        if(!AuthorityDialog.Ask(owner,"Append scientific finding","Append this reviewed "+receipt["finding"]!["engine"]+" receipt to the dedicated PostgreSQL and SQL Server Odds databases?\n\nSHA-256\n"+id+"\n\nCreate the append-only findings table if absent. Existing identical receipts are read back.")){
            status.Text="Append declined. The receipt is available locally.";return;
        }
        var r=await Call("append",("id",id),("confirmation","append/"+id));
        engineResult.Text+="\n\nDatabase read-back\n"+Print(r);
        status.Text=r["pg"]?["id"]?.ToString()==id && r["ms"]?["id"]?.ToString()==id?"Both stores verified the identical receipt.":"Partial or unavailable store. Retry the same reviewed receipt.";
    }
    async Task Sensors(){var r=await Call("gpu");accel.Text=r["device"]==null?"GPU telemetry unavailable":r["device"]+"    ·    "+r["temperature_C"]+" °C    ·    "+r["used_MiB"]+" / "+r["total_MiB"]+" MiB    ·    "+r["power_W"]+" W";}
    async Task Accelerate(){await RunInstrument("cuda",false);gpuResult.Text=engineResult.Text;status.Text=Last?["cpu_fallback"]!=null?"CUDA unavailable or contradicted. CPU witness returned.":"CUDA witness · "+Last?["measurement"]?["observation"]?["status"];}
    async Task Stores(){var r=await Call("stores");stores.Text="PostgreSQL 18 · Windows Credential Manager\nSQL Server 2022 · Windows integrated authentication\n\n"+Print(r);}
}
