using System.IO;
using System.Net;
using System.Net.Http;
using System.Text;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Regenesis.Center;

namespace DragonHydra.Odds;
internal sealed class ApiFakes:ITransport {
    internal int Accounts,Requests;
    internal string Scenario="valid";
    internal string? LastUrl;
    public Status Inspect(Provider p,string method,string address,byte[] key){
        if(!StatusTransport.Allowed(p,method,address)||!Center.Valid(key))throw new InvalidOperationException();
        Accounts++;
        return StatusTransport.Parse(200,"application/json",Encoding.UTF8.GetBytes("""{"get":"status","results":1,"errors":[],"response":{"account":{"email":"fixture@example.invalid"},"subscription":{"active":true}}}"""));
    }
    internal HttpMessageHandler NewHandler()=>new FakeHandler(this);
    sealed class FakeHandler(ApiFakes fixture):HttpMessageHandler {
        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage req,CancellationToken cancel){
            var uri=req.RequestUri!;fixture.Requests++;fixture.LastUrl=uri.AbsoluteUri;
            bool open=uri.Host=="api.openai.com",anthropic=uri.Host=="api.anthropic.com";
            if(uri.Scheme!="https"||(!open&&!anthropic)||uri.Query!=""||uri.UserInfo!="")throw new InvalidOperationException();
            string? auth=open?req.Headers.Authorization?.Parameter:req.Headers.GetValues("x-api-key").Single();
            if(auth!="fixture-synthetic-value" || (anthropic && req.Headers.GetValues("anthropic-version").Single()!="2023-06-01"))throw new InvalidOperationException();
            if(fixture.Scenario=="tls")throw new HttpRequestException(HttpRequestError.SecureConnectionError,"synthetic");
            int code=fixture.Scenario switch {"redirect"=>302,"offline"=>503,"denied"=>401,_=>200};
            var res=new HttpResponseMessage((HttpStatusCode)code);
            if(code==302)res.Headers.Location=new Uri("https://example.invalid/");
            string data;
            if(req.Method==HttpMethod.Get && uri.AbsolutePath=="/v1/models"){
                data=fixture.Scenario=="malformed"?"""{"data":[{"id":"invalid id"}]}""":open?"""{"data":[{"id":"gpt-fixture"}]}""":"""{"data":[{"id":"claude-fixture"}]}""";
            } else {
                if(req.Method!=HttpMethod.Post||uri.AbsolutePath!=(open?"/v1/responses":"/v1/messages"))throw new InvalidOperationException();
                string body=await req.Content!.ReadAsStringAsync(cancel);
                using var d=JsonDocument.Parse(body);
                if(body.Contains(auth)||body.Length>750||d.RootElement.GetProperty("model").GetString()!=(open?"gpt-fixture":"claude-fixture"))throw new InvalidOperationException();
                if(open&&d.RootElement.GetProperty("store").GetBoolean())throw new InvalidOperationException();
                string gate=fixture.Scenario=="wrong"?"both":"neither";
                data=open?JsonSerializer.Serialize(new{status="completed",output=new[]{new{type="message",content=new[]{new{type="output_text",text=gate}}}}}):JsonSerializer.Serialize(new{content=new[]{new{type="text",text=gate}}});
            }
            res.Content=new StringContent(data,Encoding.UTF8,"application/json");return res;
        }
    }
}

internal sealed partial class Shell {
    readonly List<string> apiChecks=new();
    void Check(bool ok,string name){if(!ok)throw new InvalidDataException(name);apiChecks.Add(name);}
    static void Press(Button b){if(!b.IsEnabled)throw new InvalidOperationException("Disabled control");b.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));}
    static IEnumerable<Button> Buttons(DependencyObject node){
        for(int i=0;i<VisualTreeHelper.GetChildrenCount(node);i++){
            var child=VisualTreeHelper.GetChild(node,i);
            if(child is Button b)yield return b;
            foreach(var next in Buttons(child))yield return next;
        }
    }
    void Choice(Window owner,bool? proceed){
        Dispatcher.BeginInvoke(DispatcherPriority.Background,new Action(()=>{
            var w=Application.Current.Windows.OfType<Window>().SingleOrDefault(w=>w.Owner==owner && w.IsVisible);
            if(w==null)return;
            var options=Buttons(w).ToArray();
            if(proceed==null)w.Close();
            else Press(options.Single(b=>Equals(b.Content,proceed.Value?"Proceed":"Cancel")));
        }));
    }
    async Task SettingsSmoke(){
        var v=isolatedVault!;var fake=fixtureWire!;
        var report=Path.Combine(Here,"state","api-settings-smoke.json");
        var png=Path.Combine(Here,"state","api-settings.png");
        try{
            Check(providers.Active==null && fake.Requests+fake.Accounts==0,"Start in local mode with zero provider calls");
            Exception? uiError=null;
            string[] names=["API-Football (API-Sports)","APIfootball.com","TheSportsDB","Highlightly","football-data.org","Sportmonks","AllSportsAPI","The Odds API","Sportradar","SportsDataIO","OpenAI","Anthropic"];
            _ = Dispatcher.BeginInvoke(DispatcherPriority.Background,new Action(async()=>{
                var ui=OwnedWindows.OfType<ProviderSettings>().Single();
                try{
                    Check(ui.Owner==this && ui.IsVisible && ui.Title=="API Integration Center","Settings opens an owned native modal");
                    Check(ui.Cards.Items.Cast<ListBoxItem>().Select(c=>(string)c.Content).SequenceEqual(names),"All twelve historical card labels match");
                    foreach(var p in Catalog.All){
                        ui.Cards.SelectedIndex=Array.IndexOf(Catalog.All,p);
                        Check(Catalog.ValidLink(p,p.Links[1])&&Catalog.ValidLink(p,p.Links[2])&&ui.Test.IsEnabled==p.CanCheck,"Registration, docs and test eligibility · "+p.Id);
                    }
                    Check(fake.Requests+fake.Accounts==0,"Browsing all cards sends zero requests");
                    ui.Cards.SelectedIndex=0;
                    var sport=Catalog.All[0];
                    Check(ui.Entry.IsVisible && ui.Entry.Password.Length==0,"Masked entry empty on selection");
                    async Task Save(string text){ui.Entry.Password=text;Choice(ui,true);Press(ui.SaveKey);await ui.Pending;}
                    async Task Remove(){Choice(ui,true);Press(ui.RemoveKey);await ui.Pending;}
                    bool Stored(Provider p,string s){var bytes=v.Read(p,false);try{return bytes!=null&&Encoding.ASCII.GetString(bytes)==s;}finally{if(bytes!=null)Array.Clear(bytes);}}
                    await Save("fixture-first");Check(Stored(sport,"fixture-first")&&ui.Entry.Password.Length==0,"Native save writes scoped vault target and clears entry");
                    Press(ui.Test);await ui.Pending;
                    Check(fake.Accounts==1&&providers.Accounts.Current(sport).Status==Status.Verified&&providers.Accounts.Current(sport).LastSuccess?.Kind==DateTimeKind.Utc,"Main UI quota-exempt account check validates fixture and UTC receipt");
                    await Save("fixture-second");Check(Stored(sport,"fixture-second")&&providers.Accounts.Current(sport).LastSuccess==null,"Replacement clears prior verification");
                    foreach(string id in new[]{"openai","anthropic"}){
                        var p=Catalog.Get(id);ui.Cards.SelectedIndex=Array.IndexOf(Catalog.All,p);await Save("fixture-synthetic-value");
                        int n=fake.Requests;Choice(ui,false);Press(ui.Discover);await ui.Pending;
                        Check(fake.Requests==n && ui.Feedback.Text.Contains("declined"),"Cancel model discovery without network · "+id);
                        Choice(ui,true);Press(ui.Discover);await ui.Pending;
                        Check(fake.Requests==n+1 && ui.Models.Items.Count==1,"Discover first page through approved model endpoint · "+id);
                        Press(ui.Use);await ui.Pending;Check(providers.Active==p,"Select returned model · "+id);
                        n=fake.Requests;
                        var denied=await providers.Interpret(false,false,c=>false,()=>Task.FromResult("sealed gate"),CancellationToken.None);
                        Check(fake.Requests==n && denied.Contains("declined")&&denied.Contains("sealed gate"),"Declined interpretation takes local path · "+id);
                        string? disclosure=null;
                        var yes=await providers.Interpret(false,false,c=>{disclosure=c.Disclosure;return true;},()=>Task.FromResult("sealed gate"),CancellationToken.None);
                        Check(fake.Requests==n+1&&disclosure!.Contains(fake.LastUrl!)&&disclosure.Contains("charges possible")&&disclosure.Contains("Interpret the sealed outcome gate")&&yes.Contains("Matched sealed gate"),"Per-request cost, destination, operation and validated output · "+id);
                        var dialog=AuthorityDialog.Create(ui,"Authorize cloud interpretation",disclosure!);
                        dialog.Loaded+=(_,_)=>Dispatcher.BeginInvoke(DispatcherPriority.Background,new Action(()=>dialog.Close()));
                        Check(dialog.ShowDialog()!=true,"Closing native consent dialog denies permission · "+id);
                        foreach(var scenario in new[]{"wrong","tls","redirect","offline","denied"}){
                            n=fake.Requests;fake.Scenario=scenario;
                            string reply=await providers.Interpret(false,false,c=>true,()=>Task.FromResult("sealed gate"),CancellationToken.None);
                            Check(fake.Requests==n+1&&reply.StartsWith("Local mode")&&reply.Contains("sealed gate"),"Fallback with no retry · "+id+" · "+scenario);
                        }
                        fake.Scenario="malformed";Choice(ui,true);Press(ui.Discover);await ui.Pending;Check(ui.Feedback.Text.Contains("Unexpected model list"),"Reject malformed discovery · "+id);fake.Scenario="valid";
                        await Remove();Check(v.Read(p,false)==null&&providers.Active==null&&!providers.Selections.ContainsKey(p.Id)&&Stored(sport,"fixture-second"),"Remove clears only selected key, model and route · "+id);
                    }
                    ui.Cards.SelectedIndex=0;await Remove();
                    Check(v.Read(sport,false)==null&&v.Read(sport,true)==null,"Remove clears credential and account receipt");
                    ui.UpdateLayout();var bmp=new RenderTargetBitmap((int)ui.ActualWidth,(int)ui.ActualHeight,96,96,PixelFormats.Pbgra32);bmp.Render(ui);
                    var encoder=new PngBitmapEncoder();encoder.Frames.Add(BitmapFrame.Create(bmp));using var fs=File.Create(png);encoder.Save(fs);
                }catch(Exception e){uiError=e;}finally{ui.Close();}
            }));
            apiMenu.RaiseEvent(new RoutedEventArgs(MenuItem.ClickEvent));
            if(uiError!=null)throw uiError;
            var lines=File.ReadAllLines(auditFile);
            Check(lines.Any(l=>l.Contains("\"decision\":\"declined\""))&&lines.All(l=>!l.Contains("fixture-")&&JsonDocument.Parse(l).RootElement.EnumerateObject().Count()==4),"Consent journal records decisions without keys or scientific content");
            var core=web.CoreWebView2;
            for(int i=0;i<160;i++){if(await core.ExecuteScriptAsync("document.querySelectorAll('.fixture').length===18")== "true")break;await Task.Delay(250);}
            Check(await core.ExecuteScriptAsync("document.querySelectorAll('.fixture').length===18")=="true","Main UI displays 18 sealed fixtures with all test keys removed");
            int before=fake.Requests;
            await core.ExecuteScriptAsync("document.getElementById('interpret').click()");
            bool local=false;
            for(int i=0;i<360;i++){if(await core.ExecuteScriptAsync("document.getElementById('message').textContent.startsWith('Local mode (cloud disabled)')")=="true"){local=true;break;}await Task.Delay(250);}
            Check(local&&fake.Requests==before,"Main window explains real sealed gate locally after all keys removed");
        }finally{
            foreach(var p in Catalog.All){v.Delete(p,true);v.Delete(p,false);}
            Check(Catalog.All.All(p=>v.Read(p,true)==null && v.Read(p,false)==null),"Isolated Credential Manager namespace empty after cleanup");
        }
        File.WriteAllText(report,JsonSerializer.Serialize(new{utc=DateTime.UtcNow,checks=apiChecks,passed=apiChecks.Count,network="fake provider transport",fakeAccountChecks=fake.Accounts,fakeProviderRequests=fake.Requests},new JsonSerializerOptions{WriteIndented=true}));
        Application.Current.Shutdown(0);
    }
}
