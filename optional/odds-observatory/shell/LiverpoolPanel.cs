using System.Globalization;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;

namespace DragonHydra.Odds;
internal sealed class LiverpoolPanel : ScrollViewer {
    readonly Func<JsonObject,Task<JsonNode>> invoke;
    readonly StackPanel content=new(){Margin=new Thickness(18)}, cards=new();
    readonly WrapPanel retry=new();
    readonly Dictionary<string,CheckBox> selectors=new();
    readonly Dictionary<string,Button> actions=new();
    readonly DatePicker start=new(){SelectedDate=DateTime.UtcNow.Date};
    readonly TextBox days=new(){Text="14",Width=42},page=new(){Text="1",Width=42};
    readonly TextBlock status=Label("Local mode · choose an action."),meta=Label("");
    static readonly string[] sides=["home","draw","away"];
    static readonly Dictionary<string,string> labels=new(){["participants"]="Fixtures and participants",["scores"]="Scores",["odds"]="Bookmaker odds",["predictions"]="Sportmonks predictions",["xg"]="Expected goals (xG)"};
    internal Task Pending{get;private set;}=Task.CompletedTask;
    internal JsonNode? Last{get;private set;}
    internal Button ActionButton(string name)=>actions[name];
    internal Button RetryButton=>retry.Children.OfType<Button>().First();
    internal void Select(string key,bool value)=>selectors[key].IsChecked=value;
    internal string StatusLine=>status.Text+" "+meta.Text;
    internal int CardCount=>cards.Children.Count;

    static TextBlock Label(string s,int size=14)=>new(){Text=s,FontSize=size,TextWrapping=TextWrapping.Wrap,Margin=new Thickness(4),Foreground=new SolidColorBrush(Color.FromRgb(22,46,61))};
    static string Value(JsonNode? n)=>n?.ToString()??"—";
    static Button MakeButton(string title,Action click){
        var b=new Button{Content=title,Padding=new Thickness(12,5,12,5),Margin=new Thickness(4)};
        b.Click+=(_,_)=>click();return b;
    }
    void AddButton(Panel panel,string key,string text,Action click){var b=MakeButton(text,click);actions[key]=b;panel.Children.Add(b);}
    internal LiverpoolPanel(Func<JsonObject,Task<JsonNode>> invoke,Action<string> review){
        this.invoke=invoke;Content=content;VerticalScrollBarVisibility=ScrollBarVisibility.Auto;
        content.Children.Add(Label("Liverpool · Odds & Predictions",23));
        content.Children.Add(Label("External hypotheses from Sportmonks Football V3 · Team 8"));
        content.Children.Add(Label("Free Plan leagues: Danish Superliga and Scottish Premiership. Liverpool coverage requires a suitable plan. Predictions, xG and Premium Odds are add-ons. Standard odds depend on league and plan coverage."));
        var fields=new WrapPanel();content.Children.Add(fields);
        foreach(var (name,field) in new (string,FrameworkElement)[]{("Start date (UTC)",start),("Days (1–31)",days),("Page",page)}){
            fields.Children.Add(Label(name));AutomationProperties.SetName(field,name);fields.Children.Add(field);}
        var choices=new WrapPanel();content.Children.Add(choices);
        foreach(var (key,title) in labels){var cb=new CheckBox{Content=title,Margin=new Thickness(5),IsChecked=false};selectors[key]=cb;choices.Children.Add(cb);}
        content.Children.Add(Label("Fixture IDs and kickoff times come from the base endpoint. Select the additional data to request."));
        var commands=new WrapPanel();content.Children.Add(commands);
        AddButton(commands,"request","Review one Sportmonks request…",()=>Run(Current()));
        AddButton(commands,"latest","Open last local capture",()=>Run(new(){["action"]="latest"}));
        AddButton(commands,"sample","View offline example",()=>Run(new(){["action"]="sample"}));
        AddButton(commands,"review","Review latest event for SQL import",()=>{if(Last?["receipt"] is {} h)review(h.ToString());});
        actions["review"].IsEnabled=false;
        AutomationProperties.SetLiveSetting(status,AutomationLiveSetting.Polite);
        content.Children.Add(status);content.Children.Add(retry);content.Children.Add(meta);content.Children.Add(cards);
    }
    JsonObject? Current(){
        if(start.SelectedDate is not DateTime d||!int.TryParse(days.Text,out int n)||n<1||n>31||!int.TryParse(page.Text,out int p)||p<1||p>10000){
            status.Text="Enter a UTC start date, 1–31 days and a positive page number (up to 10,000).";return null;}
        return new(){["action"]="request",["start"]=d.ToString("yyyy-MM-dd",CultureInfo.InvariantCulture),["days"]=n,["page"]=p,
            ["categories"]=new JsonArray(selectors.Where(c=>c.Value.IsChecked==true).Select(c=>(JsonNode?)JsonValue.Create(c.Key)).ToArray())};
    }
    void Run(JsonObject? req){if(req!=null&&IsEnabled)Pending=Execute(req);}
    async Task Execute(JsonObject req){
        IsEnabled=false;retry.Children.Clear();status.Text="Opening instrument…";
        try{
            var data=await invoke(req);Last=data;
            actions["review"].IsEnabled=data["receipt"]!=null && req["action"]?.ToString()!="sample";
            string state=Value(data["status"]);
            if(state!="captured"){
                status.Text=state switch{
                    "access_forbidden"=>"HTTP 403 · Sportmonks refused the entire fixture page. League access or a selected include may be restricted.",
                    "missing_key" or "credential_unavailable"=>"Sportmonks token unavailable. Local mode.",
                    "declined"=>"Request declined. Local mode.",
                    "cooldown" or "rate_limited"=>"Sportmonks Fixture quota exhausted · retry manually after "+Value(data["wait_until"]),
                    "no_capture"=>"No successful Liverpool capture saved on this computer.",
                    _=>"Sportmonks · "+state+". Local mode."};
                if(data["receipt"]!=null)status.Text+="\nEvidence "+data["receipt"]+" · "+data["acquired_utc"]+" · remaining "+Value(data["remaining"]);
                if(state=="access_forbidden" && !(DateTimeOffset.TryParse(data["wait_until"]?.ToString(),out var reset)&&reset>DateTimeOffset.UtcNow) && req["categories"] is JsonArray selected){
                    status.Text+="\n"+Value(data["restriction"]?["basis"]);
                    foreach(var node in data["restriction"]?["candidates"]?.AsArray()??new JsonArray()){
                        string k=node!.ToString();if(!labels.ContainsKey(k)||!selected.Any(x=>x?.ToString()==k))continue;
                        retry.Children.Add(MakeButton("Review retry without "+labels[k],()=>{
                            var reduced=req.DeepClone().AsObject();
                            var kept=selected.Where(x=>x?.ToString()!=k).Select(x=>x!.DeepClone()).ToArray();
                            reduced["categories"]=new JsonArray(kept);
                            start.SelectedDate=DateTime.ParseExact(Value(req["start"]),"yyyy-MM-dd",CultureInfo.InvariantCulture);
                            days.Text=Value(req["days"]);page.Text=Value(req["page"]);
                            foreach(var s in selectors)s.Value.IsChecked=kept.Any(x=>x.ToString()==s.Key);
                            Run(reduced);
                        }));
                    }
                }
                if(state=="access_forbidden" && data["wait_until"]!=null)status.Text+="\nEntity cooldown until "+data["wait_until"]+".";
                if(cards.Children.Count>0)status.Text+="\nPrevious display retained below.";
                return;
            }
            cards.Children.Clear();var rows=data["rows"]!.AsArray();
            status.Text=Value(data["source_mode"])+" · "+rows.Count+" fixture(s) on this page"+(data["more_pages"]?.GetValue<bool>()==true?" · further pages available":"");
            meta.Text="Acquired UTC "+data["acquired_utc"]+"   |   "+data["entity"]+" quota remaining "+Value(data["remaining"])+
                "   |   reset "+Value(data["resets_in_seconds"])+" s\nPlan as reported: "+string.Join(", ",data["plans"]!.AsArray().Select(Value))+
                "\nReceipt SHA-256 "+data["receipt"]+"\nPayload SHA-256 "+data["raw_sha256"]+"\n"+data["url"];
            if(rows.Count==0)cards.Children.Add(Label("No eligible fixture rows on this page."));
            foreach(var r in rows)if(r!=null)RenderRow(r);
        }catch(Exception){status.Text="Local instrument unavailable. The sealed viewer remains accessible.";}
        finally{IsEnabled=true;}
    }
    void RenderRow(JsonNode r){
        var stack=new StackPanel();
        cards.Children.Add(new Border{BorderBrush=Brushes.LightSlateGray,BorderThickness=new Thickness(1),CornerRadius=new CornerRadius(8),Padding=new Thickness(12),Margin=new Thickness(4,8,4,0),Child=stack});
        stack.Children.Add(Label(r["home"]!=null&&r["away"]!=null?r["home"]+"  ·  "+r["away"]:"Fixture "+r["id"]+" · participant identities unavailable",18));
        string kick=Value(r["kickoff_utc"]);
        stack.Children.Add(Label("Kickoff UTC "+kick+(DateTimeOffset.TryParse(kick,out var t)?"   |   Local "+t.ToLocalTime().ToString("yyyy-MM-dd HH:mm zzz"):"")+"   |   Fixture "+r["id"]));
        var m=r["market"]!;
        var grid=new System.Windows.Controls.Primitives.UniformGrid{Columns=3};stack.Children.Add(grid);
        foreach(string side in sides){
            var best=m["best"]?[side];var price=Label(side.ToUpperInvariant()+"   "+Value(best?["decimal"]),17);price.FontWeight=FontWeights.SemiBold;
            var col=new StackPanel();grid.Children.Add(col);col.Children.Add(price);
            col.Children.Add(Label("Bookmaker "+Value(best?["bookmaker_id"])+"\nProvider hypothesis "+(m["provider_percent"]?[side] is {} p?p+"%":"—")));
        }
        var detail=new StackPanel();
        foreach(var quote in m["prices"]!.AsArray())detail.Children.Add(Label("Bookmaker "+quote!["bookmaker_id"]+" · "+quote["outcome"]+"  "+quote["decimal"]+" · updated UTC "+Value(quote["updated_utc"])));
        detail.Children.Add(Label("Prediction updated UTC "+Value(m["prediction_updated_utc"])+"\nCURRENT score (home / away) "+Value(r["home_goals"])+" / "+Value(r["away_goals"])+
            "   |   Expected goals "+Value(r["expected_goals"]?["home"])+" / "+Value(r["expected_goals"]?["away"])));
        var compare=r["comparison"]!;stack.Children.Add(Label(Value(compare["status"])));
        if(compare["models"] is JsonObject models){
            detail.Children.Add(Label("Sealed receipt "+compare["receipt"]+" · cutoff UTC "+compare["cutoff"]));
            foreach(var (model,val) in models)detail.Children.Add(Label(model+" · local % (H/D/A) "+string.Join(" / ",sides.Select(k=>Value(val?["local_percent"]?[k])))+
                " · provider minus local (pp) "+string.Join(" / ",sides.Select(k=>Value(val?["external_minus_local_pp"]?[k])))));
            detail.Children.Add(Label("Independent SciPy score-grid checks: "+compare["scipy"]?.ToJsonString()));
        }
        stack.Children.Add(new Expander{Header="Bookmaker quotes, scores and verification",Content=detail,Margin=new Thickness(4)});
    }
}
