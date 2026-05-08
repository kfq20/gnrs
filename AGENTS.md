# PROJECT KNOWLEDGE BASE

**Generated:** 2026-04-09

## OVERVIEW
Project: **TongWorld Charter Harness**
Goal: build a structured, world-grounded system for `atomic goal -> organizational charter clause`.
Style: optimize for agent readability, explicit plans, and versioned project knowledge.
Stack: Python 3.11+, Markdown-first docs, structured search MVP.

## STRUCTURE
- `src/tongworld_charter/`: core Python package; current MVP lives here.
- `examples/`: runnable demos, currently `run_mvp.py`.
- `tests/`: test and smoke-check layer.
- `data/`: current source of truth for world schemas, seed goals, and seed templates.
- `docs/design-docs/`: architecture notes, beliefs, MVP explanations.
- `docs/exec-plans/active/`: active implementation plans.
- `docs/exec-plans/completed/`: completed plans and decision logs.
- `docs/product-specs/`: task and product-level specs.
- `docs/references/`: external references copied into the repo for agent access.
- `docs/generated/`: generated artifacts like derived schemas or indexes.
- `scripts/`: automation, lint, or maintenance helpers.

## COMMANDS
| Action | Command |
|--------|---------|
| Run MVP | `python3 examples/run_mvp.py` |
| Import package | `PYTHONPATH=src python3 -c "import tongworld_charter"` |
| Run unittest smoke tests | `PYTHONPATH=src python3 -m unittest discover -s tests` |

## CODING STANDARDS
- Favor explicit structured representations over opaque prompt flows.
- Keep world constraints, scoring, and search logic separate.
- Put durable project context in `docs/`, not only in chat.
- Keep this file short; deeper detail belongs in linked docs.

## WHERE TO LOOK
- Architecture: `ARCHITECTURE.md`
- Core beliefs: `docs/design-docs/core-beliefs.md`
- Charter AOG: `docs/design-docs/charter-aog-formulation.md`
- Product framing: `docs/product-specs/charter-generation.md`
- Active plan: `docs/exec-plans/active/0001-harness-bootstrap.md`
- Current MVP report: `docs/design-docs/mvp-overview.md`

## NOTES
- The current code is an MVP baseline, not the final research system.
- Use `data/` as the first place to edit demo world knowledge before touching Python code.
- OpenAI harness notes are stored at `docs/references/harness-engineering-openai.md`.
- Prefer adding new plans/docs to the repo instead of keeping key decisions only in memory.
