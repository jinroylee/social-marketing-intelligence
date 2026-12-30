from __future__ import annotations

import importlib.util
import json
import os
import re

import pytest

from git_repo import ROOT, Repo


def test_database_preflight_fails_once_without_credentials_or_test_tracebacks(monkeypatch, capsys):
    from types import SimpleNamespace
    import tools.check as checks

    secret = "SENTINEL_CHECK_PASSWORD"
    monkeypatch.setenv('SMI_TEST_DATABASE_URL', f'postgresql://smi:{secret}@127.0.0.1:1/smi')
    monkeypatch.setenv('SMI_CHECK_BASE', 'controlled-preflight-base')
    monkeypatch.setattr(checks, 'resolve_base', lambda *args: 'controlled-preflight-base')
    monkeypatch.setattr(checks.Runner, 'run', lambda *args, **kwargs: 0)
    monkeypatch.setattr(checks.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(stdout=b'v25.2.1'))
    monkeypatch.setattr(checks.shutil, 'which', lambda name: 'node')
    def unavailable(*args, **kwargs):
        raise checks.psycopg.OperationalError(secret)
    monkeypatch.setattr(checks.psycopg, 'connect', unavailable)
    code = checks.main([])
    result = capsys.readouterr()
    assert code == 1
    assert result.err.count("Test PostgreSQL is unavailable") == 1
    assert "Traceback" not in result.out + result.err
    assert secret not in result.out + result.err


def test_document_checker_detects_broken_links_missing_tables_and_symlinks(tmp_path):
    spec = importlib.util.spec_from_file_location("repository_doc_checks", ROOT / "tools/check_docs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    (tmp_path / "docs").mkdir()
    (tmp_path / "src").mkdir()
    for name in ("README.md", "GLOSSARY.md", "AGENTS.md"):
        (tmp_path / name).write_text("# Documentation\n")
    (tmp_path / "CLAUDE.md").symlink_to("AGENTS.md")
    (tmp_path / "docs/data-model.md").write_text("```mermaid\nerDiagram\n sample {\n int id PK\n }\n```\n")
    (tmp_path / "src/schema.sql").write_text("CREATE TABLE IF NOT EXISTS sample (id INTEGER);\n")
    assert module.check_docs(tmp_path) == []
    (tmp_path / "README.md").write_text("[Missing](docs/missing.md)\n")
    (tmp_path / "src/schema.sql").write_text("CREATE TABLE IF NOT EXISTS missing_table (id INTEGER);\n")
    (tmp_path / "CLAUDE.md").unlink()
    errors = module.check_docs(tmp_path)
    assert len(errors) == 3
    assert any("Broken link" in error for error in errors)
    assert any("Missing physical ERD table: missing_table" in error for error in errors)
    assert any("Expected relative CLAUDE.md" in error for error in errors)


def test_client_verification_section_describes_parser_installation():
    text = (ROOT / 'docs/development.md').read_text()
    section = text.split('## Client and API verification\n', 1)[1].split('\n## ', 1)[0]
    package = json.loads((ROOT / 'tools/package.json').read_text())
    assert 'acorn' in (package.get('dependencies', {}) | package.get('devDependencies', {}))
    command = 'npm ci --prefix tools --ignore-scripts'
    assert command in (ROOT / '.github/workflows/checks.yml').read_text()
    lines = re.search(r'```bash\n(.*?)```', section, re.DOTALL)[1].splitlines()
    assert command in lines and lines.index(command) < lines.index('uv run --locked python tools/check.py --static')
    prose = section.split('```', 1)[0].lower()
    assert not re.search(r'without[^.]*npm dependencies', prose)
    assert 'locked' in prose and 'tools' in prose and ('parser' in prose or 'acorn' in prose) and 'dependenc' in prose


def test_the_setup_documents_name_the_parser_installation_and_the_comparison_base():
    for name in ('README.md', 'docs/user-guide.md', 'docs/development.md'):
        documentation = (ROOT / name).read_text()
        assert 'npm ci --prefix tools --ignore-scripts' in documentation, name
        assert 'SMI_CHECK_BASE' in documentation and 'HEAD~1' in documentation, name


def test_an_unusable_base_stops_the_check_before_its_first_stage(monkeypatch, capsys):
    import tools.check as checks

    monkeypatch.setattr(checks.Runner, 'run', lambda *args, **kwargs: pytest.fail('a stage started'))
    for argv, variable in ((['--base', 'no-such-revision'], 'HEAD'), ([], 'no-such-revision'), (['--base', ''], 'HEAD'),
                           (['--base=--output=x'], 'HEAD')):
        monkeypatch.setenv('SMI_CHECK_BASE', variable)
        assert checks.main(argv) == 2
        result = capsys.readouterr()
        assert 'INPUT_INVALID' in result.err and '--base' in result.err
        assert 'no-such-revision' not in result.out + result.err and 'comparison base=' not in result.out
        assert os.environ['SMI_CHECK_BASE'] == variable


def test_the_base_is_the_option_then_the_variable_then_the_parent_commit(tmp_path, monkeypatch):
    from tools.repository import resolve_base

    repo = Repo(tmp_path / 'repo')
    second, third = [(repo.write('README.md', text), repo.commit())[1] for text in ('two', 'three')]
    monkeypatch.setenv('SMI_CHECK_BASE', repo.base)
    assert resolve_base(repo.path, third) == third
    assert resolve_base(repo.path) == repo.base
    monkeypatch.delenv('SMI_CHECK_BASE')
    assert resolve_base(repo.path) == second
