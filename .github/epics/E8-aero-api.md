## Epic Outcome

Expose the shared agent through a deployable API with documented operational behavior.

## In Scope

- FastAPI request and streaming response contract
- Containerized local stack and configuration
- Persistence/vector and cache integrations where required by the agreed MVP

## Acceptance Criteria

- [ ] `POST /v1/agent` validates a prompt and returns the documented response stream.
- [ ] Invalid input and provider/service failures return documented errors.
- [ ] Docker Compose starts the services required by the MVP.
- [ ] A repeatable load-test report records environment and p95 latency; the target is agreed before the sprint that delivers it.

## Dependencies

- Depends on the shared stem foundation in Epic 1.

## Portfolio Mapping

**Project:** P7 — Production AI API  
**Phase:** 5  
**Sub-project:** aero
