# Install resurrection-skills into OpenCode / Claude Code / Codex / DeepSeek Harness.
# Examples:
#   .\install.ps1 --target all --scope global
#   .\install.ps1 --target all --scope project --project C:\path\to\project
$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot

$translated = @()
foreach ($a in $args) {
    if ($a -eq "--global") { $translated += @("--scope", "global") }
    else { $translated += $a }
}

python install.py @translated
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
