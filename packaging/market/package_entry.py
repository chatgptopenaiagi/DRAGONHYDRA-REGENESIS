"""Use the same isolated standard-library CLI as the source checkout."""
from pathlib import Path
import subprocess
import sys


def run():
    cli = Path(__file__).with_name("runtime") / "cli.py"
    return subprocess.call([sys.executable, "-I", "-B", "-X", "utf8", str(cli), *sys.argv[1:]])
