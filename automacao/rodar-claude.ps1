# Roda a agencia inteira no Claude (conta logada no Claude Code, sem ANTHROPIC_API_KEY)
# Uso: powershell -ExecutionPolicy Bypass -File automacao/rodar-claude.ps1 -Projeto ../projetos/001-meu-tema
param(
  [Parameter(Mandatory=$true)][string]$Projeto,
  [ValidateSet("A","D","FULL")][string]$Pipeline = "FULL",
  [switch]$WebSearch,
  [int]$MaxRetries = 2
)
$ErrorActionPreference = 'Stop'
$extra = @()
if ($WebSearch) { $extra += '--web-search' }
python automacao/orquestrador.py --project $Projeto --pipeline $Pipeline --backend claude-cli --max-retries $MaxRetries @extra
