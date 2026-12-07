# DragonHydra scientific workspace

Open the Observatory and choose **Cognitive & findings** in the top navigation. **Prospective forecasts** returns to the Chromium fixture view. **Settings → API Integration Center** opens the per-user credential controls in the same Windows application.

| View | What you can do |
|---|---|
| Findings | Read PostgreSQL, SQL Server or this workstation’s content-addressed receipts. Select a row to see measured endpoints, a contradiction flag and the exact receipt. Search by SHA-256 or page through results. Select a local receipt to request an append or retry a partial write. |
| Local Qwen | Check the model served at loopback port 18080. Select the served size, enter a scientific question or choose the fixed calibration fixture. Verify its two-number proposal with SciPy. Free-text answers remain proposals. |
| Sealed ledger & kernel | Read the local ledger, filter fixtures by league and replay the selected fixture. The replay verifies the original configuration, outcome assignments and cutoffs for the full ledger. The selected display includes probabilities, entropy, seeded Monte Carlo, numerical differences, the original receipt and supplemental hash. Brier, log loss and reliability use the separately labeled eight-row synthetic fixture. |
| Instruments | Execute the registered calibration fixture through a fixed local MCP tool. Select an engine to see its measured values, resource sample, receipt and any failed numerical endpoints. An unsupported adapter reports its status. |
| CUDA | Read temperature, memory and power on demand. Run the fixed eight-thread FP64 calibration witness. A failed or unavailable GPU witness yields the CPU rational-arithmetic result with its input hash. |
| Databases | Check each dedicated store using its existing local authentication. Read counts and ordered content fingerprints for fixtures, model runs and sealed forecasts. Fingerprints are compared within each engine because driver representations differ. |

## Authority and persistence

A new window starts in local mode. The cloud-capable operation is **Explain outcome gate** on a prospective fixture. The only scientific inputs sent to a cloud interpreter are two Boolean flags. The result must match the independently computed gate. A decline, missing key, invalid reply or unavailable provider returns to the local path. Qwen can witness the gate locally. The sealed gate remains available if Qwen is busy or unavailable.

Settings reuses the 12 entries listed in `optional/provider-center/PROVENANCE.json` and the existing per-provider Windows Credential Manager targets. A key change clears prior verification and model selection. Saved credentials persist for the current Windows user. Model lists and interpretation selection last for the current application session. OpenAI and Anthropic model discovery each request one page after a separate cost-and-destination confirmation. The returned list is available for selection. API-Sports has the single user-triggered quota-exempt account check. OpenAI and Anthropic interpretation calls each show the operation, model, method, exact HTTPS destination and the text **Cost unknown — charges possible**. Cancel is the default.

The per-user credential never enters the web page. The local consent journal records UTC time, provider ID, operation and approval or decline. Each outbound request requires its own decision. Confirmation also applies to credential replacement or removal and appending a finding. Rejected hypotheses use the same local receipt mechanism as verified observations. A GPU or raw-variance contradiction stays visible alongside the independent result. The application has no model promotion operation.

The scientific stores deduplicate by the SHA-256 of the canonical receipt bytes. PostgreSQL uses a statement trigger to reject updates, deletes and truncation. SQL Server uses a native append-only ledger table. Each database commits locally. If only one store is available, review the receipt and retry the same hash to finish replication. The other store recognizes its existing row and checks its contents. The Findings source selector also works from the local receipt archive when a database is unavailable.

## Reproduce

Run these commands from `C:\xampp\DRAGONHYDRA-REGENESIS` in PowerShell. Close only the Observatory before build and UI acceptance commands. Its app-owned loopback Apache listener occupies port 80 while the window is open. Run one window test at a time.

```powershell
.\OddsObservatory.ps1 build
.\OddsObservatory.ps1 test
.\OddsObservatory.ps1 api-smoke
.\OddsObservatory.ps1 science-smoke
.\OddsObservatory.ps1 smoke
.\OddsObservatory.ps1 replay
.\OddsObservatory.ps1 findings
```

The provider smoke test uses a disposable Credential Manager namespace and fake external transports. Scientific acceptance reads the previously approved SQL receipt, exercises the live local model and instruments, and cancels a proposed new SQL append. Local captures are in `optional/odds-observatory/state`. The current window can also be reopened or focused through `OddsObservatory.cmd`.
