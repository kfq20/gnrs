# Core Beliefs

## Bounded problem, rigorous method

We are **not** trying to solve all of TongWorld or all of AGI.
We are solving one bounded task well:

```text
atomic management goal -> organizational charter clause
```

## Structure before prose

- The primary object is a structured clause graph, not raw charter text.
- Natural language is a rendering layer, not the only source of truth.

## TongWorld grounding is mandatory

- A clause must reference supported roles, actions, observables, evidence channels, and scenes.
- Unsupported rules should fail early in scoring/validation.

## Value is explicit

- Goals and clauses carry value vectors.
- Fairness, order, efficiency, autonomy, and safety are treated as optimization dimensions.

## Search over one-shot generation

- Candidate clauses should be improved by explicit search and scoring.
- LLMs, if used later, should assist parsing or rendering, not replace the core optimization loop.

## Repo as record system

- Durable decisions belong in the repository.
- Plans, references, specs, and architecture notes should stay versioned and locally readable.
- Demo world knowledge should live in `data/` files, not in hidden Python constants.

## Data before prompt

- If the system can read structured JSON artifacts, prefer that over embedding the same knowledge in prompts.
- Changing demo rules, world assumptions, or seed cases should usually begin with `data/` edits.
