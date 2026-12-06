using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Net.Security;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Windows.Forms;

namespace Regenesis.Center {
internal class MemoryVault : IVault {
    readonly Dictionary<string,byte[]> rows=new Dictionary<string,byte[]>();
    internal int KeyReads;
    static string Name(Provider p,bool state) {return (state?"meta/":"key/")+p.Id;}
    public byte[] Read(Provider p,bool state) {
        if(!state) KeyReads++;byte[] bytes;
        return rows.TryGetValue(Name(p,state),out bytes)?(byte[])bytes.Clone():null;
    }
    public void Write(Provider p,bool state,byte[] value) {rows[Name(p,state)]=(byte[])value.Clone();}
    public void Delete(Provider p,bool state) {rows.Remove(Name(p,state));}
}
internal sealed class FakeTransport : ITransport {
    internal int Calls; internal Status Next=Status.Verified;internal byte[] LastBuffer;
    public Status Inspect(Provider p,string method,string address,byte[] bytes) {
        if(!StatusTransport.Allowed(p,method,address)) throw new InvalidOperationException();
        Calls++;LastBuffer=bytes;return Next;
    }
}
internal static class Checks {
    static int count; static int failed;
    static void Check(string name,bool valid) {count++;if(!valid) failed++;Console.WriteLine((valid?"PASS ":"FAIL ")+name);}
    static byte[] Ascii(string text) {return Encoding.ASCII.GetBytes(text);}
    const string Expected="{\"get\":\"status\",\"errors\":[],\"results\":1,\"response\":{\"account\":{\"email\":\"dummy@example.invalid\"},\"subscription\":{\"active\":true}}}";
    static bool Rejected(Action a) {try{a();return false;}catch(ArgumentException){return true;}}
    static int Summary() {Console.WriteLine("Checks "+count+"; failures "+failed);return failed==0?0:1;}
    internal static int Run() {
        var p=Catalog.Get("apisports");var other=Catalog.Get("openai");
        Check("twelve distinct ids and names",Catalog.All.Length==12 && Catalog.All.Select(x=>x.Id).Distinct().Count()==12 && Catalog.All.Select(x=>x.Name).Distinct().Count()==12);
        Check("exactly one documented exempt metadata endpoint",Catalog.All.Count(x=>x.CanCheck)==1 && p.CanCheck);
        Check("fixed official links",Catalog.All.All(x=>x.Links.Where(s=>s!=null).All(s=>Catalog.ValidLink(x,s))));
        Check("foreign navigation denied",!Catalog.ValidLink(p,other.Links[0]) && !Catalog.ValidLink(other,other.Links[0]+"?token=dummy"));
        Check("legacy identity has no navigation or network route",!Catalog.All.Any(x=>x.Id=="theoddsapi_com" || x.Links.Any(s=>s!=null && new Uri(s).Host=="theoddsapi.com")) && !Catalog.Get("theodds").CanCheck);
        foreach(string url in new[]{"http://v3.football.api-sports.io/status","https://v3.football.api-sports.io.evil.invalid/status","https://v3.football.api-sports.io/status?key=x","https://v3.football.api-sports.io/status/","https://v3.football.api-sports.io:444/status","https://bad@v3.football.api-sports.io/status","https://v3.football.api-sports.io/fixtures"}) Check("reject altered endpoint "+new Uri(url).Host+new Uri(url).AbsolutePath,!StatusTransport.Allowed(p,"GET",url));
        Check("method and provider binding",!StatusTransport.Allowed(p,"POST",StatusTransport.Address) && !StatusTransport.Allowed(other,"GET",StatusTransport.Address));
        var request=StatusTransport.Build(p,"GET",StatusTransport.Address,Ascii("synthetic-demo"));
        Check("header-only direct bounded request",request.Method=="GET" && request.RequestUri.Query=="" && request.Headers["x-apisports-key"]=="synthetic-demo" && request.Proxy==null && !request.UseDefaultCredentials && !request.AllowAutoRedirect && request.Timeout<=5000 && request.ReadWriteTimeout<=5000);
        Check("invalid certificate fails closed",!request.ServerCertificateValidationCallback(null,null,null,SslPolicyErrors.RemoteCertificateChainErrors) && !request.ServerCertificateValidationCallback(null,null,null,SslPolicyErrors.None));
        Check("no request for forbidden transport target",Rejected(()=>StatusTransport.Build(other,"GET",StatusTransport.Address,Ascii("dummy"))));
        foreach(int redirect in new[]{301,302,307,308}) Check("redirect "+redirect,StatusTransport.Parse(redirect,"",null)==Status.RedirectBlocked);
        Check("authentication denied",StatusTransport.Parse(401,"",null)==Status.AuthDenied);
        Check("ambiguous forbidden reported",StatusTransport.Parse(403,"",null)==Status.Forbidden);
        Check("explicit scope denied",StatusTransport.Parse(200,"application/json",Ascii("{\"errors\":{\"scope\":\"denied\"}}"))==Status.InsufficientScope);
        Check("body-level token error",StatusTransport.Parse(200,"application/json",Ascii("{\"errors\":{\"token\":\"invalid\"}}"))==Status.AuthDenied);
        Check("rate limited",StatusTransport.Parse(429,"",null)==Status.RateLimited);
        Check("provider outage",StatusTransport.Parse(503,"",null)==Status.ProviderUnavailable);
        Check("expected authenticated shape",StatusTransport.Parse(200,"application/json; charset=utf-8",Ascii(Expected))==Status.Verified);
        Check("inactive subscription reported separately",StatusTransport.Parse(200,"application/json",Ascii(Expected.Replace("true","false")))==Status.Inactive);
        Check("empty account cannot verify",StatusTransport.Parse(200,"application/json",Ascii(Expected.Replace("dummy@example.invalid","")))==Status.UnexpectedResponse);
        Check("wrong result count cannot verify",StatusTransport.Parse(200,"application/json",Ascii(Expected.Replace(":1,",":0,")))==Status.UnexpectedResponse);
        Check("status response never cached",request.CachePolicy.Level==System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
        Check("public listing cannot verify",StatusTransport.Parse(200,"application/json",Ascii("{\"data\":[]}"))==Status.UnexpectedResponse);
        Check("unexpected errors cannot verify",StatusTransport.Parse(200,"application/json",Ascii(Expected.Replace("[]","\"none\"")))==Status.UnexpectedResponse);
        Check("malformed response",StatusTransport.Parse(200,"application/json",Ascii("{"))==Status.UnexpectedResponse);
        Check("oversized response",StatusTransport.Parse(200,"application/json",new byte[StatusTransport.Limit+1])==Status.UnexpectedResponse);
        Check("login HTML cannot verify",StatusTransport.Parse(200,"text/html",Ascii(Expected))==Status.UnexpectedResponse);
        var vault=new MemoryVault();var fake=new FakeTransport();var now=new DateTime(2020,1,1,0,0,0,DateTimeKind.Utc);
        var c=new Center(vault,fake,()=>now);
        Check("initially untested",c.Current(p).Status==Status.Untested);
        Check("no call on cancellation",c.OnUserCheck(p,false).Status==Status.Untested && fake.Calls==0 && vault.KeyReads==0);
        Check("disabled provider never reads secret",c.OnUserCheck(other,true).Status==Status.Disabled && vault.KeyReads==0);
        Check("missing key never egresses",c.OnUserCheck(p,true).Status==Status.MissingKey && fake.Calls==0);
        Check("invalid input rejected",Rejected(()=>c.Save(p,"abc\r\nxyz")) && Rejected(()=>c.Save(p,"")) && Rejected(()=>c.Save(p,"é")) && Rejected(()=>c.Save(p,new string('X',513))));
        c.Save(other,"dummy-other");c.Save(p,"dummy-primary");
        Check("save never connects",fake.Calls==0 && c.Current(p).Status==Status.Untested);
        var r=c.OnUserCheck(p,true);
        Check("confirmed success stored UTC",r.Status==Status.Verified && c.Current(p).LastSuccess==now && r.TimeText.EndsWith("UTC"));
        Check("credential read buffer cleared",fake.LastBuffer.All(b=>b==0));
        Check("state blob excludes secret",Encoding.ASCII.GetString(vault.Read(p,true))==Status.Verified+"|"+now.ToString("o"));
        foreach(Status s in new[]{Status.AuthDenied,Status.InsufficientScope,Status.Timeout,Status.ProviderUnavailable,Status.RedirectBlocked,Status.TlsFailure}) {
            fake.Next=s;var failure=c.OnUserCheck(p,true);Check("redacted transition "+s,failure.Status==s && failure.LastSuccess==now);
        }
        c.Save(p,"dummy-changed");Check("replace invalidates previous verification",c.Current(p).Status==Status.Untested && !c.Current(p).LastSuccess.HasValue);
        Check("replace is scoped",Encoding.ASCII.GetString(vault.Read(other,false))=="dummy-other" && Encoding.ASCII.GetString(vault.Read(p,false))=="dummy-changed");
        c.Remove(p);Check("remove isolated",vault.Read(p,false)==null && c.Current(p).LastSuccess==null && vault.Read(other,false)!=null);
        Check("invalid status record cannot verify",Receipt.Decode(Ascii("Verified|not-a-date")).Status==Status.Untested);
        var testVault=new WindowsVault(Guid.NewGuid());Check("test vault target isolated and per provider",testVault.Target(p,false).Contains("/Test/") && testVault.Target(p,false)!=testVault.Target(other,false) && testVault.Target(p,true)!=testVault.Target(p,false) && testVault.Target(p,false)!=new WindowsVault().Target(p,false));
        return Summary();
    }
    internal static int VaultRoundtrip() {
        var v=new WindowsVault(Guid.NewGuid()); var a=Catalog.Get("apisports");var b=Catalog.Get("openai");
        bool wrote=false;
        try {
            v.Write(a,false,Ascii("synthetic-one"));wrote=true;v.Write(b,false,Ascii("synthetic-two"));
            Check("test-namespace Windows generic write/read",Encoding.ASCII.GetString(v.Read(a,false))=="synthetic-one");
            v.Write(a,false,Ascii("synthetic-three"));Check("test-namespace replace isolated",Encoding.ASCII.GetString(v.Read(a,false))=="synthetic-three" && Encoding.ASCII.GetString(v.Read(b,false))=="synthetic-two");
            v.Delete(a,false);Check("test-namespace remove",v.Read(a,false)==null);
        } catch(Win32Exception ex) {Console.WriteLine("Vault unavailable; Windows code "+ex.NativeErrorCode);return 3;}
        finally {if(wrote){v.Delete(a,false);v.Delete(b,false);}}
        Check("test-namespace cleanup verified",v.Read(a,false)==null && v.Read(b,false)==null);
        return Summary();
    }
    internal static int Smoke(string png) {
        var v=new MemoryVault();var net=new FakeTransport();bool consent=true;int opened=0;
        var center=new Center(v,net,()=>new DateTime(2024,1,1,0,0,0,DateTimeKind.Utc));
        using(var form=new CenterForm(center,msg=>consent,(p,url)=>{if(Catalog.ValidLink(p,url))opened++;})) {
            form.Text+=" • synthetic UI smoke";form.Show();Application.DoEvents();
            Check("real native form visible",form.Visible && form.IsHandleCreated && form.Entry.IsHandleCreated);
            Check("twelve keyboard-selectable cards",form.Selector.Items.Count==12 && form.Selector.TabStop);
            bool bound=true;
            for(int i=0;i<12;i++){
                form.Selector.SelectedIndex=i;Application.DoEvents();var p=Catalog.All[i];
                bound &= form.NameLabel.Text==p.Name && form.TestKey.Enabled==p.CanCheck && form.Entry.UseSystemPasswordChar && form.Entry.TextLength==0;
                for(int j=0;j<5;j++) bound &= form.Links[j].Enabled==(p.Links[j]!=null);
            }
            Check("all card controls bound to catalog",bound);
            Check("startup and card navigation read no key and never connect",net.Calls==0 && v.KeyReads==0);
            form.Selector.SelectedIndex=0;form.Entry.Text="dummy-smoke";form.Reveal.Checked=true;
            Check("explicit reveal affects only new input",!form.Entry.UseSystemPasswordChar);
            form.SaveKey.PerformClick();Check("save clears and remasks",form.Entry.TextLength==0 && form.Entry.UseSystemPasswordChar && net.Calls==0);
            consent=false;form.TestKey.PerformClick();Check("cancelled click remains offline",net.Calls==0);
            consent=true;form.TestKey.PerformClick();Check("dummy confirmed check reaches fake only",net.Calls==1 && form.StatusLabel.Text.Contains("Verified") && form.ClockLabel.Text.Contains("2024-01-01"));
            form.Links[0].PerformClick();Check("explicit navigation invokes injected link action",opened==1);
            form.Entry.Text="dummy-unsaved";form.Selector.SelectedIndex=1;Check("switch discards unsaved entry",form.Entry.TextLength==0);
            form.Selector.SelectedIndex=0;form.RemoveKey.PerformClick();Check("remove invalidates form status",form.StatusLabel.Text.Contains("Untested") && form.ClockLabel.Text.Contains("None recorded"));
            using(var bmp=new Bitmap(form.Width,form.Height)){
                form.DrawToBitmap(bmp,new Rectangle(Point.Empty,form.Size));bmp.Save(png,System.Drawing.Imaging.ImageFormat.Png);
            }
            form.Close();Application.DoEvents();
        }
        return Summary();
    }
}
}
