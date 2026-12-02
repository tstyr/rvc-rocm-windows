$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
foreach ($name in @('install-amd.ps1', 'update-amd.ps1', 'scripts/amd-environment.ps1', 'scripts/launch-amd.ps1')) {
    $tokens = $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile((Join-Path $root $name), [ref]$tokens, [ref]$errors)
    if ($errors) { throw ($errors | Out-String) }
}

# Run from a clean folder with spaces to exercise both batch wrappers without a GPU.
$tempRoot = Join-Path ([IO.Path]::GetTempPath()) ("RVC launch test " + [guid]::NewGuid())
New-Item -ItemType Directory -Path (Join-Path $tempRoot 'scripts') | Out-Null
try {
    . (Join-Path $root 'scripts/amd-environment.ps1')
    $fixture = Join-Path $tempRoot 'checksum [test].txt'
    [IO.File]::WriteAllBytes($fixture, [Text.Encoding]::ASCII.GetBytes('abc'))
    if ((Get-AmdFileSha256 $fixture) -ne 'BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD') {
        throw 'Installer SHA-256 check did not match the test vector.'
    }
    foreach ($name in @('start-amd.bat', 'diagnose-amd.bat', 'scripts/amd-environment.ps1', 'scripts/launch-amd.ps1')) {
        Copy-Item -LiteralPath (Join-Path $root $name) -Destination (Join-Path $tempRoot $name)
    }
    foreach ($name in @('start-amd.bat', 'diagnose-amd.bat')) {
        $message = & (Join-Path $tempRoot $name) 2>&1 | Out-String
        if ($LASTEXITCODE -ne 1 -or $message -notmatch 'AMD environment missing') {
            throw "$name did not report a missing environment: $message"
        }
    }
} finally {
    if ($fixture -and (Test-Path -LiteralPath $fixture)) { Remove-Item -LiteralPath $fixture }
    foreach ($name in @('start-amd.bat', 'diagnose-amd.bat', 'scripts/amd-environment.ps1', 'scripts/launch-amd.ps1')) {
        Remove-Item -LiteralPath (Join-Path $tempRoot $name) -ErrorAction SilentlyContinue
    }
    Remove-Item -LiteralPath (Join-Path $tempRoot 'scripts'), $tempRoot
}
Write-Host 'Windows launcher checks passed (no GPU test was performed).'
