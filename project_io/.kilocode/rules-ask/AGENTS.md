# Ask Mode Rules (Non-Obvious Only)

## Framework Structure
```
.aios-core/
  agents/         # Agent persona definitions (YAML/Markdown)
  tasks/          # Executable task workflows
  workflows/      # Multi-step workflow definitions
  templates/      # Document and code templates
  checklists/     # Validation and review checklists
  rules/          # Framework rules and patterns

docs/
  stories/        # Development stories (numbered)
  prd/            # Product requirement documents
  architecture/   # System architecture documentation
```

## Agent Commands
- `*help` - Show available commands
- `*create-story` - Create new story (@sm)
- `*task {name}` - Execute specific task
- `*workflow {name}` - Run workflow

## 4 Primary Workflows
1. **Story Development Cycle** - Full 4-phase: Create(@sm) Validate(@po) Implement(@dev) QA(@qa)
2. **QA Loop** - Iterative review-fix cycle (max 5 iterations)
3. **Spec Pipeline** - Transform requirements into spec (6 phases)
4. **Brownfield Discovery** - Legacy assessment (10 phases)

## Configuration Files
- `.aios/config.yaml` - Framework configuration
- `.env` - Environment variables
- `aios.config.js` - Project-specific settings