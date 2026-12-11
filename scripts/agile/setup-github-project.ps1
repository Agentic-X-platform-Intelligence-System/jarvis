param(
    [switch]$AcknowledgeManualConfiguration
)

$ErrorActionPreference = "Stop"
$Org = "Agentic-X-platform-Intelligence-System"
$Repo = "$Org/jarvis"
$ProjectTitle = "AXIS/Jarvis Agile Board"
$Root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$StateFile = Join-Path $Root ".github\project-state.json"
if (-not (Test-Path (Split-Path $StateFile -Parent))) {
    New-Item -ItemType Directory -Path (Split-Path $StateFile -Parent) -Force | Out-Null
}
$RequiredViews = @("Backlog", "Sprint Board", "Roadmap", "Learning Tracker")
$RequiredFields = @(
    @{ Name = "Status"; DataType = "SINGLE_SELECT"; GraphTypes = @("ProjectV2SingleSelectField"); Options = @("Todo", "In Progress", "Review", "Done") },
    @{ Name = "Sprint"; DataType = "TEXT"; GraphTypes = @("ProjectV2Field", "ProjectV2IterationField"); ExpectedType = "Text or Iteration"; Options = @() },
    @{ Name = "Story Points"; DataType = "NUMBER"; GraphTypes = @("ProjectV2Field"); ExpectedType = "Number"; Options = @() },
    @{ Name = "Epic"; DataType = "TEXT"; GraphTypes = @("ProjectV2Field"); ExpectedType = "Text"; Options = @() },
    @{ Name = "Priority"; DataType = "SINGLE_SELECT"; GraphTypes = @("ProjectV2SingleSelectField"); Options = @("P0", "P1", "P2", "P3") }
)

function Invoke-Gh {
    param([Parameter(Mandatory = $true)][string[]]$Arguments)

    $output = & gh @Arguments 2>&1
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        $message = ($output | Out-String).Trim()
        throw "gh $($Arguments -join ' ') failed with exit code $exitCode. $message"
    }
    return ($output | Out-String).Trim()
}

function Get-ProjectFields {
    param([int]$Number)

    $json = Invoke-Gh -Arguments @(
        "project", "field-list", "$Number",
        "--owner", $Org,
        "--format", "json"
    )
    $result = $json | ConvertFrom-Json
    if ($result.PSObject.Properties.Name -contains "fields") {
        return @($result.fields)
    }
    throw "GitHub returned project fields in an unexpected JSON shape."
}

Write-Host "Checking GitHub authentication..."
Invoke-Gh -Arguments @("auth", "status") | Out-Null

Write-Host "Finding project '$ProjectTitle'..."
$existingJson = Invoke-Gh -Arguments @(
    "project", "list",
    "--owner", $Org,
    "--format", "json"
)
$existing = $existingJson | ConvertFrom-Json
$project = $existing.projects | Where-Object { $_.title -eq $ProjectTitle } | Select-Object -First 1

if (-not $project) {
    Write-Host "Creating project: $ProjectTitle"
    $createdJson = Invoke-Gh -Arguments @(
        "project", "create",
        "--owner", $Org,
        "--title", $ProjectTitle,
        "--format", "json"
    )
    $project = $createdJson | ConvertFrom-Json
}

$projectNumber = [int]$project.number
$projectUrl = $project.url
if ($projectNumber -le 0 -or -not $projectUrl) {
    throw "GitHub returned an invalid project number or URL."
}

Write-Host "Ensuring repository $Repo is linked..."
$linkOutput = & gh project link $projectNumber --owner $Org --repo $Repo 2>&1
$linkExitCode = $LASTEXITCODE
if ($linkExitCode -ne 0) {
    $linkMessage = ($linkOutput | Out-String).Trim()
    if ($linkMessage -match "(?i)already linked") {
        Write-Host "Repository is already linked."
    } else {
        throw "Failed to link $Repo to project #$projectNumber. $linkMessage"
    }
}

$previousState = $null
if (Test-Path $StateFile) {
    $previousState = Get-Content $StateFile -Raw | ConvertFrom-Json
}

$manualSteps = [System.Collections.Generic.List[string]]::new()
$fieldIssues = [System.Collections.Generic.List[string]]::new()
$openQuestions = [System.Collections.Generic.List[string]]::new()
$followUpNotes = [System.Collections.Generic.List[string]]::new()
$createdFields = [System.Collections.Generic.List[string]]::new()
if ($null -ne $previousState -and $previousState.PSObject.Properties.Name -contains "followUpNotes") {
    foreach ($note in $previousState.followUpNotes) {
        $followUpNotes.Add([string]$note)
    }
} elseif ($null -ne $previousState.manualSteps) {
    foreach ($note in $previousState.manualSteps) {
        if ($note -match "historical Sprint 1|existing items") {
            $followUpNotes.Add([string]$note)
        }
    }
}
$fields = Get-ProjectFields -Number $projectNumber

foreach ($required in $RequiredFields) {
    $field = $fields | Where-Object { $_.name -eq $required.Name } | Select-Object -First 1
    $createdThisRun = $false
    if (-not $field) {
        Write-Host "Creating missing field: $($required.Name)"
        $fieldArgs = @(
            "project", "field-create", "$projectNumber",
            "--owner", $Org,
            "--name", $required.Name,
            "--data-type", $required.DataType,
            "--format", "json"
        )
        if ($required.Options.Count -gt 0) {
            $fieldArgs += @("--single-select-options", ($required.Options -join ","))
        }
        Invoke-Gh -Arguments $fieldArgs | Out-Null
        $createdFields.Add($required.Name)
        $createdThisRun = $true
        $fields = Get-ProjectFields -Number $projectNumber
        $field = $fields | Where-Object { $_.name -eq $required.Name } | Select-Object -First 1
        if (-not $field) {
            throw "GitHub did not return the newly created '$($required.Name)' field."
        }
    }

    if ($field.type -notin $required.GraphTypes) {
        $message = "Field '$($required.Name)' has type '$($field.type)'; expected $($required.GraphTypes -join ' or ')."
        $fieldIssues.Add($message)
        $manualSteps.Add($message)
    } elseif ($field.type -eq "ProjectV2Field" -and -not $createdThisRun) {
        $manualSteps.Add("Verify that '$($required.Name)' is a $($required.ExpectedType) field in Project settings; gh field-list reports only the generic custom-field type.")
    }

    if ($required.Options.Count -gt 0 -and $field.type -eq "ProjectV2SingleSelectField") {
        $existingOptions = @()
        if ($null -ne $field.options) {
            $existingOptions = @($field.options | ForEach-Object { $_.name })
        }
        $missingOptions = @($required.Options | Where-Object { $_ -notin $existingOptions })
        if ($missingOptions.Count -gt 0) {
            $message = "Add option(s) '$($missingOptions -join ', ')' to the '$($required.Name)' field."
            $fieldIssues.Add($message)
            $manualSteps.Add($message)
        }
    }
}

$manualSteps.Add("Create and verify the Backlog, Sprint Board, Roadmap, and Learning Tracker views using docs/GITHUB-PROJECTS.md.")
$manualSteps.Add("Review and enable the documented project workflow automations using docs/GITHUB-PROJECTS.md.")
$openQuestions.Add("Confirm with the owner whether Context Platform M0 work belongs on this Jarvis board before adding it.")

$previousAcknowledgement = $null
if ($null -ne $previousState -and $previousState.setupStatus -eq "complete") {
    $previousAcknowledgement = $previousState.manualConfigurationAcknowledgedAt
}

$acknowledgementBlocked = $AcknowledgeManualConfiguration -and $fieldIssues.Count -gt 0
$isAcknowledged = -not $acknowledgementBlocked -and (
    $AcknowledgeManualConfiguration -or
    ($previousAcknowledgement -and $fieldIssues.Count -eq 0)
)
$acknowledgedAt = $previousAcknowledgement
if ($AcknowledgeManualConfiguration -and -not $acknowledgementBlocked) {
    $acknowledgedAt = Get-Date -Format "yyyy-MM-ddTHH:mm:ssK"
}

$setupStatus = "pending_manual_configuration"
$stateManualSteps = @($manualSteps)
if ($isAcknowledged) {
    $setupStatus = "complete"
    $stateManualSteps = @()
} elseif ($previousAcknowledgement -and $fieldIssues.Count -gt 0) {
    $stateManualSteps = @("Previous manual configuration acknowledgement is no longer valid because field checks now fail.") + @($manualSteps)
}

$state = @{
    schemaVersion = 3
    org = $Org
    repo = $Repo
    projectTitle = $ProjectTitle
    projectNumber = $projectNumber
    projectUrl = $projectUrl
    setupStatus = $setupStatus
    fieldsCreated = @($createdFields)
    requiredViews = $RequiredViews
    manualSteps = $stateManualSteps
    openQuestions = @($openQuestions)
    followUpNotes = @($followUpNotes)
    manualConfigurationAcknowledgedAt = $acknowledgedAt
    lastAutomatedCheckAt = (Get-Date -Format "yyyy-MM-ddTHH:mm:ssK")
}
$state | ConvertTo-Json -Depth 6 | Set-Content $StateFile -Encoding UTF8

if ($acknowledgementBlocked) {
    throw "Manual configuration was not acknowledged because project field checks failed. The state file remains pending; resolve: $($fieldIssues -join ' ')"
}

Write-Host @"

Project base verified:
  Number: $projectNumber
  URL:    $projectUrl
  State:  $StateFile

"@
if ($setupStatus -eq "complete") {
    Write-Host "Manual configuration acknowledged by operator at $acknowledgedAt. Views and workflows are not independently verified by the script."
} else {
    Write-Warning "Manual configuration is pending. Complete the listed steps, then rerun with -AcknowledgeManualConfiguration."
    foreach ($step in $manualSteps) {
        Write-Host "  - $step"
    }
}
foreach ($question in $openQuestions) {
    Write-Host "Open owner decision: $question"
}
Write-Host "Project fields created in this run: $(@($createdFields).Count)"
