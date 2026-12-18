$ErrorActionPreference = 'Stop'

$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location $repoRoot
try {
    $cargoBin = Join-Path $env:USERPROFILE '.cargo\bin'
    if ((Test-Path $cargoBin) -and ($env:PATH -notlike "*$cargoBin*")) {
        $env:PATH = "$cargoBin;$env:PATH"
    }

    function Find-Python {
        $pyCmd = Get-Command python -ErrorAction SilentlyContinue
        if ($pyCmd -and ($pyCmd.Source -notlike '*WindowsApps*')) {
            return @{ Exe = $pyCmd.Source; Prefix = @() }
        }
        $launcher = Get-Command py -ErrorAction SilentlyContinue
        if ($launcher) {
            return @{ Exe = $launcher.Source; Prefix = @('-3') }
        }
        throw 'Python 3.9+ was not found. Install Python and ensure python or py is in PATH.'
    }

    function Invoke-Checked {
        param(
            [Parameter(Mandatory = $true)][string]$Exe,
            [string[]]$CommandArgs = @()
        )
        & $Exe @CommandArgs
        if ($LASTEXITCODE -ne 0) {
            throw "Command failed with exit code ${LASTEXITCODE}: $Exe $($CommandArgs -join ' ')"
        }
    }

    if (-not (Get-Command aidoku -ErrorAction SilentlyContinue)) {
        throw 'aidoku CLI was not found. Install pinned aidoku-cli from Aidoku/aidoku-rs.'
    }

    $python = Find-Python

    # Aidoku CLI may return exit code 0 on read failure, so verify ZIP/Wasm/JSON first.
    Invoke-Checked $python.Exe ($python.Prefix + @('scripts/check_artifacts.py', 'package'))
    Invoke-Checked aidoku @('verify', 'package.aix')
    Invoke-Checked aidoku @('build', '-o', 'public', '-n', 'BookOrbit Sources', 'package.aix')
    Invoke-Checked $python.Exe ($python.Prefix + @('scripts/check_artifacts.py', 'source-list'))
} finally {
    Pop-Location
}
