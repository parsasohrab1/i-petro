[CmdletBinding()]
param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$ErrorActionPreference = "Stop"
Set-Location $RepoRoot

$Agent = Get-Command "agent" -ErrorAction SilentlyContinue
if (-not $Agent) {
    throw "Cursor Agent CLI ('agent') was not found in PATH. Install/authenticate Cursor CLI first."
}

$PromptFile = Join-Path $RepoRoot ".cursor/commands/update-iran-ai-events.md"
if (-not (Test-Path $PromptFile)) {
    throw "Missing Cursor task prompt: $PromptFile"
}

$Prompt = Get-Content -Raw -Encoding UTF8 $PromptFile
$Today = Get-Date -Format "yyyy-MM-dd"
$TaskPrompt = @"
Run the repository's daily Iranian AI events maintenance task now.
Follow this task specification exactly:
$Prompt

Today's local date: $Today
Repository root: $RepoRoot
Work only on the Iranian AI events calendar and related dashboard code/tests.
Run the tests and dashboard build. If successful, commit and push the changes.
If no evidence-backed changes are found, do not create an empty commit.
"@

& $Agent.Source -p --force --output-format text $TaskPrompt
if ($LASTEXITCODE -ne 0) {
    throw "Cursor Agent failed with exit code $LASTEXITCODE"
}
