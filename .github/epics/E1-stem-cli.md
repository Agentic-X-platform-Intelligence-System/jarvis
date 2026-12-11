## Epic Outcome

Deliver a reliable shared agent foundation and Jarvis CLI that can call multiple LLM providers and safely use registered tools.

## In Scope

- Provider-neutral LLM contract and provider adapters
- Configurable local-first routing
- Typed tool registration and provider-compatible schemas
- Agent loop and CLI integration
- Safe P1 tools and repeatable smoke tests

## Acceptance Criteria

- [ ] Jarvis can answer a weather request through a registered tool.
- [ ] Jarvis can read an allowed project file through a registered tool.
- [ ] Provider selection follows documented configuration and routing rules.
- [ ] Five deterministic smoke cases pass without requiring live provider credentials.
- [ ] Tool failures and provider errors are reported explicitly.

## Out of Scope

- LangChain/LangGraph integration
- Routing to separate AXIS sub-projects

## Dependencies

- Blocks Epic 2 (Aura on shared stem).

## Portfolio Mapping

**Project:** P1 — Smart CLI + tool use  
**Phase:** 1  
**Sub-project:** stem, jarvis
