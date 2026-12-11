# Agile setup scripts

PowerShell scripts to bootstrap GitHub labels, milestones, issues, and Projects for AXIS/Jarvis.

## Prerequisites

```powershell
gh auth status
gh api repos/Agentic-X-platform-Intelligence-System/jarvis --jq ".permissions"
# Required: "push": true for labels/issues; project scopes for board
```

Grant project scopes:

```powershell
gh auth refresh -s read:project,project
```

## Scripts

| Script | Purpose |
|--------|---------|
| `setup-labels.ps1` | Create/update labels from `.github/labels.json` |
| `setup-milestones.ps1` | Create milestones M1–M9 |
| `setup-github-project.ps1` | Find/create org project, link repo, create missing fields, and report manual setup still required |
| `setup-issues.ps1` | Create epics E1–E9 + Sprint 1 stories |
| `setup-all.ps1` | Run all of the above |

## Usage

```powershell
cd D:\Upgrade\AXIS
.\scripts\agile\setup-all.ps1
```

After completing the manual GitHub Project views, workflow rules, and field checks, record the operator acknowledgement:

```powershell
.\scripts\agile\setup-github-project.ps1 -AcknowledgeManualConfiguration
```

If project creation fails on scopes:

```powershell
.\scripts\agile\setup-all.ps1 -SkipProject
gh auth refresh -s read:project,project
.\scripts\agile\setup-github-project.ps1
.\scripts\agile\setup-issues.ps1 -ProjectNumber <N>
```

## Outputs

- `.github/project-state.json` — project details, automated field-check time, manual configuration status, open owner questions, and follow-up notes. `complete` records operator acknowledgement; views and workflows are not independently verified by the script.
- `.github/issue-map.json` — epic/story issue numbers (after setup-issues)

## Manual fallback

See [docs/sprints/GITHUB-ISSUES-BACKLOG.md](../../docs/sprints/GITHUB-ISSUES-BACKLOG.md).
