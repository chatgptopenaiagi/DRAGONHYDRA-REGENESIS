using System.IO;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Threading;
using Regenesis.Center;
namespace DragonHydra.Odds;
internal sealed partial class Shell {
    async Task MonksSmoke(){
        var tests=new List<string>();var p=Catalog.Get("sportmonks");var v=isolatedVault!;
        void Must(bool ok,string s){if(!ok)throw new InvalidDataException(s);tests.Add(s);}
        async Task Hit(string op){Press(monks.Control(op));await monks.Pending;}
        try{
            Press(openScience);await workspace.Pending;
            workspace.Pages.SelectedItem=workspace.Pages.Items.Cast<TabItem>().Single(t=>Equals(t.Header,"External data sources"));
            sources.SelectedIndex=1;UpdateLayout();await Dispatcher.Yield(DispatcherPriority.ApplicationIdle);await monks.Pending;
            Must(monks.IsVisible&&monks.View!["recent_count"]!.GetValue<int>()==0,"Independent Sportmonks section opens offline");
            await Hit("leagues");Must(monks.StatusLine.Contains("No usable")&&monks.View!["recent_count"]!.GetValue<int>()==0,"Missing token sends zero requests");
            providers.Save(p,"fixture-monks-only");sportsProceed=false;await Hit("leagues");Must(monks.StatusLine.Contains("declined"),"Operator can decline a quota-consuming page");
            sportsProceed=true;monks.Fixture.Text="99120001";await Hit("detail");
            var good=monks.View!["events"]![0]!;string id=good["receipt"]!.ToString();
            Must(good["source_mode"]!.ToString().StartsWith("synthetic")&&good["remaining"]!.GetValue<int>()==117&&monks.View["total_rows"]!.GetValue<int>()==1,"Capture normalized a labeled synthetic fixture with measured quota");
            Must(!monks.Control("append").IsEnabled,"Import unavailable before preview");
            await Hit("preview");Must(monks.Control("append").IsEnabled,"Verified payload preview enables receipt-scoped import");
            sportsProceed=false;await Hit("append");Must(monks.StatusLine.Contains("declined"),"Declined preview leaves SQL untouched");
            sportsProceed=true;await Hit("append");Must(monks.StatusLine.Contains("Both stores verified"),"Confirmed import dispatches matching receipt to both isolated writer targets");
            monks.Fixture.Text="99120002";await Hit("detail");var rate=monks.View!["events"]![0]!;
            Must(rate["http_status"]!.GetValue<int>()==429&&rate["imported"]!.GetValue<int>()==0&&rate["raw_sha256"]!.ToString().Length==64,"429 retained as zero-import evidence with a response hash");
            Must(!monks.Control("range").IsEnabled&&monks.Control("leagues").IsEnabled&&monks.StatusLine.Contains("Sportmonks quota exhausted for Fixture"),"Both fixture routes blocked; league entity remains available");
            await Hit("leagues");Must(monks.View!["quotas"]!["League"]!=null,"Independent entity can capture during fixture cooldown");
            await Task.Delay(4900);Must(monks.Control("detail").IsEnabled&&monks.View!["recent_count"]!.GetValue<int>()==3,"Reset elapses without issuing another request");
            monks.Fixture.Text="99120003";await Hit("detail");Must(monks.StatusLine.Contains("network_unavailable"),"Network failure leaves local receipts visible");
            providers.Remove(p);await Hit("leagues");Must(monks.StatusLine.Contains("No usable"),"Removed token prevents further requests");
            workspace.Pages.SelectedIndex=2;Press(workspace.Control("fixtures"));await workspace.Pending;Must(workspace.ForecastData!["ledger"]!["model_records"]!.GetValue<int>()==180,"Original ledger remains operational with Sportmonks unavailable");
            var rec=new{checks=tests.Count,tests,fixture_receipt=id,fixture_capture=good.DeepClone(),rate_limit_event=rate.DeepClone(),base_pid=Environment.ProcessId,provider_network_calls=0};
            File.WriteAllText(Path.Combine(Here,@"state\sportmonks-ui-acceptance.json"),JsonSerializer.Serialize(rec,new JsonSerializerOptions{WriteIndented=true}));
        }finally{v.Delete(p,true);v.Delete(p,false);}
        Application.Current.Shutdown(0);
    }
}
