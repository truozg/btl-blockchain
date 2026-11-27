param([string]$Python = "python")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
& $Python -c "import sys; assert sys.version_info >= (3,12), 'This pinned environment requires Python 3.12 or newer'"
if ($LASTEXITCODE -ne 0) { throw "Python 3.12 or newer is required" }
& $Python -m venv .venv
if ($LASTEXITCODE -ne 0) { throw "Cannot create Python environment" }
& .venv/Scripts/python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Cannot install requirements" }
& .venv/Scripts/python.exe -m pip check
if ($LASTEXITCODE -ne 0) { throw "Dependency check failed" }
Write-Output "Python ready. Install Foundry 1.5.1 and Solidity 0.8.30 separately for the local chain demo."
