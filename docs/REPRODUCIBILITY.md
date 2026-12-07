# Reproduce the verified checkpoint

This is a reproduction guide, not an instruction to reissue forecasts or populate production stores. The documented host is the configured Windows workstation. This documentation revision has not rerun its scientific tests or accessed the databases.

## 1. Pin source and prerequisites

The last published implementation/documentation checkpoint before this revision is `93a5cf22e184dba459375c5dfb15b529612dd098`. The [Liverpool receipt](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-RECEIPT.json) names tested implementation `779f9910d59b52e47bf44009e415f09767f1676d`. The earlier [native receipt](../optional/odds-observatory/observed/DHR-NATIVE-001-receipt.json) names `4f5dd01931859223e954ae4cead6ad3f24c0dd76`.

~~~powershell
Set-Location -LiteralPath 'C:\xampp\DRAGONHYDRA-REGENESIS'
git status --short
git rev-parse HEAD
git ls-remote origin HEAD
~~~

Do not reset or checkout an older commit over the active laboratory. Use a separately authorized isolated checkout for historical source experiments. The current launcher enforces the exact root above; a relocated clone requires an adapted launcher and is not the measured host configuration.

Prerequisites are PowerShell 7, existing Anaconda Python at C:\Users\Administrator\anaconda3\python.exe, .NET 10 SDK, installed WebView2 assemblies/runtime, configured local XAMPP PHP/Apache and database clients. NuGet sources are disabled in this project. The integrated checks require the dedicated local databases, the existing per-user PostgreSQL18 Credential Manager entry, SQL Server integrated authentication and a free port 80. The native scientific smoke test also uses local instruments and the existing Qwen listener. See [launcher](../OddsObservatory.ps1), [project](../optional/odds-observatory/Observatory.csproj), [native guide](../optional/odds-observatory/NATIVE-WORKSPACE.md) and [fusion guide](../research/fusion/README.md).

The repository retains the prospective ledger and frozen index/anchors. Check exact retained hashes against the [Liverpool receipt](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-RECEIPT.json). Private historical source archives, SQL database files, per-user credentials, binaries, latest screenshots and state markers are not recreated by Git. Restore them only from the authorized local custody/backup process. A fresh clone cannot reproduce the live 250,817-match edition without its original private data. Do not download data or install services as part of this verification.

## 2. Offline verification and recorded acceptance commands

From the exact configured project root, verify without opening a new forecast cycle:

~~~powershell
.\Observatory.ps1 verify
.\Prospective.ps1 verify
.\OddsObservatory.ps1 replay
.\Commander.ps1 verify
~~~

Expected recorded prospective result: 18 fixtures, 180 model records, 20 ledger events, zero reconciliations; ledger head:

`15028640d0a99ccf85d06c11c2710c7ccbab54407a2e83db8e62ac856c983ca5`

The [original prospective guide](../research/pfo/README.md) describes the anchor and replay contract. Do not run cycle, capture, issue, reconcile, seal, publish or history-import for documentation-only verification.

To reproduce the recorded Liverpool engineering acceptance on the configured host, close only the Observatory normally, if authorized. Run native window tests sequentially. The following commands build and may create ignored local test/state artifacts; they are not required merely to inspect the repository:

~~~powershell
.\OddsObservatory.ps1 build
.\OddsObservatory.ps1 test
.\OddsObservatory.ps1 liverpool-smoke
.\OddsObservatory.ps1 replay
.\OddsObservatory.ps1 liverpool
~~~

Expected at the tested revision: build exit 0 without warnings/errors, 106 regression tests (including 17 Liverpool tests), seven native-window checks and all 32 include combinations. The Liverpool smoke uses the real local MCP protocol with synthetic payloads and simulated denials; no live Sportmonks calls or production appends. See [verification](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-VERIFICATION.md).

Earlier native acceptance commands, for a separately authorized local run:

~~~powershell
.\OddsObservatory.ps1 api-smoke
.\OddsObservatory.ps1 science-smoke
.\OddsObservatory.ps1 smoke
.\OddsObservatory.ps1 findings
~~~

These were recorded as 51 provider UI checks and 22 scientific workspace checks in the earlier report. Do not add those earlier counts to the later 106/7 suite as if they were one execution. The science smoke reads existing SQL findings, exercises local engines and cancels a proposed new append. The provider smoke uses isolated vault entries and fake transports. Consult [native report](../optional/odds-observatory/observed/DHR-NATIVE-001-verification.md) for the exact earlier test commands and observed limits.

## 3. Database schemas and read-only verification

The canonical implementations, rather than hand-written replacement SQL, are the schema references:

| Scope | Implementation |
| --- | --- |
| Original SQLite blobs/events, uniqueness and append-only triggers | [ledger.py](../research/pfo/ledger.py) |
| Mirrored fixtures, model_runs, sealed_forecasts, scoreline_grids, verification_receipts, contradiction_log, cognitive_instrument_results, historical_matches, cohort_metrics, odds_snapshots, publication_chunks and publications | [schema.php](../optional/odds-observatory/schema.php) |
| Fixed database operations, read procedures and fingerprints | [dbcli.php](../optional/odds-observatory/dbcli.php) |
| scientific_findings: id char(64), payload (PostgreSQL text / SQL Server varchar(7000)) | [scientific_findings.php](../optional/odds-observatory/scientific_findings.php) |
| external_api_captures: receipt_sha256, source, tier, entity_type, remaining_quota, source_url, acquired_utc, evidence_cutoff_utc, raw_sha256, receipt_json, raw_base64 | [sportsdb_store.py](../optional/odds-observatory/sportsdb_store.py) |
| Historical edition gfh_ tables and publications | [historical/sqlstore.py](../optional/odds-observatory/historical/sqlstore.py) |

Schema creation/provisioning and actual import are privileged operations, not part of this read-only reproduction. For an isolated new environment, review the registered DDL and adapter operations in the pinned source; obtain separate approval for provisioning the dedicated stores, restoring authorized artifacts and running publication. There is no claim of a portable one-command restore of the private historical edition.

Use Cognitive & findings → Databases to inspect the dedicated stores and Findings to read the exact receipt ID below. The recorded stores are PostgreSQL database dragonhydra_odds (public schema) and SQL Server database DragonHydraOdds (dbo schema). Read-only examples for PostgreSQL, on the already selected authorized database:

~~~sql
SELECT COUNT(*) FROM public.fixtures;
SELECT COUNT(*) FROM public.model_runs;
SELECT COUNT(*) FROM public.sealed_forecasts;
SELECT id, payload FROM public.scientific_findings
WHERE id = '46bf7556e109b91b7268177775b4917d7bcd54c94b2abb37b17cc32564bd61f7';
SELECT source, receipt_sha256, raw_sha256
FROM public.external_api_captures ORDER BY receipt_sha256;
~~~

For SQL Server use the same SELECT statements with dbo instead of public on DragonHydraOdds. Counts alone do not prove integrity: run the existing read-only fingerprint adapter and compare each engine with its own recorded fingerprints.

| Table | PostgreSQL fingerprint | SQL Server fingerprint |
| --- | --- | --- |
| fixtures (18) | 76327edaca00185f09165260cd3f599e922c1f72b31c335ff937bf6d788e0f8f | 44f81ad6b65e95711314bc538060d738a172b958e5bc1c1bfc24070b60bc21aa |
| model_runs (180) | 359459a6da8e9225a79ba559bde82dcc9703780fa7c313a2e42bef8919aac1cf | 7340e61889fc79417059dccfd04e6390263d469de35f06848085bd5386253fa2 |
| sealed_forecasts (180) | 53417dd9f3f2e2431297445efb85219390695747b48a0510fd423ae037d6b074 | 90d5723656639b7867bdba44acbb8b5746978190aee3dedac17eaeb14d78f781 |

Source: [recorded SQL fingerprints](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-RECEIPT.json). The earlier SciPy write changed findings from zero to one per engine. Later Liverpool acceptance read two TheSportsDB captures in each store and zero Sportmonks captures. The additional TheSportsDB capture's origin was not established; do not claim both were authorized by the single Arsenal action.

## 4. Verify the approved SciPy receipt bytes

The [canonical SciPy finding](evidence/scipy-finding.json) reproduces the approved finding object from the [native engineering receipt](../optional/odds-observatory/observed/DHR-NATIVE-001-receipt.json). It is compact UTF-8 without a BOM or trailing newline, using the repository's sorted-key canonical encoding. Numeric spelling matters.

~~~powershell
$expected = '46bf7556e109b91b7268177775b4917d7bcd54c94b2abb37b17cc32564bd61f7'
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath '.\docs\evidence\scipy-finding.json').Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw 'SciPy finding hash mismatch' }
$actual
~~~

Compare that hash and canonical payload with the read-back from both stores. Do not hash a pretty-printed JSON display, a CSV export or a terminal line ending instead of the original bytes. For other retained artifacts, use the [evidence index](evidence/README.md) and the original engineering receipts.

## 5. Finish

Confirm the working tree is clean with git status --short. Compare all recorded fingerprints and retain any discrepancies. Treat failures, unavailable adapters and absent local state as explicit results. Do not repair them by altering the protected scientific records. Successful replay does not validate future forecasting performance, current provider access, token rotation or a fresh workstation deployment.
