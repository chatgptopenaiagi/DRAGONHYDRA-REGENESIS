# Optional SQL Server research

SQLite remains the single-user offline receipt store. Parquet preserves independently hashable columnar snapshots. DuckDB can aggregate those snapshots where an isolated engine is available. PostgreSQL 18 is a candidate for concurrent temporal catalogs with restricted writers and read-only views. SQL Server could support temporal revision history, calibration aggregates, analysis cubes, full-text evidence search and DQS checks after independent fixture validation. Application publication, observation and availability timestamps must be carried explicitly. SQL Server system versioning describes database change time.

Preregister one identical frozen corpus, availability predicate, outcome keys, receipt checksum and calibration query across engines. Verify row parity, counts, null policy and numeric tolerance first. Then compare warm/cold latency, median and tail across fixed repetitions, peak working set and disk bytes on the same host. Use temporary isolated fixtures and least-privilege access in a separately authorized experiment. Record unreachable engines and uncertainty. Integration requires a measured workload benefit.

The root backlog and capability registry are protected by earlier receipts. This directory extends them and references their original hashes. The optional credential UI follows this discovery as a separate desktop component.
