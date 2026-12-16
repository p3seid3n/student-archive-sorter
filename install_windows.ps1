$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Install Python 3.11+ from python.org first." }
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { throw "Install Ollama from ollama.com and reopen PowerShell." }
if (-not (Get-Command tesseract -ErrorAction SilentlyContinue)) { throw "Install Tesseract OCR with German, English and French language packs and add it to PATH." }
py -3 -m venv .venv
if ($LASTEXITCODE) { throw "venv failed" }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE) { throw "pip failed" }
ollama pull qwen3-vl:4b
if ($LASTEXITCODE) { throw "Model download failed; ensure Ollama is running." }
Write-Host "Launch: .\.venv\Scripts\python.exe app.py"
tesseract --list-langs
