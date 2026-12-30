$ErrorActionPreference = 'Stop'
$repo = 'Scofieeld16/CRB-IPTV-EPG'
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $project
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw 'GitHub CLI gh introuvable. Installe GitHub CLI puis relance.' }
gh auth status
if ($LASTEXITCODE -ne 0) { throw 'Connecte-toi avec gh auth login avant de publier.' }
gh repo view $repo *> $null
if ($LASTEXITCODE -eq 0) { throw "Le dépôt $repo existe déjà. Clone-le et fusionne les fichiers au lieu de créer un doublon." }
if (-not (Test-Path '.git')) { git init -b main }
git add .
git commit -m 'Initial CRB IPTV EPG source map'
if ($LASTEXITCODE -ne 0) { throw 'Échec du commit local.' }
gh repo create $repo --public --source . --remote origin --push
if ($LASTEXITCODE -ne 0) { throw 'Échec de création/push du dépôt GitHub.' }
Write-Host "Dépôt créé : https://github.com/$repo" -ForegroundColor Green
Write-Host 'Lance ensuite : gh workflow run validate-sources.yml --repo Scofieeld16/CRB-IPTV-EPG --ref main'
