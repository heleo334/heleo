# Premium value design

## Make it feel advanced

Advanced content is not longer content. Add decision support and reusable assets.

### 1. Decision model

Give the reader a fixed order of operations. Example:

`目标效果 → 输入诊断 → 核心变量 → 参数基线 → 局部修正 → 导出检查`

Explain why this order prevents wasted iterations.

### 2. Evidence checkpoints

After every operation, define what the reader should be able to see or measure. A step without a checkpoint is not reproducible.

### 3. Prompt architecture

Split prompts into:

- invariant objective;
- controllable variables;
- hard constraints;
- negative constraints;
- repair prompts keyed to visible failures.

Place the complete copy-ready prompt system in the free section. Do not add the reasons, clause interpretation, or detailed usage explanation there. Reserve the operational decision model, parameters, checkpoints, and failure diagnosis for paid content.

### 4. Failure lookup

Include a compact symptom table. Prefer concrete visual symptoms to generic advice.

### 5. Transfer cases

Use variants that require different decisions. Explain the delta rather than repeating the same walkthrough.

### 6. Asset packaging

State:

- package version;
- included files;
- required software/models;
- tested environment;
- update date;
- what remains manual.

### 7. Skill positioning

Promise only what the Skill actually automates. Show observable input/output effects and the access link only. Do not publish the Skill document, internal rules, or complete capability specification.

### 8. 1V1 support boundary

Increase perceived value through specificity:

- accepted submission materials;
- supported problem types;
- response channel;
- exclusions;
- whether revisions are included.

Do not use unlimited-support language unless the operator explicitly agrees.

## Recommended value ladder

| Layer | Reader receives | Business role |
|---|---|---|
| Free | 2–3 proof cases, complete copy-only prompt system, free group discussion and periodic public-interest analysis | earn trust |
| Complete guide | operations, parameters, checkpoints, troubleshooting, canvas and Skill-effect access | core paid value |
| Files + Skill | reusable implementation and automation | speed and repeatability |
| 1V1 | diagnosis of the buyer's own result | risk reduction |
