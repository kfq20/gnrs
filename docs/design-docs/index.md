# Design Docs Index

- `core-beliefs.md`: project principles for humans and agents.
- `mvp-overview.md`: current MVP math, diagrams, and flow.
- `charter-aog-formulation.md`: canonical And-Or Graph formulation for charter representation.
- `attendance-aog-example.md`: concrete Chinese walk-through of one attendance clause as an AOG instance.
- `candidate-generator-layer.md`: slot-level candidate generation layer and future LLM/retrieval integration point.
- `aog-assembly-layer.md`: how slot candidates are assembled into an instantiated CharterAOG.
- `aog-scoring-layer.md`: scoring instantiated CharterAOGs directly instead of flat clause records.
- `aog-search-layer.md`: MCMC-style search over slot assignments that induce CharterAOG instances.
- `compatibility-scoring-extension.md`: explicit `S_compat` layer for coherent institutional combinations.
- `parameter-node-extension.md`: parameter nodes and parameter-aware assembly/search/scoring.
- `mcmc-proposal-design.md`: explicit move families and proposal design for deeper AOG search.
- `refined-operator-design.md`: finer operator types such as parameter-only and coordinated moves.
- `external-dataset-shortlist.md`: ranked shortlist of external datasets/resources for richer candidate generation.
- `atomic-goal-scene-taxonomy.md`: scene-first taxonomy for classifying TongWorld atomic goals.
- `atomic-goal-construction-method.md`: stepwise method for deriving atomic goals from TongWorld scenes.
- `executability-and-evidentiary-constraints.md`: formal executability and evidentiary constraints for TongWorld charter rules.
