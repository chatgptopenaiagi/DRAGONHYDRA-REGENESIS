"""Native Observatory bridge to the bounded MCP tool catalogue."""
import asyncio
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mcp import ClientSession
from mcp.client.stdio import stdio_client,StdioServerParameters
from sportsdb_action import start

TOOLS={"sample":"simulated_liverpool_window","latest":"last_liverpool_window","request":"request_liverpool_window"}

async def call(message):
    action=message["action"]
    name=TOOLS[action]
    args={k:message[k] for k in ("start","days","page","categories")} if action=="request" else {}
    p=StdioServerParameters(command=sys.executable,args=["-I","-B",str(Path(__file__).with_name("sportmonks_mcp.py"))])
    async with stdio_client(p) as (r,w),ClientSession(r,w) as c:
        await c.initialize()
        result=await c.call_tool(name,args)
        if result.is_error:return {"status":"instrument_unavailable"}
        return result.structured_content or json.loads(result.content[0].text)

if __name__=="__main__":start(lambda r:asyncio.run(asyncio.wait_for(call(r),145)))
