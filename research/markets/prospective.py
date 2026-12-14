"""Read the existing prospective ledger through its anchored, read-only replay."""
from contextlib import closing
from pathlib import Path
import sys

PFO = Path(__file__).resolve().parents[1] / "pfo"


def read_forecasts():
    sys.path.insert(0, str(PFO))
    from ledger import events, open_db
    from anchors import validate
    from workflow import verify
    with closing(open_db()) as db:
        db.execute("BEGIN")
        checkpoint = validate(db)
        replay = verify(db)
        if replay["seq"] != checkpoint:
            raise ValueError("prospective ledger has an unanchored tail")
        return replay, events(db, "forecast")
