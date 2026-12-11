# Ensure GitHub milestones M1-M9 exist.

$ErrorActionPreference = "Stop"
$Repo = "Agentic-X-platform-Intelligence-System/jarvis"

$milestones = @(
    @{ Title = "M1 - stem + CLI"; Due = "2026-07-17"; Desc = "Epic E1: stem kernel and Jarvis CLI" },
    @{ Title = "M2 - Aura voice"; Due = "2026-07-24"; Desc = "Epic E2: Aura voice on shared stem" },
    @{ Title = "M3 - Edith RAG"; Due = "2026-08-07"; Desc = "Epic E3: RAG knowledge base" },
    @{ Title = "M4 - Karen review"; Due = "2026-08-21"; Desc = "Epic E4: Code review bot" },
    @{ Title = "M5 - Friday research"; Due = "2026-09-04"; Desc = "Epic E5: Research agent" },
    @{ Title = "M6 - Cognis migrator"; Due = "2026-09-18"; Desc = "Epic E6: Java migrator" },
    @{ Title = "M7 - Kinetix crew"; Due = "2026-09-25"; Desc = "Epic E7: Dev crew" },
    @{ Title = "M8 - Aero API"; Due = "2026-10-02"; Desc = "Epic E8: Production API" },
    @{ Title = "M9 - P8 SaaS"; Due = "2026-10-09"; Desc = "Epic E9: SaaS capstone" }
)

$existingJson = gh api "repos/$Repo/milestones?state=all&per_page=100"
if ($LASTEXITCODE -ne 0) {
    throw "Failed to list milestones for $Repo."
}
$existingMilestones = @($existingJson | ConvertFrom-Json)

foreach ($m in $milestones) {
    $existing = $existingMilestones | Where-Object { $_.title -eq $m.Title } | Select-Object -First 1
    if ($existing) {
        Write-Host "Exists milestone: $($m.Title)"
        continue
    }

    Write-Host "Creating milestone: $($m.Title)"
    gh api "repos/$Repo/milestones" -f title="$($m.Title)" -f due_on="$($m.Due)T23:59:59Z" -f description="$($m.Desc)" | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to create milestone '$($m.Title)'."
    }
}

Write-Host "All milestones exist."
