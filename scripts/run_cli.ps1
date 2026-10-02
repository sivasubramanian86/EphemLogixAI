# EphemLogixAI - CLI Launcher Script
param(
    [Parameter(Mandatory=$false)]
    [string[]]$Files = @("samples\privacy_preserving_rag.md"),

    [Parameter(Mandatory=$false)]
    [string]$Query = "",

    [Parameter(Mandatory=$false)]
    [ValidateSet("brief", "study_guide", "faq", "podcast")]
    [string]$Studio = "",

    [Parameter(Mandatory=$false)]
    [int]$TopK = 4
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$BackendDir = Join-Path $ProjectRoot "backend"
$CliScript = Join-Path $ProjectRoot "ephemlogix_cli.py"

# Build arguments array
$cliArgs = @($CliScript, "--files")
foreach ($f in $Files) {
    if (-not [System.IO.Path]::IsPathRooted($f)) {
        $f = Join-Path $ProjectRoot $f
    }
    $cliArgs += $f
}

if ($Query) {
    $cliArgs += @("--query", $Query)
}

if ($Studio) {
    $cliArgs += @("--studio", $Studio)
}

if ($TopK) {
    $cliArgs += @("--top-k", $TopK)
}

Push-Location $BackendDir
try {
    poetry run python @cliArgs
} finally {
    Pop-Location
}
