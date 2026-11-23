# H3-R2-L4-1 — Marked registry lists still use a second, incompatible code-span parser

- Class: `registry-drift` (C5 / C4 documented-list agreement).
- Severity: **BLOCKER** — AC13(e)'s mandatory agreement test accepts a documented list containing an unregistered code.
- Location: `tests/h3_registry_scan.py:599` (also `:600`); the correction adds AC2 parsing at `:567–568`, but only uses it to exclude marker lines at `:580`.
- Review head: `0d769533173303fda8db56deea750ebb835573f8`.
- Expected: H3 contract AC13(e), its marker/list paragraph, R60 and constraint 16 require every code span of a marked list to belong to its registry and the listed set to equal the registry. AC2(a) defines equal-length backtick delimiters, escaped opening backticks, and multiline spans. `docs/development.md:352` likewise states that each code span in the region is a code of the named set. A multiline unknown code must fail; a valid multiline registered code must count. Text without an actual code span must not become a listed code.
- Actual: `documented_lists` still extracts list contents with the per-line regex `re.finditer(r'(`+)(.+?)\1', line)`. It ignores multiline spans, recognizes escaped backticks, and can match a prefix of a longer closing delimiter. Consequently an otherwise complete registry list with a multiline unknown code passes; a complete list with one valid code written as a multiline span fails; escaped/unmatched backticks cause false failures.
- Correction-class scope / new evidence: this follows H3-R1-C12's code-span parsing class in the same corrected function. C12's marker-only reproduction is fixed. This finding supplies new evidence about **code-span contents inside an active marked region**, which still use the old parser despite the new AC2 parser call. It does not challenge either decided constraint 45 or 46.

## Reproduction

Run from the review source root. The command reads tracked source and registries, writes synthetic fixtures only under the authorized output directory, makes no provider/database calls, and disables bytecode.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B - <<'PY'
import importlib.util, shutil, sys
from pathlib import Path
root = Path.cwd()
spec = importlib.util.spec_from_file_location('h3_l4', root / 'tests/h3_registry_scan.py')
s = importlib.util.module_from_spec(spec)
sys.modules['h3_l4'] = s
spec.loader.exec_module(s)
fixture = Path('/Users/makinarocks/smi-h2/outputs/review/531ae5f696b94824958f110ead25a6ec/dispatches/H3-r2-review/l4-probes/repo')
(fixture / 'docs').mkdir(parents=True, exist_ok=True)
for directory in s.OWNERS.values():
    target = fixture / directory / 'codes.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(root / directory / 'codes.py', target)
cases = {
    'multiline_unknown': '`provider_pending` `provider_operation_ambiguous`\n`\ngone_wait\n`\n',
    'multiline_valid': '`\nprovider_pending\n`\n`provider_operation_ambiguous`\n',
    'escaped_unknown': '`provider_pending` `provider_operation_ambiguous`\n\\`gone_wait\\`\n',
    'unequal_delimiters': '`provider_pending` `provider_operation_ambiguous`\n`gone_wait``\n',
    'control_unknown': '`provider_pending` `provider_operation_ambiguous`\n`gone_wait`\n',
    'control_valid': '`provider_pending` `provider_operation_ambiguous`\n',
}
for label, body in cases.items():
    relative = 'docs/' + label + '.md'
    text = '<!-- registry: ingestion-wait-codes -->\n' + body + '<!-- /registry -->\n'
    (fixture / relative).write_text(text)
    spans, _ = s.freshness().parse_markdown(text)
    print(label)
    print('  AC2 spans:', [(v.line, v.text, v.end_line) for v in spans])
    print('  agreement:', [str(v) for v in s.documented(fixture, [relative])[1]])
missed = []
for marker, (owner, attribute) in s.MARKERS.items():
    codes = sorted(s.registry(owner, fixture)[attribute])
    text = '<!-- registry: ' + marker + ' -->\n' + ' '.join('`'+v+'`' for v in codes) + '\n`\ngone_wait\n`\n<!-- /registry -->\n'
    relative = 'docs/all-markers.md'
    (fixture / relative).write_text(text)
    if s.documented(fixture, [relative])[1] == []:
        missed.append(marker)
print('markers silently accepting unknown multiline code:', missed)
PY
```

Literal output:

```text
multiline_unknown
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2), (3, 'gone_wait', 5)]
  agreement: []
multiline_valid
  AC2 spans: [(2, 'provider_pending', 4), (5, 'provider_operation_ambiguous', 5)]
  agreement: ["docs/multiline_valid.md:1: ingestion-wait-codes list misses ['provider_pending']"]
escaped_unknown
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2)]
  agreement: ["docs/escaped_unknown.md:3: 'gone_wait\\\\' is not a code of ingestion-wait-codes"]
unequal_delimiters
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2)]
  agreement: ["docs/unequal_delimiters.md:3: 'gone_wait' is not a code of ingestion-wait-codes"]
control_unknown
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2), (3, 'gone_wait', 3)]
  agreement: ["docs/control_unknown.md:3: 'gone_wait' is not a code of ingestion-wait-codes"]
control_valid
  AC2 spans: [(2, 'provider_pending', 2), (2, 'provider_operation_ambiguous', 2)]
  agreement: []
markers silently accepting unknown multiline code: ['api-error-codes', 'api-retry-kinds', 'api-next-actions', 'ingestion-wait-codes', 'cost-codes', 'cost-refusal-reasons', 'cost-paused-reasons', 'cost-meter-failure-reasons', 'recent-x-codes', 'polling-codes', 'polling-statuses']
```

## All observed instances

One common extraction site, `tests/h3_registry_scan.py:599–600`, affects all 11 marker names listed in the final probe line. The four proven disagreement forms are multiline unknown codes silently accepted; multiline valid codes omitted; escaped backticks read as spans; and unequal delimiter runs read as spans. The production marked lists currently pass (`documented(real_root)[1] == []`); the defect is the mandated check's failure to detect permitted future drift and its rejection of permitted formatting.

## Other focused checks

Read the correction diff, contract/constraints, both neutral summaries, accepted correction classes, check record and staged full-suite log. Inspected the changed docs and configuration owner instructions against the relevant code; the configuration registry subset counts and constants agree. Used `git grep` for the wait-code spellings against the emitting registry and documented list. Inspected the documented-list common extraction and AC2 parser directly, ran clean/unknown single-line controls, and ran the multiline unknown-code probe across every supported marker. No full suite or database test was rerun.
