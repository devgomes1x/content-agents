# Instala a skill content-agents e o slash command /agencia no Claude (usuario atual).
# Nao copia .env, client_secret.json nem dados de pautas.
param([string]$Repo = (Get-Location).Path)
$ErrorActionPreference = 'Stop'

$skillDst = Join-Path $env:USERPROFILE '.claude\skills\content-agents'
$cmdDst   = Join-Path $env:USERPROFILE '.claude\commands'
New-Item -ItemType Directory -Force -Path $skillDst, $cmdDst | Out-Null

Copy-Item (Join-Path $Repo 'skill\SKILL.md') (Join-Path $skillDst 'SKILL.md') -Force
Copy-Item (Join-Path $Repo 'SKILL.md')       (Join-Path $skillDst 'AGENCIA-SKILL.md') -Force
Copy-Item (Join-Path $Repo 'AGENTS.md')      (Join-Path $skillDst 'AGENTS.md') -Force
Copy-Item (Join-Path $Repo 'CLAUDE.md')      (Join-Path $skillDst 'CLAUDE.md') -Force
Copy-Item (Join-Path $Repo 'README.md')      (Join-Path $skillDst 'README.md') -Force
foreach ($dir in @('agentes','skills','playbooks','templates','config','contexto','automacao','vendor')) {
  $target = Join-Path $skillDst $dir
  if (Test-Path (Join-Path $Repo $dir)) {
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Copy-Item (Join-Path (Join-Path $Repo $dir) '*') $target -Recurse -Force
  }
}
foreach ($dir in @('projetos/_modelo','examples')) {
  $target = Join-Path $skillDst $dir
  New-Item -ItemType Directory -Force -Path $target | Out-Null
  Copy-Item (Join-Path (Join-Path $Repo $dir) '*') $target -Recurse -Force
}
Copy-Item (Join-Path $Repo 'package-lock.json') (Join-Path $skillDst 'package-lock.json') -Force
Copy-Item (Join-Path $Repo 'package.json') (Join-Path $skillDst 'package.json') -Force
Copy-Item (Join-Path $Repo '.claude\commands\agencia.md') (Join-Path $cmdDst 'agencia.md') -Force

Push-Location $Repo
try { python automacao/gerar_agentes_claude.py } finally { Pop-Location }

Write-Output "Skill instalada: $skillDst"
Write-Output "Slash command:  $(Join-Path $cmdDst 'agencia.md')  ->  /agencia <pauta>"
