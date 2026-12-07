using System.Diagnostics;
using System.IO;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using Microsoft.Web.WebView2.Core;
namespace DragonHydra.Odds;
internal sealed partial class Shell {
    static async Task<JsonNode> Operation(string[] args,string? input,CancellationToken token){
        using var p=Process.Start(args.SequenceEqual(new[]{"liverpool"})?PythonCall("sportmonks_window_client.py"):args.SequenceEqual(new[]{"history-import"})?PythonCall(@"historical\entry.py"):args.SequenceEqual(new[]{"monks"})?PythonCall("sportmonks_action.py"):args.SequenceEqual(new[]{"monks-fixture"})?PythonCall("sportmonks_smoke_worker.py"):args.SequenceEqual(new[]{"sports"})?PythonCall("sportsdb_action.py"):args.SequenceEqual(new[]{"sports-fixture"})?PythonCall("sportsdb_smoke_worker.py"):args.SequenceEqual(new[]{"workspace"})?PythonCall("science_workspace.py"):PythonCall("operations.py",args))??throw new IOException("Laboratory bridge unavailable");
        using var timeout=CancellationTokenSource.CreateLinkedTokenSource(token);timeout.CancelAfter(TimeSpan.FromMinutes(args[0]=="history-import"?45:4));
        using var cancel=timeout.Token.Register(()=>{try{if(!p.HasExited)p.Kill(true);}catch(InvalidOperationException){}});
        var output=p.StandardOutput.ReadToEndAsync(timeout.Token);var error=p.StandardError.ReadToEndAsync(timeout.Token);
        if(input!=null)await p.StandardInput.WriteAsync(input);p.StandardInput.Close();await p.WaitForExitAsync(timeout.Token);
        if(p.ExitCode!=0)throw new IOException((await error).Split('\n',StringSplitOptions.RemoveEmptyEntries).LastOrDefault()?.Trim()??"Local operation failed");
        return JsonNode.Parse(await output)??throw new InvalidDataException("Missing laboratory response");
    }
    void Send(object value){if(!closing)web.CoreWebView2.PostWebMessageAsJson(JsonSerializer.Serialize(value));}
    async Task Message(string json){
        if(busy){Send(new{error="Local operation in progress."});return;}busy=true;
        try{
            if(json.Length>180000)throw new ArgumentException("Request exceeds limit");var req=JsonNode.Parse(json)!.AsObject();string t=req["type"]!.ToString(),h=req["receipt"]?.ToString()??"";
            if((t is "verify" or "queue" or "export" or "import") && (h.Length!=64||h.Any(c=>!char.IsAsciiHexDigit(c))))throw new ArgumentException("Select a sealed fixture.");
            if(t is "verify" or "import"){
                string note=t=="verify"?"Run the registered fixture witnesses and append the verification receipt to PostgreSQL and SQL Server?":"Import the validated fixture CSV into both dedicated databases? Existing sealed rows must match exactly.";
                if(MessageBox.Show(this,note+"\n\nForecast receipt\n"+h,Title,MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)!=MessageBoxResult.Yes){Send(new{type="cancelled",message="Cancelled by operator."});return;}}
            if(t=="center"||t=="commander"){var p=PythonCall(Path.Combine(Root,t=="center"?@"research\fusion\entry.py":@"research\commander\command.py"),"gui");p.RedirectStandardInput=p.RedirectStandardOutput=p.RedirectStandardError=false;Process.Start(p)?.Dispose();Send(new{type=t,message=t=="center"?"Opened the Scientific Instrument Center.":"Opened Engineering Commander."});return;}
            if(t=="offline-ledger"){body.Visibility=Visibility.Collapsed;workspace.Visibility=Visibility.Visible;workspace.OfflineLedger();return;}
            if(t=="history-import"){
                var preview=await Operation(["workspace"],"""{"operation":"history-preview"}""",lifetime.Token);
                if(preview["current"]?.GetValue<bool>()==true){Send(new{type=t,message="Already imported · "+preview["matches"]+" unique matches"});return;}
                if(!AuthorityDialog.Ask(this,"Import historical observations","Import the new historical edition into both dedicated Odds databases?")){Send(new{type=t,message="Import declined."});return;}
                var receipt=await Operation(["history-import"],null,lifetime.Token);Send(new{type=t,message=receipt["status"]+" · "+receipt["matches"]+" unique matches"});return;}
            string pub=req["publication"]?.ToString()??"";
            if(t=="interpret"){
                var flags=await Operation(["gate-context",h,pub],null,lifetime.Token);
                string answer=await providers.Interpret(flags["entropy_block"]!.GetValue<bool>(),flags["tv_block"]!.GetValue<bool>(),
                    c=>AuthorityDialog.Ask(this,"Authorize cloud interpretation",c.Disclosure),
                    async()=>(await Operation(["interpret",h,pub],null,lifetime.Token))["message"]!.GetValue<string>(),lifetime.Token);
                workspace.SetGate(answer);UpdateRoute();Send(new{type=t,message=answer});return;
            }
            string[] args=t switch{"verify"=>["verify",h,pub,"--confirmed"],"import"=>["import",h,pub,"--confirmed"],"export"=>["export",h,pub],"requests"=>["requests"],"replay"=>["replay"],"queue"=>["queue",h,req["ability"]!.ToString(),req["model"]!.ToString()],_=>throw new ArgumentException("Unregistered action")};
            var r=await Operation(args,t=="import"?req["csv"]!.ToString():null,lifetime.Token);
            if(t=="export")Send(new{type=t,title="Sealed comparison exported",body=r["csv"]+"\n"+r["receipt"]+"\nSHA-256  "+r["sha256"],message="Exported reproducible CSV and JSON receipt."});
            else if(t=="requests")Send(new{type=t,title="Commander requests",body=r.AsArray().Count>0?r.ToJsonString(new JsonSerializerOptions{WriteIndented=true}):"No pending instrument requests."});
            else Send(new{type=t,message=t switch{"verify"=>"MCP verification committed and matched in both SQL stores.","import"=>"Validated fixture imported in both stores.","queue"=>"Commander request queued for human review.","replay"=>"Ledger replay verified "+r["model_records"]+" model records.",_=>"Complete."}});
        }catch(Exception ex){Send(new{error=ex.Message});}finally{busy=false;}
    }
    async Task Smoke(){
        var core=web.CoreWebView2;for(int i=0;i<110;i++){await Task.Delay(250);if(await core.ExecuteScriptAsync("document.querySelectorAll('#fixtureList button').length>0")=="true")break;}
        var check=await core.ExecuteScriptAsync("""
            (() => {
                const q=s=>document.querySelector(s), all=s=>[...document.querySelectorAll(s)];
                if (!q('#modelRows tr')) return {error:document.body.innerText.slice(-350)};
                const fixtures=all('.fixture').length;
                q('#retained').click();
                const retained=all('.fixture').length, retainedText=q('#decisionText').textContent;
                q('#retained').click();
                all('.fixture').find(b=>b.innerText.includes('Abstain')).click();
                const abstain=q('#decisionText').textContent;
                q('[data-tab=instruments]').click();
                const cards=all('.card').length;
                q('[data-tab=models]').click();
                all('.fixture').find(b=>b.innerText.includes('Hamburger SV') && b.innerText.includes('FC Schalke 04')).click();
                q('tr[data-key=static_poisson]').click();
                return {fixtures,retained,cards,abstain,retainedText,models:all('#modelRows tr').length,
                    heatCells:all('#heat .cell').length,leading:q('#leading').textContent,seed:q('#config').textContent,
                    reliability:q('#calibration .reliability')!==null,sparkline:q('#calibration .spark')!==null,
                    sql:q('#ledger').textContent,viewport:[innerWidth,innerHeight]};
            })()
            """);
        var row=JsonNode.Parse(check)!.AsObject();
        for(int i=0;i<40;i++){
            await Task.Delay(150);
            if(await core.ExecuteScriptAsync("document.querySelector('#mcp').textContent.includes('MCP receipt')")=="true")break;
        }
        row["auditStatus"]=JsonNode.Parse(await core.ExecuteScriptAsync("document.querySelector('#mcp').textContent"));
        row["sqlStatus"]=JsonNode.Parse(await core.ExecuteScriptAsync("document.querySelector('#message').textContent"));
        File.WriteAllText(Path.Combine(Here,@"state\ui-smoke.json"),row.ToJsonString());
        if(row["fixtures"]==null||row["cards"]?.GetValue<int>()!=14||row["heatCells"]?.GetValue<int>()!=36||row["models"]?.GetValue<int>()!=11
            ||row["abstain"]?.ToString().StartsWith("Abstain")!=true||row["retainedText"]?.ToString().Contains("retained")!=true
            ||row["auditStatus"]?.ToString().Contains("MCP receipt")!=true||row["sqlStatus"]?.ToString().Contains("Verified SQL publication")!=true
            ||row["reliability"]?.GetValue<bool>()!=true||row["sparkline"]?.GetValue<bool>()!=true)throw new InvalidDataException(row.ToJsonString());
        using(var f=File.Create(Path.Combine(Here,@"state\observatory.png")))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
        if(File.Exists(Path.Combine(Here,@"state\historical\active.json")))await HistoricalSmoke();
        Application.Current.Shutdown(0);
    }
}
