## Epic Outcome

Move the existing voice experience into the Aura package and run it through the shared stem agent.

## In Scope

- Speech recognition, speech synthesis, and wake-word components in `aura/`
- Voice loop integration with the stem agent
- Canonical `apps/voice/main.py` entry point

## Acceptance Criteria

- [ ] `python -m apps.voice.main` starts the supported voice flow.
- [ ] Voice requests are handled by the stem agent rather than a duplicate legacy brain.
- [ ] Existing supported command-line entry points remain compatible during migration.
- [ ] Voice components and the entry point have automated smoke coverage.

## Dependencies

- Depends on Epic 1 (shared stem agent foundation).

## Portfolio Mapping

**Project:** P1 — Aura voice  
**Phase:** 1  
**Sub-project:** aura
