# MiauMiau Engineering Commander

The Commander connects the existing loopback Qwen listener to registered scientific experiments. Open `Commander.cmd` from the project directory for the native console. Its Scientific Instrument Center button opens the original 43 cards. The Gaussian action runs a new experiment and records its receipt in the local mission index.

Run from PowerShell in `C:\xampp\DRAGONHYDRA-REGENESIS`:

```powershell
.\Commander.ps1 status
.\Commander.ps1 gui
.\Commander.ps1 gaussian
.\Commander.ps1 gaussian-offline
.\Commander.ps1 experiment
.\Commander.ps1 live
.\Commander.ps1 mcp
.\Commander.ps1 test
.\Commander.ps1 prior-tests
.\Commander.ps1 verify
```

`gaussian` offers one function to the current Qwen listener. It accepts one exact experiment argument, makes a real stdio MCP call, compares the results with two fixed SELECT statements, and returns a small numerical object to the model. `gaussian-offline` executes the frozen mathematics using existing Anaconda libraries. `experiment` recompiles the C++ Brier fixture and compares it with the original captured Qwen and Anaconda MCP observations. `live` collects fresh model observations. Its mathematical probe status and code-review outcome are separate fields. `mcp` exercises both local adapters. The optional `copilot` command explicitly retries a local-only reviewer and returns a failure exit if it cannot substantiate the review.

## Authority and persistence

The current Codex chat owns implementation. Qwen can request a registered calculation. The client verifies the listener image, model identity metadata, alias, idle slot, function name, argument schema and scientific result. The application controls the executor. The Gaussian function accepts no paths, SQL, shell, tool definitions, random seeds or destinations from the model. The MCP server uses stdio for the bounded request and exits. Full agent mode and server-side MCP configuration are unnecessary for this interface.

The SQLite run catalog is `research/commander/state/missions.sqlite3`. Each new operation writes an individual receipt under `scratch/`; the run catalog stores its path and SHA-256. The original demonstration has its own preserved database at `observed/mission-ledger.sqlite3`. A fixed synthetic artifact and SQLite intent journal implement compare-and-swap writes, recovery after interruption and one-step rollback. SQLite serializes cooperating writers. The journal stops on a conflicting external edit. Unknown actions and the four restricted action classes have no execution authority. No original approval ticket was consumed.

The project validates C-volume mappings and checks project-controlled directories for reparse points. Managed child processes receive C-local working directories and cache locations. Protection observations cover this project and the operations it issued. They do not constitute machine-wide write tracing. The GUI and credential store of a different application are outside the Commander action interface.

## Evidence map

| Artifact | Contents |
|---|---|
| `gaussian-protocol.json`, `observed/gaussian.json` | Frozen scientific criteria and actual model/tool/result exchange |
| `observed/runtime-help.json`, `observed/browser-human.json` | Installed executable flags, process settings and human browser observations |
| `human-evidence.json`, `observed/attached-*.json` | Pavel's inference and independent PID-specific client probes |
| `RECOVERY.json`, `ASSET-REGISTRY.json` | Historical component inventory, baseline and public model hashes |
| `CAPABILITY-REGISTRY.json`, `observed/host-metadata.json` | Instrument states, SDK search scope and live metadata |
| `observed/local-code-review.json`, `observed/trace-review.json` | Rejected mathematical claims retained as regression fixtures |
| `observed/copilot-provider-default.json`, `observed/wddm.json` | Actual review context rejection and per-process GPU memory sample |
| `VERIFICATION-REPORT.md`, `ENGINEERING-RECEIPT.json`, `FROZEN-HASHES.json` | Conclusions, execution evidence and local integrity checks |
