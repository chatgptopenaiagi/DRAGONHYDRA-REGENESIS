using System.IO;
using System.Text.Json.Nodes;
using Microsoft.Web.WebView2.Core;
namespace DragonHydra.Odds;
internal sealed partial class Shell {
    async Task WaitForHistory(string predicate){
        for(int i=0;i<160;i++){
            try{if(await web.CoreWebView2.ExecuteScriptAsync(predicate)=="true")return;}
            catch(InvalidOperationException){}
            await Task.Delay(200);
        }
        var status=await web.CoreWebView2.ExecuteScriptAsync("document.querySelector('#status')?.textContent");
        throw new InvalidDataException("Historical view did not become ready. "+status);
    }
    async Task HistoricalSmoke(){
        var core=web.CoreWebView2;
        await core.ExecuteScriptAsync("document.querySelector('#historyLink').click()");
        await WaitForHistory("document.querySelector('#rawMatch')?.disabled===false && document.querySelectorAll('#results tbody tr').length>0 && document.querySelector('#status')?.textContent.includes('loaded')");
        var result=new JsonObject();
        async Task Record(string name,string expr){result[name]=JsonNode.Parse(await core.ExecuteScriptAsync(expr));}
        await Record("cohort","[document.querySelector('#country').value,document.querySelector('#division').value,document.querySelector('#season').selectedOptions[0].text,document.querySelector('#summary').textContent]");
        await Record("match_rows","document.querySelectorAll('#results tbody tr').length");
        await Record("quote_sources","document.querySelectorAll('#odds tbody tr').length");
        await Record("heat_cells","document.querySelectorAll('#heat .cell').length");
        if(result["quote_sources"]!.GetValue<int>()<1||result["heat_cells"]!.GetValue<int>()!=36)throw new InvalidDataException("Missing market or score cells");
        using(var f=File.Create(Path.Combine(Here,@"state\historical-observatory.png")))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
        await core.ExecuteScriptAsync("document.querySelector('#next').click()");
        await WaitForHistory("document.querySelector('#paging').textContent.startsWith('2 /')");
        await core.ExecuteScriptAsync("document.querySelector('[data-view=teams]').click()");
        await WaitForHistory("document.querySelectorAll('#teamGames tbody tr').length>0");
        await Record("team_matches","document.querySelectorAll('#teamGames tbody tr').length");
        await core.ExecuteScriptAsync("document.querySelector('[data-view=sources]').click()");
        await WaitForHistory("document.querySelectorAll('#records tbody tr').length>0");
        await Record("selectable_sources","document.querySelector('#source').options.length");
        await core.ExecuteScriptAsync("document.querySelector('#records tbody button').click()");
        await WaitForHistory("document.querySelector('#dialog').open && document.querySelectorAll('#values tbody tr').length>0");
        await core.ExecuteScriptAsync("document.querySelector('#close').click();document.querySelector('[data-view=research]').click()");
        await WaitForHistory("document.querySelectorAll('#metrics tbody tr').length===7 && document.querySelectorAll('#witness tbody tr').length===4");
        await core.ExecuteScriptAsync("document.querySelector('#import').click()");
        await WaitForHistory("document.querySelector('#status').textContent.includes('Already imported')");
        await Record("import","document.querySelector('#status').textContent");
        File.WriteAllText(Path.Combine(Here,@"state\historical-ui.json"),result.ToJsonString());
    }
}
