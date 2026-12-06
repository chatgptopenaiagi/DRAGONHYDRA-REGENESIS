"""Earlier foreground probes are retained as observations. All new requests attach to the existing server."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from attached import trial
if __name__=="__main__":
    print(trial("brier"))
