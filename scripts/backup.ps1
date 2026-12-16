[CmdletBinding()]
param([ValidateSet('demo','live')][string]$Mode='demo',[string]$Output='backups')
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
Push-Location $projectRoot
try {
  $targetPath=[IO.Path]::GetFullPath((Join-Path $projectRoot $Output))
  if(!$targetPath.StartsWith($projectRoot+[IO.Path]::DirectorySeparatorChar)){throw 'Backup output must be inside the project'}
  New-Item -ItemType Directory -Force -Path $targetPath | Out-Null
  $stamp=[DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
  $backupFile=Join-Path $targetPath "$Mode-$stamp.dump"
  docker compose -p "seismoscope-$Mode" exec -T db pg_dump -U seismo_admin -d seismoscope -Fc -f /tmp/seismoscope-backup.dump
  if($LASTEXITCODE -ne 0){throw 'pg_dump failed'}
  docker compose -p "seismoscope-$Mode" cp db:/tmp/seismoscope-backup.dump $backupFile
  if($LASTEXITCODE -ne 0){throw 'Backup copy failed'}
  $manifest=@{mode=$Mode;dataset_id=$(if($Mode -eq 'demo'){'demo-v1'}else{'live'});migration='0001';created_at=[DateTime]::UtcNow.ToString('o');file=[IO.Path]::GetFileName($backupFile);sha256=(Get-FileHash -LiteralPath $backupFile -Algorithm SHA256).Hash.ToLowerInvariant()}
  $manifest | ConvertTo-Json | Set-Content -LiteralPath "$backupFile.manifest.json"
  Write-Host "Backup created: $backupFile"
}finally{Pop-Location}
