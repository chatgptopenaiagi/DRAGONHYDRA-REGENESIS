# Liverpool Odds & Predictions verification

On 7 December 2026 the native DragonHydra Odds Observatory rendered the Liverpool panel and successfully exercised category selection, whole-page subscription denial, operator-controlled retry and offline access to sealed forecasts. Tested application commit 779f9910d59b52e47bf44009e415f09767f1676d is in the independent local repository.

| Check | Observed result |
|---|---|
| Application build | Exit 0, zero warnings and zero errors |
| Observatory regression suite | 106 passed, including 17 Liverpool tests and the prior external evidence tests |
| Include routing | All 32 combinations of the five category controls produced exactly the expected includes on the single team-8 endpoint |
| Native main-window smoke | Seven checks passed. The panel rendered two synthetic fixtures through real local MCP stdio. A simulated HTTP 403 offered a reduced request, showed the authorization dialog again, and retained the previous display when the retry was declined. |
| Sealed replay | 18 fixtures, 180 model records, 20 ledger events and zero reconciliations. Ledger head 15028640d0a99ccf85d06c11c2710c7ccbab54407a2e83db8e62ac856c983ca5. |
| Databases | PostgreSQL and SQL Server each matched its own earlier fingerprints for all fixture, model-run and sealed-forecast rows. Both external capture tables contained the same two TheSportsDB receipts at final read-back. |
| File preservation | The sealed index, prospective SQLite file, active historical edition marker and three previous source-acceptance files matched their recorded pre-increment SHA-256 values. |

The screenshot shows a synthetic example with fixed clocks. Its home/draw/away provider percentages are 51.5 / 27 / 21.5 and its best observed decimal prices are 2.15 / 3.40 / 3.80. The second fixture deliberately has missing market coverage. Neither synthetic fixture matches a sealed prospective game. A separate regression uses an actual anchored local forecast to exercise the exact side-and-kickoff join, all ten local models, and the independent SciPy grid checks. This tests matching and arithmetic, with no inference about forecasting performance.

The real Liverpool endpoint and account entitlements were untested. The operator controls the five categories, and each live request opens a fresh native approval dialog. This verification used zero live Sportmonks API calls, accessed no real Sportmonks token, and made zero changes to either production SQL database. Synthetic captures and failure receipts exercised isolated writers. The account-level token rotation was unverified, and the earlier proposed single synthetic Sportmonks SQL append remains pending.

The earlier authorized live Arsenal lookup has receipt b0190e4ef4296a09a0d7cc96ad58bc2f65bbfbf718f3f13b2a0e1b07fdc7872f and payload SHA-256 0876565a5777c6026afb2bd136f01853f73a79934c8e8d6c7f9eba4662f29653. Both stores already held that exact row when it was checked. The private journal also recorded a separate V1 upcoming request outside that acceptance action. At this increment's read-back, each SQL table held one additional TheSportsDB receipt, c0940621948ed252314e6051d18ea711546f0e4a3b9a5369772d420cd77c989f. Its origin was not established. No Sportmonks rows were present.

## Reproduce

Run these commands from C:\xampp\DRAGONHYDRA-REGENESIS.

~~~powershell
.\OddsObservatory.ps1 build
.\OddsObservatory.ps1 test
.\OddsObservatory.ps1 liverpool-smoke
.\OddsObservatory.ps1 replay
.\OddsObservatory.ps1 liverpool
~~~

The source audit is in optional/odds-observatory/SPORTMONKS-MCP-AUDIT.md. Machine-readable evidence is in optional/odds-observatory/observed/SPORTMONKS-LIVERPOOL-RECEIPT.json. The ignored state directory contains liverpool-suite.txt, liverpool-build.txt, liverpool-ui-acceptance.json, liverpool-replay.txt and liverpool-offline-window.png. The engineering receipt pins these local artifacts.
