# Global historical football intelligence

The Historical section of DragonHydra Odds Observatory reads a private, retrospective Football-Data.co.uk edition. Launch OddsObservatory.ps1 history from the project root, or choose **Global historical football intelligence** in the Prospective window. Country, competition and season select a cohort. Choose the date in a match row to inspect the original decimal prices, bookmaker or aggregate identity, stage, implied probabilities, overround and no-margin 1X2 probabilities. Team histories show observed goals scored and conceded per match. Their indices use the league-wide goals per team-match as 1.00.

**Source observations** exposes every parsed record, including quality flags, retained field values, source paths and SHA-256. The archive parser maps the old Greek HT and AT team headings to HomeTeam and AwayTeam. Input bytes remain intact. Dates are recorded calendar dates. A browser origin is acquisition evidence. Extracted folders can supply a content-inferred league and season without a proven download URL. File modification times are filesystem metadata. The first observed snapshot time and per-quote availability are separate.

## Operator commands

~~~powershell
Set-Location 'C:\xampp\DRAGONHYDRA-REGENESIS'
pwsh -NoProfile -File .\OddsObservatory.ps1 history
pwsh -NoProfile -File .\OddsObservatory.ps1 history-import
pwsh -NoProfile -File .\OddsObservatory.ps1 test
pwsh -NoProfile -File .\OddsObservatory.ps1 smoke
& 'C:\Users\Administrator\anaconda3\python.exe' -I -B -X utf8 optional/odds-observatory/historical/entry.py --deep
~~~

The Import New Historical Data button invokes the fixed native historical entry point and scans only the authorized inbox on C:. The publisher's manual-download and private research terms apply. There is no remote download, training or export route for these records. MariaDB is outside this workflow. The optional Qwen classification receives two boolean gate states from a prospective fixture only.

## Custody and publication

1. Scan the physical inbox without following reparse points. Verify a stable file and retain its bytes in the ignored state/historical/objects directory. Original ZIP containers and decompressed CSV members have distinct digests. Size, traversal, encryption and duplicate member checks come from the existing archive importer.
2. Match supported browser origins to the pinned publisher catalogue. Use byte equality where possible. For independently extracted division files, check division codes, observed match dates and a consistent season. An inferred catalogue match is labeled explicitly. Unresolved files receive an inventory reason.
3. Reuse the pinned archive quality parser for observed fields, dates, outcomes, missing cells, odds classification and row flags. A stable content/context/record number identifies a source observation. Choose one clean row per country, competition, season, date and ordered team pair. Contradictory clean scores exclude the identity from research. Flagged and overlapping source records remain inspectable. Where clean sources agree, prefer a complete half-time result, then the longest recorded payload and a deterministic identifier.
4. SQL tables prefixed gfh_ hold files, datasets, observations, unique match versions, read views, edition membership and committed fingerprints in the existing dedicated Observatory databases. The writer binds data to fixed operations. Content rows are reused by SHA-256. Each database verifies every typed field before commit. An edition becomes current locally only after both engines agree. A partial dual-store commit is retryable. The fast repeat checks the two committed markers; --deep replays the local projections and reads every stored field again.
5. State resides in optional/odds-observatory/state/historical. Source files, match rows, GUI projections and raw odds stay outside Git. The Windows C: storage preflight verifies actual database locations. SQL Server uses integrated authentication. PostgreSQL uses libpq with the single per-user PostgreSQL18 credential and local SCRAM. Imports use the operator's existing grants. PHP reads fixed documents from SQL Server via a prepared procedure running with the contained reader.
6. The seven-model evaluation uses the separately committed HIST-001 protocol. The named season and parameters are fixed. Same-day observations are updated as a batch. Historical publication clocks and price freshness are unknown. The market calibration view uses complete Bet365 preclosing H/D/A triples from the selected source row. Other providers and closing prices remain available in the comparison table. SymPy verifies the algebraic mass correction, while SciPy, R and Octave check a numeric probability vector.

The original Prospective SQLite ledger, its models, the donor material and the existing frozen research protocols remain independent of this edition. The prospective screen can open the Commander, show additional verification evidence, display full-time grid moments, and request a schema-limited gate interpretation from an existing local Qwen endpoint. The read-only gate classification must agree with the recorded policy before it is displayed.

Publisher policy: https://football-data.co.uk/contact.php. Local inventory and verification reports provide source hashes, counts, model metrics and the tested implementation identity.
