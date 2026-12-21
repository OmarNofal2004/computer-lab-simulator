$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonCommand = if (Get-Command py -ErrorAction SilentlyContinue) { 'py' } else { 'python' }
& $pythonCommand -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.12 or newer, then run setup.ps1 again.' }
& '.\.venv\Scripts\python.exe' -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed. Check internet access and retry.' }
Write-Host 'Setup complete. Run start.ps1 to open the simulator.'
