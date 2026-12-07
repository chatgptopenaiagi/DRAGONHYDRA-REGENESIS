# Sportmonks Football V3 source audit

**Decision.** The Observatory uses its own three-tool stdio adapter for Sportmonks. A stock upstream launch would transmit an account token in a URL and consume quota before the operator could approve a request.

## Source custody

On 7 December 2026 the read-only review pinned GitHub commit 3de90ecdb99fac4cde9ad5d3c5da239f7394b738 and npm package @sportmonks/football-mcp-server 1.5.0. The npm binary name is sportmonks-football-mcp-server. Only the scoped registry artifact was audited. The seven downloaded Git files matched the pinned Git tree's blob IDs. The five-file npm archive matched the registry SHA-512 integrity value. The local SHA-256 values below identify the bytes inspected. Registry signature verification and a reproducible TypeScript build were outside this static review. [Git tree](https://github.com/SportMonks/MCP/tree/3de90ecdb99fac4cde9ad5d3c5da239f7394b738) · [npm 1.5.0](https://www.npmjs.com/package/@sportmonks/football-mcp-server/v/1.5.0)

| Artifact | SHA-256 |
|---|---|
| npm tarball | ae4079f10efbadb677ac6e237250bbf0405a553696287ffb5a93725ab2e38058 |
| Published dist/index.js | c568b199e1b9fedb718ff1b479028223462ca326c03fbb7cd6feb7bc2ab8e99a |
| Git src/index.ts | 379a5032ba631e38d94afd4ff9b41e091cc09d7f921ca43a0440c8d18b68851e |
| package.json in both inputs | ab3656d0d6e92a5fe53ea416c60363ba50e1fd644b3a2bdb6d42373c5cc77ba2 |
| Git package-lock.json | 3482b08d91b32afc60ff76a045bb1e5fcfdb9a90e63436943c54535ececeaebb |

The source and package each declare MIT licensing and Node ≥18. The manifest declares one direct runtime dependency, @modelcontextprotocol/sdk ^1.29.0. The repository lock resolves 1.29.0 and lists 185 non-root package entries, including 91 without the dev flag. The lockfile uses an unscoped root package name. The published package omits the lockfile. TypeScript, Node types, ts-node and Vitest are development dependencies. The prepublish script runs build and test. No upstream scripts or installed dependencies were executed. There was no transitive code or vulnerability assessment. [Package manifest](https://github.com/SportMonks/MCP/blob/3de90ecdb99fac4cde9ad5d3c5da239f7394b738/package.json)

## Upstream behavior

| Surface | Static finding |
|---|---|
| Authentication | Reads SPORTMONKS_API_TOKEN from the environment. apiRequest sets the api_token search parameter and passes the resulting URL to fetch. The debug URL logger masks that parameter, which does not change the outbound URL. |
| Startup | main awaits initializeReferenceData before connecting stdio. Two parallel authenticated walks fetch core types and football states. fetchAllPages requests more pages while pagination.has_more is true. Startup therefore has a variable request cost. |
| Network and quota | GET uses a 20-second abort timer and the platform fetch redirect behavior. HTTP 429 becomes a structured rate-limit error. This code has no persistent per-entity cooldown based on remaining or resets_in_seconds. It gives the caller retry advice. Upstream error responses can carry provider response text. |
| Tools | tools/list returns JSON input schemas. The 24 named tools include search, team, fixtures, odds, standings, historic seasons, transfers and match facts. The get_matches schema accepts multiple options. Some handlers perform several provider reads. Tool invocation proceeds directly to the handler. |
| Additional surfaces | Three prompt templates and two resources are declared. Reading the OpenAPI resource can fetch a specification from a separate Vercel host. The audit did not contact that host. |
| Logs | Every tool call records its arguments, elapsed time and result on stderr and, by default, in a temporary JSON-lines log. File logging can be turned off. URL logging is separately configurable. |

Source locations cover authentication and upstream error handling around lines 756–843, automatic pagination and initialization around 861–950, logging around 958–1016, tool schemas from 3583, OpenAPI retrieval around 4334, and stdio bootstrap at 4718. These behaviors were cross-checked in the published JavaScript. [Pinned TypeScript](https://github.com/SportMonks/MCP/blob/3de90ecdb99fac4cde9ad5d3c5da239f7394b738/src/index.ts) · [Upstream logging](https://github.com/SportMonks/MCP/blob/3de90ecdb99fac4cde9ad5d3c5da239f7394b738/OBSERVABILITY.md)

## Local instrument and UI

Open the Liverpool panel with OddsObservatory.ps1 liverpool or use Cognitive & findings → External data sources → Odds & Predictions. View offline example runs the real local MCP protocol over stdio against a fixed synthetic payload. Open last local capture checks the receipt and payload hashes. The request tool accepts only start, days, page and a category selection. It opens the native operator confirmation before reading the Sportmonks entry in Windows Credential Manager. A programmatic approval flag is absent from the tool schema. The destination is fixed to HTTPS on api.sportmonks.com for team 8. Each accepted operation makes one GET using the Authorization header. An empty selection asks for the base fixture page. The default window is 14 calendar dates including the start, with a supported range of 1–31. [Team fixture endpoint](https://docs.sportmonks.com/v3/endpoints-and-entities/endpoints/fixtures/get-fixtures-by-date-range-for-team)

| Choice | Requested include |
|---|---|
| Fixtures and participants | participants |
| Scores | scores |
| Bookmaker odds | odds |
| Sportmonks predictions | predictions.type |
| Expected goals | xGFixture.type |

A 403 rejects the entire page. The panel offers to remove only a selected category. It marks named categories using the provider's error fields, or presents possible restrictions if the provider gives no reason. Clicking a reduced request opens a fresh consent dialog. League access itself can still prevent a base-fixture request. HTTP 429 and exhausted Fixture quotas use the shared Sportmonks journal and the reported reset clock. The GUI makes no automatic retry or second-page request.

The native SQL preview can append a capture independently to PostgreSQL and SQL Server after a separate receipt-specific confirmation. SHA-256 covers the capture metadata and its original payload hash. Completed successful captures retain the original bytes. For a complete 403 or 429 body only the observed SHA-256, status, quota and metadata are retained. The empty binary field in a mirrored failure represents withheld bytes. Such a failure cannot be replayed as a match. If one SQL transaction succeeds while its peer is unavailable, the exact same receipt can be submitted again after review.

The UI maps each quote to its fixture, bookmaker and explicit outcome in the standard full-time result market. Suspended and stopped quotes are excluded. Reported fixture participants determine home and away. A missing participant include permits a fixture-ID preview without a team assignment. Provider probabilities must carry the fulltime-result-probability type code and three valid labeled percentages. Missing observations display as unavailable. xG uses the expected-goals type code. Provider estimates are external hypotheses. Exact kickoff and both sides must match a single sealed fixture before local model comparisons appear. For a match, the panel reports provider-minus-local percentage points, the sealed cutoff, receipt and independent SciPy grid agreement. A later historical acquisition cannot establish that the provider estimate was available at forecast cutoff. [Probability schema](https://docs.sportmonks.com/v3/tutorials-and-guides/tutorials/odds-and-predictions/predictions/probabilities) · [Expected goals](https://docs.sportmonks.com/v3/tutorials-and-guides/tutorials/expected/includes)

Sportmonks lists the Danish Superliga and Scottish Premiership for the permanent Free Plan. Predictions, xG and Premium Odds are add-ons. Sportmonks distinguishes its Standard Odds Feed from its Premium product. Premier League coverage and the account's accessible seasons, odds and prediction entitlements require account evidence. The supplied 50-row historical sample provides parser coverage only. [Free Plan FAQ](https://www.sportmonks.com/faq/) · [Feed coverage](https://www.sportmonks.com/football-api/premium-odds-feed/)

## Reproduction on the local workstation

Run from the project directory in PowerShell.

~~~powershell
.\OddsObservatory.ps1 build
.\OddsObservatory.ps1 test
.\OddsObservatory.ps1 liverpool-smoke
.\OddsObservatory.ps1 replay
.\OddsObservatory.ps1 liverpool
~~~

The local MCP server entry is optional/odds-observatory/sportmonks_mcp.py and uses the existing Anaconda environment with -I -B. The UI starts its short-lived stdio client when an operator selects an action. No npm installation, background registration or token in MCP configuration is required.
