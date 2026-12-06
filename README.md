# DRAGONHYDRA Disagreement Observatory

The observatory checks whether a probability still belongs to the correct outcome. Its first case is a documented exchange of Draw and Away in a football forecast. Both versions total 99.9%. Each receipt includes its source, values, evidence clock, comparison result and SHA-256.

## Run locally

```powershell
Set-Location -LiteralPath 'C:\xampp\DRAGONHYDRA-REGENESIS'
.\Observatory.ps1
.\Observatory.ps1 compare -InputFile .\fixtures\swap-example.json
.\Observatory.ps1 test
.\Observatory.ps1 verify
.\Observatory.ps1 replay
```

The default view shows the source date, capture date, association failures and synthetic holdout scores. `compare` accepts a JSON array of domain labels and two arrays of label/percentage pairs named `reference_pct` and `candidate_pct`. A missing comparison side produces ABSTAINED. A missing label inside a supplied claim produces CONTRADICTED. A completed comparison returns zero for any scientific disposition. A failed integrity check returns a nonzero process exit.

`verify` checks the frozen inputs, expected dispositions and observed output. `replay` emits the canonical JSON payload as one line. The committed observation uses UTF-8 and a single LF terminator. For byte comparisons on Windows use its SHA-256 from `verify`, or hash the canonical payload with the LF convention. The tools use isolated Python and the standard library. The measured reference environment is in CAPABILITY-REGISTRY.json.

## Inspect the evidence

- `RECOVERY-MANIFEST.json` contains recovery records and frozen file hashes.
- `DONOR-REGISTRY.json` lists public refs, licenses, component paths and Git blob identities.
- `evidence/historical.json` records the release description of the Football Live transposition.
- `evidence/screenshot.json` records the separately checked display and its post-kickoff observation.
- `evidence/cohort-audit.json` records upstream dataset counts, rights and observation times.
- `evidence/survivor-summary.json` records the J: working-tree comparison and private inventory digests.
- `fixtures/expectations.json` states the expected dispositions. `results/observed.json` contains the independently computed report.
- `VERIFICATION-REPORT.md` and `ENGINEERING-RECEIPT.json` record acceptance, commands and remaining uncertainty.
