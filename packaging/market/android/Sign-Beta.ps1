param([Parameter(Mandatory)][string]$InputApk, [Parameter(Mandatory)][string]$OutputApk,
      [Parameter(Mandatory)][string]$SignerJar)
$ErrorActionPreference = 'Stop'
$directory = Join-Path $env:LOCALAPPDATA 'DragonHydraRegenesis\MarketBetaSigning'
[IO.Directory]::CreateDirectory($directory) | Out-Null
$key = Join-Path $directory 'market-beta.p12'
$secret = Join-Path $directory 'pass.dpapi'
if (!(Test-Path -LiteralPath $secret)) {
    if (Test-Path -LiteralPath $key) { throw 'Restore the matching signing credential for the existing key' }
    $pass = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(48))
    $encoded = ConvertFrom-SecureString (ConvertTo-SecureString $pass -AsPlainText -Force)
    [IO.File]::WriteAllText($secret, $encoded)
}
$secure = ConvertTo-SecureString ([IO.File]::ReadAllText($secret))
$env:DHR_MARKET_KEYPASS = [Net.NetworkCredential]::new('', $secure).Password
try {
    if (!(Test-Path -LiteralPath $key)) {
        & keytool -genkeypair -storetype PKCS12 -keystore $key -storepass:env DHR_MARKET_KEYPASS -alias market-beta -keyalg RSA -keysize 3072 -validity 10000 -dname 'CN=DragonHydra Market Beta'
        if ($LASTEXITCODE) {throw 'Beta key generation failed'}
    }
    & java -jar $SignerJar sign --ks $key --ks-key-alias market-beta --ks-pass env:DHR_MARKET_KEYPASS --v4-signing-enabled false --out $OutputApk $InputApk
    if ($LASTEXITCODE) {throw 'APK signing failed'}
    & java -jar $SignerJar verify --verbose --print-certs $OutputApk
    if ($LASTEXITCODE) {throw 'APK signature verification failed'}
} finally {
    Remove-Item Env:DHR_MARKET_KEYPASS
}
