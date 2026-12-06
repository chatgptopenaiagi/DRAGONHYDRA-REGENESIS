"""Optional foreground stdio MCP. Two argument-free tools; no arbitrary SQL or network listener."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from db import check
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
server=MCPServer("Regenesis local database instruments",log_level="ERROR")
annotation=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False)
diagnostic=sys.argv[1:]==["--diagnostic"]
@server.tool(annotations=annotation)
def sqlserver_calibration()->dict:
    """Fixed synthetic calibration SELECT over local Windows shared memory."""
    return check("sqlserver",routine=not diagnostic)
@server.tool(annotations=annotation)
def postgresql_calibration()->dict:
    """Fixed synthetic calibration SELECT on local PostgreSQL using its scoped Windows credential."""
    return check("postgresql",saved=True,routine=not diagnostic)
if __name__=="__main__":
    if sys.argv[1:] not in ([],["--diagnostic"]):raise SystemExit(2)
    server.run(transport="stdio")
