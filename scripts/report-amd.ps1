param(
    [switch]$InventoryOnly,
    [switch]$Smoke,
    [ValidateRange(0, 63)][int]$ExperimentalGpuIndex,
    [string]$Python
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'amd-environment.ps1')
$root = Split-Path -Parent $PSScriptRoot
$experimental = $PSBoundParameters.ContainsKey('ExperimentalGpuIndex')
if (($InventoryOnly -and ($Smoke -or $experimental -or $Python)) -or
    ($Smoke -and ($experimental -or $Python)) -or ($Python -and -not $experimental)) {
    throw 'Use -InventoryOnly, -Smoke, or -ExperimentalGpuIndex separately. -Python requires an experimental index.'
}
$mode = if ($InventoryOnly) { 'inventory' } elseif ($experimental) { 'experimental-fp32' } else { 'rx7600' }
$relative = 'logs/community-reports/' + [guid]::NewGuid().ToString('N')
$work = Join-Path $root $relative
$null = New-Item -ItemType Directory -Path $work
$env:PYTHONIOENCODING = 'utf-8'

function Get-PublicValue($Value, [string]$Pattern) {
    $text = ([string]$Value).Trim()
    if ($text -cmatch $Pattern) { return $text }
}

function Get-PublicNumber($Value) {
    if ($Value -is [int] -or $Value -is [long] -or $Value -is [decimal] -or
        ($Value -is [double] -and -not ([double]::IsNaN($Value) -or [double]::IsInfinity($Value)))) {
        return $Value
    }
}

function Read-RunStatus([string]$Name) {
    $file = Join-Path $work $Name
    if (Test-Path -LiteralPath $file -PathType Leaf) {
        try { return Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json }
        catch { return $null }
    }
}

function Get-FailureCategory([string]$Text) {
    switch -Regex ($Text) {
        'matching TheRock device packages|GPU architecture could not be identified' { return 'matching-device-packages-unavailable' }
        'experimental GPU index is not visible' { return 'gpu-index-not-visible' }
        'Windows ROCm PyTorch is required|No module named .*torch|WinError 126|WinError 127' { return 'rocm-runtime-unavailable' }
        'not detect|not detected|no HIP GPUs' { return 'target-gpu-not-detected' }
        'out of memory|paging file|WinError 1455|bad allocation|memory allocation (still )?failed' { return 'out-of-memory' }
        'non-finite|nan gradient|inf gradient' { return 'non-finite-values' }
        'not supported|not implemented|invalid device function|no kernel image' { return 'unsupported-operation' }
        'FFmpeg and ffprobe|smoke-test model assets' { return 'smoke-prerequisites-unavailable' }
        default { return 'diagnostic-or-test-failed' }
    }
}

function Invoke-ReportWorker([string]$Module, [string[]]$Arguments, [int]$Seconds, [string]$Stage) {
    Write-Host "Running $Stage (up to $Seconds seconds)..."
    $process = $null
    try {
        # The module and arguments use only fixed values and generated relative paths.
        $process = Start-Process -FilePath $Python -WorkingDirectory $root -WindowStyle Hidden -PassThru `
            -ArgumentList (@('-X', 'utf8', '-X', 'faulthandler', '-m', $Module) + $Arguments) `
            -RedirectStandardOutput (Join-Path $work "$Stage.stdout.log") `
            -RedirectStandardError (Join-Path $work "$Stage.stderr.log")
        # Acquire a handle before the process exits so ExitCode stays available.
        $null = $process.Handle
        if ($process.WaitForExit($Seconds * 1000)) {
            return [ordered]@{ status = 'completed'; exit_code = $process.ExitCode }
        }
        return [ordered]@{ status = 'timeout' }
    } catch {
        return [ordered]@{ status = 'worker-unavailable' }
    } finally {
        if ($process) {
            if (-not $process.HasExited) {
                & "$env:SystemRoot\System32\taskkill.exe" /PID $process.Id /T /F 2>$null | Out-Null
                $null = $process.WaitForExit(5000)
            }
            $process.Dispose()
        }
    }
}

$namePattern = '^[A-Za-z0-9][A-Za-z0-9 ()+._-]{0,99}$'
$versionPattern = '^[0-9][A-Za-z0-9.+_-]{0,63}$'
$archPattern = '^gfx[0-9a-f]+$'
$checkPattern = '^(matmul|conv1d|conv2d|conv_transpose1d|fft|stft|stft_40k_training|attention|weight_norm|autograd|adamw)/(fp32|fp16|amp)$|^(tensor_transfer|vram_accounting|device_enumeration)$'
$report = [ordered]@{
    schema = 1
    mode = $mode
    project = (Get-Content -LiteralPath (Join-Path $root 'CHANGELOG.md') -Encoding UTF8 |
        ForEach-Object { if ($_ -match '^## (v[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.-]+)?)$') { $Matches[1] } } |
        Select-Object -First 1)
    hardware = [ordered]@{}
    diagnostics = [ordered]@{ status = 'untested' }
    smoke = [ordered]@{ status = 'untested' }
}
$git = Get-Command git.exe -ErrorAction SilentlyContinue
if ($git -and (Test-Path -LiteralPath (Join-Path $root '.git'))) {
    $report.project_commit = Get-PublicValue (& $git.Source -C $root rev-parse --verify HEAD 2>$null) '^[0-9a-f]{40,64}$'
}

try {
    $windows = Get-CimInstance Win32_OperatingSystem | Select-Object -First 1
    $computer = Get-CimInstance Win32_ComputerSystem
    $report.hardware = [ordered]@{
        windows_version = Get-PublicValue $windows.Version $versionPattern
        windows_build = Get-PublicValue $windows.BuildNumber '^[0-9]{4,6}$'
        cpu = @(Get-CimInstance Win32_Processor | ForEach-Object { Get-PublicValue $_.Name $namePattern })
        system_memory_bytes = [uint64]$computer.TotalPhysicalMemory
        windows_amd_adapters = @(Get-CimInstance Win32_VideoController |
            Where-Object { $_.Name -match '^(AMD|Radeon)\b' } | ForEach-Object {
                [ordered]@{ name = Get-PublicValue $_.Name $namePattern; driver = Get-PublicValue $_.DriverVersion $versionPattern }
            })
    }
} catch {
    $report.hardware = @{ error = 'windows-inventory-unavailable' }
}

$exitCode = 0
if (-not $InventoryOnly) {
    if (-not $Python) { $Python = Join-Path (Get-AmdRuntimeDirectory $root) 'Scripts/python.exe' }
    if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) {
        $report.diagnostics = @{ status = 'untested'; error = 'project-python-unavailable' }
        $exitCode = 1
    } else {
        $Python = (Resolve-Path -LiteralPath $Python).ProviderPath
        Set-AmdRuntimeDefaults
        $report.runtime = [ordered]@{}
        $arguments = @('--report', "$relative/diagnostics-private.json")
        if ($experimental) {
            Write-Host 'Experimental FP32 diagnostic only. This GPU is unverified for RVC training.'
            $arguments += @('--experimental-device', [string]$ExperimentalGpuIndex)
        }
        $run = Invoke-ReportWorker 'scripts.diagnose_amd' $arguments 180 'diagnostics'
        $diagnostic = Read-RunStatus 'diagnostics-private.json'
        foreach ($key in 'python', 'torch', 'rocm', 'hip') {
            $report.runtime[$key] = Get-PublicValue $diagnostic.$key $versionPattern
        }
        $report.hardware['rocm_visible_gpus'] = @($diagnostic.visible_devices | Where-Object { $_.name } | ForEach-Object {
            $arch = ([string]$_.arch).Split(':')[0]
            [ordered]@{
                index = [int]$_.index
                name = Get-PublicValue $_.name $namePattern
                architecture = Get-PublicValue $arch $archPattern
                vram_bytes = [uint64]$_.vram_bytes
            }
        })
        $success = $run.status -eq 'completed' -and $run.exit_code -eq 0 -and $diagnostic.pass -eq $true
        $report.diagnostics = [ordered]@{
            status = if ($success) { 'pass' } else { 'fail' }
            target_index = Get-PublicNumber $diagnostic.device_index
            last_check = Get-PublicValue $diagnostic.running $checkPattern
            checks = [ordered]@{}
        }
        foreach ($check in $diagnostic.checks.PSObject.Properties) {
            if ($check.Name -notmatch $checkPattern) { continue }
            $report.diagnostics.checks[$check.Name] = if ($check.Value -eq 'pass') { 'pass' } else { Get-FailureCategory $check.Value }
        }
        if (-not $success) {
            $exitCode = 1
            $errorLog = Get-Content -LiteralPath (Join-Path $work 'diagnostics.stderr.log') -Tail 30 -Encoding UTF8 -ErrorAction SilentlyContinue
            $report.diagnostics.error = if ($run.status -ne 'completed') { $run.status } else {
                Get-FailureCategory ((@($diagnostic.error) + @($errorLog)) -join ' ')
            }
        } elseif ($Smoke) {
            $smokeRun = Invoke-ReportWorker 'scripts.smoke_amd' @($relative) 420 'smoke'
            $result = Read-RunStatus 'smoke-status.json'
            $passed = $smokeRun.status -eq 'completed' -and $smokeRun.exit_code -eq 0 -and $result.stages.conversion -eq 'pass'
            $report.smoke = [ordered]@{
                status = if ($passed) { 'pass' } else { 'fail' }
                precision = 'FP32'
                batch_size = 1
                stages = [ordered]@{}
            }
            foreach ($stage in 'prerequisites', 'preprocessing', 'features', 'training', 'exports', 'conversion') {
                $report.smoke.stages[$stage] = switch ($result.stages.$stage) {
                    'pass' { 'pass' }
                    'running' { 'fail' }
                    default { 'untested' }
                }
            }
            foreach ($metric in 'steps', 'epoch_seconds', 'steps_per_second', 'peak_reserved_bytes') {
                $value = Get-PublicNumber $result.$metric
                if ($null -ne $value) { $report.smoke[$metric] = $value }
            }
            if (-not $passed) {
                $exitCode = 1
                $errorLog = Get-Content -LiteralPath (Join-Path $work 'smoke.stderr.log') -Tail 30 -Encoding UTF8 -ErrorAction SilentlyContinue
                $trainingLog = Join-Path $work ("community-smoke-{0}/amd-training.log" -f (Split-Path -Leaf $work))
                $trainingTail = Get-Content -LiteralPath $trainingLog -Tail 30 -Encoding UTF8 -ErrorAction SilentlyContinue
                $report.smoke.error = if ($smokeRun.status -ne 'completed') { $smokeRun.status } else {
                    Get-FailureCategory ((@($errorLog) + @($trainingTail)) -join ' ')
                }
            }
        }
    }
}

$output = Join-Path $work 'community-report.json'
[IO.File]::WriteAllText($output, (($report | ConvertTo-Json -Depth 8) + [Environment]::NewLine))
Write-Host ("Saved {0}/community-report.json. Review it before sharing." -f $relative)
exit $exitCode
