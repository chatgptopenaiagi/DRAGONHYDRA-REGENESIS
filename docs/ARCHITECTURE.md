# Architecture and authority

Baseline: source checkpoint 93a5cf22e184dba459375c5dfb15b529612dd098. This document describes the recorded implementation and separates it from proposed extensions. See the [original architecture](../ARCHITECTURE.md) and [scientific method](../SCIENTIFIC-METHOD.md) for the deterministic recovery kernel.

## Components and trust boundaries

~~~mermaid
flowchart TD
    H[Human operator] --> UI[Native Odds Observatory]
    UI --> K[Local kernel and sealed replay]
    UI --> A[Explicit request authorization]
    A --> C[Credential Manager and bounded provider adapter]
    C --> E[External evidence preview]
    UI --> M[Bounded local MCP instruments]
    M --> F[Local scientific receipts]
    E --> W[Separate receipt-specific write approval]
    F --> W
    W --> P[PostgreSQL dedicated database]
    W --> S[SQL Server dedicated database]
    K --> L[SQLite prospective ledger and frozen supplements]
    P --> V[Verified read-back and publication]
    S --> V
    V --> UI
~~~

The native .NET Windows shell hosts a WebView2/PHP read surface and native scientific/settings panels. The application owns its loopback Apache listener on port 80; it detects a conflicting listener rather than taking over another service. The PHP reader checks ordered publication chunks and their SHA-256. The current local inference endpoint is 127.0.0.1:18080; only its served model was exercised. The CPU reference and local replay remain independent of inference and external networks.

## Temporal and scientific integrity

The prospective SQLite ledger stores source blobs by SHA-256 and ordered events with sequence, identity, UTC observation time, predecessor and content hash. Issuance is anchored before kickoff. Source publication, local capture, evidence cutoff and later outcome revision have distinct meanings. Verification checks the first-seal anchor, chain, eligible evidence, configuration and outcome-keyed probabilities. Supplemental score grids and later audit receipts reference, rather than replace, the original issued records.

The 18-fixture cohort contains ten model records per fixture. A later historical capture cannot establish availability before the original cutoff. Provider probabilities are external hypotheses. Rejected hypotheses and numerical contradictions remain inspectable. A matching SHA-256 demonstrates byte agreement with the referenced record, not truth, external timestamp certification or immunity to an administrator replacing local evidence and history.

[Prospective protocol and integrity](../research/pfo/README.md) · [Frozen supplemental index](../optional/odds-observatory/SEALED.json)

## Mirrored storage

| Store | Responsibility |
| --- | --- |
| SQLite | Original prospective issuance ledger, source blobs and replay |
| PostgreSQL 18 (dragonhydra_odds) | Dedicated normalized scientific records, findings and external evidence; local Credential Manager authentication |
| SQL Server 2022 (DragonHydraOdds) | Matching dedicated records and materialized publications; Windows integrated authentication; constrained read procedures |
| Local archive | Content-addressed receipts and private state for offline access |

The fixed schema and operations are [schema.php](../optional/odds-observatory/schema.php), [dbcli.php](../optional/odds-observatory/dbcli.php), [scientific_findings.php](../optional/odds-observatory/scientific_findings.php), [sportsdb_store.py](../optional/odds-observatory/sportsdb_store.py) and [historical SQL store](../optional/odds-observatory/historical/sqlstore.py).

Scientific findings and external API captures use content-addressed keys. PostgreSQL uses append-only statement triggers for those tables; SQL Server uses native append-only ledger tables. The publication schema checks every typed field on matching row identities. The engines commit independently: this is not a distributed atomic transaction. A partially committed receipt is reviewed and retried by exact identity, never duplicated. A materialized edition becomes current locally only after both stores acknowledge it. Database fingerprints use each engine's own driver byte representation; compare before/after within an engine, not across the two engines.

The private historical edition has its own gfh_ tables, observations, source hashes and edition membership. It is not the prospective ledger. Raw historical data and current edition state are not shipped in Git. See [historical custody](../optional/odds-observatory/historical/README.md).

## Authorization gates

| Action | Required boundary |
| --- | --- |
| Local kernel, replay and read-only findings | No external account or cloud call |
| Local Qwen and registered MCP instruments | Bounded local operation; unavailable engines explicitly reported |
| External model discovery or interpretation | Fresh provider, operation, destination and cost confirmation; Cancel by default |
| API-Sports account check | Explicit user-triggered, previously classified quota-exempt check |
| TheSportsDB / Sportmonks acquisition | Operator-triggered bounded request; quota and subscription checks |
| Credential replacement/removal | Native per-user Credential Manager controls and confirmation |
| Scientific or external evidence append | Preview and separate receipt-specific operator approval |
| Forecast issuance, reconciliation or publication | Separate explicit operational scope; never a consequence of browsing or importing external evidence |

Cloud interpretation starts disabled. The recorded cloud-capable gate explanation sends only two Boolean flags. Invalid or unavailable replies, absent keys and declined calls return to the local path. Provider identity and model selection do not grant spending permission. Never include a personal token in a URL, browser payload, log or source file. Do not equate synthetic testing with live account entitlement.

## External evidence adapters

TheSportsDB V1 uses its public test key; V2 is optional and separately confirmed. Sportmonks uses its own per-user credential, Authorization header and entity-specific quota journal. The Liverpool panel supports five independent includes, all unchecked by default; zero selected categories requests base metadata. HTTP 403 ends that request. Named or ambiguous restrictions are shown and a reduced request requires fresh authorization. No automatic retries or pagination. Rate-limit and empty-result evidence stays separate from successful matches. Only separately approved captures may enter the mirrored evidence stores.

The stock Sportmonks MCP 1.5.0 is not the runtime adapter: source and package inspection found token-in-URL authentication and automatic startup requests. The local three-tool stdio adapter is bounded and tested with synthetic data. See [audit](../optional/odds-observatory/SPORTMONKS-MCP-AUDIT.md).

## Offline behavior and limits

A missing API key, expired quota, unreachable network or unavailable local model must not disable kernel computations or sealed forecast viewing. A local finding archive remains usable without the SQL servers. Features that specifically require a service report unavailability rather than fabricating results. Offline replay still requires its preserved local ledger and anchors. Private historical data is not reconstructed from a clone.

Open issues: live Sportmonks token rotation and entitlements; production cloud calls; least-privilege writer provisioning; Rust batch adapter; controlled quantization comparisons; future ComfyUI integration. The current cohort had zero reconciled outcomes at the recorded checkpoint, so no prospective superiority is established.
