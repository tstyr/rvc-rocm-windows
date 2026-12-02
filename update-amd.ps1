param(
    [string]$RuntimeDirectory,
    [string]$Python312,
    [switch]$DiagnosticsOnly
)

# Use this script from the updated checkout to apply its pinned ROCm dependencies.
if ($DiagnosticsOnly) {
    & (Join-Path $PSScriptRoot 'install-amd.ps1') @PSBoundParameters
} else {
    & (Join-Path $PSScriptRoot 'install-amd.ps1') @PSBoundParameters -Repair
}
