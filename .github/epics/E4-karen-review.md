## Epic Outcome

Produce a useful, evidence-linked review of a GitHub pull request while keeping a human in control of any posted review.

## In Scope

- Read pull request metadata and changed lines through authorized GitHub APIs
- Summarize findings with precise file and line references
- Report uncertainty and avoid unsupported findings

## Acceptance Criteria

- [ ] `karen review <PR-URL>` produces a review summary for an accessible pull request.
- [ ] Findings include actionable explanations and valid file/line references.
- [ ] A fixture-based evaluation covers common correctness and error-handling cases.
- [ ] No review comment is posted without explicit human approval.

## Dependencies

- Depends on the shared stem foundation in Epic 1.

## Portfolio Mapping

**Project:** P3 — Code Review Bot  
**Phase:** 2  
**Sub-project:** karen
