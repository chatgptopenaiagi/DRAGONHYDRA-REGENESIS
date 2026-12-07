"""Local stdio instrument. Discovery and local reads never contact Sportmonks."""
from pathlib import Path
import sys
from typing import Annotated,Literal
from pydantic import Field
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from sportmonks_window import latest, request_page, sample

server=MCPServer("DragonHydra Sportmonks evidence",log_level="ERROR")
read=ToolAnnotations(readOnlyHint=True,destructiveHint=False,idempotentHint=True,openWorldHint=False)

@server.tool(annotations=read)
def simulated_liverpool_window()->dict:
    """Render the labeled, frozen synthetic example entirely offline."""
    return sample()

@server.tool(annotations=read)
def last_liverpool_window()->dict:
    """Read the most recent local Liverpool capture and verify its original bytes."""
    return latest()

@server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,idempotentHint=False,openWorldHint=True))
def request_liverpool_window(start:str,categories:list[Literal["participants","scores","odds","predictions","xg"]],days:Annotated[int,Field(strict=True,ge=1,le=31)]=14,page:Annotated[int,Field(strict=True,ge=1,le=10000)]=1)->dict:
    """Ask the Windows operator to approve one Sportmonks fixture page for team 8. Dates UTC, 1–31 days."""
    return request_page(start,categories,days,page)

if __name__=="__main__":server.run(transport="stdio")
