# Current scientific checkpoints

The Bundesliga disagreement gate retained 96 of 153 fixtures and increased both ensemble losses on the retained subset. The registered promotion bar failed. The complete same-fixture comparisons, block uncertainty intervals and exploratory threshold sensitivities appear in the [scientific report](research/bundesliga/REPORT.md).

~~~powershell
.\Research.ps1 show
.\Research.ps1 test
.\Research.ps1 verify
.\Research.ps1 replay
~~~

| Record | Evidence |
| --- | --- |
| Registered experiment | [Protocol](research/bundesliga/protocol.json), [research registry](research/bundesliga/REGISTRY.json), [engineering receipt](research/bundesliga/ENGINEERING-RECEIPT.json) |
| Frozen data products | [SQLite experiment index](research/bundesliga/v1/experiment.sqlite3), [read-only Observatory JSON](research/bundesliga/v1/observatory.json), [artifact hashes](research/bundesliga/v1/SHA256.json) |
| G donor recovery | [Additive recovery manifest](recovery/core-next/RECOVERY-MANIFEST.json), [donor registry](recovery/core-next/DONOR-REGISTRY.json), [mathematical findings](recovery/core-next/MATHEMATICAL-INSTRUMENTS.md), [engineering receipt](recovery/core-next/ENGINEERING-RECEIPT.json) |
| New hypotheses | [Bundesliga research backlog](research/bundesliga/RESEARCH-BACKLOG.md), [CORE NEXT research backlog](recovery/core-next/RESEARCH-BACKLOG.md) |
| Optional Godot viewer | [Local viewer and headless probe](viewer/godot/README.md), [capability receipt](viewer/godot/RECEIPT.json) |

The two additive records preserve all 42 initial artifact hashes and the original nine Observatory receipts. The private donor manifests and content are excluded from Git.
