"""Unregistered, disconnected discovery client. Requests initialize and tools/list only."""
import asyncio,hashlib,json,os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from storage import HERE,write,utc
from catalog import IDE
from mcp import ClientSession
from mcp.client.stdio import stdio_client,StdioServerParameters
EXE=Path(IDE)/"Extensions/Microsoft/SSMS.CopilotUiTools/McpServer/SQLtoolsMCPserver.exe"
EXPECTED="50d9f9d75e8486e0c519bc62ac29ba259b323c9311484436cd5e6879b9c3b665"
def shape(schema):
    # Store normalized argument definitions only. Omit descriptions, examples and defaults.
    if isinstance(schema,list):return [shape(v) for v in schema]
    if not isinstance(schema,dict):return schema
    return {k:({n:shape(x) for n,x in v.items()} if k in ("properties","$defs","definitions") else shape(v))
        for k,v in schema.items() if k in ("type","properties","required","items","enum","additionalProperties","anyOf","oneOf","allOf","$ref","$defs","definitions","minimum","maximum","format")}
async def probe(w):
    with EXE.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=EXPECTED:raise ValueError("unverified binary")
    env=dict(APPDATA=str(w),LOCALAPPDATA=str(w),USERPROFILE=str(w),TEMP=str(w),TMP=str(w),
        SQLtools__ConnectionProvider="SSMS",SQLtools__SkillContentProvider="Internal",SqlTools__AutoConnectToDefault="false",
        SqlTools__TelemetryEnabled="false",SqlTools__EnableAuthorMode="false",DOTNET_CLI_TELEMETRY_OPTOUT="1",
        APPLICATIONINSIGHTS_CONNECTION_STRING="",HTTP_PROXY="http://127.0.0.1:9",HTTPS_PROXY="http://127.0.0.1:9")
    config=StdioServerParameters(command=str(EXE),args=[],env=env,cwd=w)
    with open(os.devnull,"w") as quiet:
        async with stdio_client(config,errlog=quiet) as (read,wr), ClientSession(read,wr) as client:
            info=await client.initialize();listing=await client.list_tools();out={}
            while True:
                for t in listing.tools:
                    schema=t.input_schema
                    out[t.name]=dict(schema=shape(schema),schema_digest=hashlib.sha256(json.dumps(schema,sort_keys=True).encode()).hexdigest())
                if not listing.next_cursor:break
                if len(out)>150:raise ValueError("tool list bound")
                listing=await client.list_tools(cursor=listing.next_cursor)
            return dict(status="catalog_verified",protocol=info.protocol_version,server_name=info.server_info.name,reported_server_version=info.server_info.version,tools=out)
def run(dest):
    with tempfile.TemporaryDirectory(dir=HERE/".tmp",ignore_cleanup_errors=True) as wd:
        try:result=asyncio.run(asyncio.wait_for(probe(Path(wd)),12))
        except Exception as e:result=dict(status="catalog_unavailable",category=type(e).__name__)
    write(dest/"microsoft-mcp.json",dict(result,observed_utc=utc(),executable=str(EXE),binary_sha256=EXPECTED,tool_invocations=0,registered_with_codex=False))
    return result
if __name__=="__main__":
    r=run(Path(sys.argv[1]));print(r["status"],len(r.get("tools",{})),r.get("category",""))
