using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Threading;
using Regenesis.Center;

namespace DragonHydra.Odds;
internal sealed class SportsEvidence : ScrollViewer {
    readonly Window owner;
    readonly IVault vault;
    readonly Func<JsonObject,Task<JsonNode>> call;
    readonly Func<string,string,bool> confirm;
    internal readonly ComboBox Tier=Pick("V1 · free public key","V2 · personal key");
    internal readonly ComboBox Kind=Pick("Team name","Team ID","Event name","Event ID");
    internal readonly TextBox Query=Field("Arsenal","Team or event name or ID"),League=Field("4328","TheSportsDB league ID");
    internal readonly Button Lookup=Cmd("Lookup team or event by name/ID"),Upcoming=Cmd("Refresh upcoming fixtures from TheSportsDB"),Append=Cmd("Append selected capture to both Odds databases…"),Verify=Cmd("Verify stored payload");
    readonly Button prev=Cmd("Previous"),next=Cmd("Next");
    readonly TextBlock auth=Text(),last=Text(),limits=Text(),notice=Text();
    readonly ListBox logs=new(){MaxHeight=145},rows=new(){MaxHeight=140};
    readonly TextBox detail=new(){IsReadOnly=true,FontFamily=new FontFamily("Consolas"),Height=106,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,HorizontalScrollBarVisibility=ScrollBarVisibility.Auto};
    readonly DispatcherTimer timer=new(){Interval=TimeSpan.FromSeconds(1)};
    readonly Dictionary<string,string> authState=new();
    DateTimeOffset? until;
    string cooldownStatus="",lastHash="";
    int offset,total;
    bool running;
    internal Task Pending{get;private set;}=Task.CompletedTask;
    internal JsonNode? View{get;private set;}
    internal string StatusLine=>notice.Text+" "+limits.Text;
    internal JsonNode? MirrorResult{get;private set;}
    static ComboBox Pick(params string[] labels){var c=new ComboBox{Margin=new Thickness(3),MinWidth=108};foreach(var label in labels)c.Items.Add(label);c.SelectedIndex=0;return c;}
    static TextBox Field(string value,string label){var t=new TextBox{Text=value,Width=170,MaxLength=90,Padding=new Thickness(5),Margin=new Thickness(3)};AutomationProperties.SetName(t,label);return t;}
    static TextBlock Text(string value="",int size=14)=>new(){Text=value,FontSize=size,TextWrapping=TextWrapping.Wrap,Margin=new Thickness(3),Foreground=new SolidColorBrush(Color.FromRgb(28,57,66))};
    static Button Cmd(string s)=>new(){Content=s,Padding=new Thickness(8,4,8,4),Margin=new Thickness(3)};
    static WrapPanel Row(params UIElement[] items){var w=new WrapPanel();foreach(var i in items)w.Children.Add(i);return w;}
    internal SportsEvidence(Window owner,IVault vault,Func<JsonObject,Task<JsonNode>> call,Action settings,Func<string,string,bool>? confirm=null){
        this.owner=owner;this.vault=vault;this.call=call;this.confirm=confirm??((t,s)=>AuthorityDialog.Ask(owner,t,s));
        var s=new StackPanel{Margin=new Thickness(13,6,13,8)};Content=s;VerticalScrollBarVisibility=ScrollBarVisibility.Auto;
        var title=Text("TheSportsDB · External football evidence",22);title.FontWeight=FontWeights.SemiBold;s.Children.Add(title);
        var keys=Cmd("Manage V2 key in Settings");keys.Click+=(_,_)=>{settings();authState.Clear();Auth();};
        s.Children.Add(Row(Tier,keys));s.Children.Add(auth);s.Children.Add(last);
        s.Children.Add(Row(Text("Lookup"),Kind,Query,Lookup));s.Children.Add(Row(Text("League ID"),League,Upcoming));
        s.Children.Add(Text("A request stores a private local evidence receipt. SQL import requires a separate confirmation."));
        s.Children.Add(limits);s.Children.Add(notice);AutomationProperties.SetLiveSetting(notice,AutomationLiveSetting.Polite);
        s.Children.Add(Text("Recent capture events",16));s.Children.Add(logs);s.Children.Add(Row(Verify,Append));s.Children.Add(detail);
        s.Children.Add(Text("External team and fixture observations",16));s.Children.Add(rows);s.Children.Add(Row(prev,next));
        notice.Text="Offline view · no provider request made.";Verify.IsEnabled=Append.IsEnabled=false;
        Tier.SelectionChanged+=(_,_)=>Auth();
        Lookup.Click+=(_,_)=>Launch(()=>Fetch(new[]{"team-name","team-id","event-name","event-id"}[Kind.SelectedIndex],Query.Text.Trim()));
        Upcoming.Click+=(_,_)=>Launch(()=>Fetch("upcoming",League.Text.Trim()));
        logs.SelectionChanged+=(_,_)=>{if(logs.SelectedItem is ListBoxItem {Tag:JsonNode item})SelectReceipt(item["receipt"]!.ToString(),item["status"]!.ToString()=="captured");};
        rows.SelectionChanged+=(_,_)=>{if(rows.SelectedItem is ListBoxItem {Tag:JsonNode item})SelectReceipt(item["receipt"]!.ToString(),true);};
        Verify.Click+=(_,_)=>Launch(async()=>{var r=await call(new(){["action"]="verify",["receipt"]=lastHash});detail.Text=Pretty(r);notice.Text=r["payload_verified"]?.GetValue<bool>()==true?"Receipt and stored payload SHA-256 verified.":"Capture log verified. No imported payload.";});
        Append.Click+=(_,_)=>Launch(async()=>{
            string id=lastHash;
            if(!this.confirm("Append TheSportsDB capture","Append this single external capture and its exact bytes to PostgreSQL and SQL Server?\n\nReceipt SHA-256\n"+id+"\n\nCreate the dedicated append-only external table if absent.")){notice.Text="SQL import declined. Local capture preserved.";return;}
            var r=await call(new(){["action"]="append",["receipt"]=id,["confirmation"]="append/"+id});MirrorResult=r;
            bool ok=r["pg"]?["receipt_sha256"]?.ToString()==id && r["ms"]?["receipt_sha256"]?.ToString()==id;
            detail.Text=Pretty(r);notice.Text=ok?"Identical capture verified in both databases.":"Partial or unavailable store. Review and retry this same receipt.";
        });
        prev.Click+=(_,_)=>Launch(async()=>{offset=Math.Max(offset-25,0);await Refresh();});
        next.Click+=(_,_)=>Launch(async()=>{offset+=25;await Refresh();});
        timer.Tick+=(_,_)=>Buttons();
        IsVisibleChanged+=(_,_)=>{if(IsVisible){Open();}else timer.Stop();};
        Auth();
    }
    void Auth(){if(auth==null)return;auth.Text=Tier.SelectedIndex==0?"V1 · public access. No personal key required.":"V2 · "+authState.GetValueOrDefault("V2","Untested. The saved TheSportsDB key is checked on request.");}
    internal void Open(){if(!running)Launch(Refresh);}
    void Launch(Func<Task> work){if(!running)Pending=Execute(work);}
    async Task Execute(Func<Task> work){
        running=true;IsEnabled=false;
        try{await work();}catch(Exception){notice.Text="TheSportsDB evidence unavailable. Local instruments remain available.";}
        finally{running=false;IsEnabled=true;Buttons();}
    }
    static string Pretty(JsonNode n)=>n.ToJsonString(new JsonSerializerOptions{WriteIndented=true});
    internal static string DescribeRow(JsonNode r)=>r["kind"]+"  ·  "+r["name"]+"  ·  "+(r["day"]??r["league"])+"  ·  "+r["source"]+"  ·  acquired "+r["acquired_utc"]+"  ·  "+r["receipt"];
    void SelectReceipt(string id,bool canImport){lastHash=id;Verify.IsEnabled=true;Append.IsEnabled=canImport;detail.Text="Receipt SHA-256   "+id;}
    void Buttons(){
        bool cooling=until.HasValue&&until.Value>DateTimeOffset.UtcNow;
        Lookup.IsEnabled=Upcoming.IsEnabled=!cooling;
        if(cooling){var sec=Math.Ceiling((until!.Value-DateTimeOffset.UtcNow).TotalSeconds);
            limits.Text=cooldownStatus+"   Wait until "+until.Value.UtcDateTime.ToString("u")+" ("+sec+" s).";if(IsVisible)timer.Start();}
        else{timer.Stop();limits.Text=until.HasValue?"Wait elapsed. A new request requires an operator click.":"";}
        prev.IsEnabled=offset>0;next.IsEnabled=offset+25<total;
    }
    async Task Refresh(){
        var v=await call(new(){["action"]="view",["offset"]=offset});if(v["events"] is not JsonArray list)throw new InvalidOperationException();
        View=v;total=v["total_rows"]!.GetValue<int>();var cool=v["cooldown"];
        until=DateTimeOffset.TryParse(cool?["wait_until"]?.ToString(),out var t)?t:null;
        cooldownStatus=cool?["status"]?.ToString()=="rate_limited"?"Rate limit reached – TheSportsDB temporarily unavailable. Using local data only.":"Provider requested a pause · using local data.";
        last.Text="Last successful capture (UTC)   "+(v["last_success"]?.ToString()??"None")+"     ·     Rate limits in last "+v["recent_count"]+" events   "+v["recent_rate_limits"];
        logs.Items.Clear();rows.Items.Clear();lastHash="";Verify.IsEnabled=Append.IsEnabled=false;
        foreach(var item in list){if(item==null)continue;logs.Items.Add(new ListBoxItem{Content=item["acquired_utc"]+"   "+item["tier"]+"   "+item["operation"]+"   ·   "+item["status"]+"   ·   HTTP "+(item["http_status"]?.ToString()??"—")+"   ·   new/updated "+item["imported"]+(item["retry_after"]==null?"":"   ·   Retry-After "+item["retry_after"]),Tag=item,ToolTip=item["url"]?.ToString()});}
        foreach(var item in v["rows"]!.AsArray()){if(item!=null)rows.Items.Add(new ListBoxItem{Content=DescribeRow(item),Tag=item,ToolTip=item["source_url"]?.ToString()});}
        if(logs.Items.Count>0)logs.SelectedIndex=0;Buttons();
    }
    async Task Fetch(string op,string q){
        string tier=Tier.SelectedIndex==0?"V1":"V2";
        var args=new JsonObject{["action"]="describe",["tier"]=tier,["operation"]=op,["query"]=q};
        var descriptor=await call(args);
        if(descriptor["url"]==null){notice.Text="Enter a valid team or event name, or a numeric provider ID.";return;}
        byte[]? key=null;
        try{
            if(tier=="V2"){
                key=vault.Read(Catalog.Get("sportsdb"),false);
                if(!Center.Valid(key)){authState["V2"]="No usable key · local data only.";Auth();notice.Text=auth.Text;return;}
                if(!confirm("Authorize TheSportsDB V2 request","TheSportsDB V2\nGET "+descriptor["url"]+"\n\nOperation: "+op+"\nPersonal key in the X-API-KEY header. Uses account quota; cost unknown — charges possible.\n\nProceed with this request and local capture?")){notice.Text="V2 request declined. Using local data only.";return;}
                args["confirmed"]=true;args["key"]=Encoding.ASCII.GetString(key!);
            }
            args["action"]="capture";
            var result=await call(args);string code=result["status"]?.ToString()??"unavailable";
            if(tier=="V2")authState["V2"]=code switch{"captured"=>"Last request accepted.","authentication_denied"=>"Authentication denied.","access_forbidden"=>"Access forbidden.",_=>"Authentication unverified · "+code};
            await Refresh();Auth();
            notice.Text=code switch{
                "rate_limited"=>"Rate limit reached – TheSportsDB temporarily unavailable. Using local data only.",
                "cooldown"=>"Request blocked by the saved wait period. Using local data only.",
                "captured"=>"Capture stored · "+result["imported"]+" new or updated observations · "+result["receipt"],
                "network_unavailable"=>"Network unavailable. Using local data only.","authentication_denied"=>"Authentication denied. Using local data only.",
                "access_forbidden"=>"Access forbidden for this account or tier. Using local data only.",
                _=>"TheSportsDB · "+code+" · no observations imported. Using local data only."};
        }finally{args.Remove("key");if(key!=null)CryptographicOperations.ZeroMemory(key);}
    }
}
