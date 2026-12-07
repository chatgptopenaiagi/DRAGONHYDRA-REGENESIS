using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

// Adapter for the narrow JSON value types consumed by the original Framework account parser.
namespace System.Web.Script.Serialization;
internal sealed class JavaScriptSerializer {
    public int MaxJsonLength {get;set;}
    public int RecursionLimit {get;set;}
    public object DeserializeObject(string text) {
        if(text.Length>MaxJsonLength) throw new FormatException();
        using var doc=JsonDocument.Parse(text,new JsonDocumentOptions { MaxDepth=RecursionLimit });
        return Value(doc.RootElement);
    }
    static object Value(JsonElement e) => e.ValueKind switch {
        JsonValueKind.Object => e.EnumerateObject().ToDictionary(p=>p.Name,p=>Value(p.Value),StringComparer.Ordinal),
        JsonValueKind.Array => e.EnumerateArray().Select(Value).ToArray(),
        JsonValueKind.String => e.GetString(),
        JsonValueKind.Number when e.TryGetInt32(out int n) => n,
        JsonValueKind.Number => e.GetDouble(),
        JsonValueKind.True => true, JsonValueKind.False => false,
        JsonValueKind.Null => null, _=>throw new FormatException()
    };
}
