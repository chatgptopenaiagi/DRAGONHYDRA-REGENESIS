# DragonHydra offline verification

Run 2026-12-14T08:55:05+00:00 · Python 3.15.2 · SQLite 3.53.4 · Windows

Market implementation and test files SHA-256 `51570f2e4ef9994ae278ea9eadcca6b67baf788aa111539cb91b886745ad7f41`

- **PASS · Disagreement experiment** — 72 tests. Canonical observation e6ca9148c7e465990a36b3470ac28d9fd87ba9d7e9cb573ab5f8cd1e0395d790.
- **PASS · Bundesliga holdout** — 27 tests. Recomputed holdout and SQLite index 7abe37769efd2e32c311af84bbf93ac5eb3e280e16590456653b7fd471a652d4.
- **PASS · Dynamic Probability Lab** — 41 tests. Recomputed selection, issued forecasts, scores and risk curves e489b748e8f3f6a75fc7f2d6137aed316375c5a5c3480d9b303b20f099a5ab3f.
- **PASS · Prospective ledger** — 34 tests. 2 captures, 18 fixtures, 180 forecasts, 0 reconciliations, 18 supplements. Head 15028640d0a99ccf85d06c11c2710c7ccbab54407a2e83db8e62ac856c983ca5.
- **PASS · Market editions and comparisons** — 19 tests. 27 synthetic observations. Edition 8db2a9eadd9bc7639748e4b5f8b555b0d84a9488cf41b885fdc30715bda34b4d.

**PASS** · 193 tests in passing groups.

Workers reject Python socket operations and child processes. SQLite uses disposable test databases or the two named read-only checkpoints.

This run covers the portable CPU path. Live provider access, private historical data, SQL publication, native UI, independent external engines and deployment require separate verification.
