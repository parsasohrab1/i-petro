# Standing daily refresh for the iPetro dashboard (BPMS → تسک روزانه).
$ErrorActionPreference = "Continue"
Set-Location -Path (Split-Path -Parent $PSScriptRoot)
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUNBUFFERED = "1"
$env:PYTHONWARNINGS = "ignore"
if (-not $env:DATABASE_URL) {
  $pg = (docker exec ipetro-pg printenv POSTGRES_PASSWORD).Trim()
  $env:DATABASE_URL = "postgresql://ipetro:${pg}@127.0.0.1:5433/ipetro"
}
& py -3 scripts\daily_board.py *>> "data\daily_board.log"
exit $LASTEXITCODE
