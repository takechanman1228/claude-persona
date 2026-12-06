# persona-skills installer (Windows PowerShell)
# Copies the self-contained `persona` skill into an agent's user skills folder.
#
#   .\install.ps1            # Claude Code  (~\.claude\skills\persona)
#   .\install.ps1 -Codex     # Codex        (~\.agents\skills\persona)
#   .\install.ps1 -All       # both
#
# One-command install (Claude Code):
#   irm https://raw.githubusercontent.com/takechanman1228/claude-persona/main/install.ps1 | iex

param(
    [switch]$Codex,
    [switch]$All
)

$ErrorActionPreference = "Stop"

$Version = "0.3.1"
$RepoUrl = if ($env:PERSONA_SKILLS_REPO) { $env:PERSONA_SKILLS_REPO } else { "https://github.com/takechanman1228/claude-persona" }
$ClaudeDir = Join-Path $env:USERPROFILE ".claude\skills\persona"
$CodexDir = Join-Path $env:USERPROFILE ".agents\skills\persona"
$ScriptDir = if ($MyInvocation.MyCommand.Path) { Split-Path -Parent $MyInvocation.MyCommand.Path } else { $null }

if ($All) { $Targets = @($ClaudeDir, $CodexDir) }
elseif ($Codex) { $Targets = @($CodexDir) }
else { $Targets = @($ClaudeDir) }

Write-Host "persona-skills $Version installer"
Write-Host ""

$PythonCmd = if (Get-Command python3 -ErrorAction SilentlyContinue) { "python3" }
             elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" }
             else { $null }
if (-not $PythonCmd) {
    Write-Host "Error: python3 is required but not installed." -ForegroundColor Red
    exit 1
}

& $PythonCmd -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if ($LASTEXITCODE -ne 0) {
    $PyVer = & $PythonCmd --version 2>&1
    Write-Host "Error: Python 3.10+ is required. Found: $PyVer" -ForegroundColor Red
    exit 1
}

$TempDir = $null
if ($ScriptDir -and (Test-Path (Join-Path $ScriptDir "skills\persona\SKILL.md"))) {
    $Src = Join-Path $ScriptDir "skills\persona"
    Write-Host "[ok] Installing from local source"
} else {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        Write-Host "Error: git is required to download the skill." -ForegroundColor Red
        exit 1
    }
    $TempDir = Join-Path ([System.IO.Path]::GetTempPath()) "persona-skills-install"
    if (Test-Path $TempDir) { Remove-Item -Recurse -Force $TempDir }
    Write-Host "[..] Downloading $RepoUrl"
    # git and pip report progress on stderr. Under Windows PowerShell 5.1,
    # redirecting that stream while $ErrorActionPreference is "Stop" turns
    # the first line into a terminating error, so relax it around the call.
    $ErrorActionPreference = "Continue"
    git clone --quiet --depth 1 $RepoUrl $TempDir 2>$null
    $CloneExit = $LASTEXITCODE
    $ErrorActionPreference = "Stop"
    if ($CloneExit -ne 0) {
        Write-Host "Error: could not download $RepoUrl" -ForegroundColor Red
        exit 1
    }
    $Src = Join-Path $TempDir "skills\persona"
    Write-Host "[ok] Downloaded repository"
}

foreach ($Target in $Targets) {
    Write-Host "[..] Installing into $Target"
    if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Target) | Out-Null
    Copy-Item $Src $Target -Recurse -Force
    Get-ChildItem -Path $Target -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force
    Write-Host "[ok] Installed"
}

$Requirements = Join-Path $Targets[0] "requirements.txt"
Write-Host "[..] Installing Python dependencies for analysis (best effort)"
$ErrorActionPreference = "Continue"
& $PythonCmd -m pip install --user -r $Requirements 2>$null | Out-Null
$PipExit = $LASTEXITCODE
$ErrorActionPreference = "Stop"
if ($PipExit -eq 0) {
    Write-Host "[ok] Python dependencies installed"
} else {
    Write-Host "[warn] Could not install Python dependencies automatically." -ForegroundColor Yellow
    Write-Host "       Run manually:" -ForegroundColor Yellow
    Write-Host "       $PythonCmd -m pip install --user -r $Requirements" -ForegroundColor Yellow
}

if ($TempDir -and (Test-Path $TempDir)) {
    Remove-Item -Recurse -Force $TempDir -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "[ok] persona-skills $Version installed"
Write-Host ""
Write-Host "Next: restart your agent, then ask it something like"
Write-Host '  "Build a panel of running shoe shoppers and test these three concepts"'
Write-Host 'or call the skill directly: /persona (Claude Code) or $persona (Codex).'

# A failed best-effort pip install must not be reported as a failed install.
$global:LASTEXITCODE = 0
