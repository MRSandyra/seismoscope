[CmdletBinding()]
param([switch]$Integration,[switch]$Browser)
$ErrorActionPreference='Stop'
$projectRoot=Split-Path -Parent $PSScriptRoot
Push-Location $projectRoot
try {
  $python=Join-Path $projectRoot 'backend/.venv/Scripts/python.exe'
  $ruff=Join-Path $projectRoot 'backend/.venv/Scripts/ruff.exe'
  $mypy=Join-Path $projectRoot 'backend/.venv/Scripts/mypy.exe'
  if(!(Test-Path $python)){throw 'Backend venv absent. Run uv sync --frozen in backend first, or use CI.'}
  & $ruff check backend
  if($LASTEXITCODE){throw 'Ruff failed'}
  & $mypy --config-file backend/pyproject.toml backend/src
  if($LASTEXITCODE){throw 'mypy failed'}
  if($Integration){
    docker compose -p seismoscope-test -f compose.yaml -f compose.test.yaml up -d --wait db
    if($LASTEXITCODE){throw 'Test PostGIS startup failed'}
    & $python scripts/test-backend.py
  }else{
    $tempName='.tools/pytest-'+[Guid]::NewGuid().ToString('N')
    & $python -m pytest backend/tests/unit -q -p no:cacheprovider "--basetemp=$tempName" --junitxml=docs/evidence/backend-unit.xml
  }
  if($LASTEXITCODE){throw 'Backend tests failed'}
  & $python -c 'from pathlib import Path; from seismoscope.api.main import app; import json; expected=json.loads(Path("docs/openapi.json").read_text()); assert app.openapi()==expected,"OpenAPI drift"'
  if($LASTEXITCODE){throw 'OpenAPI drift'}
  & ./frontend/node_modules/.bin/openapi-typescript.cmd docs/openapi.json -o .tools/generated.ts
  if($LASTEXITCODE){throw 'Type generation failed'}
  if((Get-FileHash .tools/generated.ts).Hash -ne (Get-FileHash frontend/src/api/generated.ts).Hash){throw 'Generated TypeScript drift'}
  npm.cmd --prefix frontend run lint
  if($LASTEXITCODE){throw 'ESLint failed'}
  npm.cmd --prefix frontend run build
  if($LASTEXITCODE){throw 'Frontend type/build failed'}
  & ./frontend/node_modules/.bin/vitest.cmd run --root frontend --reporter=junit --outputFile="$projectRoot/docs/evidence/frontend-unit.xml"
  if($LASTEXITCODE){throw 'Frontend tests failed'}
  if($Browser){
    & ./frontend/node_modules/.bin/playwright.cmd test --config frontend/playwright.config.ts
    if($LASTEXITCODE){throw 'Playwright failed'}
  }
}finally{Pop-Location}
