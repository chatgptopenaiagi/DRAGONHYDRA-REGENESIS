using System.IO;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;
using Regenesis.Center;
namespace DragonHydra.Odds;
internal sealed partial class Shell {
    async Task SportsSmoke(){
        var tests=new List<string>();
        void Must(bool ok,string s){if(!ok)throw new InvalidDataException(s);tests.Add(s);}
        var p=Catalog.Get("sportsdb");var v=isolatedVault!;
        int Count()=>sports.View!["recent_count"]!.GetValue<int>();
        async Task Lookup(string name){sports.Query.Text=name;Press(sports.Lookup);await sports.Pending;}
        try{
            Press(openScience);await workspace.Pending;
            var tab=workspace.Pages.Items.Cast<TabItem>().Single(t=>Equals(t.Header,"External data sources"));
            workspace.Pages.SelectedItem=tab;UpdateLayout();await System.Windows.Threading.Dispatcher.Yield(System.Windows.Threading.DispatcherPriority.ApplicationIdle);await sports.Pending;
            Must(sports.IsVisible && Count()==0,"Optional source opens in offline view without a request");
            await Lookup("Example");Must(Count()==1 && sports.View!["total_rows"]!.GetValue<int>()==1,"Public V1 lookup stores a timestamped capture and normalized observation");
            Press(sports.Verify);await sports.Pending;Must(sports.StatusLine.Contains("SHA-256 verified"),"Re-verify raw payload from the native controls");
            sports.Tier.SelectedIndex=1;await Lookup("Example");Must(Count()==1&&sports.StatusLine.Contains("No usable key"),"V2 missing key blocks network");
            providers.Save(p,"fixture-sports-only");sportsProceed=false;await Lookup("Example");Must(Count()==1&&sports.StatusLine.Contains("declined"),"V2 decline produces zero requests");
            sportsProceed=true;await Lookup("Example");Must(Count()==2&&sports.View!["total_rows"]!.GetValue<int>()==1,"V2 Proceed uses isolated vault and deduplicates the same observation");
            providers.Remove(p);await Lookup("Example");Must(Count()==2,"Removing V2 key blocks subsequent calls");
            sports.Tier.SelectedIndex=0;await Lookup("Limited");
            var limited=sports.View!["events"]![0]!;
            Must(sports.StatusLine.Contains("Rate limit reached")&&!sports.Lookup.IsEnabled&&!sports.Upcoming.IsEnabled,"Simulated 429 disables both operator actions");
            Must(limited["http_status"]!.GetValue<int>()==429&&limited["raw_sha256"]!.ToString().Length==64&&limited["imported"]!.GetValue<int>()==0&&limited["retry_after"]!.ToString()=="4 seconds","Rate-limit event includes body hash, clock, Retry-After and zero imports");
            workspace.Pages.SelectedIndex=2;Press(workspace.Control("read-external"));await workspace.Pending;
            Press(workspace.Control("fixtures"));await workspace.Pending;
            Must(workspace.ForecastData!["ledger"]!["model_records"]!.GetValue<int>()==180,"Sealed fixture and external observation controls work while rate-limited");
            workspace.Pages.SelectedItem=tab;UpdateLayout();await System.Windows.Threading.Dispatcher.Yield(System.Windows.Threading.DispatcherPriority.ApplicationIdle);await sports.Pending;await Task.Delay(4800);
            Must(Count()==3&&sports.Lookup.IsEnabled,"Elapsed cooldown does not trigger a retry");
            await Lookup("Offline");Must(Count()==4&&sports.StatusLine.Contains("Network unavailable"),"Explicit later attempt records separate offline status");
            Press(sports.Verify);await sports.Pending;
            var result=new {checks=tests.Count,tests,events=sports.View!["events"],recent_rate_limits=sports.View["recent_rate_limits"],provider_network_calls=0};
            File.WriteAllText(Path.Combine(Here,@"state\sportsdb-ui-acceptance.json"),JsonSerializer.Serialize(result,new JsonSerializerOptions{WriteIndented=true}));
        }finally{v.Delete(p,true);v.Delete(p,false);}
        Application.Current.Shutdown(0);
    }
}
