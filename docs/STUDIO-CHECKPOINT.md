# AXIS Studio implementation checkpoint

Work is paused at the current working tree. No commit or push has been made.
Use this file to resume the local MVP work.

## Completed and checked

- [x] Inspect the nested Jarvis repository and preserve existing voice and CLI code.
- [x] Add a local FastAPI service with SQLite persistence, project and scene/shot
  records, graph layout, scoped agent credentials, proposals and human review.
- [x] Record canonical context snapshots and attributed activity. Reject stale
  approvals and keep layout changes separate from content versions.
- [x] Add a Next.js workspace with editable React Flow project map, storyboard,
  inspector, approval inbox, activity history and local asset import.
- [x] Add offline generation selection for Runway, Google Veo and the fal
  multi-model gateway. Add request and response mappings and a local reference
  image for the observatory pilot. The simulator returns a labeled still image.
- [x] Add the local agent handoff CLI and setup, demo and verification instructions
  in [STUDIO-MVP.md](STUDIO-MVP.md).
- [x] Run the full Python suite against the current changes. 11 tests passed.
- [x] Run TypeScript type checking and Vitest against the current changes.
  Both passed, with one Vitest test.
- [x] Run a production build and a browser acceptance test on the earlier
  workspace revision. Both passed before the latest reference-image changes.
  Repeat these checks for the current revision.
- [x] Run `git diff --check` for tracked changes.

## Remaining actions

- [ ] Re-run `npm.cmd run build` and then `npm.cmd run test:e2e` from
  `apps/web/`. Run them sequentially because both use `.next/`.
- [ ] Review the current screenshot and exercise reference-image selection and
  import in the browser. The acceptance test covers the demo reference.
- [ ] Review untracked source files and the final Git diff before any commit.
- [ ] Decide whether and when to authorize live provider integration. Live
  requests, credentials, billing, cloud resources and actual video quality
  remain unverified and are disabled in this implementation.
- [ ] Evaluate a real user-directed agent handoff using the scoped CLI. The
  Python tests verify permissions and proposal behavior, but no live LLM was run.
- [ ] Plan later work on multi-user authentication, production deployment,
  asynchronous live jobs, full video editing and cross-tool integrations.

## Working tree and environment

The repository is `D:\Projects\AXIS Studio\jarvis` on
`chore/agile-setup`. At the last check it was ahead 16 and behind 16 of its
tracking branch. Existing untracked `.claude/` and `.specify/` directories
were present before implementation and were left alone.

Changes include `axis_studio/`, `apps/web/`, `tests/test_studio.py`,
`docs/STUDIO-MVP.md`, and updates to `README.md`, `pyproject.toml` and
`.gitignore`. Local virtual environments, Node dependencies, build output,
test artifacts and workspace data are ignored.

The browser test required running installed Edge outside the shell sandbox on
this machine. Set `PLAYWRIGHT_BROWSER_CHANNEL=msedge` to use Edge. The test
starts isolated local servers and a temporary database. No live generation
calls were made.
