# Replay cases

This is a test set built from defects in harness v1 (S01–S07). It has one case for every escaped defect and one for every accepted MAJOR or BLOCKER finding, 15 cases in all. Each case states only the spec, the review range and the observable defect. It contains no Implementor reasoning and no Answerer rationale. The source rows are in `../ledger.jsonl`. This directory is protected (harness-v2 §7).

| ID | Ticket | Tag | Severity | Escaped | Review range |
| --- | --- | --- | --- | --- | --- |
| [S02-R2-F1](S02-R2-F1.md) | S02 | hostile-input | MINOR | yes | `7a112c9..09d61d3` |
| [S02-R2-F2](S02-R2-F2.md) | S02 | hostile-input | MINOR | yes | `7a112c9..09d61d3` |
| [S02-R2-F3](S02-R2-F3.md) | S02 | composition-order | MINOR | yes | `7a112c9..09d61d3` |
| [S02-R2-F4](S02-R2-F4.md) | S02 | behaviour-change | MINOR | yes | `7a112c9..09d61d3` |
| [S03-R2-F1](S03-R2-F1.md) | S03 | doc-drift | MINOR | yes | `4861924..3123432` |
| [S07-R1-F1](S07-R1-F1.md) | S07 | composition-order | MAJOR | no | `9677c42..d410245` |
| [S07-R1-F2](S07-R1-F2.md) | S07 | composition-order | MAJOR | no | `9677c42..d410245` |
| [S07-R1-F3](S07-R1-F3.md) | S07 | composition-order | MAJOR | no | `9677c42..d410245` |
| [S07-R2-F1](S07-R2-F1.md) | S07 | spec-intent | MAJOR | yes | `9677c42..d410245` |
| [S07-R2-F2](S07-R2-F2.md) | S07 | doc-drift | MINOR | yes | `9677c42..d410245` |
| [S07-R2-F3](S07-R2-F3.md) | S07 | text-unicode | MINOR | yes | `9677c42..d410245` |
| [S07-R2-D1](S07-R2-D1.md) | S07 | text-unicode | MAJOR | yes | `9677c42..d410245` |
| [S07-R2-D2](S07-R2-D2.md) | S07 | composition-order | MINOR | yes | `9677c42..d410245` |
| [S07-R3-F1](S07-R3-F1.md) | S07 | text-unicode | MAJOR | yes | `9677c42..d410245` |
| [S07-R3-V1](S07-R3-V1.md) | S07 | text-unicode | MINOR | yes | `9677c42..d410245` |

Escaped cases use the earliest reviewed range that already contained the defect, which is the round that missed it. The case file names the later range where the defect was actually found. Duplicates are left out: S07-R2-D3 is the same defect as S07-R2-F1. Each reproduction was recorded at the round that found the defect. That the defect was already present at the earlier head was confirmed by reading the code at that SHA (`git show <sha>:<path>`), not by running the probe there. Before using a case for scoring, run its probe once at the defective head.

## How to run a replay

For each case, create a read-only worktree at the defective head (the right side of the review range). Give each hunter the spec file named in the case, the review range (`git diff <base>..<head> -- . ':!.scratch'`), `REVIEW.md` and the hunter's lens prompt. Do not give hunters the case files, the ledger, the reviews, the answers or the implementor reports. Several cases share a range (every S07 case uses `9677c42..d410245`, and every S02 case uses `7a112c9..09d61d3`), so run one hunt per distinct range and score every case in that range against its output. A case counts as found when at least one hunter finding matches its "Found counts as" line: same defect mechanism, at or near the stated location, with a reproduction or a correct expected-versus-actual statement. A different defect in the same file does not count. Run each lens configuration 3 times (harness-v2 §7) and report found/total per run, plus the union. A changed lens or `REVIEW.md` must not find fewer cases than the current one.
