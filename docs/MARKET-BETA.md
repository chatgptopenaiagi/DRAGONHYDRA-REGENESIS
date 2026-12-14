# DragonHydra Market beta 1

The release is `v0.2.0-beta.1`. Download assets from the repository's Releases page and compare their SHA-256 digests with `SHA256SUMS.txt`. [GitHub prerelease](https://github.com/chatgptopenaiagi/DRAGONHYDRA-REGENESIS/releases/tag/v0.2.0-beta.1)

| Asset | Offline use |
|---|---|
| Windows x64 EXE | Double-click to open the synthetic market-day report in your browser. From PowerShell, pass `self-check`, `compare`, `explore`, `demo`, `import`, `quotes`, `matches` or `replay`. Python is bundled. The executable is unsigned. |
| Python wheel | Install the downloaded wheel in a Python 3.11+ environment with `python -m pip install --no-index --no-deps <wheel-path>`. Use `dragonhydra-market` or `python -m dragonhydra_market` with the same commands. |
| Android APK | Open the installed **DragonHydra Market Beta** app and choose a report from the selector. It includes the synthetic market day, two-book early comparison and three-book late scenario with movement. The universal DEX package has no native ABI restriction or Internet permission. It requires Android 7.0/API 24 or later and a working System WebView. File import, arbitrary CLI cutoffs and scenario recalculation run in the EXE or wheel. |

```powershell
.\DragonHydra-Market-v0.2.0-beta.1-windows-x64.exe self-check
dragonhydra-market compare --match harbour-vale --before 2026-03-14T15:00:00Z
dragonhydra-market explore --match harbour-vale --entry-at 2026-03-14T10:00:00Z --output movement.html
```

The packages include project code and the 27-row synthetic market day. The full offline suite and sealed forecast comparisons run in the source checkout. Edition provenance is supplied by the file owner. Actual closing-line evidence, live provider entitlements, the private historical SQL edition, physical ARM64 device behavior and Linux execution require separate validation. [Edition and instrument guide](MARKET-RESEARCH.md) · [200-test verification report](verification/MARKET-002.md)

## Rebuild on Windows

Check out the release tag. Use an x64 CPython virtual environment with PyInstaller 6.22.3, setuptools 84.2.1, wheel 0.48.0 and pip. The Android path uses JDK 17, Android SDK Platform 36 and Build Tools 36.0.0. Place `java`, `javac`, `keytool` and PowerShell 7 on PATH. The SDK location defaults to the current user's Android SDK.

```powershell
.\MarketObservatory.ps1 verify
python -I -B packaging/market/build.py --out .tmp/beta-build
```

The builder stages named source files from the current Git commit and embeds that commit in all three packages. Use an empty output directory. APK signing uses a dedicated per-user beta key under LocalAppData, with the password protected by Windows DPAPI. The private key and password remain outside the packages. Rebuilding with another key produces a different APK signature. Published hashes identify the released bytes. The deterministic replay contract covers observations and calculations.
