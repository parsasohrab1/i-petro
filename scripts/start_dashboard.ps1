# Start Docker, the iPetro database, and the dashboard. Safe to run again.
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location -Path $root
New-Item -ItemType Directory -Force -Path (Join-Path $root "data") | Out-Null
$log = Join-Path $root "data\dashboard_start.log"

function Write-Log($msg) {
  $line = "{0} {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
  Add-Content -Path $log -Value $line -Encoding utf8
}

function Test-Dashboard {
  $code = & curl.exe -s -o NUL -w "%{http_code}" --max-time 5 http://127.0.0.1:8088/login
  return $code -eq "200"
}

if (Test-Dashboard) {
  Write-Log "dashboard already answering on 8088"
  exit 0
}

$dockerOk = $false
docker version --format "{{.Server.Version}}" 1>$null 2>$null
if ($LASTEXITCODE -eq 0) { $dockerOk = $true }
if (-not $dockerOk) {
  $dockerExe = "C:\Program Files\Docker\Docker\Docker Desktop.exe"
  if (-not (Test-Path $dockerExe)) {
    Write-Log "Docker Desktop exe missing"
    exit 1
  }
  Start-Process -FilePath $dockerExe | Out-Null
  Write-Log "starting Docker Desktop"
  for ($i = 0; $i -lt 40; $i++) {
    docker version --format "{{.Server.Version}}" 1>$null 2>$null
    if ($LASTEXITCODE -eq 0) { $dockerOk = $true; break }
    Start-Sleep -Seconds 3
  }
}
if (-not $dockerOk) {
  Write-Log "Docker engine did not become ready"
  exit 1
}

docker start ipetro-pg 1>$null 2>$null
$dbOk = $false
for ($i = 0; $i -lt 20; $i++) {
  $ready = docker exec ipetro-pg pg_isready -U ipetro -d ipetro 2>&1 | Out-String
  if ($ready -match "accepting") { $dbOk = $true; break }
  Start-Sleep -Seconds 2
}
if (-not $dbOk) {
  Write-Log "database did not accept connections"
  exit 1
}

$pg = (docker exec ipetro-pg printenv POSTGRES_PASSWORD).Trim()
if (-not $pg) {
  Write-Log "database password was empty; server not started"
  exit 1
}

$env:DATABASE_URL = "postgresql://ipetro:${pg}@127.0.0.1:5433/ipetro"
$env:COOKIE_SECURE = "0"
$env:OPEN_ACCESS = "1"
$env:PYTHONUNBUFFERED = "1"
$outLog = Join-Path $root "data\uvicorn.out.log"
$errLog = Join-Path $root "data\uvicorn.err.log"
Start-Process -FilePath "py" -ArgumentList @("-3","-m","uvicorn","server.app:app","--host","0.0.0.0","--port","8088","--workers","1") -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog | Out-Null

$up = $false
for ($i = 0; $i -lt 20; $i++) {
  if (Test-Dashboard) { $up = $true; break }
  Start-Sleep -Seconds 1
}
if ($up) {
  Write-Log "dashboard up at http://127.0.0.1:8088/"
  exit 0
}
Write-Log "uvicorn started but the login page did not answer"
exit 1
