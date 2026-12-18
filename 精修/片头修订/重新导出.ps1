#Requires -Version 7.3
[CmdletBinding()]
param([switch]$VerifyOnly)
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$env:PYTHONUTF8 = '1'
$env:PYTHONOPTIMIZE = '0'
$py = $env:PYTHON ?? 'python'
Push-Location -LiteralPath $PSScriptRoot
try {
    $steps = @('assets.py','motion.py','join.py','compare.py','check.py','verify_poster.py')
    if ($VerifyOnly) {
        & $py -c "from assets import verify_sources; verify_sources()"
        $steps = @('compare.py','verify_poster.py')
    }
    foreach ($step in $steps) {
        Write-Host "Running $step"
        & $py $step
    }
} finally {
    Pop-Location
}
