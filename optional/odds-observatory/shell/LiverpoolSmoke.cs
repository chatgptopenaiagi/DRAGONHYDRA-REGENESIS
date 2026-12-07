using System.IO;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace DragonHydra.Odds;
internal sealed partial class Shell {
    async Task LiverpoolSmoke(){
        var tests=new List<string>();
        void Must(bool ok,string s){if(!ok)throw new InvalidDataException(s);tests.Add(s);}
        async Task Hit(Button b){Press(b);await liverpool.Pending;}
        openScience.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        await workspace.Pending;
        workspace.Pages.SelectedItem=workspace.Pages.Items.Cast<TabItem>().Single(t=>Equals(t.Header,"External data sources"));
        sources.SelectedItem=sources.Items.Cast<TabItem>().Single(t=>Equals(t.Header,"Odds & Predictions"));
        UpdateLayout();await Dispatcher.Yield(DispatcherPriority.ApplicationIdle);
        Must(liverpool.IsVisible&&testRequests==0,"Main window opens the Liverpool panel without a provider request");
        await Hit(liverpool.ActionButton("sample"));
        Must(testRequests==0&&liverpool.CardCount==2,"Real MCP stdio renders two offline fixture cards");
        Must(liverpool.StatusLine.Contains("Synthetic demonstration")&&liverpool.StatusLine.Contains("179")&&liverpool.Last!["raw_sha256"]!.ToString().Length==64,"Synthetic label, capture hash and Fixture quota rendered");
        UpdateLayout();await Dispatcher.Yield(DispatcherPriority.Render);
        var bmp=new RenderTargetBitmap((int)ActualWidth,(int)ActualHeight,96,96,PixelFormats.Pbgra32);
        bmp.Render(this);var png=new PngBitmapEncoder();png.Frames.Add(BitmapFrame.Create(bmp));
        using(var file=File.Create(Path.Combine(Here,@"state\liverpool-offline-window.png")))png.Save(file);
        liverpool.Select("participants",true);liverpool.Select("predictions",true);
        await Hit(liverpool.ActionButton("request"));
        Must(testRequests==1&&liverpool.StatusLine.Contains("HTTP 403")&&liverpool.RetryButton.Content.ToString()!.Contains("predictions"),"403 offers removal of the named category without automatic retry");
        await Hit(liverpool.RetryButton);
        Must(testRequests==2&&liverpool.StatusLine.Contains("declined")&&liverpool.CardCount==2,"Explicit retry omits predictions; declined request preserves previous display");
        Must(liverpool.Last!["categories"]!.AsArray().Select(c=>c!.ToString()).SequenceEqual(new[]{"participants"}),"Reduced request retains exactly the other selection and requires fresh native consent");
        workspace.Pages.SelectedIndex=2;Press(workspace.Control("fixtures"));await workspace.Pending;
        Must(workspace.ForecastData!["ledger"]!["model_records"]!.GetValue<int>()==180,"Sealed viewer remains reachable after an access denial");
        File.WriteAllText(Path.Combine(Here,@"state\liverpool-ui-acceptance.json"),JsonSerializer.Serialize(new{tests,provider_network_calls=0},new JsonSerializerOptions{WriteIndented=true}));
        Application.Current.Shutdown(0);
    }
}
