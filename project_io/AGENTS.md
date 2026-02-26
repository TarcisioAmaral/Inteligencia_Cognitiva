# AGENTS.md

This file provides guidance to agents when working with code in this repository.

## Build/Test Commands
```bash
npm run build          # node ../tools/build-core.js (custom build)
npm test               # runs both unit and integration tests
npm run test:unit      # jest tests/unit
npm run test:integration  # jest tests/integration
npm run lint           # eslint
npm run typecheck      # tsc --noEmit
```

## Agent Authority Matrix (CRITICAL)
- **@devops ONLY**: `git push`, `gh pr create/merge`, MCP add/remove/configure, CI/CD, releases
- **@dev**: `git add/commit/status/branch/checkout/merge(stash/diff/log)` - BLOCKED from push
- **@po**: Story validation (Draft→Ready transition), 10-point checklist, GO/NO-GO decision
- **@sm**: Story creation via `*draft` or `*create-story`
- Story flow: `@sm *draft → @po *validate → @dev *develop → @qa *qa-gate → @devops *push`

## Story Lifecycle
```
Draft → Ready → InProgress → InReview → Done
```
- **@po MUST update status field** from Draft→Ready when validation passes (GO verdict)
- Story file sections: Title/Description/AC/Scope editable by @po only; File List/checkboxes by @dev

## MCP Tool Priority (CRITICAL)
ALWAYS prefer native tools over MCP:
- Read/Write files → use native `Read`/`Write` tools, NOT docker-gateway
- Run commands → use `Bash` tool, NOT docker-gateway
- Use docker-gateway ONLY for: EXA search, Context7 docs, Apify scrapers (inside Docker)

## Known Issues
- **Docker MCP Secrets Bug**: `docker mcp secret set` doesn't pass credentials. Workaround: edit `~/.docker/mcp/catalogs/docker-mcp.yaml` directly with hardcoded env values

## IDS Principle
REUSE > ADAPT > CREATE - Always query registry before creating new artifacts. Adaptation limited to <30% changes.

## Requirements
- Node.js 18+, npm 9+
