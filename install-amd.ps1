param(
    [string]$RuntimeDirectory,
    [string]$Python312,
    [switch]$DiagnosticsOnly,
    [switch]$Repair
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'scripts/amd-environment.ps1')

function Invoke-SetupStep {
    param([string]$Stage, [string]$Program, [string[]]$CommandArgs)
    Write-Host $Stage
    & $Program @CommandArgs
    if ($LASTEXITCODE -ne 0) {
        throw "$Stage (exit code $LASTEXITCODE)"
    }
}

$previousFindMode = $env:MIOPEN_FIND_MODE
$previousFindDb = $env:MIOPEN_DEBUG_DISABLE_FIND_DB
Push-Location $PSScriptRoot
$transcriptRunning = $false
$setupLog = $null
try {
    if ($DiagnosticsOnly -and $Repair) {
        throw 'Choose either diagnostics or repair. / 診断か修復のどちらかを指定してください。'
    }
    $null = New-Item -ItemType Directory -Path 'logs' -Force
    $setupLog = Join-Path $PSScriptRoot ("logs/install-amd-{0}.log" -f (Get-Date -Format 'yyyyMMdd-HHmmssfff'))
    Start-Transcript -LiteralPath $setupLog | Out-Null
    $transcriptRunning = $true
    Write-Host "Install log / インストールログ: $setupLog"
    if (-not [Environment]::Is64BitOperatingSystem -or [Environment]::OSVersion.Version.Build -lt 22000) {
        throw 'Windows 11 x64 is required. / Windows 11 x64 が必要です。'
    }
    $gpu = Get-CimInstance Win32_VideoController | Where-Object Name -eq 'AMD Radeon RX 7600'
    if (-not $gpu) {
        throw 'Windows could not detect a Radeon RX 7600. / WindowsがRadeon RX 7600を認識していません。'
    }
    $gpu | Format-Table Name, DriverVersion
    if (-not $RuntimeDirectory) { $RuntimeDirectory = Get-AmdRuntimeDirectory $PSScriptRoot }
    $RuntimeDirectory = [IO.Path]::GetFullPath($RuntimeDirectory)
    $python = Join-Path $RuntimeDirectory 'Scripts/python.exe'
    $diagnosticArgs = @('-X', 'utf8', '-X', 'faulthandler', '-m', 'scripts.diagnose_amd', '--report', 'logs/amd-diagnostics.json')
    Set-AmdRuntimeDefaults
    if ($DiagnosticsOnly) {
        if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
            throw 'Run install-amd.bat first. / 先に install-amd.bat でセットアップしてください。'
        }
        Invoke-SetupStep 'Run GPU diagnostics / GPU診断' $python $diagnosticArgs
        return
    }

    $uv = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue
    if (-not $uv) {
        throw 'Install uv and reopen PowerShell. / uvをインストールし、PowerShellを開き直してください。'
    }
    if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue) -or
        -not (Get-Command ffprobe -ErrorAction SilentlyContinue)) {
        throw 'Add FFmpeg and ffprobe to PATH. / ffmpeg と ffprobe をPATHに追加してください。'
    }

    $stamp = @(
        Get-AmdFileSha256 (Join-Path $PSScriptRoot 'requirements-rocm.txt')
        Get-AmdFileSha256 (Join-Path $PSScriptRoot 'requirements-amd.txt')
    ) -join ':'
    $completion = Join-Path $RuntimeDirectory 'amd-setup-complete.txt'
    $reuse = -not $Repair -and (Test-Path -LiteralPath $python -PathType Leaf) -and
        (Test-Path -LiteralPath $completion -PathType Leaf) -and
        ([IO.File]::ReadAllText($completion).Trim() -eq $stamp)
    if (-not $reuse) {
        if ((Test-Path -LiteralPath $RuntimeDirectory) -or $Repair) {
            $RuntimeDirectory = "$RuntimeDirectory.rebuild-$(Get-Date -Format 'yyyyMMddHHmmssfff')"
            $python = Join-Path $RuntimeDirectory 'Scripts/python.exe'
        }
        if (-not $Python312) {
            $Python312 = & $uv.Source python find --system 3.12
            if ($LASTEXITCODE -ne 0) {
                Invoke-SetupStep 'Get a user-local Python 3.12 / ユーザー専用Python 3.12の取得' $uv.Source @(
                    'python', 'install', '3.12.13', '--no-bin', '--no-registry'
                )
                $Python312 = & $uv.Source python find --managed-python 3.12.13
                if ($LASTEXITCODE -ne 0) { throw 'Could not locate installed Python 3.12.' }
            }
        }
        Invoke-SetupStep 'Check Python 3.12 x64 / Python 3.12 x64の確認' $Python312 @(
            '-c', 'import platform,sys; sys.exit(not (sys.version_info[:2] == (3,12) and platform.machine().lower() == ''amd64''))'
        )
        Invoke-SetupStep 'Create virtual environment / 仮想環境の作成' $uv.Source @(
            'venv', '--python', $Python312, $RuntimeDirectory
        )
        Write-Host "New runtime / 新しい仮想環境: $RuntimeDirectory"
    }
    Invoke-SetupStep 'Check dedicated Python 3.12 x64 environment / 専用のPython 3.12 x64仮想環境を確認' $python @(
        '-c', 'import sys; sys.exit(not (sys.prefix != sys.base_prefix and sys.version_info[:2] == (3,12) and sys.maxsize > 2**32))'
    )

    if (-not $reuse) {
        Invoke-SetupStep 'Install TheRock PyTorch and application dependencies / TheRock版PyTorchとアプリ依存関係の導入' $uv.Source @(
            'pip', 'install', '--python', $python, '--index', 'https://nightly.repo.amd.com/rocm/whl-next/',
            '--index-strategy', 'unsafe-first-match', '-r', 'requirements-rocm.txt', '-r', 'requirements-amd.txt'
        )
    }
    Invoke-SetupStep 'Check dependencies / 依存関係の整合性確認' $uv.Source @('pip', 'check', '--python', $python)
    Invoke-SetupStep 'Run GPU diagnostics / GPU診断' $python $diagnosticArgs
    Invoke-SetupStep 'Download and verify model assets / モデルの取得とハッシュ検証' $python @(
        '-X', 'utf8', '-m', 'rvc.lib.tools.prerequisites_download', '--amd-assets'
    )
    [IO.File]::WriteAllText((Join-Path $RuntimeDirectory 'amd-setup-complete.txt'), $stamp)
    $pointer = Join-Path $PSScriptRoot '.amd-runtime'
    $pending = "$pointer.$([guid]::NewGuid().ToString('N')).part"
    [IO.File]::WriteAllText($pending, "$RuntimeDirectory`r`n", [Text.UTF8Encoding]::new($false))
    if (Test-Path -LiteralPath $pointer -PathType Leaf) {
        [IO.File]::Replace($pending, $pointer, "$pointer.previous")
    } else {
        [IO.File]::Move($pending, $pointer)
    }
    Write-Host 'Setup complete. Run start-amd.bat. / セットアップ完了。start-amd.batで起動してください。'
} catch {
    $message = "Setup failed / セットアップ失敗: $($_.Exception.Message)"
    if ($transcriptRunning) { Write-Host $message }
    [Console]::Error.WriteLine($message)
    [Console]::Error.WriteLine('GPU diagnostic report / GPU診断レポート: logs/amd-diagnostics.json')
    exit 1
} finally {
    if ($transcriptRunning) { Stop-Transcript | Out-Null }
    Pop-Location
    $env:MIOPEN_FIND_MODE = $previousFindMode
    $env:MIOPEN_DEBUG_DISABLE_FIND_DB = $previousFindDb
}
