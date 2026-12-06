"""Bounded read-only SQLite projection versus a disposable Parquet copy. Run under Anaconda."""
import hashlib
import json
from pathlib import Path
import sqlite3
import statistics
import tempfile
import time
import pyarrow as pa
import pyarrow.parquet as pq

here=Path(__file__).resolve().parent
src=here/"live"/"observatory.sqlite3"
sql="""SELECT json_extract(e.payload,'$.fixture') AS fixture,m.key AS model,
       json_extract(m.value,'$.p.Home') AS home,json_extract(m.value,'$.p.Draw') AS draw,
       json_extract(m.value,'$.p.Away') AS away FROM events e,json_each(e.payload,'$.models') m
       WHERE e.kind='forecast' ORDER BY fixture,model"""
# Cast encoded JSON to text for SQLite versions enforcing the JSON BLOB restriction.
sql=sql.replace("e.payload","CAST(e.payload AS TEXT)")
def timed(fn):
    elapsed=[]
    for i in range(6):
        t=time.perf_counter_ns();result=fn()
        if i:elapsed.append((time.perf_counter_ns()-t)/1e6)
    return result,statistics.median(elapsed)
with sqlite3.connect(src.resolve().as_uri()+"?mode=ro",uri=True) as db:
    db.execute("PRAGMA query_only=ON")
    rows,sql_ms=timed(lambda:db.execute(sql).fetchall())
    names=["fixture","model","home","draw","away"]
    t=pa.table({name:[r[i] for r in rows] for i,name in enumerate(names)})
    scratch=here/".tmp";scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as s:
        dest=Path(s)/"frozen.parquet";pq.write_table(t,dest)
        q,parquet_ms=timed(lambda:pq.read_table(dest).to_pylist())
        assert [tuple(x[k] for k in names) for x in q]==rows
        print(json.dumps({"rows":len(rows),"keyed_probability_cells":len(rows)*3,"exact_parity":True,
            "sqlite_projection_median_ms":sql_ms,"parquet_read_median_ms":parquet_ms,
            "repetitions":5,"warmups":1,"parquet_bytes":dest.stat().st_size,"sqlite_file_bytes":src.stat().st_size,
            "projection_sha256":hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(",",":")).encode()).hexdigest(),
            "scope":"same projection; SQLite includes JSON extraction, Parquet pre-materialized. Excludes export time; no comparative engine ranking."}))
