# AXIS Studio local MVP

The Studio workspace is a local, single-founder film planning application. It
combines an editable project graph, storyboard, creative proposals, approvals,
activity history and offline generation previews. Jarvis voice and CLI entry
points remain separate.

## Run locally

Run the following from the `jarvis/` directory with Python 3.11 or newer and
Node.js 20 or newer installed. These minimal dependencies cover Studio only.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install "fastapi>=0.115,<1" "uvicorn>=0.30,<1" "httpx>=0.27,<1" "pytest>=8,<10"
.\.venv\Scripts\python.exe -m uvicorn axis_studio.api:create_app --factory --host 127.0.0.1 --port 8765
```

In a second terminal from `jarvis/` run

```powershell
Set-Location apps/web
npm.cmd ci
npm.cmd run dev
```

Open [the local workspace](http://127.0.0.1:3000). The API creates a founder
token in `.axis-studio/founder-token` under its working directory. Read it
locally and enter it on the connection screen. The browser retains it for the
current tab session. Set `AXIS_STUDIO_TOKEN` to supply your own token and
`AXIS_STUDIO_DATA` to choose a different data directory. Keep both private.
Use loopback binding as shown. This is not a public deployment configuration.

## Demonstrate the workflow

1. Connect and open **The Last Observatory** demo pilot.
2. Select a scene or shot on the project map. Drag nodes to arrange them.
   Connect a scene to a shot to change its parent after confirmation.
3. Open **Generate**, select a provider and model, then simulate a generation.
   Select a PNG or JPEG reference from the project. The simulator returns
   that reference as a labeled still preview. Import a local image or video
   to review your own assets.
4. Edit a shot brief, explain the change and submit a proposal. Approve or
   reject it in **Approvals**.
5. Inspect **Activity** and refresh or reopen the workspace to verify persistence.

All provider selections use the offline simulator. No provider credentials,
network generation requests or cloud resources are used. The Runway, Google
Veo and fal request mappings in `axis_studio/providers.py` are integration
contracts for future live transport. Their capabilities and output quality
have not been verified against live services. Review model availability,
authentication, data terms and spending limits before enabling any live path.

## Agent handoff

In **Activity → Agent access**, issue a project-scoped token and give it only
to the intended local agent. The token can retrieve node context and submit
proposals for that project. It cannot approve changes or access other projects.
Revoke all project tokens from the same dialog when finished.

With the API running, set `AXIS_STUDIO_AGENT_TOKEN` in the agent's environment.
From `jarvis/`, retrieve context with

```powershell
.\.venv\Scripts\python.exe -m axis_studio.agent context PROJECT_ID NODE_ID
```

To submit a proposal, pipe JSON containing `title`, `content`, `rationale`,
`base_version` and optional `evidence_refs` to the same command with
`propose` in place of `context`. Use the retrieved `context_version` as
`base_version`. Refresh the workspace to see the proposal. A human must
approve it. Stale proposals are rejected on approval and must be resubmitted
against current context.

## Engineering boundaries

- `axis_studio/store.py` owns SQLite persistence and transactional approvals.
  Canonical changes create versioned snapshots and attributed events. Layout
  changes do not advance the creative context version.
- `axis_studio/api.py` exposes the local API. Founder credentials authorize
  administration and review. Scoped agent tokens are stored as hashes.
- `axis_studio/providers.py` describes provider requests and normalizes
  responses without making network calls. The catalog is a demo capability
  list. The workspace currently simulates completed jobs synchronously.
- `apps/web/` contains the Next.js workspace and React Flow graph. Its API
  rewrite targets the loopback service on port 8765.
- The SQLite database contains project content and imported assets. Back up
  the local data directory securely. Multi-user access, cloud deployment,
  live generation, billing and a full video editor remain future work.

## Verify

From `jarvis/` run

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_studio.py -q
Set-Location apps/web
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
```

For the browser acceptance test, stop local servers using ports 3000 and 8765,
then run `npm.cmd run test:e2e`. Playwright needs Chromium installed, or set
`PLAYWRIGHT_BROWSER_CHANNEL=msedge` to use an installed Edge browser. The
test starts isolated servers with a temporary database and a test-only token.
