# Charter Generation Spec

## Task

Input:

- one `AtomicGoal`
- one TongWorld world model
- optional priors/templates

Output:

- one `ClauseGraph`
- optional rendered charter text

## Required properties

- covers the source goal
- grounded in TongWorld observables and evidence
- executable against TongWorld action primitives
- includes procedural fields such as exception, enforcement, and appeal
- aligns with the goal's value preference vector

## Current MVP scope

- attendance
- property protection
- task fulfillment

## Current data artifacts

- `data/world_model.json`
- `data/seed_goals.json`
- `data/seed_templates.json`

## Non-goals for now

- full legal system
- full social simulation
- end-to-end LLM generation of final rules
