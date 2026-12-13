# One-command pipeline on Windows: preprocess -> train -> export -> headers.
#
#   powershell -ExecutionPolicy Bypass -File scripts\run_pipeline.ps1
#
# Activates .venv (or venv) in the repo root if present, points preprocess.py at
# the JGA25 captures, and stops at the first failing step.

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

foreach ($candidate in @(".venv", "venv")) {
    $activate = Join-Path $candidate "Scripts\Activate.ps1"
    if (Test-Path $activate) {
        . $activate
        Write-Host "== venv: $candidate ($(python -V 2>&1))"
        break
    }
}

if (-not $env:MHE_RAW_DIR) { $env:MHE_RAW_DIR = "data/raw/jga25" }
$env:PYTHONIOENCODING = "utf-8"
Write-Host "== MHE_RAW_DIR=$env:MHE_RAW_DIR"

python scripts/check_env.py

$steps = @(
    @{ name = "[1/5] preprocess";        cmd = { python src/training/preprocess.py } },
    @{ name = "[2/5] train";             cmd = { python src/training/train.py } },
    @{ name = "[3/5] export tflite";     cmd = { python scripts/export_v3_tflite.py } },
    @{ name = "[4/5] model_data.h";      cmd = { python scripts/generate_model_header.py } },
    @{ name = "[5/5] norm_params.h";     cmd = { python scripts/generate_norm_params.py } }
)

foreach ($step in $steps) {
    Write-Host ""
    Write-Host "== $($step.name)"
    & $step.cmd
    if ($LASTEXITCODE -ne 0) {
        Write-Host "!! failed: $($step.name) (exit $LASTEXITCODE)"
        exit $LASTEXITCODE
    }
}

Write-Host ""
Write-Host "== done. Flash with: cd src\inference; pio run -t upload"
