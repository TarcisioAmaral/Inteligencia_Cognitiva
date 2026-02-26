# Architect Mode Rules (Non-Obvious Only)

## Architect Authority (@architect)
- Owns: System architecture decisions, technology selection, integration patterns, complexity assessment
- Delegates: Detailed DDL to @data-engineer, query optimization to @data-engineer

## Delegation Flow
```
@architect (decides technology) -> @data-engineer (implements DDL)
```

## Spec Pipeline Phases
| Phase | Agent | Output | Skip If |
|-------|-------|--------|---------|
| 1. Gather | @pm | requirements.json | Never |
| 2. Assess | @architect | complexity.json | source=simple |
| 3. Research | @analyst | research.json | SIMPLE class |
| 4. Write Spec | @pm | spec.md | Never |
| 5. Critique | @qa | critique.json | Never |
| 6. Plan | @architect | implementation.yaml | If APPROVED |

## Complexity Classes
| Score | Class | Phases |
|-------|-------|--------|
| <= 8 | SIMPLE | gather -> spec -> critique (3) |
| 9-15 | STANDARD | All 6 phases |
| >= 16 | COMPLEX | 6 phases + revision cycle |

## 5 Complexity Dimensions (1-5 each)
- Scope, Integration, Infrastructure, Knowledge, Risk

## Constitutional Gate (Article IV)
Every statement in spec.md MUST trace to FR-*, NFR-*, CON-*, or research finding. NO invented features.

## IDS Verification Gates
- G1: Epic Creation - query registry for reusable entities
- G5: QA Review - blocks merge if new entity without registry entry