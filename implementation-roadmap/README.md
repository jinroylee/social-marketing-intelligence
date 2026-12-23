# Implementation roadmap

This roadmap is the ordered plan from the installed system to the approved product. First, it builds a campaign-first, single-workspace local pilot. Then it builds the later depth. A campaign is a planned, paid marketing activity for a brand, for example a set of sponsored posts by social media creators. "Campaign-first" means that the pilot starts with the campaign planning workflow. See [the glossary](../GLOSSARY.md) for each domain term. This roadmap is a proposed plan. Nothing in it is implemented behavior or an accepted ADR. The [product documentation](../docs/README.md) describes what the software does today.

## Start here

Read [the implementation sequence](implementation-sequence.md). It lists all 45 specs in build order. For each spec, it gives the direct blockers, milestones, critical paths, safe parallel waves and the execution mode. It also lists the user decisions that do not have answers yet. The build starts with [S01](specs/01-stable-verification-clock.md), the only spec that has no blockers.

## Layout

| Path | Contents |
| --- | --- |
| [`implementation-sequence.md`](implementation-sequence.md) | Entry point: the order, blockers, milestones, critical path, parallel waves and user decisions |
| [`specs/`](specs/01-stable-verification-clock.md) | 45 specs. The header of each spec gives the size, execution mode, owners and direct blockers |
| [`decisions/`](decisions/000-product-map.md) | The decision map, the open decision W01 (richer agent, blocks S39), the accepted decision W02 (live X windows, 2026-12-02), and the record of the owner compliance decisions of 2026-12-02 (003) |
| [`gap-analysis.md`](gap-analysis.md) | A comparison of the installed foundations with the approved target |
| [`architecture-target.md`](architecture-target.md) | The proposed module ownership and shared contracts |
| [`traceability.md`](traceability.md) | Maps each of the 99 requirement IDs and three r2 UI IDs to its specs and acceptance checks |
| `plan.json`, `traceability.json` | Machine-readable copies of the plan and the trace |
| [`source/`](source/plan_source.json) | `plan_source.json`, the only file to edit. It also contains the templates, generators and verifier |
| [`verification/`](verification/verification-results.txt) | The latest output of the verifier and the static checks |

## Implementing a spec

Spec files are plans. They are not tickets. A built spec keeps its plan text. Its status line says "built" and names the records that give the built truth: the owner contract or the plan-gate decisions, the ADRs and the product docs. Before you start, publish and claim the work through [the local issue tracker](../docs/agents/issue-tracker.md). A **single-pass** spec is small and pinned enough for one agent to complete. A **wayfinder** spec lists the decisions to chart first. After that, the work is split into slices.

## Changing the roadmap

Edit [`source/plan_source.json`](source/plan_source.json). Edit the gap-analysis text and the architecture text in the `.tmpl` files in `source/`. Never edit the rendered files. Regeneration overwrites all of them: the specs, the sequence, the gap analysis, the architecture, the traceability files and `plan.json`. Specs refer to each other with `{{slug}}` tokens, so the S-numbers change automatically when the order changes.

From the repository root, regenerate and verify the files:

```bash
python implementation-roadmap/source/build_plan.py
python implementation-roadmap/source/write_sequence.py
python implementation-roadmap/source/verify_plan.py --frontier > implementation-roadmap/verification/verification-results.txt
uv run --locked python tools/check.py --static > implementation-roadmap/verification/static-check-results.txt
```

The verifier checks only the structure. It checks these items:

- Unique specs.
- Dependency order and rationale.
- Decision blockers.
- Complete requirement coverage.
- Links.
- The approved UI hashes.

It cannot prove that a spec is correct or that a human accepted it.

## Inputs

The approved inputs stay in [`.scratch/product-design-2026-11/`](../.scratch/product-design-2026-11/README.md):

- **Requirements:** the matrix and decisions in `task1-recovery/`.
- **Codebase analysis:** `task2/`.
- **Approved UI design:** r2, in `task3/r2/`.
- **UI approval:** the record in `ui-review-status.md`.

The specs link to these inputs, and the verifier reads the requirement IDs and UI hashes from them. Do not move them. File hashes lock the r2 design, and the design links to its sibling folders by relative path. If you move one of these folders, the links break. The same folder also contains the review history for the two spec-review rounds.
