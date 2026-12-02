param([ValidateSet('start', 'diagnose')][string]$Mode)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'amd-environment.ps1')
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path (Get-AmdRuntimeDirectory $root) 'Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    [Console]::Error.WriteLine('AMD environment missing. Run install-amd.ps1. / AMD用仮想環境がありません。install-amd.ps1を実行してください。')
    exit 1
}

Set-AmdRuntimeDefaults
Push-Location $root
try {
    if ($Mode -eq 'diagnose') {
        & $python -X utf8 -X faulthandler -m scripts.diagnose_amd --report 'logs/amd-diagnostics.json' @args
        exit $LASTEXITCODE
    }
    $env:APPLIO_AMD_NATIVE = '1'
    $env:PATH = "$root;$env:PATH"
    & $python -X utf8 -c 'from rvc.lib.amd_runtime import rx7600_device; rx7600_device()'
    if ($LASTEXITCODE -ne 0) {
        [Console]::Error.WriteLine('AMD GPU check failed. Run diagnose-amd.bat. / AMD GPUの確認に失敗しました。diagnose-amd.batを実行してください。')
        exit $LASTEXITCODE
    }
    & $python -X utf8 app.py @args
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
