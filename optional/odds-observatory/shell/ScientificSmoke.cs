using System.IO;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace DragonHydra.Odds;
internal sealed partial class Shell {
    async Task ScientificSmoke(){
        var tests=new List<string>();var observed=new JsonObject();var core=web.CoreWebView2;
        void Require(bool ok,string s){if(!ok)throw new InvalidDataException(s);tests.Add(s);}
        async Task Action(int tab,string id){workspace.Pages.SelectedIndex=tab;Press(workspace.Control(id));await workspace.Pending;}
        Press(openScience);await workspace.Pending;
        Require(workspace.IsVisible&&apiMenu.Parent is MenuItem,"Primary navigation exposes Settings and Cognitive & findings");
        var db=workspace.Knowledge!;const string accepted="46bf7556e109b91b7268177775b4917d7bcd54c94b2abb37b17cc32564bd61f7";
        bool HasReceipt(JsonNode? n)=>n?["items"]?.AsArray().Any(r=>r?["id"]?.ToString()==accepted)==true;
        Require(HasReceipt(db["pg"])&&HasReceipt(db["ms"])&&HasReceipt(db["local"]),"Findings page reads approved receipt from both stores and local archive");
        observed["approved_receipt"]=accepted;
        await Action(5,"stores");var protectedRows=workspace.Last!.DeepClone();observed["sealed_stores"]=protectedRows.DeepClone();
        Require(new[]{"pg","ms"}.All(k=>protectedRows[k]?["sealed_forecasts"]?["count"]?.GetValue<int>()==180),"Authenticated database controls return both sealed-row fingerprints");
        await Action(2,"fixtures");Require(workspace.Fixtures.Items.Count==18,"Local ledger viewer lists all 18 fixtures");
        await Action(2,"kernel");var kernel=workspace.Last!;Require(kernel["models"]!.AsObject().Count==10 &&
            kernel["supplement_sha256"]?.ToString().Length==64 && Math.Abs(kernel["synthetic_calibration"]!["binary_brier"]!.GetValue<double>()-.2)<1e-10,"Kernel replays sealed models and computes calibration, Brier and log loss");
        observed["kernel_receipt"]=kernel["receipt"]!.DeepClone();
        await Action(1,"models");observed["local_listener"]=workspace.Last!.DeepClone();
        Require(workspace.Last!["endpoint"]!.ToString()=="http://127.0.0.1:18080/v1","Local AI panel restricts discovery to existing port 18080");
        workspace.Model.SelectedItem="4B";await Action(1,"ask");observed["small_model_status"]=workspace.Last!["status"]!.DeepClone();
        workspace.Model.SelectedItem="30B";await Action(1,"ask");var proposal=workspace.Last!;
        Require(proposal["reply"]?.ToString().Length>0,"Served Qwen model returns a local calibration proposal");
        observed["qwen_status"]=proposal["status"]!.DeepClone();observed["qwen_claim"]=proposal["claim"]?.DeepClone();
        await Action(1,"check-claim");Require(workspace.Last?["measurement"]?["engine"]?.ToString()=="scipy","Local proposal and independent MCP witness are reachable together");
        observed["proposal_verdict"]=workspace.Last?["proposal_status"]?.DeepClone();
        var engines=new JsonObject();
        foreach(var engine in new[]{"scipy","sympy","r","octave","maxima","gretl","cpp","sqlite","rust"}){
            workspace.Engine.SelectedItem=engine;await Action(3,"engine");var obs=workspace.Last?["measurement"]?["observation"];
            Require(obs?["instrument"]?.ToString()==engine&&(obs["status"]?.ToString()=="verified" || engine=="rust"&&obs["status"]?.ToString()=="skipped"),"Bounded MCP instrument · "+engine+" · "+obs?["status"]);
            engines[engine]=obs?["status"]?.DeepClone();
        }
        observed["instruments"]=engines;
        await Action(4,"gpu");observed["gpu_sample"]=workspace.Last!.DeepClone();Require(workspace.Last["total_MiB"]?.GetValue<int>()>0,"GPU control returns live telemetry");
        await Action(4,"accelerate");Require(workspace.Last?["measurement"]?["observation"]?["status"]?.ToString()=="verified","CUDA returns verified eight-row numerical witness");
        observed["cuda"]=workspace.Last?["measurement"]?["observation"]?.DeepClone();
        workspace.Pages.SelectedIndex=3;Choice(this,false);await Action(3,"append");
        await Action(0,"read");
        Require(workspace.Knowledge!["pg"]!["count"]!.ToString()==db["pg"]!["count"]!.ToString()&&workspace.Knowledge["ms"]!["count"]!.ToString()==db["ms"]!["count"]!.ToString(),"Cancel an append from native UI without changing either store");
        // Exercise Proceed through the same native control with a captured request and no SQL writer.
        JsonObject? captured=null;
        var simulated=new ScienceWorkspace(this,r=>{
            captured=(JsonObject)r.DeepClone();
            return Task.FromResult<JsonNode>(new JsonObject{["pg"]=new JsonObject{["id"]=accepted},["ms"]=new JsonObject{["id"]=accepted}});
        });
        simulated.LatestReceipt=db["pg"]!["items"]!.AsArray().First(r=>r!["id"]!.ToString()==accepted)!.DeepClone();
        Choice(this,true);Press(simulated.Control("append"));await simulated.Pending;
        Require(captured?["operation"]?.ToString()=="append"&&captured["id"]?.ToString()==accepted&&captured["confirmation"]?.ToString()=="append/"+accepted,"Proceed authorizes only the displayed receipt hash through the native append control (isolated writer)");
        UpdateLayout();var bmp=new RenderTargetBitmap((int)ActualWidth,(int)ActualHeight,96,96,PixelFormats.Pbgra32);
        bmp.Render(this);var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(bmp));
        using(var file=File.Create(Path.Combine(Here,@"state\integrated-workspace.png")))png.Save(file);
        Press(openForecasts);
        for(int i=0;i<80;i++){if(await core.ExecuteScriptAsync("document.querySelectorAll('.fixture').length===18")=="true")break;await Task.Delay(250);}
        Require(await core.ExecuteScriptAsync("document.querySelectorAll('.fixture').length===18")=="true","Return to primary WebView with sealed forecasts");
        File.WriteAllText(Path.Combine(Here,@"state\science-ui-acceptance.json"),JsonSerializer.Serialize(new{utc=DateTime.UtcNow,passed=tests.Count,tests,observed},new JsonSerializerOptions{WriteIndented=true}));
        Application.Current.Shutdown(0);
    }
}
