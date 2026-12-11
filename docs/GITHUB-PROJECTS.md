# GitHub Projects Setup

Guide for the **AXIS/Jarvis Agile Board** on GitHub Projects (v2).

## Project URL

After setup:

```text
https://github.com/orgs/Agentic-X-platform-Intelligence-System/projects/<NUMBER>
```

## Prerequisites

GitHub CLI with **project** scopes:

```powershell
gh auth refresh -s read:project,project
```

Verify:

```powershell
gh auth status
gh project list --owner Agentic-X-platform-Intelligence-System
```

## Automated setup

From repo root:

```powershell
cd D:\Upgrade\AXIS
.\scripts\agile\setup-github-project.ps1
```

The script:

1. Finds or creates org project **AXIS/Jarvis Agile Board**
2. Ensures the `jarvis` repository is linked
3. Creates missing custom fields without replacing existing fields or values
4. Writes `.github/project-state.json` with the remaining manual configuration steps

The script does **not** configure views or workflow automations and does not change existing issue statuses. A successful script run means the project base was created/checked, not that the dashboard is ready. Complete and verify the manual steps below before treating it as ready. Existing single-select fields are not rewritten; if an option is missing, add it without removing existing options.

This board currently represents the Jarvis backlog. Whether Context Platform M0 work from the separate kickoff/specification review belongs here remains an owner decision; the setup scripts do not add it.

After completing the manual setup below, rerun the script with an explicit acknowledgement:

```powershell
.\scripts\agile\setup-github-project.ps1 -AcknowledgeManualConfiguration
```

The acknowledgement records that an operator reviewed the manual configuration; it is not an independent verification of views or workflow automations. The script checks required field object types and single-select options. GitHub CLI reports text and number custom fields using the same generic type, so verify those specific field types in the UI before acknowledging. If an automated field check fails, the state stays pending and the acknowledgement command fails. A later normal run preserves an existing acknowledgement while field checks still pass.

## Manual view configuration

After the project is created, add these views in the GitHub UI:

### 1. Backlog (Table)

- **Filter:** `repo:Agentic-X-platform-Intelligence-System/jarvis`
- **Columns:** Title, Assignees, Status, Sprint, Story Points, Epic, Priority, Labels
- **Group by:** Epic (custom field or label)
- **Sort:** Priority ascending

### 2. Sprint Board (Board)

- **Filter:** `sprint:"Sprint 1"` (update each week) OR current iteration field
- **Columns:** Todo | In Progress | Review | Done
- **Group by:** Status

### 3. Roadmap (Roadmap)

- **Filter:** `label:epic`
- **Date field:** Start / Target dates on epic issues (use milestones M1–M9)

### 4. Learning Tracker (Table)

- **Filter:** `label:learning`
- **Columns:** Title, Status, Sprint, Story Points

## Custom fields

The setup script creates missing fields. Verify the field types/options below in **Project settings → Fields**; it will not rewrite existing fields or remove options. Text and number custom fields both appear as a generic custom-field type in `gh project field-list`, so confirm their specific types in the UI.

| Field name | Type |
|------------|------|
| Status | Single select: Todo, In Progress, Review, Done |
| Sprint | Text or Iteration |
| Story Points | Number |
| Epic | Text (E1–E9) |
| Priority | Single select: P0, P1, P2, P3 |

Map **Status** to board columns for drag-and-drop. GitHub's default `Todo` option is used in place of `To Do`.

## Workflow automations

In **Project settings → Workflows**, enable:

- **Auto-add to project:** new issues in `jarvis` repo (optional)
- **Auto-archive:** items closed for 14+ days
- **Status sync:** when issue closed → Status = Done (if available)

These workflows are not configured by `setup-github-project.ps1`; review each rule in the project UI and verify its scope before enabling it. The script cannot verify these manual UI settings.

## Milestones

Create repo milestones (via script or UI):

| Milestone | Due | Epic |
|-----------|-----|------|
| M1 — stem + CLI | 2026-07-17 | E1 |
| M2 — Aura voice | 2026-07-24 | E2 |
| M3 — Edith RAG | 2026-08-07 | E3 |
| M4 — Karen review | 2026-08-21 | E4 |
| M5 — Friday research | 2026-09-04 | E5 |
| M6 — Cognis migrator | 2026-09-18 | E6 |
| M7 — Kinetix crew | 2026-09-25 | E7 |
| M8 — Aero API | 2026-10-02 | E8 |
| M9 — P8 SaaS | 2026-10-09 | E9 |

Run:

```powershell
.\scripts\agile\setup-milestones.ps1
```

## Linking issues to the project

After creating issues:

```powershell
$projectNum = <PROJECT_NUMBER>
gh project item-add $projectNum --owner Agentic-X-platform-Intelligence-System --url https://github.com/Agentic-X-platform-Intelligence-System/jarvis/issues/<ISSUE_NUMBER>
```

Or bulk-link via `setup-issues.ps1` after setting `$ProjectNumber`.

## Modification log

| Date | Change |
|------|--------|
| 2026-06-28 | Initial GitHub Projects setup guide |
