"""Prove the accepted S01 documentation correction and repeatable regeneration."""

import hashlib
import subprocess
from pathlib import Path


def baseline(path):
    return subprocess.run(['git', 'show', '6db209f:' + path], check=True, capture_output=True, text=True).stdout


def snapshot():
    return {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(Path('implementation-roadmap').rglob('*')) if path.is_file()}


subprocess.run(['python', 'implementation-roadmap/source/build_plan.py'], check=True)
subprocess.run(['python', 'implementation-roadmap/source/write_sequence.py'], check=True)
before = snapshot()
subprocess.run(['python', 'implementation-roadmap/source/build_plan.py'], check=True)
subprocess.run(['python', 'implementation-roadmap/source/write_sequence.py'], check=True)
assert snapshot() == before
print('PASS: repeated source regeneration produces identical roadmap files.')

source = Path('implementation-roadmap/source/gap-analysis.md.tmpl')
rendered = Path('implementation-roadmap/gap-analysis.md')
paths = [*Path('docs').rglob('*.md'), source, rendered]
obsolete = 'current-test-fixture-limitation'
assert not [str(path) for path in paths if obsolete in path.read_text()]
print('PASS: zero obsolete fragment references in docs, the source template, and rendered gap analysis.')

development = Path('docs/development.md').read_text()
for title in ('Relative fixture time', 'Complete failure inventory', 'Verified baseline'):
    assert '\n## ' + title + '\n' in development
guide = Path('docs/user-guide.md').read_text()
assert 'development.md#relative-fixture-time' in guide
assert 'development.md#complete-failure-inventory' in guide
assert 'current freshness-fixture limitation' not in guide
assert 'Rerun the checks against the current code and database before claiming a current pass.' in guide
print('PASS: guide links reach actual headings and retain the current-pass rerun requirement.')

original_roadmap = baseline('docs/roadmap.md')
expected = ''.join(line for line in original_roadmap.splitlines(keepends=True)
                   if not line.startswith('| **Freshness-sensitive test fixtures'))
assert Path('docs/roadmap.md').read_text() == expected
print('PASS: only the completed fixture row was removed; every separate human/provider gate is unchanged.')

template = source.read_text()
original_template = baseline(str(source))
assert template.count('{{stable-verification-clock}}') == original_template.count('{{stable-verification-clock}}')
for text in (template, rendered.read_text()):
    assert text.count('../docs/development.md#verified-baseline') == 2
    assert text.count('current verification result') == 2
    assert 'Historical planning evidence: the inherited run recorded 51 passed / 1 failed, roughly 8% of about 652 tests' in text
    assert 'about 200 hard-coded September/October 2026 fixture dates' in text
    assert 'tests/test_assistant_enrichment.py:261' in text
print('PASS: current-result links, historical run/counts, and stable-verification-clock references are preserved.')
