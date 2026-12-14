# Reproduce the Observatory checkpoint

For beta `v0.2.0-beta.1`, the release receipt identifies the exact tagged commit, test run, build artifacts and downloaded hashes. [Beta engineering receipt](verification/MARKET-002-RELEASE.md)

For the portable CPU acceptance, run `.\MarketObservatory.ps1 verify` from the repository root. Add `--report-dir .tmp/verification` to retain the run as Markdown. The suite covers the original frozen experiments, prospective ledger, market edition and exploratory instruments using standard-library Python. The SQL-backed Windows checkpoint below has additional prerequisites. [Portable research guide](MARKET-RESEARCH.md) · [Observed portable run](verification/MARKET-001.md)

The tested implementation is `779f9910d59b52e47bf44009e415f09767f1676d`. The engineering receipt was committed at `d3da376e5e59c0fd5c0bdc20ba1b4a4060c33224`. The repository landing-page commit was `93a5cf22e184dba459375c5dfb15b529612dd098`. Use a checkout containing this guide for the copied evidence. The following commands assume PowerShell on the configured Windows workstation.

## 1. Check the original bytes and replay offline

Use the repository's existing path and Anaconda Python at `C:\Users\Administrator\anaconda3\python.exe`. A Git-only audit can also check the hashes before installing or opening any instruments.

~~~powershell
Set-Location -LiteralPath 'C:\xampp\DRAGONHYDRA-REGENESIS'
git status --short --branch
git merge-base --is-ancestor 779f9910d59b52e47bf44009e415f09767f1676d HEAD
if ($LASTEXITCODE) { throw 'Tested implementation is outside this lineage' }

$odds = 'optional/odds-observatory'
$run = Get-Content "$odds/observed/SPORTMONKS-LIVERPOOL-RECEIPT.json" -Raw | ConvertFrom-Json
$native = Get-Content "$odds/observed/DHR-NATIVE-001-receipt.json" -Raw | ConvertFrom-Json
$checks = @{
  'research/pfo/live/observatory.sqlite3' = $run.validated.retained_files_before_and_after_sha256.'research\pfo\live\observatory.sqlite3'
  'optional/odds-observatory/SEALED.json' = $run.validated.retained_files_before_and_after_sha256.'optional\odds-observatory\SEALED.json'
  'docs/evidence/scipy-calibration-eight.json' = $native.approved_finding.id
  'research/fusion/fixture.csv' = $native.approved_finding.finding.input_sha256
}
foreach ($item in $checks.GetEnumerator()) {
    if ((Get-FileHash -LiteralPath $item.Key -Algorithm SHA256).Hash -ne $item.Value) {
        throw "Checkpoint hash differs for $($item.Key)"
    }
}

.\OddsObservatory.ps1 replay
~~~

Expect ledger sequence **20**, head `15028640d0a99ccf85d06c11c2710c7ccbab54407a2e83db8e62ac856c983ca5`, two captures, 18 forecast bundles, 180 model records and zero reconciliations. Replay verifies the anchored chain and recomputes from sealed inputs. Preserve the recorded acquisition and issue clocks. A fresh capture or issuance starts a different experiment. [Checkpoint receipt](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-RECEIPT.json)

## 2. Identify the SQL edition and its schemas

On the checkpoint workstation, both dedicated databases already exist. Read their counts and engine-specific fingerprints using the bounded reader below. Credentials stay in the local authentication path.

~~~powershell
$python = 'C:\Users\Administrator\anaconda3\python.exe'
'{"operation":"stores"}' | & $python -I -B -X utf8 "$odds/science_workspace.py"
~~~

For each engine expect 18 `fixtures`, 180 `model_runs` and 180 `sealed_forecasts`. Compare the returned fingerprints with the **same engine** in `validated.sql_seal_fingerprints.stores` in the checkpoint receipt. For the shared SciPy finding, open `.\OddsObservatory.ps1 findings` and look up `46bf7556e109b91b7268177775b4917d7bcd54c94b2abb37b17cc32564bd61f7` under each database source. The hash identifies the exact original JSON bytes, including its observation timestamp. A newly run experiment receives its own timestamp and receipt.

| Schema owner | Objects and reconstruction boundary |
|---|---|
| [Core SQL schema](../optional/odds-observatory/schema.php) and [publisher](../optional/odds-observatory/store.py) | Fixtures, model runs, sealed forecasts, score grids, verification receipts, contradictions, cognitive results, historical holdout, cohort metrics, odds snapshots and publication chunks. |
| [Scientific findings](../optional/odds-observatory/scientific_findings.php) | Append-only table created through the approved findings workflow. The checkpoint's exact SciPy receipt is archived in this guide. |
| [Historical edition](../optional/odds-observatory/historical/README.md) | Separate `gfh_` tables, local staged edition and restricted source inbox. Full historical reproduction requires the original authorized files and edition. |
| [External capture writer](../optional/odds-observatory/sportsdb_store.py) | Separate `external_api_captures` tables. An operator previews a receipt and authorizes its append. No new provider request is needed to verify the existing checkpoint. |

**For a separately authorized reconstruction of the core SQL projection**, configure the existing supported local PostgreSQL 18 instance, operator's `PostgreSQL18` Credential Manager entry, SQL Server 2022 default instance with Windows integrated authentication, ODBC Driver 18 and XAMPP PHP's PDO PostgreSQL/ODBC drivers. Run `.\OddsObservatory.ps1 publish` and type `APPEND` at the prompt. The publisher can create the dedicated databases, create core tables, verify matching rows and set the publication pointer after both commits. This is a database-writing operation. Use step 1 or the bounded reader above for routine verification.

The core publisher alone cannot reconstruct the original audit, findings, external capture history or private historical edition. Exact integrated reproduction also requires the checkpoint's authorized SQL stores or their preserved copies, the matching private `optional/odds-observatory/state` artifacts and restricted inbox. A clean clone contains the sealed SQLite cohort, model supplements, schemas, tests and published evidence. A new reconstruction can reproduce the scientific values while acquiring different operational timestamps and receipts.

## 3. Reproduce the Windows acceptance checks

Use the configured workstation with .NET 10, the Visual Studio WebView2 assemblies, installed WebView2 runtime, XAMPP Apache/PHP and the local numerical engines used by the tests. Close the Observatory normally to free its binary and loopback port 80. The integrated suite reads both SQL stores and the private historical stage. One test checks the owner's pinned Sportmonks sample and reports a skip if that file is absent. [Application setup](../optional/odds-observatory/README.md) · [Historical inputs](../optional/odds-observatory/test_historical.py)

Run each command to completion in this order.

~~~powershell
.\OddsObservatory.ps1 build
.\OddsObservatory.ps1 test
.\OddsObservatory.ps1 liverpool-smoke
.\OddsObservatory.ps1 replay
~~~

The recorded build had zero warnings and errors. The test suite passed **106 tests**, including all **32** category combinations. The separate native smoke passed **seven checks** using simulated Sportmonks responses. Its output is `optional/odds-observatory/state/liverpool-ui-acceptance.json`. The final replay should return the same ledger head as step 1. [Recorded results](../optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-VERIFICATION.md) · [Archived screenshots and SciPy receipt](evidence/README.md)
