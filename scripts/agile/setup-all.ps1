# Run all Agile GitHub setup steps (repo-scoped + project if authorized)

param(
    [switch]$SkipProject,
    [int]$ProjectNumber = 0
)

$ErrorActionPreference = "Stop"
$ScriptDir = $PSScriptRoot

Write-Host "=== 1/4 Labels ==="
& "$ScriptDir\setup-labels.ps1"

Write-Host "`n=== 2/4 Milestones ==="
& "$ScriptDir\setup-milestones.ps1"

if (-not $SkipProject) {
    Write-Host "`n=== 3/4 GitHub Project ==="
    & "$ScriptDir\setup-github-project.ps1"
    $stateFile = Join-Path (Split-Path (Split-Path $ScriptDir -Parent) -Parent) ".github\project-state.json"
    if (-not (Test-Path $stateFile)) {
        throw "Project setup did not write state file: $stateFile"
    }
    $state = Get-Content $stateFile -Raw | ConvertFrom-Json
    if ($ProjectNumber -le 0) { $ProjectNumber = [int]$state.projectNumber }
} else {
    Write-Host "`n=== 3/4 GitHub Project (skipped) ==="
}

Write-Host "`n=== 4/4 Issues (epics + Sprint 1) ==="
& "$ScriptDir\setup-issues.ps1" -ProjectNumber $ProjectNumber

if (-not $SkipProject -and $state.setupStatus -ne "complete") {
    Write-Warning "Bootstrap commands completed, but the project dashboard is not verified as ready. See .github/project-state.json and docs/GITHUB-PROJECTS.md."
} else {
    Write-Host "`nBootstrap commands completed. Verify the remaining Sprint 0 checklist items."
}
