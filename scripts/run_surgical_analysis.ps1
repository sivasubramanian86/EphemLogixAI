# EphemLogixAI - Surgical Book Analysis Launcher
param(
    [Parameter(Mandatory=$false)]
    [string]$FilePath = "D:\Siva\Books\FINANCE\Finance_Books\Rewire Your Brain.pdf",

    [Parameter(Mandatory=$false)]
    [ValidateSet("quick", "full", "interactive", "list-prompts")]
    [string]$Mode = "quick",

    [Parameter(Mandatory=$false)]
    [ValidateSet("auto", "gemini", "local")]
    [string]$Engine = "auto",

    [Parameter(Mandatory=$false)]
    [string]$Export = ""
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$BackendDir = Join-Path $ProjectRoot "backend"
$AnalysisScript = Join-Path $ScriptDir "surgical_book_analysis.py"

if (-not (Test-Path $FilePath)) {
    Write-Error "File not found: $FilePath"
    exit 1
}

$cliArgs = @($AnalysisScript, "--file", $FilePath, "--mode", $Mode, "--engine", $Engine)
if ($Export) {
    $cliArgs += @("--export", $Export)
}

Push-Location $BackendDir
try {
    poetry run python -u @cliArgs
} finally {
    Pop-Location
}
