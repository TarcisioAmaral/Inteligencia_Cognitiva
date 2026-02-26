# Debug Mode Rules (Non-Obvious Only)

## Debugging Commands
```bash
export AIOS_DEBUG=true     # Enable debug mode
tail -f .aios/logs/agent.log   # View agent logs
npm run trace -- workflow-name # Trace workflow execution
```

## Known Issues
- **Docker MCP Secrets Bug**: Credentials set via `docker mcp secret set` NOT passed to containers
  - Symptom: MCP shows "(N prompts)" instead of "(N tools)", auth fails
  - Fix: Edit `~/.docker/mcp/catalogs/docker-mcp.yaml` with hardcoded env values

## Error Recovery
- Provide recovery suggestions for failures
- Include error context in messages
- Suggest rollback when appropriate
- Document manual fixes required

## Escalation Triggers (QA Loop)
- `max_iterations_reached` (default: 5)
- `verdict_blocked`
- `fix_failure` (after retries)
- `manual_escalate`

## Log Locations
- Agent logs: `.aios/logs/agent.log`
- QA loop status: `qa/loop-status.json`