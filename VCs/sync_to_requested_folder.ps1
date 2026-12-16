$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$target = "C:\Users\asus\Documents\companies\petro pala toos\AI\products\clones\VCs"
New-Item -ItemType Directory -Force -Path $target | Out-Null
Copy-Item -Path (Join-Path $PSScriptRoot "*") -Destination $target -Recurse -Force
Write-Host "Investor workspace copied to: $target"
Write-Host "Review each investor README and the MSTID SteelMindAI project folder."
