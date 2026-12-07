# DragonHydra Odds Observatory

Open **Settings → External data sources** for TheSportsDB and Sportmonks V3 captures. **Odds & Predictions** opens the Liverpool fixture window, including a local example. The five checkboxes control the precise includes in one operator-approved GET. A denied page shows possible restricted categories and offers an explicitly confirmed reduced request. Run `OddsObservatory.ps1 liverpool` to open this panel directly. [Sportmonks audit and instrument guide](SPORTMONKS-MCP-AUDIT.md)


Open **OddsObservatory.cmd** in the Regenesis project. The Windows window launches its own XAMPP Apache process on 127.0.0.1:80 and loads the authenticated PHP application in WebView2. Close the window to release the listener. If another application owns port 80, the Observatory reports that conflict. MariaDB stays stopped.

## Using a fixture

Select a league, kickoff window or the retained-outcome filter. The Models tab shows as-issued home/draw/away probabilities. Selecting any model cell opens the vector and receipt information. The right panel shows regular-time final-score probabilities when the laboratory supplied a score grid. The 6 × 6 viewport covers scores from 0–0 through 5–5. The leading score and top three use the complete grid. Use **Instruments → Inspect full score grid** for its tails. An empty grid means that model supplied only an outcome forecast.

The gate governs the ensemble's home/draw/away decision. Its registered limits are 0.965 normalized entropy and 0.12 total variation. The gate trace shows both observed values. Exact-score retention and next-goal timing have no registered policy in this cohort. The most probable scoreline is a descriptive mode. The initial cohort has no reconciled results, so prospective Brier and log-loss fields are empty. Historical draw reliability for comparable BL1 models comes from the separately labeled 153-match DHR-BL-001 holdout with its own model configuration.

F6 focuses fixtures, arrow keys navigate the list, and F7 focuses the model grid. Use arrow keys and Enter in the grid. F5 or **Run independent verification** opens the native confirmation for the selected receipt. It invokes the fixed stdio MCP tool verify_fixture for static Poisson, dynamic Poisson and dynamic Dixon–Coles. SciPy, R and Octave return signed differences for each labeled probability. Every new verification append requires operator confirmation. The status light displays the latest recorded check. Missing, unavailable or contradictory evidence has its own display. Commander requests enqueue only the selected fixture, instrument and model for human review.

## Local stores and provenance

The original Prospective SQLite ledger and raw OpenLigaDB captures remain the issuance records. Its first-seal anchor and hash chain guard replay. The dedicated PostgreSQL database dragonhydra_odds and SQL Server database DragonHydraOdds each hold normalized records and an immutable materialized JSON publication. Publication checks every typed field in each store, then atomically advances a local pointer. The engines commit independently. A partial failure can be retried after confirmation and the previous published edition remains visible until both stores acknowledge the new one. Matching row identities must match their stored content.

The window reads the selected publication from SQL Server with Windows integrated authentication via ODBC Driver 18 and local shared memory. Prepared reader procedures execute as a contained, no-login user with three SELECT grants. PHP checks ordered chunks and SHA-256 before rendering. Issuance, supplemental diagnostic and subsequent verification clocks have distinct meanings. An audit is supplemental evidence. It never changes an issued forecast. PostgreSQL credentials are retrieved from the operator's per-user Windows Credential Manager target PostgreSQL18 only by the bounded native bridge. The initial operator account had provisioning privileges. Supplying a dedicated least-privilege writer for routine operation remains a deployment decision. The browser receives neither database credential.

The project-owned Apache configuration exposes one exact loopback route. A new session capability connects each native window to the read-only PHP surface. A browser CSV upload validates an exact sealed tabulation. Only a subsequent native confirmation can initiate the paired database operation. There is no capture, bookmaker, model-generation or purchase interface. Fresh OpenLigaDB captures are a separate explicit Prospective operation. Local source provenance and attribution are in research/pfo/protocol.json and research/pfo/SOURCES.json (OpenLigaDB, ODbL-1.0).

## Reproduce on this workstation

Run from the project directory. Build uses installed .NET 10, Visual Studio's WebView2 assemblies and the installed WebView2 runtime. NuGet sources are disabled for this project. The receipt lists the versions that were observed. The documented integrated tests require the current two databases, a readable PostgreSQL18 entry and a free port 80. Close the Observatory window before running the test or smoke commands.

~~~powershell
Set-Location -LiteralPath 'C:\xampp\DRAGONHYDRA-REGENESIS'
pwsh -NoProfile -File .\OddsObservatory.ps1 build
pwsh -NoProfile -File .\OddsObservatory.ps1 replay
pwsh -NoProfile -File .\OddsObservatory.ps1 test
pwsh -NoProfile -File .\OddsObservatory.ps1 smoke
pwsh -NoProfile -File .\Prospective.ps1 test
pwsh -NoProfile -File .\Commander.ps1 verify
.\OddsObservatory.cmd
~~~

For another compatible Prospective cohort, issue and anchor its forecasts in the existing Prospective tools first. Run OddsObservatory.ps1 seal to create new post-issue diagnostic receipts, followed by OddsObservatory.ps1 publish. The latter asks the operator to type APPEND to publish that edition to both databases. Existing supplemental parents and model records are checked for immutability. Additional model types or new protocol editions require a reviewed schema and interface extension. Replay and viewing never issue forecasts.

## Files and export format

- web/ contains the Chromium interface and PHP reader. serve.py deploys only its PHP handler to the project-owned XAMPP site. httpd-odds.conf and php.ini are private to this application.
- schema.php and dbcli.php define the transactions and registered queries. store.py verifies the scientific projection against source evidence and builds the mirrored publications. operations.py handles confirmed actions and content-addressed export.
- SEALED.json maps original forecast event hashes to supplemental SHA-256 digests in sealed/. State and binary build products are ignored by Git. state/active-publication.json names the edition committed in both databases. state/committed-audits/ holds local operation receipts.
- **Export sealed receipt + CSV** writes state/exports/<bundle digest>/comparison.csv and receipt.json. Repeating an export for the same published fixture and audit produces identical bytes. The JSON contains the publication, original event, supplemental evidence, reconciled outcome, revisions, latest verified audit, and CSV digest.
- The Prospective tool's native exchange format is JSON. The Observatory defines fixture comparison CSV v1 as UTF-8 with LF endings, one row per sealed model in protocol order. It preserves the outcome label association and full stored numeric precision. Columns in order are fixture, league, scheduled_utc, forecast_id, model, Home, Draw, Away, entropy_bits, decision, brier, log_loss, receipt, configuration_sha256, cutoff_utc and supplement_sha256. Unscored losses are empty. SQL and native export use the same frozen bytes. No historical market-odds file was supplied for this cohort.
- observed/ contains the implementation acceptance report and receipt. The report distinguishes real SQL/UI observations from scientific outcomes still awaiting evidence.
