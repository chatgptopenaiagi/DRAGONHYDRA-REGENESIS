# DragonHydra Market Observatory beta 1 engineering receipt

Release `v0.2.0-beta.1` was published on 14 December 2026 at 09:59:12 UTC. The public GitHub release ID is `481421290`. Its tag points to `3cbeaeaec821a28adf35340a6b7df5a2c45eb4f2` on the lineage of baseline `7d859a83e2a01e7ff7db51a0327696526afefc24`. [Public prerelease and downloads](https://github.com/chatgptopenaiagi/DRAGONHYDRA-REGENESIS/releases/tag/v0.2.0-beta.1)

| Published file | Bytes | SHA-256 |
|---|---:|---|
| DragonHydra-Market-v0.2.0-beta.1-android-universal.apk | 33,436 | `08895766f28ddaa478b1548e950a7cb2d9d7027cdf88b03031b0c5220021f93a` |
| DragonHydra-Market-v0.2.0-beta.1-windows-x64.exe | 11,616,945 | `f15ea75a11d78bfdd6cbda7c8a66ab806c981eaaa969f0b83f3049d88e5ce475` |
| dragonhydra_market-0.2.0b1-py3-none-any.whl | 24,906 | `c0fb3a1af1871ed24564fe1f280598eacb53bebbf0cf0a3ad0e12a2ef15aae2d` |
| SHA256SUMS.txt | 346 | `9493d63f5730f4384188ccfb50e8bc09df3d4900e88b1b0c09c7b8880b7c1c4a` |

## Acceptance observations

- **Scientific replay.** A clean clone of the tagged commit passed 200 tests on Windows with Python 3.15.2 and SQLite 3.53.4. The 26 market tests include seven new regressions. All 180 sealed forecasts and 18 supplements replayed at head `15028640d0a99ccf85d06c11c2710c7ccbab54407a2e83db8e62ac856c983ca5`, with zero reconciliations. Version 1 reproduced the baseline scenario HTML SHA-256 `3069ff32fd2bcb9311729cd140ae781e8431af087ea2c9e8b6fd916eb2aee972`. [Verification report](MARKET-002.md)
- **Desktop distributions.** The standalone x64 executable and an offline installation of the wheel passed their packaged self-check from outside the checkout. The wheel replayed the EXE-created edition. Both generated the same version-2 Harbour–Vale HTML as the source CLI and the Android bundled scenario, SHA-256 `45b262f5ce9fcb03f429c7f2a77fb435750c75f3e3e52bcfe55db222fd548ffe`.
- **Android.** The universal DEX APK installed and cold-launched on a fresh x86_64 API 37 emulator in airplane mode. The market day, early comparison and late scenario rendered in System WebView. Package metadata declares minimum API 24, target API 36 and no Internet permission. APK Signature Scheme v2 and v3 verified with beta certificate SHA-256 `f063ff21b55bcc2fe43e1262d19b2dfc3cb7006046fc2bb33316507c0d533d25`.
- **Publication.** The public release API returned `prerelease=true` and `draft=false`. All four unauthenticated downloads matched the local hashes and GitHub asset digests. The previous checkpoint remained available as the latest stable release.

## Limits and next research step

The APK reads three precomputed reports. Arbitrary imports and recalculation run in the wheel and EXE. The EXE lacks Authenticode signing. Physical ARM64 hardware, Linux execution, live entitlements and the private historical SQL edition were outside this acceptance. Source observation times describe custody as declared by the supplier. The next research step is to compare observed price ratios against a permissioned feed with independently identified closing prices and measure coverage by bookmaker.
