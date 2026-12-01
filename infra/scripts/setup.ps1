<#
Windows counterpart of setup.sh: installs the prerequisites listed in README.md ("Prerequis")
with winget (Git, Docker Desktop, fnm and the Node of .nvmrc, uv and pre-commit), then the
project itself (.\make.ps1 install). Safe to run again: what is already there is left alone.
Written for Windows PowerShell 5.1, the version shipped with Windows; PowerShell 7 works too.

Usage, from the repository root (Bypass: the execution policy may not allow scripts yet):
  powershell -ExecutionPolicy Bypass -File infra\scripts\setup.ps1 [-Check]
  -Check  only report what is missing; installs and changes nothing.
#>
[CmdletBinding()]
param([switch] $Check)

$ErrorActionPreference = 'Stop'
$PreCommitVersion = '4.7.0'

if ($PSVersionTable.PSEdition -eq 'Core' -and -not $IsWindows) {
  Write-Host 'This script is for Windows. On Linux and macOS: bash infra/scripts/setup.sh'
  exit 1
}

$Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location -LiteralPath $Root
$NodeVersion = (Get-Content .nvmrc -Raw).Trim()

$Todo = New-Object System.Collections.Generic.List[string]     # still missing, or to do by hand
$Warnings = New-Object System.Collections.Generic.List[string] # advice that does not block

function Write-Step([string] $Text) { Write-Host "`n== $Text" }
function Write-Ok([string] $Text) { Write-Host "   ok  $Text" }
function Test-Command([string] $Name) { [bool](Get-Command $Name -ErrorAction SilentlyContinue) }

# Returns $true when the script may fix $What. With -Check, records it as missing instead.
function Test-Fixable([string] $What) {
  if ($Check) { $Todo.Add("missing: $What"); return $false }
  return $true
}

# Runs a native command with its output hidden, and returns whether it succeeded.
# Windows PowerShell 5.1 turns redirected stderr into errors: relax the preference here.
function Test-Native([scriptblock] $Command) {
  $ErrorActionPreference = 'Continue'
  $global:LASTEXITCODE = 0
  & $Command *> $null
  return ($LASTEXITCODE -eq 0)
}

function Invoke-Checked([scriptblock] $Command) {
  $global:LASTEXITCODE = 0
  & $Command
  if ($LASTEXITCODE -ne 0) { throw "Command failed (exit code $LASTEXITCODE): $("$Command".Trim())" }
}

# winget updates the PATH of new sessions only: reload it for this one.
function Update-SessionPath {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
    [Environment]::GetEnvironmentVariable('Path', 'User')
  # uv installs its tools there.
  $env:Path = "$HOME\.local\bin;$env:Path"
}

function Install-WingetPackage([string] $Id) {
  $global:LASTEXITCODE = 0
  winget install --id $Id --exact --source winget --silent `
    --accept-package-agreements --accept-source-agreements
  # 0x8A15002B: already installed, no newer version. Not an error.
  if ($LASTEXITCODE -ne 0 -and $LASTEXITCODE -ne -1978335189) {
    throw "winget could not install $Id (exit code $LASTEXITCODE)."
  }
  Update-SessionPath
}

function Write-Summary {
  Write-Step 'Summary'
  foreach ($item in $Warnings) { Write-Host "   warning: $item" }
  if ($Todo.Count -eq 0) {
    if ($Check) { Write-Host '   Everything is installed.' }
    else { Write-Host "   Done. Open a new terminal (PATH and profile changes), then '.\make.ps1 dev'." }
    exit 0
  }
  Write-Host '   Still to do:'
  foreach ($item in $Todo) { Write-Host "   - $item" }
  if (-not $Check) { Write-Host '   Then run this script again.' }
  exit 1
}

Update-SessionPath

# --- Execution policy ----------------------------------------------------------------------

Write-Step 'PowerShell execution policy'
# The Process scope is skipped: it is Bypass while this script runs, not in the next terminal.
$policy = 'Restricted'
$policyScope = 'Default'
foreach ($scope in 'MachinePolicy', 'UserPolicy', 'CurrentUser', 'LocalMachine') {
  $value = "$(Get-ExecutionPolicy -Scope $scope)"
  if ($value -ne 'Undefined') { $policy = $value; $policyScope = $scope; break }
}
if ($policy -notin 'Restricted', 'AllSigned') {
  Write-Ok "$policy ($policyScope)"
}
elseif ($policyScope -in 'MachinePolicy', 'UserPolicy') {
  $Todo.Add("your organisation's policy ($policy) blocks make.ps1: ask IT to allow local scripts (RemoteSigned)")
}
elseif (Test-Fixable 'execution policy RemoteSigned for your user (needed by make.ps1)') {
  # RemoteSigned: local scripts run, downloaded ones must be signed.
  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
  Write-Ok 'RemoteSigned (CurrentUser)'
}

# --- winget and Git ------------------------------------------------------------------------

Write-Step 'winget and Git'
if (-not (Test-Command winget)) {
  $Todo.Add('install "App Installer" from the Microsoft Store (it provides winget)')
  Write-Summary
}
Write-Ok 'winget'
if (Test-Command git) { Write-Ok 'git' }
elseif (Test-Fixable 'Git') { Install-WingetPackage 'Git.Git' }

# --- Node ----------------------------------------------------------------------------------

Write-Step "Node $NodeVersion (fnm)"
# fnm rather than nvm-windows: it reads .nvmrc and switches version on cd, without admin rights.
if (Test-Command fnm) { Write-Ok 'fnm' }
elseif (Test-Fixable 'fnm') { Install-WingetPackage 'Schniz.fnm' }

# Every new PowerShell terminal must load fnm. profile.ps1 covers all hosts (VS Code included),
# for Windows PowerShell 5.1 (WindowsPowerShell) and PowerShell 7 (PowerShell).
$fnmLine = 'fnm env --use-on-cd --shell powershell | Out-String | Invoke-Expression'
$documents = [Environment]::GetFolderPath('MyDocuments')
foreach ($folder in 'WindowsPowerShell', 'PowerShell') {
  $profilePath = Join-Path $documents "$folder\profile.ps1"
  if ((Test-Path $profilePath) -and (Select-String -LiteralPath $profilePath -SimpleMatch 'fnm env' -Quiet)) {
    Write-Ok "fnm loaded by $profilePath"
  }
  elseif (Test-Fixable "fnm loading in $profilePath") {
    New-Item -ItemType Directory -Force -Path (Split-Path $profilePath) | Out-Null
    Add-Content -LiteralPath $profilePath -Value "`r`n# fnm (Node version manager), added by infra/scripts/setup.ps1`r`n$fnmLine"
    Write-Ok "fnm added to $profilePath"
  }
}

if (Test-Command fnm) {
  fnm env --shell powershell | Out-String | Invoke-Expression
  if (fnm list | Select-String -SimpleMatch "v$NodeVersion") {
    Invoke-Checked { fnm use $NodeVersion } | Out-Null
    Write-Ok "node $(node --version)"
  }
  elseif (Test-Fixable "Node $NodeVersion") {
    Invoke-Checked { fnm install $NodeVersion }
    Invoke-Checked { fnm use $NodeVersion }
  }
}

# --- pre-commit ----------------------------------------------------------------------------

Write-Step "pre-commit $PreCommitVersion (uv)"
# uv rather than pipx: it downloads its own Python, so none has to be installed by hand.
if (Test-Command uv) { Write-Ok 'uv' }
elseif (Test-Fixable 'uv') { Install-WingetPackage 'astral-sh.uv' }

$current = ''
if (Test-Command pre-commit) { $current = "$(pre-commit --version)".Split(' ')[-1] }
if ($current -eq $PreCommitVersion) {
  Write-Ok "pre-commit $current"
}
elseif ((Test-Command uv) -and (Test-Fixable "pre-commit $PreCommitVersion")) {
  Invoke-Checked { uv tool install --force "pre-commit==$PreCommitVersion" }
  # Adds uv's tool folder to the user PATH, for new terminals.
  Invoke-Checked { uv tool update-shell }
}
elseif ($Check -and -not (Test-Command uv)) {
  $Todo.Add("missing: pre-commit $PreCommitVersion")
}

# --- Docker --------------------------------------------------------------------------------

Write-Step 'Docker Desktop'
$dockerReady = $false
$dockerDesktop = Join-Path $env:ProgramFiles 'Docker\Docker\Docker Desktop.exe'

if (-not (Test-Command docker)) {
  # Docker Desktop runs its Linux engine in WSL 2, whose installation needs admin rights.
  if (-not (Test-Native { wsl.exe --status })) {
    $Todo.Add('install WSL 2: in PowerShell as administrator, run "wsl --install --no-distribution", then restart Windows')
  }
  elseif (Test-Fixable 'Docker Desktop') {
    Install-WingetPackage 'Docker.DockerDesktop'
    $Todo.Add('start Docker Desktop, accept its terms and wait for "Engine running" (it may ask to restart Windows)')
  }
}
elseif (-not (Test-Native { docker compose version })) {
  $Todo.Add('Docker Compose is missing: update Docker Desktop')
}
else {
  Write-Ok "$(docker compose version)"
  if (-not $Check -and -not (Test-Native { docker info }) -and (Test-Path $dockerDesktop)) {
    Write-Host '   Starting Docker Desktop...'
    Start-Process -FilePath $dockerDesktop
    for ($i = 0; $i -lt 45 -and -not (Test-Native { docker info }); $i++) { Start-Sleep -Seconds 2 }
  }
  if (Test-Native { docker info }) {
    $dockerReady = $true
    Write-Ok 'Docker engine running'
  }
  else {
    $Todo.Add('start Docker Desktop and wait for "Engine running"')
  }
}

# --- Project -------------------------------------------------------------------------------

Write-Step 'Project'
# OneDrive syncs node_modules and locks files while npm writes them.
if ($env:OneDrive -and $Root.StartsWith($env:OneDrive, [StringComparison]::OrdinalIgnoreCase)) {
  $Warnings.Add("the repository is in OneDrive ($Root): clone it outside, for example in $HOME\projets")
}

if (Test-Path .env) { Write-Ok '.env' }
elseif (Test-Fixable '.env') {
  Copy-Item .env.example .env
  Write-Ok '.env created from .env.example'
}

if ($Check) {
  if (-not (Test-Path frontend\node_modules)) { $Todo.Add('missing: front-end dependencies (.\make.ps1 install)') }
  $hook = if (Test-Command git) { "$(git rev-parse --git-path hooks/pre-commit)" } else { '' }
  if (-not ($hook -and (Test-Path $hook) -and (Select-String -LiteralPath $hook -SimpleMatch 'pre-commit' -Quiet))) {
    $Todo.Add('missing: Git hooks (.\make.ps1 install)')
  }
}
elseif ($Todo.Count -eq 0 -and $dockerReady) {
  & (Join-Path $Root 'make.ps1') install
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
else {
  $Todo.Add("run '.\make.ps1 install' once the above is done")
}

Write-Summary
