$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.\.venv\Scripts\python.exe')) {
    throw 'Run setup.ps1 once before starting the simulator.'
}
& '.\.venv\Scripts\python.exe' -m streamlit run app.py
