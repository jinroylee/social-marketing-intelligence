"""The protected paths of the guard: the gate files of the product and the harness, and no other path."""

import pytest

from h1_support import Repo
from harness.tools.h1.git_inputs import protected
from harness.tools.h1.guard import inspect

PROTECTED_BASELINE = ('tests/conftest.py', 'conftest.py', 'tools/check.py', 'tools/check_docs.py', 'tools/check_client.mjs',
                      'harness/tools/check_test_integrity.py', 'harness/tools/check_record.py', 'tools/check_approvals.json',
                      'tools/package.json', 'tools/package-lock.json', 'harness/tools/h1/guard.py', '.github/workflows/checks.yml',
                      'AGENTS.md', 'src/x/CLAUDE.md', '.claude/settings.json', '.codex/config.toml', '.cursor/rules/a.mdc',
                      '.agents/skills/a/SKILL.md', '.gitignore', 'pytest.ini', 'setup.cfg', 'ruff.toml',
                      'harness/state/holdout/a.py', 'harness/review/REVIEW.md', 'harness/RULES.md',
                      'harness/review/edge-case-catalog.md', 'harness/templates/validator-vote.md', 'harness/docs/tools.md')
NEW_PROTECTED = ('tools/docs_freshness.py', 'tools/docs_freshness_allowlist.toml', 'tools/registry_literal_exceptions.toml',
                 'tools/generate_client_registry.py')
NOT_PROTECTED = ('src/smi_review/static/client/registry.mjs', 'tools/operational_quality.py', 'tools/docs_freshness.pyc',
                 'tools/docs/freshness.py', 'docs/development.md', 'src/smi_costs/registry.py', 'tests/test_x.py',
                 'harness/state/roles.json')


def test_r98_protected_path_list():
    assert all(protected(path) for path in PROTECTED_BASELINE + NEW_PROTECTED)
    assert all(protected(path.upper()) for path in NEW_PROTECTED)
    assert not any(protected(path) for path in NOT_PROTECTED)


@pytest.mark.parametrize('path', NEW_PROTECTED + ('src/smi_review/static/client/registry.mjs',))
def test_r98_guard_reports_protected_change(tmp_path, path):
    repo = Repo(tmp_path / 'repo', {'README.md': 'base\n', path: 'before\n'})
    repo.write(path, 'after\n')
    rules = [(violation.path, violation.rule) for violation in inspect(repo.path, repo.base).violations]
    assert rules == ([] if path.endswith('registry.mjs') else [(path, 'PROTECTED_CHANGE')])
