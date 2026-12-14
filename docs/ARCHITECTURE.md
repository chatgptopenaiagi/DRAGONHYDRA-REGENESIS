# How a forecast reaches the Observatory

## Portable market editions

The Market Observatory is a Python standard-library reader and a PowerShell launcher. Its local import runs through source decoding, record validation, normalization, content hashing and atomic SQLite publication. Each immutable edition holds its exact source bytes and an indexed observation table. A reader opens the edition read-only and replays its source before querying. Earlier editions remain usable after corrections. The operator can keep the receipt independently.

Market calculations select one coherent bookmaker snapshot per match, market and clock. A self-contained HTML report renders the Python results and their evidence. An optional exact fixture join reads the prospective ledger in one verified read transaction. Odds, scenarios and exploratory comparisons have no write path to issuance, outcomes or the SQL publication pointer. [Baseline assessment](MARKET-BASELINE.md) · [File contracts, clocks and entry points](MARKET-RESEARCH.md)

## Sealed publication

A forecast has three durable representations. The local SQLite ledger records what the laboratory issued and when. PostgreSQL 18 (`dragonhydra_odds`) and SQL Server 2022 (`DragonHydraOdds`) each hold the normalized edition served to the Observatory. All three preserve the original fixture receipt. [Issuance ledger](../research/pfo/ledger.py) · [SQL publication](../optional/odds-observatory/store.py)

| Stage | Data and integrity check |
|---|---|
| Acquire | The prospective adapter records the OpenLigaDB source, acquisition time and raw-body hash. Publication time remains unknown where the source supplies no clock. [Capture provenance](../research/pfo/SOURCES.json) |
| Issue | A fixture bundle binds the eligible evidence, kickoff, cutoff, model configuration and ten labeled forecasts. Each event incorporates the previous event hash. Replay checks the chain against the seal anchors. Later results and revisions become separate events. [Protocol](../research/pfo/protocol.json) · [Anchors](../research/pfo/anchors.py) |
| Publish | The publisher checks the sealed model keys, vectors, cutoff and receipt against the comparison CSV. It populates fixture, model, probability, score-grid and verification tables in both engines. Rows have stable identities and hashes. [Schema](../optional/odds-observatory/schema.php) |
| Read | The local pointer advances after both stores acknowledge the edition. PHP reads ordered JSON chunks from the selected SQL Server publication for WebView2. A partial database commit leaves the previous edition selected. Retrying the same verified edition checks existing rows. [Store operations](../optional/odds-observatory/dbcli.php) · [Windows guide](../optional/odds-observatory/README.md) |
| Verify | A bounded MCP instrument compares a selected fixture's score models with independent numerical engines. A fresh verification receipt or a scientific finding can be appended after confirmation. The original issue retains its own timestamp and hash. [Fixture verification](../optional/odds-observatory/audit_mcp.py) · [Findings schema](../optional/odds-observatory/scientific_findings.php) |

## Optional evidence and operator decisions

**TheSportsDB.** The operator selects a V1 lookup or schedule request, or confirms a V2 request using a personal key. The capture journal records the acquisition clock, source, status and response hash. A quota response sets a cooldown. A subsequent attempt requires an operator action. [Capture implementation](../optional/odds-observatory/sportsdb_capture.py)

**Sportmonks Football V3.** A Liverpool request covers one page and only the selected categories. The native dialog identifies the destination, scope and possible charges. The bounded instrument reads the per-user token and sends it in the HTTPS Authorization header. An HTTP 403 can reject the whole page. The operator can remove a suspected include and authorize a fresh request. HTTP 429 or zero remaining quota blocks the affected entity until reset. Cached results and the labeled synthetic example remain available offline. [MCP audit and endpoint contract](../optional/odds-observatory/SPORTMONKS-MCP-AUDIT.md)

**Import.** The intake compares candidates with protected fixtures and historical observations. Previewing a capture and authorizing its mirrored SQL append are separate actions. Raw hashes, acquisition clocks and decisions live in the external evidence record. Provider predictions appear as external hypotheses alongside an exact-side, exact-kickoff match when one exists. [Append-only writer](../optional/odds-observatory/sportsdb_store.py) · [Comparison](../optional/odds-observatory/sportmonks_prices.py)

**Credentials and interpretation.** The native Settings page uses a distinct Windows Credential Manager target per provider. SQL Server uses Windows integrated authentication. PostgreSQL uses the operator's `PostgreSQL18` target. A potentially billable interpretation requires per-request approval. Cancelling leaves local interpretation and the mathematical instruments available. [Native acceptance](../optional/odds-observatory/observed/DHR-NATIVE-001-verification.md)

## Offline boundary

A machine with the local runtime and frozen repository inputs can verify the 18 fixture bundles without Internet access or a database login. The full SQL-backed window also needs its local services and current publication. At the checkpoint, the WPF shell hosted a WebView2 view served by XAMPP Apache/PHP on loopback. MariaDB stayed stopped. The separately licensed historical archive and writable source journals remain on the workstation. [Replay instructions and prerequisites](REPRODUCIBILITY.md)
