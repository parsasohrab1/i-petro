# CMD wrapper: tools\ipetro.cmd start [loopback-or-private-LAN-IP]
#              tools\ipetro.cmd manage list-users
# Does not create or delete containers, change credentials, or change firewall rules.
$ErrorActionPreference = 'Continue'
# Native Docker errors during startup are handled using exit codes.
$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root
$mode = if ($args.Count -gt 0) { $args[0] } else { 'start' }
$rest = @()
if ($args.Count -gt 1) { $rest = $args[1..($args.Count - 1)] }
$container = 'ipetro-pg-newhost'
$port = 8088

function Test-DockerReady {
    & docker ps --format '{{.Names}}' 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}
function Ensure-Database {
    if (!(Get-Command docker -ErrorAction SilentlyContinue)) {
        throw 'Docker CLI is missing. Install Docker Desktop from its official source.'
    }
    if (!(Test-DockerReady)) {
        $launchers = @(
            (Join-Path $env:LOCALAPPDATA 'Programs\DockerDesktop\Docker Desktop.exe'),
            (Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe')
        )
        $launcher = $launchers | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if (!$launcher) { throw 'Start Docker Desktop, then rerun this command.' }
        Write-Host 'Starting Docker Desktop; this can take several minutes...'
        Start-Process -FilePath $launcher
        $ready = $false
        for ($i = 0; $i -lt 60; $i++) {
            if (Test-DockerReady) { $ready = $true; break }
            Start-Sleep -Seconds 5
        }
        if (!$ready) { throw 'Docker is not ready. Check Docker Desktop and WSL status.' }
    }
    $running = & docker inspect $container --format '{{.State.Running}}' 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw "Existing database container '$container' was not found. Stop: restore the authorized database; do not create an empty replacement."
    }
    if ($running -ne 'true') {
        & docker start $container | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Could not start the existing database container.' }
    }
    $mapping = & docker port $container '5432/tcp'
    if ($LASTEXITCODE -ne 0 -or @($mapping) -notcontains '127.0.0.1:5433') {
        throw 'Expected existing PostgreSQL port 127.0.0.1:5433. Check the trusted database configuration.'
    }
    if (@($mapping).Count -ne 1) {
        throw 'Unexpected additional PostgreSQL port binding. Check database network isolation.'
    }
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        & docker exec $container pg_isready 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $ready = $true; break }
        Start-Sleep -Seconds 2
    }
    if (!$ready) { throw 'PostgreSQL is not accepting connections.' }

    # Read credentials from the existing authorized container without printing them.
    $cfg = @{}
    $raw = & docker inspect $container --format '{{json .Config.Env}}'
    if ($LASTEXITCODE -ne 0 -or !$raw) { throw 'Could not read database settings.' }
    ($raw | ConvertFrom-Json) | ForEach-Object {
        $kv = $_ -split '=', 2
        if ($kv.Count -eq 2) { $cfg[$kv[0]] = $kv[1] }
    }
    foreach ($key in @('POSTGRES_USER','POSTGRES_PASSWORD','POSTGRES_DB')) {
        if (!$cfg[$key]) { throw 'Database settings are incomplete.' }
    }
    $env:DATABASE_URL = 'postgresql://' +
        [uri]::EscapeDataString($cfg['POSTGRES_USER']) + ':' +
        [uri]::EscapeDataString($cfg['POSTGRES_PASSWORD']) +
        '@127.0.0.1:5433/' + [uri]::EscapeDataString($cfg['POSTGRES_DB'])
    # Credentials exist only in this process and its child process.
    & py -3.11 -c "import os,psycopg; c=psycopg.connect(os.environ['DATABASE_URL'],connect_timeout=5); c.close()" 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'Database login failed. Verify the existing database credentials, not the member password.' }
}

try {
    if ($mode -notin @('start','manage')) { throw 'Usage: ipetro.cmd start [private-IP] OR ipetro.cmd manage <command> [arguments]' }
    if (!(Get-Command py -ErrorAction SilentlyContinue)) { throw 'Python 3.11 launcher (py) is missing.' }
    & py -3.11 -c 'import fastapi, uvicorn, psycopg, psycopg_pool, multipart' 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'Run: py -3.11 -m pip install -r server\requirements.txt' }
    $bindIP = '127.0.0.1'
    if ($mode -eq 'start') {
        if ($rest.Count -gt 1) { throw 'Usage: ipetro.cmd start [private-IP]' }
        if ($rest.Count -eq 1) { $bindIP = $rest[0] }
        $parsed = [System.Net.IPAddress]::None
        if (![System.Net.IPAddress]::TryParse($bindIP,[ref]$parsed) -or $parsed.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork -or $parsed.IPAddressToString -ne $bindIP) {
            throw 'Use an IPv4 address assigned to this computer.'
        }
        if ($bindIP -ne '127.0.0.1') {
            if ($bindIP -notmatch '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)') { throw 'Only loopback or a private LAN address is allowed.' }
            if (!(Get-NetIPAddress -IPAddress $bindIP -AddressFamily IPv4 -ErrorAction SilentlyContinue)) { throw 'That LAN IP is no longer assigned to this computer. Run ipconfig.' }
        }
        $existing = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
            Where-Object { $_.LocalAddress -in @($bindIP,'0.0.0.0','::') }
        if ($existing) { throw "Port $port is already listening on $bindIP. Verify the current service; no existing process was stopped." }
    } elseif ($rest.Count -eq 0) { throw 'Usage: ipetro.cmd manage list-users (or another server.manage command)' }

    Ensure-Database
    $env:OPEN_ACCESS = '0'
    if ($mode -eq 'manage') {
        & py -3.11 -m server.manage @rest
        exit $LASTEXITCODE
    }

    # HTTP mode is ONLY for localhost or a deliberately trusted LAN.
    # Internet-facing service must use the TLS deployment in deploy/.
    $env:COOKIE_SECURE = '0'
    $env:PUBLIC_BASE_URL = ''
    $env:INVITATION_LAN_BASE_URL = if ($bindIP -eq '127.0.0.1') { '' } else { "http://${bindIP}:$port" }
    Write-Host "Starting i-Petro at http://${bindIP}:$port/login"
    Write-Host 'Keep this CMD window open. Press Ctrl+C to stop the server safely.'
    if ($bindIP -ne '127.0.0.1') { Write-Warning 'Trusted private LAN only; HTTP does not encrypt passwords. Use HTTPS for production.' }
    & py -3.11 -m uvicorn server.app:app --host $bindIP --port $port --workers 1
    exit $LASTEXITCODE
} catch {
    Write-Error -ErrorAction Continue $_.Exception.Message
    exit 1
} finally {
    Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
}
