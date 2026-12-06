# Scientific architecture

The data path begins with identified source bytes. Acquisition records their Git or release identity, source rights, publication basis and actual local observation time. A small evidence card carries the labeled values into a deterministic comparison. The public registries contain source metadata. Private survivor bytes stay outside the Git lineage.

| Instrument | Implementation | Observable contract |
| --- | --- | --- |
| Scientific memory | Recovery manifest, ledger, observed JSON and local Git | Each evidence revision carries an identity, actual capture timestamp, parent hash and content hash. The Git commit anchors the chain against replacement. |
| Temporal intelligence | `kernel.ledger`, `as_of`, `training_before` | Select eligible evidence under an explicit clock. Verify the chain before selection. |
| Contradiction engine | `kernel.compare` | Compare label sets and named values, reject malformed claims and abstain on inadequate reference evidence. |
| Probability observatory | `observatory.py`, `Observatory.ps1` | Print human-readable receipts or emit frozen schema-1 JSON. |
| Uncertainty laboratory | `instruments.py`, `experiment.py` | Report log loss, Brier score, entropy, calibration, intervals, model disagreement and sensitivity. |
| Evolution engine | `experiment.run` | Freeze model parameters after training and blending after calibration. Compare five forecasts on the same later outcomes. |
| Computational scheduler | `scheduler.py` | Select the tested single-worker Python CPU backend after a reference check. Store separate timing samples. |
| Domain interface | Ordered labels and labeled percentage pairs | Supply an explicit schema for each domain. Football scoring uses a validated Home/Draw/Away adapter. A binary non-sport fixture tests the general interface. |

## Optional Godot viewer design

A 2D view could place Home, Draw and Away on fixed lanes and draw source and claim probabilities from each audited receipt. Selecting the Draw lane would expose the originating document, percentage difference and receipt hash. An evidence timeline could apply the same as-of cutoff and withhold later observations. A separately labeled synthetic display could turn seeded Monte Carlo scorelines into a heatmap and a pitch replay. A richer 3D view would need a measured rendering and interaction budget.

Python owns the scientific results. The existing interchange is versioned offline JSON. A future JSONL stream could carry one verified receipt per record. Read-only local REST updates and an independent MCP adapter are later options. Rust or C++ GDExtension work depends on a measured need. Executable identity, coordinator CLI observations, template discovery and outstanding integration checks are in CAPABILITY-REGISTRY.json.

## Storage and concurrent access

Frozen JSON remains the replay contract. SQLite is the default design choice for a local receipt database when indexed lookup or transactions are required. The CPU reference verified a SQLite in-memory query. Parquet snapshots with DuckDB are proposed for frozen analytical scans, with source hashes, schema versions and explicit temporal cutoffs retained.

PostgreSQL is optional for concurrent temporal evidence and scientific catalogs. An append-only writer role would insert immutable revisions and receipts. Read-only views would expose bounded as-of results. Python/Anaconda, Rust, C++ via libpq and .NET via Npgsql are candidate adapters. A Godot viewer would consume versioned JSON or a read-only local REST endpoint. MCP would expose typed read-only tools with fixed limits. Direct database credentials are unnecessary for either interface.

An isolated synthetic fixture restore would test backup integrity, row counts, content hashes and historical replay before adopting the backend. The capability registry records the installed binaries, conflicting time-scoped directory observations and the unresolved least-privilege access prerequisite. No server or database integration was exercised.
