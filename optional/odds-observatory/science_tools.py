"""Fixed local stdio tools for the registered eight-row calibration experiment."""
from pathlib import Path
import sys
import tempfile
from typing import Literal

HERE = Path(__file__).resolve().parent
FUSION = HERE.parents[1] / "research/fusion"
sys.path.insert(0, str(FUSION))
from lab import run_one, FIXED, PROTOCOL
from storage import sha
from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

server = MCPServer("DragonHydra native scientific instruments", log_level="ERROR")

@server.tool(annotations=ToolAnnotations(destructiveHint=False, openWorldHint=False))
def calibration_fixture(engine: Literal["scipy","sympy","r","octave","maxima","gretl","cpp","cuda","sqlite","rust"]) -> dict:
    """Execute one fixed local adapter. No caller-supplied data, paths, flags or code."""
    scratch = FUSION / ".tmp"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as dest:
        record = run_one(engine, Path(dest))
        return {"engine":engine, "protocol_sha256":PROTOCOL,"input_sha256":FIXED,
                "reference_receipt_sha256":sha(FUSION/"observed/science.json"),"observation":record}

if __name__ == "__main__":
    server.run(transport="stdio")
