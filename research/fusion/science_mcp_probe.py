import asyncio,json,sys
from pathlib import Path
from mcp import ClientSession
from mcp.client.stdio import stdio_client,StdioServerParameters
async def run():
    config=StdioServerParameters(command=sys.executable,args=["-I","-B",str(Path(__file__).with_name("science_mcp.py"))])
    async with stdio_client(config) as (read,write), ClientSession(read,write) as client:
        init=await client.initialize()
        names=sorted(t.name for t in (await client.list_tools()).tools)
        assert names==["artifact","instruments","statistics","verify_experiment"]
        observations={}
        for name,args in [("statistics",{}),("artifact",{"kind":"risk_curve"}),("instruments",{}),("verify_experiment",{"engine":"r"})]:
            res=await client.call_tool(name,args)
            assert not res.is_error
            data=res.structured_content or json.loads(res.content[0].text)
            if name=="statistics":assert data["var_sample"]==2.5
            if name=="artifact":assert data["text"].startswith("coverage,brier") and len(data["sha256"])==64
            if name=="instruments":assert "postgresql" in data["instruments"]
            if name=="verify_experiment":assert not data["numeric_errors"]
            observations[name]="verified"
        invalid=await client.call_tool("artifact",{"kind":"../elsewhere"})
        assert invalid.is_error
        print(json.dumps({"protocol":init.protocol_version,"tools":observations,"invalid_artifact_rejected":True}))
asyncio.run(asyncio.wait_for(run(),20))
