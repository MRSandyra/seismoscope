<# .SYNOPSIS
Start SeismoScope locally. Docker Desktop must be running. No volumes are deleted.
.EXAMPLE
./scripts/start.ps1 -Mode demo
#>
[CmdletBinding()]
param([ValidateSet('demo','live')][string]$Mode='demo',[ValidateRange(1024,65535)][int]$Port=8080)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
$priorMode=$env:APP_MODE; $priorPort=$env:WEB_PORT
Push-Location $projectRoot
try {
  docker info --format '{{.ServerVersion}}' | Out-Null
  if($LASTEXITCODE -ne 0){throw 'Docker engine unavailable. Start Docker Desktop with Linux containers.'}
  docker compose version | Out-Null
  if($LASTEXITCODE -ne 0){throw 'Docker Compose unavailable.'}
  if(!(Test-Path -LiteralPath '.env')){
    $envText=Get-Content -LiteralPath '.env.example' -Raw
    foreach($roleName in @('ADMIN','MIGRATOR','WORKER','API')){
      $randomBytes=New-Object byte[] 24
      [System.Security.Cryptography.RandomNumberGenerator]::Fill($randomBytes)
      $passwordHex=[Convert]::ToHexString($randomBytes).ToLowerInvariant()
      $envText=$envText.Replace("GENERATE_LOCAL_${roleName}_PASSWORD",$passwordHex)
    }
    [IO.File]::WriteAllText((Join-Path $projectRoot '.env'),$envText)
  }
  $env:APP_MODE=$Mode
  if($PSBoundParameters.ContainsKey('Port')){$env:WEB_PORT=[string]$Port}
  $webPort=if($env:WEB_PORT){[int]$env:WEB_PORT}else{$line=Get-Content .env | Where-Object {$_ -match '^WEB_PORT='};if($line){[int]($line -replace '^WEB_PORT=','')}else{8080}}
  $projectName="seismoscope-$Mode"
  $listener=Get-NetTCPConnection -LocalPort $webPort -State Listen -ErrorAction SilentlyContinue
  if($listener){
    $ownPort=docker compose -p $projectName port web 80 2>$null
    if($LASTEXITCODE -ne 0 -or $ownPort -notmatch ":$webPort$"){throw "Port $webPort is in use. Use -Port with an available port."}
  }
  $composeArgs=@('compose','-p',$projectName)
  if($Mode -eq 'live'){$composeArgs+=@('--profile','live')}
  & docker @composeArgs build api web
  if($LASTEXITCODE -ne 0){throw 'Image build failed. Existing volumes preserved.'}
  & docker @composeArgs up -d --no-build --wait --wait-timeout 180
  if($LASTEXITCODE -ne 0){throw 'Compose startup failed. Inspect docker compose logs; existing volumes preserved.'}
  $response=Invoke-WebRequest -Uri "http://127.0.0.1:$webPort/health/ready" -TimeoutSec 10
  if($response.StatusCode -ne 200){throw 'API readiness failed.'}
  Write-Host "SeismoScope $Mode ready: http://127.0.0.1:$webPort"
}finally{$env:APP_MODE=$priorMode;$env:WEB_PORT=$priorPort;Pop-Location}
