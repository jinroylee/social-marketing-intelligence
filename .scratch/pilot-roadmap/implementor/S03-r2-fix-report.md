# S03 correction round 2

## Findings addressed

S03-R2-F1 was partially accepted as minor documentation drift. Applied exactly the Validator's modified correction to the two named sentences, preserving the rest of each paragraph.

- `docs/development.md` now links `configure-cost-scope` and `set-cost-ceiling` under [Explicit operator commands](../../../docs/development.md#explicit-operator-commands). The existing public-owner explanation, explicit catalog registration/publication and no-startup-setup statement remain.
- `docs/user-guide.md` now points readiness users to [section 22.1](../../../docs/user-guide.md#221-explicit-scope-rates-binding-and-allowance). It describes shipped scope/ceiling commands and separate source-route binding.

No model binding was added. Runtime, tests, local-review documentation and AGENTS.md remain unchanged.

## Files changed

`git diff --stat 99484a8..HEAD` at the delivered tree:

```text
 .../pilot-roadmap/implementor/S03-r2-fix-report.md | 42 ++++++++++++++++++++++
 .../pilot-roadmap/issues/03-operator-commands.md   |  5 +++
 docs/development.md                                |  2 +-
 docs/user-guide.md                                 |  2 +-
 4 files changed, 49 insertions(+), 2 deletions(-)
```

## Commands run and results

| Command or read | Result |
| --- | --- |
| `sed -n '166,174p' docs/development.md` and `sed -n '889,895p' docs/user-guide.md` | Read both replacement paragraphs with surrounding text. Installed command links, separate catalog/publication prerequisites, startup behavior and separate source binding remain explicit. |
| `rg -n '^### Explicit operator commands\|^### 22\.1 Explicit scope, rates, binding and allowance' docs/development.md docs/user-guide.md` | Target headings exist at development line 173 and user-guide line 751. Both links resolve to those sections. |
| `uv run --locked python tools/check_docs.py` | Exit 0. `Documentation links, physical ERD coverage and instruction symlinks passed.` |
| `uv run --locked python tools/check.py --static` | Exit 0. `All checks passed!` followed by the documentation/ERD/symlink pass. |
| `git diff --check` | Exit 0, no whitespace errors. |

A full-suite rerun is unnecessary for this docs-only correction and was not performed, as directed.

## New commit SHAs

Documentation correction is committed at `5be40dbbc475ef18f84af1d909d8e2f17b2d9033` on `integration/pilot-roadmap`. Starting HEAD was `99484a8`, whose product state matched `be5c78d`. This report and the issue Completion update are committed separately; that evidence commit identifier is supplied in `worker_done`. No push was performed.

## Remaining concerns

No accepted finding remains unaddressed within this correction. The next independent review is S03 round 3, the final allowed review. Previously separate live-provider and human acceptance gates remain.
