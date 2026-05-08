# Exec Plan 0007: External Corpus Bootstrap

## Goal

Begin enriching the candidate space with a small, curated external corpus layer.

## Why

The current internal search/representation stack is now mature enough that the main bottleneck is candidate richness rather than search architecture.

## First-wave target sources

1. NormBank
2. ContractNLI
3. Public governance procedure references:
   - Contributor Covenant 3.0
   - PSF Enforcement Procedures
   - CNCF Incident Resolution Procedures

## Tasks

1. Define a normalized external record schema.
2. Create `data/external/`.
3. Build a first small curated corpus from selected sources.
4. Implement `RetrievedTemplateGenerator` over that corpus.
5. Plug it into the current candidate pipeline.

## Success criteria

- external records exist in-repo
- generator can emit slot candidates from those records
- current AOG pipeline can consume them without redesign

## Non-goals

- full web-scale ingestion
- direct LLM generation of final clauses
- model training

## Notes

Keep this phase deliberately small and high-quality. A curated 30-100 normalized records is enough to start.
