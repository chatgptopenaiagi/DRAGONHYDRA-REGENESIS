"""Local read-only MCP facade. No database credentials, shell, write or inference tool."""
from pathlib import Path
from typing import Literal
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from guard import HERE
from reference import reference
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
server=MCPServer("Regenesis Commander",log_level="ERROR")
ro=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False)
@server.tool(annotations=ro)
def reference_result(task:Literal["association","spread"])->dict:
    """Calculate the registered synthetic mathematical result."""
    return reference(task)
@server.tool(annotations=ro)
def model_receipt(probe:Literal["brier","descriptive"])->dict:
    """Read the fixed local inference observation for one registered probe."""
    row=json.loads((HERE/"observed"/("attached-"+probe+".json")).read_bytes())
    return {k:row[k] for k in ("observed_utc","experiment","answer","resources","status")}
@server.tool(annotations=ro)
def verify_gaussian_square(experiment:Literal["DHR-GSQ-001"])->dict:
    """Calculate fixed Gaussian square moments with independent mathematical instruments."""
    from gaussian import calculate
    return calculate()
@server.tool(annotations=ro)
def localai_capabilities()->dict:
    """Return sanitized recovery observations and verify original Broker, Sentinel and MCP source hashes."""
    from guard import LOCAL,check,sha
    registry=json.loads((HERE/"RECOVERY.json").read_bytes())
    paths=["Broker/LocalAI.BrokerService.cs","Sentinel/LocalAI.SentinelService.cs","MCP/server.mjs"]
    if not all(sha(check(LOCAL/p,LOCAL))==registry["sources"][p]["sha256"] for p in paths):raise ValueError("historical source changed")
    host=json.loads((HERE/"observed/discovery.json").read_bytes())
    return {"source_hashes_matched":len(paths),"historical_database_visible_at_check":host["sql_server"].get("database_visible"),
            "checked_utc":host["observed_utc"],"adapter":"read-only recovery evidence","original_broker_invoked":False}
if __name__=="__main__":server.run(transport="stdio")
