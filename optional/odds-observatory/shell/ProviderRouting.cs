using System.IO;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using Regenesis.Center;

namespace DragonHydra.Odds;

internal enum CloudOperation { ListModels, ExplainGate }

internal sealed record CloudRequest(Provider Provider, CloudOperation Operation, string? Model, bool Entropy, bool Disagreement) {
    internal string Purpose => Operation==CloudOperation.ListModels ? "Discover available models" : "Interpret the sealed outcome gate";
    internal string Method => Operation==CloudOperation.ListModels ? "GET" : "POST";
    internal string Url => (Provider.Id,Operation) switch {
        ("openai",CloudOperation.ListModels)=> "https://api.openai.com/v1/models",
        ("openai",CloudOperation.ExplainGate)=> "https://api.openai.com/v1/responses",
        ("anthropic",CloudOperation.ListModels)=> "https://api.anthropic.com/v1/models",
        ("anthropic",CloudOperation.ExplainGate)=> "https://api.anthropic.com/v1/messages",
        _=>throw new InvalidOperationException()
    };
    internal string Gate => (Entropy,Disagreement) switch {(true,true)=>"both",(true,false)=>"entropy",(false,true)=>"disagreement",_=>"neither"};
    internal string Disclosure => Provider.Name+"\n"+Method+" "+Url+"\n\nOperation: "+Purpose+
        (Model==null?"":"\nModel: "+Model)+"\nCost unknown — charges possible.\n\n"+
        (Operation==CloudOperation.ListModels?"Requests one page of model identifiers.":"Sends two gate flags (entropy and disagreement) with a fixed instruction.")+
        "\nPermission applies to this request only.";
}

internal sealed record CloudResult(string Status, string[]? Models=null, string? Gate=null);

internal sealed class ProviderWire {
    readonly Func<HttpMessageHandler> create;
    internal ProviderWire(Func<HttpMessageHandler>? handler=null) {
        create=handler??(()=>new HttpClientHandler{AllowAutoRedirect=false,UseProxy=false,UseCookies=false,UseDefaultCredentials=false,MaxResponseHeadersLength=16});
    }
    internal static bool ModelId(string s) => s.Length is >0 and <=100 && Regex.IsMatch(s,@"\A[a-zA-Z0-9][a-zA-Z0-9._:-]*\z",RegexOptions.CultureInvariant) && !s.StartsWith("sk-",StringComparison.OrdinalIgnoreCase);
    internal async Task<CloudResult> Run(CloudRequest call,byte[] key,CancellationToken cancel) {
        const int limit=131072;
        using var lifetime=CancellationTokenSource.CreateLinkedTokenSource(cancel);
        lifetime.CancelAfter(TimeSpan.FromSeconds(15));
        try {
            using var client=new HttpClient(create());
            using var req=new HttpRequestMessage(new HttpMethod(call.Method),call.Url);
            string credential=Encoding.ASCII.GetString(key);
            if(call.Provider.Id=="openai")req.Headers.Authorization=new AuthenticationHeaderValue("Bearer",credential);
            else {req.Headers.Add("x-api-key",credential);req.Headers.Add("anthropic-version","2023-06-01");}
            if(call.Operation==CloudOperation.ExplainGate){
                if(call.Model==null||!ModelId(call.Model)) return new("Invalid model");
                string prompt="Classify the two flags. Reply with exactly one word: both, neither, entropy or disagreement. Entropy="+call.Entropy+"; disagreement="+call.Disagreement+".";
                object payload=call.Provider.Id=="openai" ? (object)new {model=call.Model,input=prompt,store=false,max_output_tokens=96} :
                    new {model=call.Model,messages=new[]{new {role="user",content=prompt}},max_tokens=96};
                req.Content=new StringContent(JsonSerializer.Serialize(payload),Encoding.UTF8,"application/json");
            }
            using var res=await client.SendAsync(req,HttpCompletionOption.ResponseHeadersRead,lifetime.Token);
            int code=(int)res.StatusCode;
            if(code!=200)return new(code switch {>=300 and <400=>"Redirect blocked",401=>"Authentication denied",403=>"Access forbidden",429=>"Rate limited",>=500=>"Provider unavailable",_=>"Request rejected"});
            if(res.Content.Headers.ContentType?.MediaType!="application/json"||res.Content.Headers.ContentLength>limit)return new("Unexpected response");
            using var stream=await res.Content.ReadAsStreamAsync(lifetime.Token);
            using var bytes=new MemoryStream();
            byte[] chunk=new byte[4096];
            for(int n;(n=await stream.ReadAsync(chunk,lifetime.Token))>0;){
                if(bytes.Length+n>limit)return new("Response exceeds limit");
                bytes.Write(chunk,0,n);
            }
            using var doc=JsonDocument.Parse(bytes.ToArray(),new JsonDocumentOptions{MaxDepth=12});
            var root=doc.RootElement;
            if(call.Operation==CloudOperation.ListModels){
                var data=root.GetProperty("data");
                if(data.GetArrayLength()>2048)return new("Response exceeds limit");
                var models=new SortedSet<string>(StringComparer.Ordinal);
                foreach(var row in data.EnumerateArray()){
                    string? model=row.GetProperty("id").GetString();
                    if(model==null||!ModelId(model)||model.Contains(credential,StringComparison.Ordinal))return new("Unexpected model list");
                    models.Add(model);
                }
                return new("Model list received",models.ToArray());
            }
            var parts=call.Provider.Id=="openai"
                ? root.GetProperty("output").EnumerateArray().Where(o=>o.GetProperty("type").GetString()=="message")
                    .SelectMany(o=>o.GetProperty("content").EnumerateArray()).Where(o=>o.GetProperty("type").GetString()=="output_text")
                : root.GetProperty("content").EnumerateArray().Where(o=>o.GetProperty("type").GetString()=="text");
            if(call.Provider.Id=="openai" && root.GetProperty("status").GetString()!="completed")return new("Incomplete response");
            var texts=parts.Select(o=>o.GetProperty("text").GetString()?.Trim()).ToArray();
            return texts.Length==1&&texts[0]==call.Gate ? new("Matched sealed gate",Gate:call.Gate) : new("Gate contradiction or unsupported output");
        }catch(OperationCanceledException){return new("Request cancelled or timed out");}
        catch(HttpRequestException e){return new(e.HttpRequestError==HttpRequestError.SecureConnectionError?"TLS verification failed":"Network unavailable");}
        catch(Exception e) when(e is IOException or JsonException or InvalidOperationException or KeyNotFoundException or FormatException or ArgumentException){return new("Unexpected response");}
    }
}

internal sealed class ProviderRouting {
    internal readonly Center Accounts;
    readonly IVault vault;
    readonly ProviderWire wire;
    readonly Action<CloudRequest,string> audit;
    internal readonly Dictionary<string,string[]> Listings=new();
    internal readonly Dictionary<string,string> Selections=new();
    internal readonly Dictionary<string,string> KeyChanges=new();
    internal readonly Dictionary<string,string> LastOperation=new();
    internal Provider? Active {get;private set;}
    internal ProviderRouting(IVault vault,ITransport status,ProviderWire wire,Action<CloudRequest,string> audit){
        this.vault=vault;this.wire=wire;this.audit=audit;
        Accounts=new Center(vault,status,()=>DateTime.UtcNow);
    }
    internal void Select(Provider p,string model){
        if(!Listings.TryGetValue(p.Id,out var items)||!items.Contains(model,StringComparer.Ordinal))throw new InvalidOperationException();
        Selections[p.Id]=model;Active=p;
    }
    internal void Local()=>Active=null;
    internal void Save(Provider p,string key){Accounts.Save(p,key);Forget(p);KeyChanges[p.Id]="Key saved · untested";}
    internal void Remove(Provider p){Accounts.Remove(p);Forget(p);KeyChanges[p.Id]="No key · local only";}
    void Forget(Provider p){LastOperation.Remove(p.Id);Listings.Remove(p.Id);Selections.Remove(p.Id);if(Active==p)Local();}
    internal async Task<CloudResult> Request(CloudRequest call,Func<CloudRequest,bool> confirm,CancellationToken token){
        if(call.Provider.Id is not ("openai" or "anthropic"))return new("Provider unavailable for this operation");
        if(call.Operation==CloudOperation.ExplainGate && (Active!=call.Provider||!Selections.TryGetValue(call.Provider.Id,out var m)||m!=call.Model))return new("Local mode selected");
        byte[]? key=null;
        try {
            key=vault.Read(call.Provider,false);
            if(!Center.Valid(key)){Forget(call.Provider);KeyChanges[call.Provider.Id]="No key · local only";return new("No usable key");}
            if(!confirm(call)){audit(call,"declined");return new("Cloud request declined");}
            audit(call,"approved");
            var result=await wire.Run(call,key!,token);
            LastOperation[call.Provider.Id]=call.Purpose+" · "+result.Status+" · "+DateTime.UtcNow.ToString("u");
            if(result.Models is {} models){
                Listings[call.Provider.Id]=models;
                if(Selections.TryGetValue(call.Provider.Id,out var old)&&!models.Contains(old)){Selections.Remove(call.Provider.Id);if(Active==call.Provider)Local();}
            }
            return result;
        }catch(Exception e) when(e is IOException or UnauthorizedAccessException or System.ComponentModel.Win32Exception or InvalidOperationException){
            return new("Protected storage or consent record unavailable");
        }finally{if(key!=null)CryptographicOperations.ZeroMemory(key);}
    }
    internal async Task<string> Interpret(bool entropy,bool tv,Func<CloudRequest,bool> confirm,Func<Task<string>> local,CancellationToken token){
        var p=Active;string reason="cloud disabled";
        if(p!=null && Selections.TryGetValue(p.Id,out var model)){
            var res=await Request(new(p,CloudOperation.ExplainGate,model,entropy,tv),confirm,token);
            if(res.Gate!=null)return p.Name+" · "+model+" · "+res.Status+": "+res.Gate+".";
            reason=res.Status;
        }
        return "Local mode ("+reason+") · "+await local();
    }
}
