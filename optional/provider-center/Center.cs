using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;

namespace Regenesis.Center {
internal enum Status { Untested, Verified, MissingKey, AuthDenied, InsufficientScope, Forbidden, Inactive, ProviderUnavailable, Timeout, Disabled, RedirectBlocked, TlsFailure, RateLimited, NetworkFailure, UnexpectedResponse, VaultUnavailable }
internal sealed class Receipt {
    internal readonly Status Status;
    internal readonly DateTime? LastSuccess;
    internal Receipt(Status s,DateTime? t) { Status=s; LastSuccess=t; }
    internal string TimeText { get {return LastSuccess.HasValue? LastSuccess.Value.ToString("yyyy-MM-dd HH:mm:ss 'UTC'",CultureInfo.InvariantCulture):"None recorded";} }
    internal byte[] Encode() {return Encoding.ASCII.GetBytes(Status.ToString()+"|"+(LastSuccess.HasValue?LastSuccess.Value.ToString("o",CultureInfo.InvariantCulture):""));}
    internal static Receipt Decode(byte[] data) {
        if(data!=null) {
            var parts=Encoding.ASCII.GetString(data).Split('|'); Status s; DateTime t;
            if(parts.Length==2 && Enum.TryParse<Status>(parts[0],false,out s) && Enum.IsDefined(typeof(Status),s)) {
                if(parts[1]=="" && s!=Status.Verified) return new Receipt(s,null);
                if(DateTime.TryParseExact(parts[1],"o",CultureInfo.InvariantCulture,DateTimeStyles.RoundtripKind,out t) && t.Kind==DateTimeKind.Utc) return new Receipt(s,t);
            }
        }
        return new Receipt(Status.Untested,null);
    }
}
internal interface ITransport { Status Inspect(Provider p,string method,string address,byte[] secret); }
internal sealed class StatusTransport : ITransport {
    internal const string Address="https://v3.football.api-sports.io/status";
    internal const int Limit=16384;
    internal static bool Allowed(Provider p,string method,string address) {
        return Object.ReferenceEquals(p,Catalog.Get("apisports")) && method=="GET" && address==Address;
    }
    internal static Status Parse(int code,string mime,byte[] data) {
        if(code>=300 && code<400) return Status.RedirectBlocked;
        if(code==401) return Status.AuthDenied;
        if(code==403) return Status.Forbidden;
        if(code==429) return Status.RateLimited;
        if(code>=500 && code<=599) return Status.ProviderUnavailable;
        if(code!=200 || data==null || data.Length>Limit || mime.Split(';')[0].Trim().ToLowerInvariant()!="application/json") return Status.UnexpectedResponse;
        try {
            var parser=new JavaScriptSerializer {MaxJsonLength=Limit,RecursionLimit=10};
            var obj=parser.DeserializeObject(new UTF8Encoding(false,true).GetString(data)) as Dictionary<string,object>;
            if(obj==null || !obj.ContainsKey("errors")) return Status.UnexpectedResponse;
            var errors=obj["errors"] as Dictionary<string,object>;
            if(errors!=null && errors.Count>0) {
                if(errors.ContainsKey("token") || errors.ContainsKey("key")) return Status.AuthDenied;
                if(errors.ContainsKey("scope") || errors.ContainsKey("permissions")) return Status.InsufficientScope;
                if(errors.ContainsKey("rateLimit")) return Status.RateLimited;
                return Status.UnexpectedResponse;
            }
            var empty=obj["errors"] as object[];
            if((empty==null || empty.Length!=0) && (errors==null || errors.Count!=0)) return Status.UnexpectedResponse;
            if(!obj.ContainsKey("get") || !Object.Equals(obj["get"],"status")) return Status.UnexpectedResponse;
            var response=obj["response"] as Dictionary<string,object>;
            var subscription=response["subscription"] as Dictionary<string,object>;
            var account=response["account"] as Dictionary<string,object>;
            if(!(subscription["active"] is bool) || !Object.Equals(obj["results"],1) || account==null || !account.ContainsKey("email") || !(account["email"] is string) || String.IsNullOrWhiteSpace((string)account["email"])) return Status.UnexpectedResponse;
            return (bool)subscription["active"]? Status.Verified : Status.Inactive;
        } catch(Exception) { return Status.UnexpectedResponse; }
    }
    internal static HttpWebRequest Build(Provider p,string method,string address,byte[] secret) {
        if(!Allowed(p,method,address) || !Center.Valid(secret)) throw new ArgumentException();
        var req=(HttpWebRequest)WebRequest.Create(Address);
        req.CachePolicy=new System.Net.Cache.RequestCachePolicy(System.Net.Cache.RequestCacheLevel.NoCacheNoStore);
        req.Method="GET"; req.AllowAutoRedirect=false; req.Proxy=null; req.UseDefaultCredentials=false;
        req.Timeout=5000; req.ReadWriteTimeout=5000; req.KeepAlive=false; req.MaximumResponseHeadersLength=16;
        req.ServerCertificateValidationCallback=delegate(object sender,System.Security.Cryptography.X509Certificates.X509Certificate cert,System.Security.Cryptography.X509Certificates.X509Chain chain,System.Net.Security.SslPolicyErrors errors) {
            return cert!=null && errors==System.Net.Security.SslPolicyErrors.None;
        };
        req.Headers["x-apisports-key"]=Encoding.ASCII.GetString(secret);
        return req;
    }
    public Status Inspect(Provider p,string method,string address,byte[] secret) {
        var req=Build(p,method,address,secret);
        using(var timer=new Timer(delegate {req.Abort();},null,5000,System.Threading.Timeout.Infinite)) {
            try {
                using(var res=(HttpWebResponse)req.GetResponse()) {
                    int code=(int)res.StatusCode;
                    if(code!=200 || res.ContentLength>Limit) return Parse(code,"",null);
                    using(var stream=res.GetResponseStream()) using(var mem=new MemoryStream()) {
                        var buffer=new byte[2048];
                        try {
                            int n;
                            while((n=stream.Read(buffer,0,buffer.Length))>0) {
                                if(mem.Length+n>Limit) return Status.UnexpectedResponse;
                                mem.Write(buffer,0,n);
                            }
                            var bytes=mem.ToArray();
                            try { return Parse(code,res.ContentType??"",bytes); }
                            finally { Array.Clear(bytes,0,bytes.Length); }
                        } finally { Array.Clear(buffer,0,buffer.Length); Array.Clear(mem.GetBuffer(),0,(int)mem.Length); }
                    }
                }
            } catch(WebException ex) {
                using(var res=ex.Response as HttpWebResponse) {
                    if(res!=null) return Parse((int)res.StatusCode,"",null);
                }
                if(ex.Status==WebExceptionStatus.TrustFailure || ex.Status==WebExceptionStatus.SecureChannelFailure) return Status.TlsFailure;
                if(ex.Status==WebExceptionStatus.Timeout || ex.Status==WebExceptionStatus.RequestCanceled) return Status.Timeout;
                return Status.NetworkFailure;
            } catch(IOException) { return Status.NetworkFailure; }
        }
    }
}
internal sealed class Center {
    readonly IVault vault; readonly ITransport transport; readonly Func<DateTime> clock;
    internal Center(IVault v,ITransport t,Func<DateTime> utcNow) { vault=v; transport=t; clock=utcNow; }
    internal static bool Valid(byte[] bytes) {
        if(bytes==null || bytes.Length<1 || bytes.Length>512) return false;
        foreach(byte b in bytes) if(b<33 || b>126) return false;
        return true;
    }
    internal Receipt Current(Provider p) { return Receipt.Decode(vault.Read(p,true)); }
    internal void Save(Provider p,string input) {
        if(String.IsNullOrEmpty(input) || input.Length>512) throw new ArgumentException();
        foreach(char ch in input) if(ch<33 || ch>126) throw new ArgumentException();
        byte[] key=Encoding.ASCII.GetBytes(input);
        try { vault.Delete(p,true); vault.Write(p,false,key); } finally { Array.Clear(key,0,key.Length); }
    }
    internal void Remove(Provider p) { vault.Delete(p,true); vault.Delete(p,false); }
    internal Receipt OnUserCheck(Provider p,bool confirmed) {
        if(!p.CanCheck) return new Receipt(Status.Disabled,null);
        var old=Current(p); if(!confirmed) return old;
        var key=vault.Read(p,false);
        Status s=Status.MissingKey;
        if(key!=null) {
            try { s=Valid(key)?transport.Inspect(p,"GET",StatusTransport.Address,key):Status.UnexpectedResponse; }
            finally {Array.Clear(key,0,key.Length);}
        }
        DateTime? t=s==Status.Verified?clock().ToUniversalTime():old.LastSuccess;
        if(s==Status.MissingKey) t=null;
        var receipt=new Receipt(s,t);vault.Write(p,true,receipt.Encode());return receipt;
    }
}
}
