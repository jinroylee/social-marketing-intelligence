# C3 — Arrow navigation is ignored on every list row

Baseline check: graph.mjs is absent at the baseline (git show exit 128).

Decided-list check: G35 explicitly includes focus on list rows; no decided exception allows the early return.

### Evidence S18-R1-L1-3

- Class: spec-intent (C6.11/C6.13).
- Location: `src/smi_review/static/client/graph.mjs:1004`.
- Input: **real**. Keyboard focus on either of the two initial entity list rows, then ArrowDown toward the other row.
- Expected: AC10 and S18-G35 say keys act with focus on the canvas **or a list row**, and an arrow picks the nearest entity within 45 degrees (tie by lower ID). Equivalent list-only keyboard use is part of the objective and AC16 checklist.
- Actual: the arrow handler unconditionally returns for any list row before computing `arrowTarget`; focus stays on the original row even when a qualifying entity exists. Enter/e/c/p have list behavior, so this is specific to arrow navigation rather than a wholly unsupported row keyboard model.
- Every instance: ArrowUp, ArrowDown, ArrowLeft and ArrowRight all hit this same unconditional row return. Entity rows are affected; relationship rows properly need no entity arrow target under G35.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe-L1.mjs keyboard
```

Literal output:

```text
{"start":"663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324","expected":"e:a7b2fa1c182287babe22c4c06bccbd399efea7ae9c3187a284ecd8d6df923963","actual":"e:663a3753104fb1fc1e77c5730da05f30e50407922d6c518c44368bf2bda54324"}
```
