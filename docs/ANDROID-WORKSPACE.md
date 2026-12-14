# Android computational workspace · v0.3.0-beta.1

Install the single signed APK on Android 7.0 (API 24) or later with System WebView. The package uses Java bytecode and Android's SQLite library. It runs on ARM64 without a native library download and also supports the x86_64 emulator. A matching beta signing certificate and increased version code allow installation over v0.2.0-beta.1. The target hardware is the Vivo V50 Lite 5G ARM64.

## Import and compare

Open the app for the bundled synthetic market day. Choose **Import** and a local UTF-8 CSV or JSON file. The file picker requests local documents. The app has no Internet permission or broad storage permission. It retains the original bytes, their SHA-256, the import mapping and normalized observations in app-private SQLite. File imports are atomic. Exact retries with the same mapping select the saved dataset. Clearing app storage or uninstalling removes the workspace.

The full format accepts the twelve Python market-observation fields. JSON uses an array of objects. A compact CSV or JSON file can supply the following five fields plus an optional `status`. The app asks for match ID, competition, home, away and kickoff for a compact file. One compact file represents one fixture. [Full schema and sample](MARKET-RESEARCH.md)

```csv
bookmaker,market,selection,odds,timestamp,status
North Book,ft_1x2,Home,2.40,2026-03-14T10:00:00Z,open
North Book,ft_1x2,Home,2.00,2026-03-14T15:00:00Z,open
South Book,ft_1x2,Home,2.10,2026-03-14T15:05:00Z,open
```

In the compact format, `timestamp` means observed time. Source update time remains unknown. An omitted or blank status yields **unreported**, retaining any supplied price. Compact-file import offers an explicit checkbox to attest that priced rows with unreported status were open. The app records that decision in the edition mapping. The full format also accepts `status` as an alias for `availability`. Open prices must exceed 1 and be at most 100,000, in ordinary decimal notation with up to eight fractional digits. Suspended rows may retain a price. Unavailable rows must have an empty price. Duplicate selections within a normalized snapshot, ambiguous fixtures, malformed records and conflicting clocks reject the file. The mobile intake limit is 2 MiB and 5,000 records.

Select a dataset, match, market, selection and observation cutoff. Use **Observations** to browse the original record order, including late arrivals. Comparisons use the latest eligible snapshot per bookmaker and the previous distinct snapshot for movement. Later partial snapshots supersede earlier complete ones. Kickoff is always excluded. For a selected observation time, **Strictly before cutoff** changes the inclusive boundary to exclusive. Highlighting includes every tied best open price. Missing, suspended, unavailable and unreported selections remain visible. A complete open bookmaker market is required for its overround and no-vig calculations.

Expand **Inputs and formulas** for the selected snapshot, source record numbers and methods. **Recorded price history** plots open observations for each book in snapshot order with gaps for non-open selections. **Export** writes the displayed comparison in JSON or CSV through the system document picker. Exports retain full-precision values, eligibility, provenance and input records. CSV prefixes formula-like bookmaker names with an apostrophe in the display column. The app requests local destinations. The user controls any subsequent sharing.

The options menu opens manual scenario editing, saved calculation search, the three frozen reports and display preferences. A scenario creates a separate labeled dataset linked to its parent edition. Enter an explicit bookmaker, timestamp, status and price. An edit replaces the matching selection in the derived copy. A new snapshot includes only the entered selection. Saved calculations retain a versioned query against an immutable edition. English, Romanian and German navigation resources follow the Android system language. Technical field names, calculation descriptions and validation diagnostics use English.

## Scientific boundary and verification

The reference implementation is `3cbeaeaec821a28adf35340a6b7df5a2c45eb4f2`, the verified v0.2.0-beta.1 tag. `7d859a8` is the earlier foundation. `OddsImport` validates input, `MarketStore` owns SQLite, `MarketMath` computes typed results, and `MarketReport` provides reproducible exports. The Activity and its script-disabled result view render these outputs. The original viewer remains a separate activity.

Prices are parsed as exact decimals. Best-price comparisons use decimal ordering. Bookmakers are ordered by Unicode code point. Market probabilities use binary64 and compensated summation in Python outcome order. Movement uses the Python reference's 28 significant digits and round-half-even decimal arithmetic before conversion to binary64. The reference checks compare each unrounded numeric result with tolerance `max(1e-12, 1e-12 × abs(Python result))`. Eligibility, nulls, winning labels, source record numbers and observed clocks must agree exactly. The comparison screen rounds numeric measures to two decimal places. JSON and CSV keep the unrounded numbers.

Build from the committed source on the configured Windows workstation and test on an explicitly selected emulator or device. The device test verifies the installed APK bytes and executes the calculation classes from that APK on Android Runtime. Its separate test DEX contains the test runner. The Python generator checks its reference source bytes against the release baseline.

```powershell
python -I -B packaging/market/build.py --android-only --out .tmp/android-workspace-build
# Install the resulting APK on the selected test device, then:
python -I -B packaging/market/android/tests/verify_device.py --serial emulator-5586 --apk .tmp/android-workspace-build/DragonHydra-Market-v0.3.0-beta.1-android-universal.apk
.\MarketObservatory.ps1 verify
```

Native calculations cover descriptive price and probability arithmetic for the three full-time markets. Prospective forecast issuance, live odds collection, private SQL datasets and advanced model execution remain outside the Android workspace. The frozen scenario report contains precomputed model results. An observed price move supplies no independent closing-line evidence or demonstrated forecasting advantage.
