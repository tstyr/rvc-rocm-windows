function Get-AmdRuntimeDirectory {
    param([string]$Root)
    $pointer = Join-Path $Root '.amd-runtime'
    if (Test-Path -LiteralPath $pointer -PathType Leaf) {
        $target = ([string](Get-Content -LiteralPath $pointer -Encoding UTF8 -TotalCount 1)).Trim()
        if ($target) { return $target }
    }
    return (Join-Path $Root '.venv-amd')
}

function Set-AmdRuntimeDefaults {
    if (-not $env:MIOPEN_FIND_MODE) { $env:MIOPEN_FIND_MODE = '2' }
    if (-not $env:MIOPEN_DEBUG_DISABLE_FIND_DB) { $env:MIOPEN_DEBUG_DISABLE_FIND_DB = '0' }
}

function Get-AmdFileSha256 {
    param([Parameter(Mandatory)][string]$Path)
    $stream = [IO.File]::OpenRead($Path)
    try {
        $algorithm = [Security.Cryptography.SHA256]::Create()
        try {
            return [BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-', '')
        } finally {
            $algorithm.Dispose()
        }
    } finally {
        $stream.Dispose()
    }
}
