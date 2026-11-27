$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
& npm.cmd --prefix .tools/foundry install --ignore-scripts --no-audit --no-fund @foundry-rs/forge-win32-amd64@1.5.1 @foundry-rs/anvil-win32-amd64@1.5.1 @foundry-rs/cast-win32-amd64@1.5.1
if ($LASTEXITCODE -ne 0) { throw 'Foundry installation failed' }
New-Item -ItemType Directory -Force .tools/bin | Out-Null
foreach ($binary in @('forge', 'cast', 'anvil')) {
    Copy-Item -LiteralPath ".tools/foundry/node_modules/@foundry-rs/$binary-win32-amd64/bin/$binary.exe" -Destination ".tools/bin/$binary.exe"
}
$compilerList = Invoke-RestMethod 'https://raw.githubusercontent.com/ethereum/solc-bin/gh-pages/windows-amd64/list.json'
$compilerName = $compilerList.releases.'0.8.30'
$compiler = $compilerList.builds | Where-Object { $_.path -eq $compilerName } | Select-Object -First 1
Invoke-WebRequest "https://raw.githubusercontent.com/ethereum/solc-bin/gh-pages/windows-amd64/$compilerName" -OutFile .tools/solc.exe
$actualHash = (Get-FileHash -LiteralPath .tools/solc.exe -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actualHash -ne $compiler.sha256.Replace('0x', '')) { throw 'Compiler checksum mismatch' }
& .tools/bin/forge.exe test --root chain --use (Resolve-Path .tools/solc.exe).Path -vv
if ($LASTEXITCODE -ne 0) { throw 'Solidity tests failed' }
