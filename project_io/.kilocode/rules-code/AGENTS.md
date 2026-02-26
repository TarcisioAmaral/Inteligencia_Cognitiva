# Code Mode Rules (Non-Obvious Only)

## Agent Authority for Code Changes
- **@dev** can: `git add/commit/status/branch/checkout/merge/stash/diff/log` and update story File List/checkboxes
- **@dev** CANNOT: `git push` (delegate to @devops), edit story Title/Description/AC/Scope (@po only)
- Request `@devops *push` when ready to push code

## Story File Update Rules
| Section | Who Can Edit |
|---------|-------------|
| Title, Description, AC, Scope | @po only |
| File List, Dev Notes, checkboxes | @dev |
| QA Results | @qa only |
| Change Log | Any agent (append only) |

## CodeRabbit Self-Healing
```
iteration = 0
while CRITICAL issues found AND iteration < 2:
  auto-fix CRITICAL/HIGH
  iteration++
if CRITICAL persist after 2 iterations:
  HALT — manual intervention required
```

## Execution Modes
- **YOLO**: 0-1 prompts, autonomous, log decisions in `decision-log-{story-id}.md`
- **Interactive**: 5-10 prompts with checkpoints (default)
- **Pre-Flight**: All questions upfront, then execute

## MCP Tool Selection
- Use native `Read`/`Write`/`Edit`/`Bash` tools for local operations
- Use docker-gateway ONLY for EXA/Context7/Apify (inside Docker)
