"""Exercise both local scientific MCP surfaces over their real stdio transports."""
import asyncio,json,sys,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE,ROOT,SCRATCH,directory,check,env,utc
from mcp import ClientSession
from mcp.client.stdio import stdio_client,StdioServerParameters
async def inspect(path, calls, work):
    conf=StdioServerParameters(command=sys.executable,args=["-I","-B",str(check(path,ROOT))],env=env(work),cwd=str(work))
    async with stdio_client(conf) as (r,w), ClientSession(r,w) as c:
        msg=await c.initialize()
        tools=sorted(t.name for t in (await c.list_tools()).tools)
        rows=[]
        for name,args,valid in calls:
            answer=await c.call_tool(name,args)
            if bool(answer.is_error)==valid:raise ValueError("unexpected tool status")
            value=(answer.structured_content or json.loads(answer.content[0].text)) if valid else None
            rows.append({"tool":name,"input":args,"success":valid,"value":value})
        return {"protocol":msg.protocol_version,"tools":tools,"calls":rows}
async def probe():
    work=directory(SCRATCH/("mcp-"+uuid.uuid4().hex))
    sci=await inspect(ROOT/"research/fusion/science_mcp.py",[("statistics",{},True)],work)
    cmd=await inspect(HERE/"commander_mcp.py",[("reference_result",{"task":"association"},True),("model_receipt",{"probe":"descriptive"},True),
            ("reference_result",{"task":"execute"},False)],work)
    s=sci["calls"][0]["value"];v=cmd["calls"][1]["value"]["answer"]
    if s["mean"]!=v["mean"] or s["var_pop"]!=v["v"] or abs(s["sd_pop"]-v["sd"])>1e-8:raise ValueError("independent result differs")
    if cmd["calls"][0]["value"]!={"A":"3/16","B":"7/16"}:raise ValueError("association result differs")
    return {"observed_utc":utc(),"status":"verified","science":sci,"commander":cmd}
def run():return asyncio.run(asyncio.wait_for(probe(),34))
