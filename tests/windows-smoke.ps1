$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
foreach ($name in @('install-amd.ps1', 'update-amd.ps1', 'scripts/amd-environment.ps1', 'scripts/launch-amd.ps1', 'scripts/report-amd.ps1')) {
    $tokens = $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile((Join-Path $root $name), [ref]$tokens, [ref]$errors)
    if ($errors) { throw ($errors | Out-String) }
}

# Run from a clean folder with spaces to exercise both batch wrappers without a GPU.
$tempRoot = Join-Path ([IO.Path]::GetTempPath()) ("RVC launch test " + [guid]::NewGuid())
$sourceFiles = @('start-amd.bat', 'diagnose-amd.bat', 'report-amd.bat', 'CHANGELOG.md',
    'scripts/amd-environment.ps1', 'scripts/launch-amd.ps1', 'scripts/report-amd.ps1')
New-Item -ItemType Directory -Path (Join-Path $tempRoot 'scripts') | Out-Null
try {
    . (Join-Path $root 'scripts/amd-environment.ps1')
    $fixture = Join-Path $tempRoot 'checksum [test].txt'
    [IO.File]::WriteAllBytes($fixture, [Text.Encoding]::ASCII.GetBytes('abc'))
    if ((Get-AmdFileSha256 $fixture) -ne 'BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD') {
        throw 'Installer SHA-256 check did not match the test vector.'
    }
    foreach ($name in $sourceFiles) {
        Copy-Item -LiteralPath (Join-Path $root $name) -Destination (Join-Path $tempRoot $name)
    }
    foreach ($name in @('start-amd.bat', 'diagnose-amd.bat')) {
        $message = & (Join-Path $tempRoot $name) 2>&1 | Out-String
        if ($LASTEXITCODE -ne 1 -or $message -notmatch 'AMD environment missing') {
            throw "$name did not report a missing environment: $message"
        }
    }
    $reportLauncher = Join-Path $tempRoot 'report-amd.bat'
    $reportRoot = Join-Path $tempRoot 'logs/community-reports'
    $null = & $reportLauncher -InventoryOnly
    if ($LASTEXITCODE -ne 0) { throw 'Inventory must work before installing Python.' }
    $null = & $reportLauncher
    if ($LASTEXITCODE -ne 1) { throw 'Missing environment must fail diagnostics.' }
    $reports = @(Get-ChildItem -LiteralPath $reportRoot -Filter 'community-report.json' -Recurse -File |
        ForEach-Object { Get-Content -LiteralPath $_.FullName -Raw -Encoding UTF8 })
    if ($reports.Count -ne 2 -or ($reports -join ' ') -match '(?i)[a-z]:[\\/]|access.token|PATH=') {
        throw 'Unexpected content or count in shareable reports.'
    }
    $parsed = @($reports | ForEach-Object { $_ | ConvertFrom-Json })
    if (@($parsed | Where-Object mode -eq 'inventory').Count -ne 1 -or
        @($parsed | Where-Object { $_.diagnostics.error -eq 'project-python-unavailable' }).Count -ne 1) {
        throw 'The reports must distinguish inventory from missing Python.'
    }
} finally {
    if ($fixture -and (Test-Path -LiteralPath $fixture)) { Remove-Item -LiteralPath $fixture }
    foreach ($name in $sourceFiles) {
        Remove-Item -LiteralPath (Join-Path $tempRoot $name) -ErrorAction SilentlyContinue
    }
    if ($reportRoot -and (Test-Path -LiteralPath $reportRoot)) {
        foreach ($run in Get-ChildItem -LiteralPath $reportRoot -Directory) {
            Remove-Item -LiteralPath (Join-Path $run.FullName 'community-report.json') -ErrorAction SilentlyContinue
            Remove-Item -LiteralPath $run.FullName
        }
        Remove-Item -LiteralPath $reportRoot, (Join-Path $tempRoot 'logs')
    }
    Remove-Item -LiteralPath (Join-Path $tempRoot 'scripts'), $tempRoot
}
Write-Host 'Windows launcher checks passed (no GPU test was performed).'
