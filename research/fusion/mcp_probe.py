import asyncio,json,sys
from pathlib import Path
from mcp import ClientSession
from mcp.client.stdio import stdio_client,StdioServerParameters
async def run():
    config=StdioServerParameters(command=sys.executable,args=["-I","-B",str(Path(__file__).with_name("db_mcp.py")),"--diagnostic"])
    async with stdio_client(config) as (read,write), ClientSession(read,write) as client:
        init=await client.initialize();listing=await client.list_tools();names=sorted(t.name for t in listing.tools)
        assert names==["postgresql_calibration","sqlserver_calibration"]
        out={}
        for name in names:
            result=await client.call_tool(name,{})
            assert not result.is_error
            data=result.structured_content or json.loads(result.content[0].text)
            out[name]=data
        assert out["sqlserver_calibration"]["status"]=="verified"
        print(json.dumps({"protocol":init.protocol_version,"tools":names,"results":out}))
asyncio.run(asyncio.wait_for(run(),20))
