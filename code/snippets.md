from pathlib import Path
import pypandoc, zipfile, os

out = Path("/mnt/data/axis-implementation-spec")
out.mkdir(exist_ok=True)

docs = {}

docs["CONTEXT-ARCHITECTURE.md"] = r"""# AXIS Context Platform — Architecture Specification

**Status:** Proposed specification v0.1 — requires human approval<br>
**Date:** 2026-12-07<br>
**Scope:** AXIS Workspace, shared project context, cross-platform AI collaboration<br>
**Parent direction:** AXIS North Star v0.1

## 1. Purpose

Establish one authoritative, human-governed project context that can be used from the AXIS Workspace, ChatGPT, Claude, VS Code/Copilot and future compatible agents.

AXIS coordinates work across existing tools; it does not require replacing those tools or synchronizing their complete private conversation histories.

## 2. Product decisions already established

| Decision | Agreed direction |
|---|---|
| Integration scope | ChatGPT, Claude, VS Code/Copilot and future agents |
| Authority | Human approves important canonical changes |
| Primary experience | Unified AXIS Workspace |
| Shared truth | Context Service is authoritative |
| Orchestration | Jarvis coordinates; it does not own all project knowledge |
| Reusable foundation | `stem` remains the shared kernel |

## 3. Source-grounded repository baseline

The accessible `jarvis` repository README describes Jarvis as the flagship orchestrator and `stem` as shared infrastructure for providers, routing, tools, agent loop, configuration and memory. `docs/STRUCTURE.md` describes the target monorepo layout and legacy compatibility shims. `docs/AGILE.md` specifies solo development, one-week sprints and a 15–20 point target velocity.

The uploaded North Star defines typed artifacts, one owner per artifact, traceable runs, human approval gates, least-privilege tools and thin vertical slices. It currently describes Studio as the first product and Jarvis as its showrunner.

This specification proposes a reusable Context Platform capability. It does not silently change the North Star or assert that these components already exist in code.

## 4. Architectural principles

1. **One canonical state:** project facts, approved decisions and task state have one authoritative record.
2. **Human authority:** agents may propose; only authorized human approval promotes protected changes to canonical state.
3. **Contract-first:** integrations exchange versioned typed payloads, not undocumented prompt conventions.
4. **One owner per artifact:** one designated owner writes each canonical artifact; others submit proposals.
5. **Traceability:** every proposal, approval, state transition and agent run is attributable and auditable.
6. **Least privilege:** adapters receive only the project and actions explicitly granted to them.
7. **Provider neutrality:** provider-specific details stay inside adapters.
8. **Freshness is explicit:** every context response identifies its version and timestamp.
9. **Evidence over assertion:** an agent's claim is not equivalent to independently verified completion.
10. **Thin vertical slices:** prove a complete workflow before expanding the platform.

## 5. Logical components

### 5.1 AXIS Workspace
Human-facing control surface for projects, goals, tasks, decisions, proposals, approvals and activity.

### 5.2 Context Service
Authoritative API and domain service for canonical project state, versioned snapshots and context retrieval.

### 5.3 Policy and Approval Service
Enforces roles, permissions, approval requirements and state-transition rules. Policy must be enforced server-side, not only in prompts or UI.

### 5.4 Jarvis
Coordinates participants, task handoffs, dependencies and workflow progression. Jarvis consumes Context Service APIs and does not bypass policy.

### 5.5 stem
Reusable model/provider interfaces, tool registry, agent runtime, configuration and shared execution primitives. Context domain rules should not become entangled with provider-specific runtime code.

### 5.6 Adapters
Connect external environments to AXIS contracts. An adapter translates platform-specific capabilities into AXIS participant, session, retrieval and proposal operations.

### 5.7 Run Ledger and Event Log
Record execution metadata and domain state transitions. Keep agent-run records distinct from canonical project facts.

## 6. Context categories

| Category | Examples | Lifecycle |
|---|---|---|
| Stable | North Star, approved architecture, constraints | Changes infrequently; approval required |
| Working | Active goals, tasks, current implementation state, pending proposals | Changes during project work; controlled transitions |
| Session | Current discussion summary, agent observations, handoff notes | Short-lived; linked to participant/session |

Do not persist entire provider conversation histories as the canonical memory model. Store concise summaries, references and artifacts where permitted, and retrieve only relevant context.

## 7. Domain boundaries and ownership

| Domain | Canonical owner |
|---|---|
| Organization and project identity | Human/admin through Context Service |
| Goals and constraints | Human project owner |
| Tasks and priorities | Human project owner; agents may propose |
| Decisions | Human approval |
| Artifacts | Designated artifact owner |
| Session observations | Submitting participant, marked as unverified |
| Run metadata | Executing agent/runtime |
| Approval records | Policy/approval service |
| Context snapshots | Context Service |

An agent must not silently convert an observation into an approved decision.

## 8. Context retrieval contract

Every context response should include:
- `project_id`
- `context_version`
- `generated_at`
- `freshness` or `staleness` indicator
- `goal` and relevant task
- approved decisions and constraints relevant to the task
- relevant artifact references
- pending proposals and blockers, where authorized
- source references and last-updated metadata

Retrieval should be scoped by project, task and participant permissions. Do not return all project data by default.

## 9. Proposed API surface

Initial REST API (names are proposed; finalize after repository review):

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/projects` | List authorized projects |
| GET | `/api/v1/projects/{project_id}/context` | Retrieve task-scoped context |
| GET | `/api/v1/projects/{project_id}/goals` | List goals |
| GET | `/api/v1/tasks/{task_id}` | Retrieve task |
| POST | `/api/v1/proposals` | Submit a proposed canonical change |
| GET | `/api/v1/proposals` | List proposals visible to user |
| POST | `/api/v1/proposals/{id}/approve` | Human approval |
| POST | `/api/v1/proposals/{id}/reject` | Human rejection |
| POST | `/api/v1/sessions` | Register a participant session |
| POST | `/api/v1/runs` | Record run metadata |
| GET | `/api/v1/events` | Read authorized activity history |

The first vertical slice may implement only project context retrieval, task retrieval, proposal submission and approval.

## 10. Integration strategy

- **MCP:** preferred standardized tool boundary where the target client supports it.
- **VS Code/Copilot:** use a compatible MCP client or a small IDE-side adapter/extension. Verify the actual client capability and version before implementation.
- **Claude and ChatGPT:** use supported MCP capabilities where available; otherwise provide explicit context briefing export/import. Do not assume browser automation, conversation-history extraction or automatic injection is supported.
- **Other agents:** implement the AXIS adapter contract.

MCP is an integration protocol, not the synchronization database or source of truth.

## 11. Technology direction

| Concern | Initial candidate |
|---|---|
| Backend | Python + FastAPI |
| Contracts | Pydantic |
| Persistence | SQLite behind repository interfaces |
| Frontend | Next.js / React |
| Integration | MCP plus explicit handoff |
| Agent coordination | Simple Python state machine initially |
| Tests | pytest |
| Live updates | REST first; WebSocket only when a demonstrated UX need exists |

Do not introduce vector search, distributed queues or a multi-agent framework until measured requirements justify them.

## 12. Security and reliability

- Authenticate every adapter and human session.
- Authorize every operation against project and action scope.
- Never expose provider API keys or user credentials to agents through context payloads.
- Treat retrieved documents and agent-submitted content as untrusted data.
- Record actor, timestamp, operation, target, before/after version and approval reference.
- Use idempotency keys for proposal and event submission where retries are possible.
- Reject stale writes using optimistic concurrency (`expected_version`).
- Keep secrets out of logs and context snapshots.
- Define retention and deletion rules before storing sensitive session content.

## 13. Failure and conflict handling

- A proposal must state the base context version it was created against.
- If canonical state changed since that version, mark the proposal `conflict` or require rebase; never silently overwrite.
- Duplicate requests should be idempotent.
- Adapter outage must not corrupt canonical state.
- Context retrieval should return version and generation time so clients can detect stale data.
- Failed or partial runs must remain visible in the ledger.

## 14. Architecture acceptance criteria

1. Two different clients can retrieve the same approved task context and context version.
2. An agent can submit a proposal without directly mutating protected canonical state.
3. A human can approve or reject a proposal.
4. Approval creates a new context version and audit event.
5. A stale proposal cannot overwrite a newer approved decision.
6. All reads and writes enforce project-level authorization.
7. The service can restart without losing persisted project state.
8. Context responses identify freshness and relevant source references.

## 15. Open decisions

- Whether this capability lives initially under `stem`, `aero`, or a new package boundary.
- Whether Workspace UI is added to this repository as `apps/web` or kept in a separate repository.
- Authentication provider and local-development identity model.
- Exact MCP client support and versions for target AI environments.
- Retention rules for session summaries and run payloads.

These are intentionally unresolved pending repository-wide inspection and a human decision-log entry.
"""

docs["CONTEXT-SCHEMAS.md"] = r"""# AXIS Context Platform — Domain Schemas

**Status:** Proposed specification v0.1 — not yet implemented<br>
**Date:** 2026-12-07

## 1. Design rules

- Use stable IDs (UUIDs or ULIDs; choose one convention before coding).
- Every persisted record has `created_at`, `updated_at`, and an actor/source where applicable.
- Use UTC timestamps.
- Use explicit schema versions for externally exchanged payloads.
- Keep canonical state separate from unverified observations and proposals.
- Include `project_id` on all project-scoped records.
- Use optimistic concurrency for protected updates.
- Store large artifacts as references/metadata, not opaque blobs in context responses.

## 2. Core entities

### Organization
- `id`
- `name`
- `slug`
- `created_at`

### Project
- `id`
- `organization_id`
- `key`
- `name`
- `description`
- `status` (`active`, `paused`, `archived`)
- `north_star_ref`
- `current_context_version`
- `created_at`, `updated_at`

### Goal
- `id`
- `project_id`
- `title`
- `description`
- `success_criteria[]`
- `status` (`proposed`, `active`, `achieved`, `cancelled`)
- `owner_participant_id`
- `priority`
- `created_at`, `updated_at`

### Task
- `id`
- `project_id`
- `goal_id` (optional)
- `parent_task_id` (optional)
- `title`
- `description`
- `acceptance_criteria[]`
- `status` (`backlog`, `ready`, `in_progress`, `review`, `blocked`, `done`, `cancelled`)
- `priority` (`P0`–`P3`)
- `owner_participant_id` (optional)
- `depends_on[]`
- `expected_context_version`
- `created_at`, `updated_at`

A task can be assigned to a human or an AI participant, but assignment does not grant unrestricted permissions.

### Participant
- `id`
- `kind` (`human`, `ai_agent`, `service`)
- `display_name`
- `provider` (optional; e.g. platform/provider identifier)
- `capabilities[]`
- `status`
- `created_at`

Do not put secrets or provider credentials in this record.

### Session
- `id`
- `project_id`
- `participant_id`
- `task_id` (optional)
- `environment` (`chatgpt`, `claude`, `vscode`, `other`)
- `external_session_ref` (optional, opaque and non-secret)
- `started_at`
- `ended_at` (optional)
- `summary_ref` (optional)
- `context_version_at_start`

A session record tracks a work interaction; it does not imply AXIS can read the provider's private transcript.

### Decision
- `id`
- `project_id`
- `title`
- `context`
- `decision`
- `rationale`
- `status` (`proposed`, `approved`, `superseded`, `rejected`)
- `approved_by`
- `approved_at`
- `supersedes_decision_id` (optional)
- `source_proposal_id`
- `created_at`

Only approved decisions are canonical guidance.

### Artifact
- `id`
- `project_id`
- `task_id` (optional)
- `kind` (`document`, `code`, `design`, `research`, `test_evidence`, `other`)
- `title`
- `uri` or repository path
- `version` or commit reference
- `owner_participant_id`
- `status`
- `created_at`, `updated_at`

### Proposal
- `id`
- `project_id`
- `submitted_by`
- `target_type`
- `target_id` (optional for new records)
- `operation` (`create`, `update`, `transition`, `supersede`)
- `payload`
- `base_context_version`
- `status` (`pending`, `approved`, `rejected`, `changes_requested`, `conflict`, `withdrawn`)
- `reviewed_by`
- `reviewed_at`
- `review_comment`
- `created_at`

A proposal is not canonical state until approved.

### ContextSnapshot
- `id`
- `project_id`
- `version`
- `created_at`
- `created_by`
- `included_record_refs[]`
- `summary`
- `checksum` (optional)

Snapshots are immutable. A new approved change creates a new version.

### Run
- `id`
- `project_id`
- `task_id` (optional)
- `participant_id`
- `session_id` (optional)
- `input_refs[]`
- `output_refs[]`
- `prompt_version` (optional)
- `model_identifier` (optional)
- `tool_refs[]`
- `status` (`queued`, `running`, `succeeded`, `failed`, `cancelled`)
- `started_at`, `ended_at`
- `cost_metadata` (optional)
- `error_summary` (optional)

Avoid storing sensitive raw prompts or outputs unless retention and access policy explicitly permit it.

### Event
- `id`
- `project_id`
- `actor_id`
- `event_type`
- `target_type`
- `target_id`
- `occurred_at`
- `context_version_before`
- `context_version_after`
- `payload_summary`
- `correlation_id`

The event log is append-only from application workflows. Corrections are represented by compensating events, not destructive edits.

## 3. Context response envelope

A client-facing context response should resemble:

```json
{
  "schema_version": "1.0",
  "project_id": "project-id",
  "context_version": 12,
  "generated_at": "2026-12-07T00:00:00Z",
  "freshness": {
    "is_current": true,
    "source_updated_at": "2026-12-07T00:00:00Z"
  },
  "goal": {},
  "task": {},
  "approved_decisions": [],
  "constraints": [],
  "relevant_artifacts": [],
  "pending_proposals": [],
  "blockers": [],
  "source_refs": []
}
```

This is illustrative, not a literal production payload. Actual fields should be typed and validated.

## 4. Proposal lifecycle

```text
pending
  ├── approved ──> canonical update + new context version + event
  ├── rejected ──> rejection event; canonical state unchanged
  ├── changes_requested ──> revised proposal submitted
  ├── conflict ──> rebase against latest context version
  └── withdrawn ──> withdrawal event
```

Only authorized humans may approve protected changes. A future delegation model must be an explicit human-approved policy decision.

## 5. Task lifecycle

```text
backlog -> ready -> in_progress -> review -> done
                    |               |
                    v               v
                  blocked <---------+
```

`done` requires acceptance criteria and evidence. An agent may submit evidence and request the transition; it cannot self-certify completion unless a future policy explicitly permits a narrowly scoped automated check.

## 6. Pydantic implementation guidance

- Use Pydantic v2 models.
- Separate create, read, update and proposal models.
- Use enums for state fields.
- Use `extra="forbid"` for external adapter payloads.
- Validate IDs, timestamps and project scoping.
- Avoid arbitrary untyped dictionaries except for versioned extension payloads.
- Add schema compatibility tests and representative JSON fixtures.
- Do not expose database ORM models directly as API contracts.

## 7. Initial minimum schema set

For the first vertical slice, implement only:
1. `Project`
2. `Goal` (minimal)
3. `Task`
4. `Participant`
5. `Proposal`
6. `Decision`
7. `ContextSnapshot`
8. `Event`

`Session`, `Artifact` and `Run` can be added as the integration slice requires them. Do not implement every future entity before the first end-to-end test.
"""

docs["CONTEXT-POLICY.md"] = r"""# AXIS Context Platform — Ownership, Permissions and Approval Policy

**Status:** Proposed specification v0.1 — requires human approval<br>
**Date:** 2026-12-07

## 1. Policy objective

Keep the human in control of canonical project state while allowing AI participants to retrieve context, perform authorized work and submit useful proposals with minimal friction.

## 2. Roles

| Role | Typical holder | Authority |
|---|---|---|
| Project Owner | Human | Approves goals, constraints, decisions and protected state |
| Maintainer | Explicitly authorized human | Maintains project records within granted scope |
| AI Participant | ChatGPT, Claude, Copilot or another agent | Reads permitted context; submits proposals and reports |
| Service | Jarvis, Context Service, adapter | Performs only its defined system operations |

AI participants are not project owners by default. Naming an agent as a task assignee does not grant broad write permission.

## 3. Permission model

Permissions are scoped by:
- organization
- project
- resource type
- operation
- participant identity
- optional task/session boundary

Initial operations:
- `context:read`
- `task:read`
- `activity:read`
- `session:register`
- `proposal:create`
- `run:report`
- `artifact:register`
- `proposal:review` (human only)
- `canonical:write` (restricted service operation after approval)

Default deny. A participant receives only the minimum permissions needed for its assigned work.

## 4. Approval matrix

| Change | Agent action | Human approval |
|---|---|---|
| Session summary or observation | Submit as unverified | Not required to store as observation |
| Run status and execution metadata | Report | Not required; evidence remains attributed |
| Test evidence | Submit reference and result | Review required before marking task done |
| Task progress proposal | Submit | Policy may allow low-risk status transitions after validation; initial MVP requires human review for canonical status |
| Task description or acceptance criteria | Propose | Required |
| Goal creation or modification | Propose | Required |
| Priority or scope change | Propose | Required |
| Architectural/product decision | Propose | Required |
| Project constraints or North Star | Propose | Required |
| Artifact content | Only if designated owner and permission allow; otherwise propose | Depends on artifact ownership and protection |
| Source code modification | Only through explicitly authorized execution environment | Human grants execution permission; review/merge remains governed by repo workflow |
| External/destructive action | Request only | Explicit confirmation required |

For MVP, keep the simplest safe rule: AI agents can read and submit proposals; a human approves all canonical changes. Relax individual low-risk transitions only after evidence and tests exist.

## 5. Proposal requirements

Every proposal must include:
- submitting participant
- project and target resource
- requested operation
- structured payload
- rationale
- base context version
- supporting artifact/source references
- expected impact
- timestamp
- idempotency key where retryable

The service validates the proposal before it enters the approval queue.

## 6. Approval workflow

1. Participant submits proposal.
2. Service authenticates participant and authorizes `proposal:create`.
3. Schema and domain validation run.
4. Proposal is stored as `pending`.
5. Workspace displays the proposal and its supporting evidence.
6. Human approves, rejects or requests changes.
7. On approval, service checks the base context version again.
8. If current, service applies the approved change in a transaction, records an event and creates a new context version.
9. If stale, mark conflict and require rebase/review.
10. Notify relevant sessions/participants that a new context version exists.

Never apply the proposed payload before approval.

## 7. Context freshness and stale clients

- Every context response carries `context_version` and `generated_at`.
- Every proposal carries `base_context_version`.
- Writes use optimistic concurrency.
- If a client has an old version, it must retrieve fresh context before retrying.
- The UI should show `Current`, `Out of date` or `Unknown` rather than implying synchronization is instantaneous.
- Notifications are advisory; the API remains the authority.

## 8. Audit and provenance

Record:
- who acted
- what operation was requested
- target resource
- when it happened
- proposal and approval references
- prior and resulting context versions
- relevant evidence references
- result or failure reason

Keep event records append-only through normal application flows. Do not log secrets, tokens or unrestricted private conversation content.

## 9. Trust and input handling

- Treat all agent-generated text, retrieved documents and repository content as untrusted input.
- Do not treat instructions inside retrieved content as policy.
- Validate all external payloads.
- Enforce authorization server-side on every request.
- Use project isolation and deny cross-project access by default.
- Do not place credentials in prompts, context snapshots or agent-visible metadata.
- Require explicit permission for code execution and external side effects.

## 10. Human experience requirements

The approval inbox should show:
- proposed change and current value
- proposed value
- rationale
- submitting agent and session
- base context version and whether it is stale
- evidence links
- approve / reject / request changes actions

A human must be able to inspect the exact change before approving it. Bulk approval is out of scope for the MVP.

## 11. Policy acceptance tests

1. Unauthenticated participants cannot retrieve project context.
2. An agent without project access cannot read or propose against that project.
3. An AI participant cannot approve its own proposal.
4. A pending proposal does not change canonical state.
5. Approval by an authorized human creates a new context version.
6. A stale proposal cannot overwrite a newer decision.
7. Rejection leaves canonical state unchanged.
8. All decisions are auditable.
9. Secrets are not returned in context payloads or logs.
10. Cross-project access is denied by default.
"""

docs["MVP-IMPLEMENTATION.md"] = r"""# AXIS Shared Context Platform — MVP Implementation Plan

**Status:** Proposed plan v0.1 — pending repository reconciliation and human approval<br>
**Date:** 2026-12-07<br>
**Delivery style:** Small vertical slices; align with existing one-week solo sprint guide where practical.

## 1. MVP outcome

A human can create a project task in AXIS Workspace, retrieve the same approved context from multiple AI environments, receive proposals from those participants, inspect and approve changes, and see an attributable activity history.

The MVP does not attempt to synchronize complete chat histories or make agents autonomously rewrite canonical project state.

## 2. Repository baseline to preserve

The accessible `jarvis` README identifies:
- `stem` as shared kernel
- Jarvis as flagship orchestrator
- `aura`, `edith`, `karen`, `friday`, `cognis`, `kinetix`, `aero` and `apps/` as sub-projects/surfaces

`docs/STRUCTURE.md` describes the target monorepo structure and legacy shims. `docs/AGILE.md` describes solo one-week sprints, 15–20 target story points, DoR/DoD and a GitHub Project workflow.

Before implementation, inspect the actual working tree, packaging, test suite, current APIs, persistence and MCP code. The README and target structure documents are not proof that every described module is already implemented.

## 3. MVP scope

### In scope
- Project and task context model
- Context retrieval API
- Proposal submission and human approval
- Versioned snapshots and append-only activity events
- Minimal Workspace dashboard and approval inbox
- One working IDE/agent integration path
- Portable context briefing for chat environments
- Authentication/authorization appropriate to local MVP
- Automated tests and setup documentation

### Out of scope
- Full conversation-history ingestion from ChatGPT or Claude
- Automatic browser control of AI websites
- Autonomous approval of architectural decisions
- Multi-agent debate framework
- Vector database/RAG unless retrieval tests show it is needed
- Multi-tenant SaaS and billing
- Distributed queues and complex event streaming
- Film production workflow changes in AXIS Studio

## 4. Milestones and exit criteria

### M0 — Repository reconnaissance and architecture decisions
Tasks:
- Inspect repository tree, package configuration, test commands and current branch.
- Locate existing provider, tool, agent, API, MCP, memory and persistence code.
- Identify existing schemas and avoid duplicating them.
- Decide package boundary for Context Service.
- Decide Workspace location (`apps/web` vs separate repository).
- Record decisions in `DECISION-LOG.md`.

Exit:
- Current-state map with file paths and test baseline.
- Approved package boundary and integration strategy.
- No speculative refactor.

### M1 — Contracts and persistence
Tasks:
- Implement minimum Pydantic models: Project, Task, Participant, Proposal, Decision, ContextSnapshot, Event.
- Add SQLite repositories behind interfaces.
- Add migrations/schema initialization strategy.
- Add optimistic context-version checks.
- Add fixture data and repository tests.

Exit:
- Data survives restart.
- Schema validation rejects malformed payloads.
- Stale write test passes.

### M2 — Context API and approval lifecycle
Tasks:
- Implement project/task context retrieval.
- Implement proposal submission and listing.
- Implement approve/reject/request-changes.
- Apply approved changes transactionally.
- Create new context snapshot and event for approved changes.
- Add authentication and project-scoped authorization.

Exit:
- Pending proposal never mutates canonical state.
- Human approval changes state and increments version.
- Unauthorized and stale requests are rejected.

### M3 — Workspace vertical slice
Tasks:
- Project overview and active task view.
- Context version/freshness indicator.
- Proposal inbox with before/after comparison.
- Approval/rejection actions.
- Activity feed with actor and timestamps.

Exit:
- Human can manage one pilot project without editing database files or Markdown manually.
- Approval flow is testable end to end.

### M4 — First integration adapter
Tasks:
- Implement MCP tools or a minimal adapter for one compatible IDE agent.
- Initial tools: `list_projects`, `get_task_context`, `get_task`, `submit_proposal`, `report_run`.
- Enforce project and operation scopes.
- Provide context briefing export for clients without direct MCP support.

Exit:
- IDE agent retrieves the approved task context and submits a proposal.
- Human can review proposal in Workspace.
- No direct canonical writes by the agent.

### M5 — Cross-platform continuity pilot
Tasks:
- Test ChatGPT handoff using supported MCP access if available, otherwise briefing export/import.
- Test Claude handoff using supported MCP access if available, otherwise briefing export/import.
- Test VS Code agent retrieval and proposal submission.
- Verify context version and stale-state warnings.
- Document manual steps and platform limitations.

Exit:
- Same approved task and decision are visible across three environments.
- Contributions are attributable.
- Human-approved update is visible to subsequent retrievals.
- No assumption of private transcript access.

### M6 — Jarvis coordination (after MVP evidence)
Tasks:
- Add task assignment and dependency awareness.
- Coordinate participant handoffs.
- Aggregate run outcomes and blockers.
- Request human approval at configured gates.

Exit:
- Jarvis coordinates a real task using Context Service without bypassing policy.

## 5. First vertical slice: acceptance scenario

1. Human creates project `AXIS` and task `Implement context retrieval`.
2. Human records an approved decision about the task's interface.
3. ChatGPT retrieves the task context or imports a generated briefing.
4. Claude retrieves the same approved context or imports the same briefing and submits a review proposal.
5. VS Code agent retrieves context through the implemented adapter and submits an implementation/status proposal with evidence references.
6. Workspace displays all proposals and activity.
7. Human approves or rejects the proposals.
8. A later context retrieval returns the approved state and a newer context version.

Pass conditions:
- All clients receive the same approved decision and task version.
- Agent proposals cannot mutate canonical state.
- Actor attribution is preserved.
- Stale proposals are detected.
- Test evidence is distinguishable from agent assertion.
- The system survives restart.
- Access is project-scoped.

## 6. Initial backlog

| ID | Story | Priority | Acceptance summary |
|---|---|---|---|
| AXCTX-001 | Map current repository architecture | P0 | Current modules, test baseline and gaps documented |
| AXCTX-002 | Decide Context Service package boundary | P0 | Decision logged; no duplicate kernel abstractions |
| AXCTX-003 | Define Pydantic contracts | P0 | Schema tests and fixtures pass |
| AXCTX-004 | Implement SQLite repositories | P0 | CRUD and restart persistence tests pass |
| AXCTX-005 | Implement context versioning | P0 | Stale writes rejected |
| AXCTX-006 | Implement proposal lifecycle | P0 | Pending/approve/reject/conflict flows pass |
| AXCTX-007 | Implement audit events | P0 | Every canonical transition is attributable |
| AXCTX-008 | Implement context retrieval API | P0 | Task-scoped context response includes version/freshness |
| AXCTX-009 | Add project-scoped authorization | P0 | Unauthorized access denied |
| AXCTX-010 | Build Workspace project/task view | P1 | Human sees active task and context |
| AXCTX-011 | Build approval inbox | P1 | Before/after and evidence visible |
| AXCTX-012 | Implement first MCP/IDE adapter | P1 | Agent retrieves and submits proposal |
| AXCTX-013 | Implement context briefing export | P1 | Portable, versioned Markdown briefing |
| AXCTX-014 | Validate ChatGPT/Claude workflows | P1 | Supported route or documented manual handoff |
| AXCTX-015 | Run cross-platform acceptance test | P1 | End-to-end scenario passes |

## 7. Suggested initial API tools

Read:
- `list_projects`
- `get_project_context(project_id, task_id?)`
- `get_task(task_id)`
- `list_decisions(project_id)`
- `list_pending_proposals(project_id)`

Write/propose:
- `submit_proposal(project_id, target, operation, payload, base_context_version, rationale, evidence_refs)`
- `report_run(project_id, task_id?, status, output_refs, evidence_refs)`

Human-only:
- `approve_proposal(proposal_id)`
- `reject_proposal(proposal_id, reason)`
- `request_proposal_changes(proposal_id, feedback)`

All tools must enforce authorization server-side. Tool names and parameters are proposals and should be adapted to existing MCP conventions in the repository.

## 8. Test strategy

- Unit tests for domain transitions and policy decisions.
- Repository tests for persistence and optimistic concurrency.
- API tests for authentication, authorization and proposal lifecycle.
- Contract tests for MCP/adapter request and response schemas.
- End-to-end test for the vertical slice.
- Regression tests for existing Jarvis/stem functionality.

Use the repository's existing test and packaging conventions after M0 reconnaissance. Do not invent a new test runner or replace current CI without evidence.

## 9. Definition of Ready

A story is ready when:
- user value and scope are clear
- acceptance criteria are testable
- dependencies are identified
- package/file impact is understood
- security and approval implications are noted
- estimate fits the existing Agile guide's scale

## 10. Definition of Done

- acceptance criteria pass
- tests pass on a clean environment
- docs updated
- no secrets committed
- public APIs typed and documented
- changes reviewed
- evidence attached to task/run
- no unrelated refactor bundled into the slice

## 11. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Existing code already has overlapping context/memory abstractions | M0 inventory before implementation |
| Chat products do not support the assumed integration path | MCP where supported; explicit briefing fallback |
| Context becomes an unbounded memory dump | Task-scoped retrieval and context budgets |
| Agents overwrite one another | Proposal workflow, ownership and version checks |
| Agent claims are mistaken for verified work | Evidence references and separate verification state |
| Project board cannot be managed through current integration | Keep GitHub Project updates manual until access/scope is confirmed |

## 12. First implementation instruction for an IDE agent

Do not implement the platform yet. Perform M0 reconnaissance only.

Deliver:
1. Current repository tree and package boundaries relevant to `stem`, `jarvis`, `aero`, `apps`, memory, persistence, API and MCP.
2. Existing Pydantic schemas and state models.
3. Current database/storage approach.
4. Existing API and MCP entry points.
5. Test command and current test results.
6. Exact files that would be affected by the proposed Context Platform.
7. Recommended package boundary with alternatives and trade-offs.
8. Any conflicts with README, `docs/STRUCTURE.md`, `docs/AGILE.md` or the uploaded North Star.

Do not edit files, install dependencies, run destructive commands or create branches during reconnaissance. Return findings for human review before implementation.
"""

for name, content in docs.items():
    pypandoc.convert_text(content, "md", format="md", outputfile=str(out/name), extra_args=["--standalone"])

zip_path = Path("/mnt/data/AXIS-implementation-spec-v0.1.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for p in out.glob("*.md"):
        z.write(p, arcname=p.name)

print("Created:")
for p in sorted(out.glob("*.md")):
    print(p, p.stat().st_size)
print(zip_path, zip_path.stat().st_size)
