# External Dataset Shortlist for TongWorld Charter Generation

## Purpose

This note summarizes a first external-data survey for enriching TongWorld charter candidate generation.

The goal is **not** to replace the current AOG-centered system with end-to-end training.

The goal is to strengthen the current pipeline by adding richer candidate sources for:

- norm body candidates
- exception candidates
- enforcement candidates
- appeal/procedure candidates
- clause-family priors
- fairness / acceptability filters

---

## 1. Recommendation in one paragraph

The best immediate strategy is to combine:

- `NormBank` as the strongest direct norm-structure source
- `Moral Stories` as a consequence and polarity branching source
- `Social Chemistry 101` as a broad norm/action expansion source
- `ContractNLI` and `CUAD` / `LEDGAR` as clause-structure and procedure priors
- `Contributor Covenant`, `PSF`, `Django`, and `CNCF` as public governance procedure templates for enforcement, reporting, and appeal

This gives TongWorld a three-layer external prior library:

1. social norms
2. clause/procedure structure
3. governance/enforcement process templates

---

## 2. Ranked shortlist

## 2.1 Best immediate social norm datasets

### 1. NormBank

**Why it matters**
- Best direct fit for TongWorld normative candidate generation.
- Already close to the shape we need: setting, behavior, role/attribute/environment conditions, and norm polarity.

**Best use in TongWorld**
- role-scene-action-polarity normalization
- norm body candidates
- social acceptability priors
- some exception awareness

**Likely AOG slots**
- `ROLE_SET`
- `SCENE_SET`
- `OBLIGATION`
- `PROHIBITION`
- possible `EXCEPTION` hints

**Risks**
- cultural/annotator bias
- share-alike obligations mentioned in the research summary, so license review is needed before deeper ingestion

**Recommendation**
- strongest first target for structured normalization

---

### 2. Moral Stories

**Why it matters**
- Very good for branching design because it explicitly distinguishes moral vs immoral action and consequences.

**Best use in TongWorld**
- consequence-aware norm candidates
- exception / sanction / outcome intuition
- polarity branching for rule alternatives

**Likely AOG slots**
- `OBLIGATION`
- `PROHIBITION`
- `ENFORCEMENT`
- possibly `EXCEPTION`

**Risks**
- story-style examples may require normalization into role-scene-action format

**Recommendation**
- excellent secondary source after NormBank

---

### 3. Social Chemistry 101

**Why it matters**
- Broad coverage of social rules, actor targeting, legality, pressure, agreement, and acceptability.

**Best use in TongWorld**
- expanding candidate diversity
- norm candidate mining
- social-intuition enrichment

**Likely AOG slots**
- `OBLIGATION`
- `PROHIBITION`
- `EXCEPTION`
- fairness / acceptability filtering

**Risks**
- social-media style artifacts
- share-alike concerns mentioned in the research summary

**Recommendation**
- useful as a broadening corpus, but not the cleanest first normalization source

---

### 4. CultureBank

**Why it matters**
- Useful if we later care about culture-conditioned variants rather than a universal rule system.

**Best use in TongWorld**
- cultural variants of enforcement and norm expectations
- exception diversity

**Recommendation**
- optional later-stage resource, not first-wave ingestion

---

### 5. ETHICS

**Why it matters**
- Better as a filter than as a generative source.

**Best use in TongWorld**
- fairness / acceptability scoring
- negative examples

**Recommendation**
- not a primary candidate generator, but useful for evaluation and filtering

---

## 2.2 Best immediate clause/procedure datasets

### 1. ContractNLI

**Why it matters**
- Strongest licensing signal in the survey (`CC-BY-4.0` per the research summary).
- Useful for entailment-style semantic checking of clause meaning.

**Best use in TongWorld**
- goal coverage checking
- exception / permission / prohibition semantic validation
- contradiction / absence detection

**Likely AOG slots**
- `OBLIGATION`
- `PROHIBITION`
- `EXCEPTION`
- validation layer more than raw generation layer

**Recommendation**
- best first legal/contract source to actually integrate because it is both useful and comparatively clean

---

### 2. CUAD

**Why it matters**
- Rich clause-type supervision across many contract clause categories.
- Good for clause-family ontology and procedural patterns.

**Best use in TongWorld**
- clause family taxonomy
- remedy / restriction / notice / governance structure templates

**Likely AOG slots**
- `ENFORCEMENT`
- `APPEAL`
- `PARAMETER`
- `TRIGGER`
- procedure priors more broadly

**Risks**
- license less clear in the survey
- commercial-contract bias

**Recommendation**
- very useful as a structural reference corpus, but do a license check before any deeper ingestion

---

### 3. LEDGAR

**Why it matters**
- Excellent for broad clause taxonomy and provision categories.

**Best use in TongWorld**
- clause family inventory
- organization rule category discovery

**Likely AOG slots**
- `NormBody` family priors
- `Procedure` family priors
- `ENFORCEMENT`
- `APPEAL`

**Risks**
- noisy labels
- license less clear in the survey
- SEC/public-company drafting bias

**Recommendation**
- useful for ontology bootstrapping, not as the first source to operationalize

---

### 4. MAUD

**Why it matters**
- Very strong for carve-outs, modifiers, and procedural edge cases.

**Best use in TongWorld**
- exceptions and procedural detail
- branch modifiers

**Likely AOG slots**
- `EXCEPTION`
- `TRIGGER`
- `PARAMETER`
- procedural modifiers

**Recommendation**
- valuable later if we want more sophisticated exception structure

---

### 5. UNFAIR-ToS / CLAUDETTE

**Why it matters**
- Strong for unilateral power, arbitration, jurisdiction, and dispute clauses.

**Best use in TongWorld**
- dispute resolution and procedural power analysis
- strong/weak appeal and review patterns

**Recommendation**
- useful as a specialized procedural overlay

---

## 2.3 Best public governance / enforcement resources

These are not benchmark datasets in the same sense, but they are likely the cleanest immediate retrieval/template resources for procedure branches.

### 1. Contributor Covenant 3.0

**Best use**
- baseline values layer
- reporting / repair framing
- sanction ladder

**Likely AOG slots**
- `ENFORCEMENT`
- `VALUE`
- `Procedure`

**License**
- strong: `CC BY-SA 4.0` per the survey

**Recommendation**
- one of the cleanest immediate template sources

---

### 2. PSF Code of Conduct + Enforcement Procedures

**Best use**
- detailed reporting and enforcement workflow
- conflict of interest
- behavioral modification plans
- recordkeeping / privacy practices

**Likely AOG slots**
- `EXCEPTION`
- `ENFORCEMENT`
- `APPEAL`
- procedural metadata and governance review paths

**License**
- strong according to the survey (`CC BY-SA 3.0` on the CoC)

**Recommendation**
- best detailed public process reference in the survey

---

### 3. Django Reporting + Enforcement Manual

**Best use**
- reporting fields
- acknowledgment windows
- reconsideration / review flow

**Likely AOG slots**
- `APPEAL`
- `Procedure`
- `PARAMETER` for time windows

**Recommendation**
- excellent operational reference, but verify license before direct reuse

---

### 4. CNCF Incident Resolution Procedures

**Best use**
- restorative / transformative justice procedures
- confidentiality, retaliation, mediation, accountability

**Likely AOG slots**
- `EXCEPTION`
- `ENFORCEMENT`
- `APPEAL`
- restorative branches in procedure design

**License**
- strong according to the survey (`CC BY 4.0`)

**Recommendation**
- high-value source for richer procedure branch design

---

### 5. Rust moderation governance

**Best use**
- oversight, audit, moderator accountability, external review

**Likely AOG slots**
- `APPEAL`
- governance meta-procedure

**Recommendation**
- very useful as an overlay for review/audit architecture, less useful as a first general template

---

## 3. Suggested phased ingestion strategy

## Phase 1: safest and highest-yield

Recommended first-wave sources:

1. `NormBank`
2. `Moral Stories`
3. `ContractNLI`
4. `Contributor Covenant 3.0`
5. `PSF Enforcement Procedures`
6. `CNCF Incident Resolution Procedures`

Reason:
- strong direct relevance
- enough diversity across norm / clause / procedure
- comparatively cleaner licensing or clearer public reuse signals than many alternatives

---

## Phase 2: structural broadening

After Phase 1 is stable:

1. `Social Chemistry 101`
2. `CUAD`
3. `LEDGAR`
4. `Django CoC reporting/enforcement docs`

Use mainly for:
- clause family expansion
- broader procedure variants
- more diverse norm candidates

---

## Phase 3: specialized overlays

Later additions if needed:

1. `MAUD`
2. `UNFAIR-ToS`
3. `Rust moderation governance`
4. `CultureBank`
5. `ETHICS`

Use mainly for:
- complex exceptions
- dispute power structure
- audit / oversight procedures
- cultural variants
- fairness filtering

---

## 4. How they should enter the current system

The current system should stay AOG-centered.

So external data should enter as:

```text
external record -> normalized record -> SlotCandidate bundle -> AOG assembly/search
```

Not as:

```text
dataset -> direct final charter text generation
```

### Best mapping

- social norm corpora -> `NormBody`, `Scope`, `Trigger`, `Exception`
- legal/contract corpora -> `Procedure`, `Enforcement`, `Appeal`, `Parameter`
- governance/public policy resources -> `Procedure`, `Enforcement`, `Appeal`, restorative branches
- benchmark/filter datasets -> scoring and evaluation

---

## 5. Recommended next concrete project step

The next best step is **not** to train a model.

It is to create:

- `data/external/`
- a normalized external record schema
- `RetrievedTemplateGenerator`

and start with a **small curated subset** from the highest-priority sources.

That will let the current search pipeline benefit from richer candidates without destabilizing the architecture.

---

## 6. Practical recommendation

If we only choose three things to operationalize first, I recommend:

1. `NormBank`
2. `ContractNLI`
3. `PSF + Contributor Covenant/CNCF` as public governance procedure templates

This combination gives:

- norm structure
- semantic validation support
- realistic procedural branches

which is exactly what the current TongWorld charter AOG needs most.
