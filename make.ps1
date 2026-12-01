<#
Windows counterpart of the Makefile: the same targets, run with PowerShell instead of make.
Keep both in step: a target added or changed in the Makefile is added or changed here too.
Written for Windows PowerShell 5.1, the version shipped with Windows; PowerShell 7 works too.

Usage: .\make.ps1 <target> [-Base origin/develop]     (.\make.ps1 help lists the targets)
#>
[CmdletBinding()]
param(
  [Parameter(Position = 0)] [string] $Target = 'help',
  # Base branch of fix-generated and redo-migrations.
  [string] $Base = 'origin/develop'
)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$Compose = @('compose', '--env-file', '.env', '-f', 'infra/docker-compose.dev.yml')

# Containers write in the mounted code with the host user id. Docker Desktop for Windows
# ignores file ownership on Windows folders: the compose default (1000) is enough there.
if ($PSVersionTable.PSEdition -eq 'Core' -and -not $IsWindows) {
  $env:HOST_UID = (id -u)
  $env:HOST_GID = (id -g)
}

# PowerShell does not stop on a failing native command: check its exit code.
# $Label is the command as shown in the error message (default: the block's text).
function Invoke-Checked([scriptblock] $Command, [string] $Label = "$Command".Trim()) {
  $global:LASTEXITCODE = 0
  & $Command
  if ($LASTEXITCODE -ne 0) { throw "Command failed (exit code $LASTEXITCODE): $Label" }
}

# $args is copied first: inside a script block, $args would be the block's own (empty) list.
function Invoke-Compose {
  $composeArgs = $args
  Invoke-Checked { docker @Compose @composeArgs } "docker compose $composeArgs"
}
function Invoke-Backend { $backendArgs = $args; Invoke-Compose run --rm api @backendArgs }
function Invoke-Frontend {
  $npmArgs = $args
  Invoke-Checked { npm --prefix frontend @npmArgs } "npm --prefix frontend $npmArgs"
}

function Assert-EnvFile {
  if (-not (Test-Path .env)) {
    throw "Missing .env file: run 'Copy-Item .env.example .env' (see README.md)."
  }
}

# Same rule as the Makefile: npm ci again when package-lock.json is newer than node_modules.
function Install-FrontendDependencies {
  $modules = 'frontend/node_modules'
  $lock = Get-Item 'frontend/package-lock.json'
  if ((Test-Path $modules) -and (Get-Item $modules).LastWriteTime -ge $lock.LastWriteTime) { return }
  Invoke-Frontend ci
  (Get-Item $modules).LastWriteTime = Get-Date
}

function Assert-BaseExists {
  $global:LASTEXITCODE = 0
  git rev-parse --verify --quiet "$Base^{commit}" | Out-Null
  if ($LASTEXITCODE -ne 0) {
    Write-Host "Unknown base '$Base': run 'git fetch origin' (or pass -Base ...)."
    exit 1
  }
}

# Port of infra/scripts/fix-generated.sh: regenerates conflicted generated files and lockfiles.
function Invoke-FixGenerated {
  $npmLock = 'frontend/package-lock.json'
  $uvLock = 'backend/uv.lock'
  $schemaFiles = @('backend/openapi.yaml', 'frontend/src/api/generated/schema.d.ts')
  $generated = @($npmLock, $uvLock) + $schemaFiles

  $conflicted = @(git diff --name-only --diff-filter=U)
  if ($conflicted.Count -eq 0) {
    Write-Host 'No conflicted file: nothing to regenerate.'
    return
  }
  $codeConflicts = @($conflicted | Where-Object { $generated -notcontains $_ })
  if ($codeConflicts.Count -gt 0) {
    Write-Host "Resolve the code conflicts first, then run '.\make.ps1 fix-generated' again:"
    $codeConflicts | ForEach-Object { Write-Host "  $_" }
    exit 1
  }
  Assert-BaseExists

  $regenerated = @()
  if ($conflicted -contains $npmLock) {
    Write-Host "== ${npmLock}: restarting from $Base, then npm install --package-lock-only"
    # git checkout rather than 'git show > file': PowerShell 5.1 would re-encode the file.
    Invoke-Checked { git checkout $Base -- $npmLock }
    # Two-week rule of the conventions, as in the bash script (npm --before).
    $before = (Get-Date).ToUniversalTime().AddDays(-14).ToString('s') + 'Z'
    Push-Location frontend
    try { Invoke-Checked { npm install --package-lock-only --no-audit --no-fund "--before=$before" } }
    finally { Pop-Location }
    $regenerated += $npmLock
  }
  if ($conflicted -contains $uvLock) {
    Write-Host "== ${uvLock}: restarting from $Base, then uv lock"
    Invoke-Checked { git checkout $Base -- $uvLock }
    Invoke-Backend uv lock
    $regenerated += $uvLock
  }
  if (@($schemaFiles | Where-Object { $conflicted -contains $_ }).Count -gt 0) {
    Write-Host '== OpenAPI schema and API types: .\make.ps1 schema'
    Invoke-Target schema
    $regenerated += $schemaFiles
  }

  Invoke-Checked { git add -- $regenerated }
  Write-Host "`nRegenerated and staged:"
  $regenerated | ForEach-Object { Write-Host "  $_" }
  $rebasing = (Test-Path (git rev-parse --git-path rebase-merge)) -or
    (Test-Path (git rev-parse --git-path rebase-apply))
  if ($rebasing) { $next = 'git rebase --continue' } else { $next = 'git commit' }
  Write-Host "Next: check 'git diff --cached', then '$next'."
}

# Port of infra/scripts/redo-migrations.sh: never 'makemigrations --merge' (conventions).
function Invoke-RedoMigrations {
  Assert-BaseExists
  $global:LASTEXITCODE = 0
  git merge-base --is-ancestor $Base HEAD
  if ($LASTEXITCODE -ne 0) {
    Write-Host "This branch does not contain the latest $Base yet. Update it first:"
    Write-Host "  git fetch origin; git merge $Base"
    exit 1
  }
  if (git status --porcelain -- backend/apps) {
    Write-Host 'backend/apps has uncommitted changes: commit them first.'
    exit 1
  }

  $added = @(git diff --name-only --diff-filter=A "$Base...HEAD" -- 'backend/apps/*/migrations/[0-9]*.py')
  if ($added.Count -eq 0) {
    Write-Host 'This branch adds no migration: nothing to redo.'
    return
  }
  $dataMigrations = @($added | Where-Object { Select-String -LiteralPath $_ -Pattern 'RunPython|RunSQL' -Quiet })
  if ($dataMigrations.Count -gt 0) {
    Write-Host 'Hand-written data migrations cannot be regenerated. Renumber them by hand'
    Write-Host "(rename the file and update its 'dependencies' to the latest migration of $Base):"
    $dataMigrations | ForEach-Object { Write-Host "  $_" }
    exit 1
  }

  $apps = @($added | ForEach-Object { ($_ -split '/')[2] } | Sort-Object -Unique)
  Write-Host 'Deleting the migrations added by this branch:'
  $added | ForEach-Object { Write-Host "  $_" }
  Remove-Item -LiteralPath $added

  Write-Host "Generating them again for: $($apps -join ' ')"
  Invoke-Backend python manage.py makemigrations @apps

  Write-Host ''
  git status --short -- backend/apps
  Write-Host 'Next: review the new migrations, then commit them (the old ones stay in Git history).'
}

# Help = $null: internal target, hidden from 'help' (as targets without '##' in the Makefile).
$Targets = [ordered]@{
  'help' = @{ Help = 'Show available commands'; Run = {
      foreach ($name in $Targets.Keys) {
        if ($Targets[$name].Help) { Write-Host ('  {0,-16} {1}' -f $name, $Targets[$name].Help) }
      }
    }
  }
  'setup' = @{ Help = 'Install the prerequisites (Docker Desktop, Node via fnm, pre-commit), then run install'; Run = {
      & (Join-Path $PSScriptRoot 'infra/scripts/setup.ps1')
      if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
  }
  'install' = @{ Help = 'Build the images, install front-end dependencies and Git hooks'; Run = {
      Assert-EnvFile
      Install-FrontendDependencies
      Invoke-Target hooks
      Invoke-Compose build
    }
  }
  'hooks' = @{ Help = 'Install the Git hooks (pre-commit and pre-push, secret detection included)'; Run = {
      if (-not (Get-Command pre-commit -ErrorAction SilentlyContinue)) {
        throw 'pre-commit is missing: run .\make.ps1 setup (see README.md).'
      }
      Invoke-Checked { pre-commit install --install-hooks }
    }
  }
  'dev' = @{ Help = 'Start PostgreSQL, API, worker and the Vite dev server'; Run = {
      Assert-EnvFile
      Install-FrontendDependencies
      Invoke-Compose build
      Invoke-Compose up --detach --wait postgres
      Invoke-Backend python manage.py migrate
      Invoke-Compose up --detach api worker
      Write-Host 'API: http://localhost:8000/api/v1/health/  Front: http://localhost:5173/'
      Invoke-Frontend run dev
    }
  }
  'down' = @{ Help = 'Stop the development containers (data is kept)'; Run = { Invoke-Compose down } }
  'logs' = @{ Help = 'Follow the logs of the development containers'; Run = { Invoke-Compose logs --follow } }
  'lint' = @{ Help = 'Check the style (ruff, ESLint, Prettier, API types)'; Run = {
      Invoke-Target lint-back
      Invoke-Target lint-front
    }
  }
  'lint-back' = @{ Help = $null; Run = { Invoke-Backend sh -c 'ruff check . && ruff format --check .' } }
  'lint-front' = @{ Help = $null; Run = {
      Install-FrontendDependencies
      Invoke-Frontend run lint
      Invoke-Frontend run format:check
      Invoke-Frontend run check:api
    }
  }
  'format' = @{ Help = 'Format the code (ruff, Prettier)'; Run = {
      Invoke-Target format-back
      Invoke-Target format-front
    }
  }
  'format-back' = @{ Help = $null; Run = { Invoke-Backend sh -c 'ruff check --fix . && ruff format .' } }
  'format-front' = @{ Help = $null; Run = {
      Install-FrontendDependencies
      Invoke-Frontend run format
    }
  }
  'test' = @{ Help = 'Run the tests (pytest, Vitest)'; Run = {
      Invoke-Target test-back
      Invoke-Target test-front
    }
  }
  'test-back' = @{ Help = $null; Run = { Invoke-Backend pytest } }
  'test-front' = @{ Help = $null; Run = {
      Install-FrontendDependencies
      Invoke-Frontend run test
    }
  }
  'schema' = @{ Help = 'Export the OpenAPI schema and regenerate the front-end API types'; Run = {
      Install-FrontendDependencies
      Invoke-Backend python manage.py spectacular --settings config.settings.test `
        --validate --fail-on-warn --file openapi.yaml
      Invoke-Frontend run generate:api
    }
  }
  'audit' = @{ Help = 'Audit dependencies (pip-audit, npm audit)'; Run = {
      Install-FrontendDependencies
      Invoke-Backend sh -c ('uv export --quiet --frozen --no-emit-project --format requirements-txt ' +
        '--output-file /tmp/requirements-audit.txt ' +
        '&& pip-audit --strict --require-hashes --disable-pip -r /tmp/requirements-audit.txt')
      Push-Location frontend
      try {
        Invoke-Checked { npm audit --omit=dev }
        Invoke-Checked { npm audit --audit-level=high }
      }
      finally { Pop-Location }
    }
  }
  'fix-generated' = @{ Help = 'After a merge conflict: regenerate lockfiles, OpenAPI schema and API types'; Run = { Invoke-FixGenerated } }
  'redo-migrations' = @{ Help = "Redo this branch's migrations on top of develop (after updating the branch)"; Run = { Invoke-RedoMigrations } }
}

function Invoke-Target([string] $Name) { & $Targets[$Name].Run }

if (-not $Targets.Contains($Target)) {
  Write-Host "Unknown target '$Target': run '.\make.ps1 help'."
  exit 2
}
try {
  Invoke-Target $Target
}
catch {
  Write-Host $_.Exception.Message -ForegroundColor Red
  exit 1
}
exit 0
