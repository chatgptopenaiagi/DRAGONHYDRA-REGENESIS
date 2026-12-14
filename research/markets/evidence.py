"""Version 1 local file adapters and immutable, independently replayable market editions."""
from contextlib import closing
import csv
from decimal import Decimal
import io
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile

from kernel import canonical, decode, instant, sha, unique_object

VERSION = "market-observations/1"
FIELDS = ("match_id", "competition", "home", "away", "kickoff_utc", "bookmaker",
          "market", "selection", "quoted_utc", "observed_utc", "availability", "decimal_odds")
MARKETS = {"ft_1x2": ("Home", "Draw", "Away"), "ft_ou_2.5": ("Over", "Under"),
           "ft_btts": ("Yes", "No")}
KINDS = ("synthetic", "personal", "historical")
MAX_BYTES = 16 * 1024 * 1024
MAX_ROWS = 50_000
CLOCK = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)")


def utc(value):
    if not isinstance(value, str) or not CLOCK.fullmatch(value):
        raise ValueError("use an ISO timestamp with seconds and an explicit UTC offset")
    return instant(value).isoformat(timespec="microseconds").replace("+00:00", "Z")


def label(value, name):
    if (not isinstance(value, str) or not 1 <= len(value) <= 300 or
            value.strip() != value or not value.isprintable()):
        raise ValueError(f"{name} requires nonblank printable text without surrounding whitespace")
    return value


def columns(names, wanted):
    if len(names) != len(wanted) or set(names) != set(wanted):
        raise ValueError("expected exactly these distinct columns: " + ", ".join(wanted))


def sqlite_rows(body):
    if body[:16] != b"SQLite format 3\x00" or body[18:20] != b"\x01\x01":
        raise ValueError("provide a standalone rollback-journal SQLite export")
    with closing(sqlite3.connect(":memory:")) as db:
        if not hasattr(db, "deserialize"):
            raise ValueError("SQLite source import requires Python sqlite3 with deserialize support")
        db.deserialize(body)
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        if not any(r[:3] == ("main", "odds", "table") for r in db.execute("PRAGMA table_list")):
            raise ValueError("SQLite input needs an ordinary odds table")
        info = db.execute("PRAGMA table_xinfo(odds)").fetchall()
        columns([r[1] for r in info], ("source_row", *FIELDS))
        if any(r[6] or (r[5] != int(r[1] == "source_row")) for r in info) or not any(
                r[1] == "source_row" and r[2].upper() == "INTEGER" for r in info):
            raise ValueError("odds needs stored columns and source_row INTEGER PRIMARY KEY")
        for number, *values in db.execute(f"SELECT source_row,{','.join(FIELDS)} FROM odds ORDER BY source_row"):
            if type(number) is not int or number < 1:
                raise ValueError("source_row must be a positive integer")
            yield number, dict(zip(FIELDS, values))


def records(body, fmt):
    if fmt == "sqlite":
        yield from sqlite_rows(body)
    elif fmt == "csv":
        reader = csv.reader(io.StringIO(body.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, [])
        columns(header, FIELDS)
        for number, values in enumerate(reader, 1):
            if len(values) != len(header):
                raise ValueError(f"CSV record {number} has {len(values)} cells")
            yield number, dict(zip(header, values))
    elif fmt == "json":
        data = json.loads(body.decode("utf-8-sig"), object_pairs_hook=unique_object, parse_float=Decimal)
        if not isinstance(data, list):
            raise ValueError("JSON input must be an array of observation objects")
        yield from enumerate(data, 1)
    else:
        raise ValueError("supported input formats are csv, json and sqlite")


def normalize(row):
    if not isinstance(row, dict):
        raise ValueError("expected an observation object")
    columns(row, FIELDS)
    result = {k: label(row[k], k) for k in FIELDS[:4] + FIELDS[5:8] + ("availability",)}
    if result["home"] == result["away"]:
        raise ValueError("home and away must be distinct")
    if result["selection"] not in MARKETS.get(result["market"], ()):
        raise ValueError("unknown market or selection")
    for k in ("kickoff_utc", "observed_utc", "quoted_utc"):
        result[k] = None if k == "quoted_utc" and row[k] in (None, "") else utc(row[k])
    if result["quoted_utc"] and result["quoted_utc"] > result["observed_utc"]:
        raise ValueError("quote clock follows its recorded observation")
    price = row["decimal_odds"]
    status = result["availability"]
    if status not in ("open", "suspended", "unavailable"):
        raise ValueError("availability must be open, suspended or unavailable")
    if price in ("", None):
        if status == "open":
            raise ValueError("open selection requires decimal odds")
        result["decimal_odds"] = None
    else:
        value = str(price)
        if not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,8})?", value) or not 1 < Decimal(value) <= 100000:
            raise ValueError("decimal odds must exceed 1, at most 100000, with up to 8 decimal places")
        if status == "unavailable":
            raise ValueError("unavailable selection cannot carry a price")
        result["decimal_odds"] = format(Decimal(value).normalize(), "f")
    return result


def edition(body, fmt, source, rights, kind):
    if len(body) > MAX_BYTES or kind not in KINDS:
        raise ValueError("invalid evidence kind or source exceeds 16 MiB")
    meta = dict(schema=VERSION, format=fmt, source=label(source, "source"),
                rights=label(rights, "rights"), kind=kind, source_sha256=sha(body))
    source_id = sha(canonical(meta))
    fixtures, keys, rows = {}, set(), []
    for number, record in records(body, fmt):
        try:
            row = normalize(record)
            identity = tuple(row[k] for k in ("competition", "home", "away", "kickoff_utc"))
            if fixtures.setdefault(row["match_id"], identity) != identity:
                raise ValueError("conflicting match identity")
            key = tuple(row[k] for k in ("match_id", "bookmaker", "market", "observed_utc", "selection"))
            if key in keys:
                raise ValueError("ambiguous selection in a bookmaker snapshot")
            keys.add(key)
            if len(rows) >= MAX_ROWS:
                raise ValueError("edition exceeds 50000 observations")
            rows.append(dict(row, source_row=number, observation_sha256=sha(canonical([source_id, number, row]))))
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"source record {number}: {exc}") from exc
    if not rows:
        raise ValueError("empty edition")
    receipt = sha(canonical([meta, [r["observation_sha256"] for r in rows]]))
    return meta, rows, receipt


STORED = ("source_row", *FIELDS, "observation_sha256")


def replay(path, expected=None):
    with closing(sqlite3.connect(path.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        documents = db.execute("SELECT metadata,body,receipt FROM source_file").fetchmany(2)
        if len(documents) != 1:
            raise ValueError("expected one source file per edition")
        metadata, body, stored_receipt = documents[0]
        m = decode(metadata)
        meta, rows, receipt = edition(body, m["format"], m["source"], m["rights"], m["kind"])
        named_receipt = path.stem if re.fullmatch(r"[a-f0-9]{64}", path.stem) else receipt
        if m != meta or receipt != stored_receipt or receipt != named_receipt or (expected is not None and receipt != expected):
            raise ValueError("edition receipt or source provenance mismatch")
        db.row_factory = sqlite3.Row
        stored = db.execute(f"SELECT {','.join(STORED)} FROM observations ORDER BY source_row")
        for row in rows:
            saved = stored.fetchone()
            if saved is None or dict(saved) != row:
                raise ValueError(f"observation differs from source record {row['source_row']}")
        if stored.fetchone() is not None:
            raise ValueError("additional observations outside source")
    return meta, rows, receipt


def import_file(path, library, source, rights, kind, expected=None):
    fmt = path.suffix.lower().lstrip(".")
    if fmt in ("db", "sqlite3"):
        fmt = "sqlite"
    if fmt == "sqlite" and any(Path(str(path) + s).exists() for s in ("-wal", "-journal", "-shm")):
        raise ValueError("export a closed standalone SQLite file before importing")
    with path.open("rb") as stream:
        body = stream.read(MAX_BYTES + 1)
    meta, rows, receipt = edition(body, fmt, source, rights, kind)
    if expected is not None and receipt != expected:
        raise ValueError("source differs from its pinned edition")
    library.mkdir(parents=True, exist_ok=True)
    target = library / (receipt + ".sqlite")
    if not target.exists():
        with tempfile.NamedTemporaryFile(dir=library, suffix=".pending", delete=False) as handle:
            temp = Path(handle.name)
        try:
            with closing(sqlite3.connect(temp)) as db, db:
                db.execute("CREATE TABLE source_file(metadata TEXT NOT NULL,body BLOB NOT NULL,receipt TEXT NOT NULL)")
                db.execute("INSERT INTO source_file VALUES(?,?,?)", (canonical(meta).decode(), body, receipt))
                fields = ",".join(k + " TEXT" for k in STORED[1:])
                db.execute(f"CREATE TABLE observations(source_row INTEGER PRIMARY KEY,{fields})")
                db.executemany(f"INSERT INTO observations VALUES({','.join(':'+k for k in STORED)})", rows)
                db.execute("CREATE INDEX market_history ON observations(match_id,market,bookmaker,observed_utc)")
                for table in ("source_file", "observations"):
                    for op in ("INSERT", "UPDATE", "DELETE"):
                        db.execute(f"CREATE TRIGGER freeze_{table}_{op} BEFORE {op} ON {table} "
                                   "BEGIN SELECT RAISE(ABORT,'immutable edition'); END")
            replay(temp, receipt)
            try:
                os.link(temp, target)  # Atomic no-replace publication, including concurrent imports.
            except FileExistsError:
                pass
        finally:
            temp.unlink(missing_ok=True)
    replay(target, receipt)
    return dict(path=str(target.resolve()), receipt=receipt, observations=len(rows), **meta)
