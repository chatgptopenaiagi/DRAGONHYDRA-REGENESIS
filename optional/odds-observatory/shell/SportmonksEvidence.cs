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
internal sealed class SportmonksEvidence : ScrollViewer {
    readonly IVault vault;
    readonly Func<JsonObject,Task<JsonNode>> invoke;
    readonly Func<string,string,bool> confirm;
    readonly Dictionary<string,Button> controls=new();
    readonly Dictionary<string,string> entities=new(){["leagues"]="League",["range"]="Fixture",["detail"]="Fixture",["odds"]="Odd"};
    readonly DispatcherTimer timer=new(){Interval=TimeSpan.FromSeconds(1)};
    readonly TextBlock status=Text(),auth=Text(),quota=Text(),recent=Text();
    readonly ListBox events=new(){MaxHeight=135};
    readonly TextBox details=new(){IsReadOnly=true,Height=138,FontFamily=new FontFamily("Consolas"),VerticalScrollBarVisibility=ScrollBarVisibility.Auto,HorizontalScrollBarVisibility=ScrollBarVisibility.Auto};
    readonly TextBox first=Field("Range start UTC",DateTime.UtcNow.Date.AddDays(-7).ToString("yyyy-MM-dd")),last=Field("Range end UTC",DateTime.UtcNow.ToString("yyyy-MM-dd")),page=Field("Page","1");
    internal readonly TextBox Fixture=Field("Sportmonks fixture ID","");
    readonly ComboBox populate=new(){Margin=new Thickness(4),HorizontalAlignment=HorizontalAlignment.Left};
    internal JsonNode? View{get;private set;}
    internal Task Pending{get;private set;}=Task.CompletedTask;
    string id="",previewId="";
    bool running;
    internal string StatusLine=>status.Text+" "+quota.Text+" "+auth.Text;
    internal Button Control(string k)=>controls[k];

    static TextBlock Text(string value="",int size=14)=>new(){Text=value,FontSize=size,Margin=new Thickness(4),TextWrapping=TextWrapping.Wrap,Foreground=new SolidColorBrush(Color.FromRgb(28,57,66))};
    static TextBox Field(string name,string value){var t=new TextBox{Text=value,Width=112,MaxLength=14,Margin=new Thickness(3),Padding=new Thickness(4)};AutomationProperties.SetName(t,name);return t;}
    static WrapPanel Row(params UIElement[] es){var s=new WrapPanel();foreach(var e in es)s.Children.Add(e);return s;}
    Button Button(string id,string label,Func<Task> run){var b=new Button{Content=label,Margin=new Thickness(3),Padding=new Thickness(9,4,9,4)};controls.Add(id,b);b.Click+=(_,_)=>Launch(run);return b;}
    internal SportmonksEvidence(IVault vault,Func<JsonObject,Task<JsonNode>> invoke,Func<string,string,bool> confirm,Action settings){
        this.vault=vault;this.invoke=invoke;this.confirm=confirm;VerticalScrollBarVisibility=ScrollBarVisibility.Auto;
        var s=new StackPanel{Margin=new Thickness(12,6,12,8)};Content=s;
        var title=Text("Sportmonks Football API V3",22);title.FontWeight=FontWeights.SemiBold;s.Children.Add(title);
        s.Children.Add(Text("Permanent Free Plan coverage: Danish Superliga and Scottish Premiership. Premier League Playground samples do not establish ongoing access."));
        s.Children.Add(Row(Button("keys","Manage Sportmonks token",()=>{settings();auth.Text="Token status untested after Settings.";return Task.CompletedTask;}),auth));
        s.Children.Add(recent);s.Children.Add(quota);auth.Text="Untested · saved token checked only on an explicit request.";
        s.Children.Add(Row(Button("leagues","Discover available leagues",()=>Fetch("leagues")),Text("Page"),page));
        s.Children.Add(Row(Text("From"),first,Text("Through"),last,Button("range","Retrieve fixtures by date range",()=>Fetch("range"))));populate.Items.Add("Automatic · population mode for ranges of 28 days or more");populate.Items.Add("Population mode · up to 1,000 per page, no includes");populate.Items.Add("Detailed mode · scores and participants, up to 50 per page");populate.SelectedIndex=0;s.Children.Add(populate);
        s.Children.Add(Text("Each click requests one page. Population mode is intended for large historical pulls. A later page needs a new confirmation."));
        s.Children.Add(Row(Text("Fixture ID"),Fixture,Button("detail","Retrieve scores and participants",()=>Fetch("detail")),Button("odds","Inspect odds availability",()=>Fetch("odds"))));
        s.Children.Add(status);AutomationProperties.SetLiveSetting(status,AutomationLiveSetting.Polite);
        s.Children.Add(Text("Capture events · local evidence",16));s.Children.Add(events);
        s.Children.Add(Row(Button("preview","Preview evidence import",Preview),Button("append","Authorize selected import…",Append)));
        s.Children.Add(details);status.Text="Local view · no Sportmonks request made.";
        events.SelectionChanged+=(_,_)=>{id=(events.SelectedItem as ListBoxItem)?.Tag as string??"";previewId="";details.Clear();Enable();};
        timer.Tick+=(_,_)=>Enable();
        IsVisibleChanged+=(_,_)=>{if(IsVisible)Launch(Refresh);else timer.Stop();};
        Enable();
    }
    void Launch(Func<Task> action){if(!running)Pending=Execute(action);}
    async Task Execute(Func<Task> action){
        running=true;IsEnabled=false;
        try{await action();}catch(Exception){status.Text="Sportmonks unavailable. Using local data only.";}
        finally{running=false;IsEnabled=true;Enable();}
    }
    void Enable(){
        if(!controls.ContainsKey("append"))return;
        var lines=new List<string>();bool waiting=false;
        foreach(var entity in entities.Values.Distinct()){
            var q=View?["quotas"]?[entity];
            bool blocked=DateTimeOffset.TryParse(q?["wait_until"]?.ToString(),out var t)&&t>DateTimeOffset.UtcNow;
            foreach(var pair in entities.Where(p=>p.Value==entity))controls[pair.Key].IsEnabled=!blocked;
            if(q==null)continue;
            var plans=q["observed_plans"]?.AsArray().Select(n=>n!.ToString()).ToArray()??[];
            string label=plans.Length==0?"plan unreported":string.Join(", ",plans);
            lines.Add(blocked?"Sportmonks quota exhausted for "+entity+" – resets in "+Math.Ceiling((t-DateTimeOffset.UtcNow).TotalSeconds)+" seconds. Using local data only.":
                entity+" · last reported remaining "+(q["remaining"]?.ToString()??"unknown")+" ("+label+") · "+q["acquired_utc"]);
            waiting|=blocked;
        }
        quota.Text=lines.Count==0?"Entity quotas · no provider observation":string.Join("\n",lines);
        if(waiting&&IsVisible)timer.Start();else timer.Stop();
        controls["preview"].IsEnabled=id!="";controls["append"].IsEnabled=previewId!=""&&previewId==id;
    }
    async Task Refresh(){
        var v=await invoke(new(){["action"]="view"});if(v["events"] is not JsonArray list)throw new InvalidOperationException();View=v;
        recent.Text="Last successful capture (UTC)   "+(v["last_success"]?.ToString()??"None");
        events.Items.Clear();id=previewId="";
        foreach(var r in list){if(r==null)continue;events.Items.Add(new ListBoxItem{Content=r["acquired_utc"]+"   "+r["operation"]+"   ·   "+r["status"]+"   ·   HTTP "+(r["http_status"]?.ToString()??"—")+"   ·   "+r["source_mode"],Tag=r["receipt"]!.ToString()});}
        if(events.Items.Count>0)events.SelectedIndex=0;Enable();
    }
    async Task Fetch(string op){
        if(!int.TryParse(page.Text,out var n)){status.Text="Enter a positive page number.";return;}
        bool large=DateOnly.TryParse(first.Text,out var begin)&&DateOnly.TryParse(last.Text,out var end)&&end.DayNumber-begin.DayNumber>=27;
        var options=new JsonObject{["page"]=n,["start"]=first.Text,["end"]=last.Text,["populate"]=populate.SelectedIndex==1||(populate.SelectedIndex==0&&large),["fixture"]=Fixture.Text.Trim()};
        var req=new JsonObject{["action"]="describe",["operation"]=op,["options"]=options};
        var descriptor=await invoke(req);
        if(descriptor["url"]==null){status.Text="Check the numeric ID, page or date range (1–100 days).";return;}
        byte[]? bytes=null;
        try{
            bytes=vault.Read(Catalog.Get("sportmonks"),false);
            if(!Center.Valid(bytes)){auth.Text="No usable Sportmonks token.";status.Text="Using local data only.";return;}
            string token=Encoding.ASCII.GetString(bytes!);
            if(descriptor["url"]!.ToString().Contains(token,StringComparison.Ordinal)){status.Text="Invalid request fields.";return;}
            if(!confirm("Authorize Sportmonks capture","Sportmonks Football API V3\nGET "+descriptor["url"]+"\n\nOperation: "+controls[op].Content+"\nOne page consumes account quota. Cost unknown — charges possible.\n\nProceed with this request and save the local capture?")){status.Text="Request declined. Using local data only.";return;}
            req["action"]="capture";req["key"]=token;req["confirmed"]=true;
            var r=await invoke(req);string code=r["status"]?.ToString()??"unavailable";await Refresh();
            auth.Text=code switch{"captured"=>"Last request accepted.","authentication_denied"=>"Authentication denied.","access_forbidden"=>"Account or plan access denied.",_=>"Authentication unverified · "+code};
            status.Text=(code=="captured"?"Captured "+r["imported"]+" new or updated observations · "+r["receipt"]:"Sportmonks · "+code+" · using local data only.")+
                (r["has_more"]?.GetValue<bool>()==true?" More pages available; enter the next page to request it.":"");
        }finally{req.Remove("key");if(bytes!=null)CryptographicOperations.ZeroMemory(bytes);}
    }
    internal async Task ReviewReceipt(string receipt){
        await Pending;
        Launch(async()=>{
            await Refresh();
            var match=events.Items.OfType<ListBoxItem>().FirstOrDefault(i=>Equals(i.Tag,receipt));
            if(match!=null)events.SelectedItem=match;else events.UnselectAll();
            id=receipt;await Preview();
        });
        await Pending;
    }
    async Task Preview(){
        var r=await invoke(new(){["action"]="preview",["receipt"]=id});
        if(r["capture"]==null)throw new InvalidOperationException();
        details.Text="SHA-256   "+id+"\n"+r["capture"]!.ToJsonString(new JsonSerializerOptions{WriteIndented=true})+
            "\n\nRaw payload"+(r["preview_truncated"]?.GetValue<bool>()==true?" (first 12,000 bytes)":"")+"\n"+r["raw_preview"];
        bool hashOnly=r["hash_only_event"]?.GetValue<bool>()==true;
        previewId=hashOnly || r["payload_verified"]?.GetValue<bool>()==true&&r["capture"]!["status"]?.ToString()=="captured"?id:"";
        status.Text=previewId==""?"Event reviewed. No eligible import.":hashOnly?"Verified event receipt. Only the response hash is retained. No observations imported.":"Payload hash verified. Review the evidence before authorizing an import.";Enable();
    }
    async Task Append(){
        if(previewId==""||id!=previewId)return;
        if(!confirm("Append Sportmonks evidence","Append this previewed capture to both dedicated Odds databases?\n\nReceipt SHA-256\n"+id+"\n\nThe external capture table is append-only.")){status.Text="Import declined. Local capture preserved.";return;}
        var r=await invoke(new(){["action"]="append",["receipt"]=id,["confirmation"]="append/"+id});details.Text=r.ToJsonString(new JsonSerializerOptions{WriteIndented=true});
        status.Text=r["pg"]?["receipt_sha256"]?.ToString()==id&&r["ms"]?["receipt_sha256"]?.ToString()==id?"Both stores verified the same capture.":"Partial or unavailable store. Retry the same previewed receipt.";
    }
}
