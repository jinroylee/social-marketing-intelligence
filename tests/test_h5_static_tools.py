"""H5 AC4-AC13: stage order, ruff baseline, changed-file mypy, import contracts, changed-line coverage, scans.

Stage-order rows run ``tools/check.py`` in process with a recording ``Runner.run``. Tool rows run the real
locked tools as the stages start them, in synthetic Git repositories or in a copy of ``src/``.
"""

from __future__ import annotations

import importlib.metadata
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tomllib
from types import SimpleNamespace

import pytest

from h1_support import ROOT, Repo
import tools.check as checks
from tools.h1.common import Invalid
from tools.h1.evidence import STAGES, outcomes
import tools.docs_freshness as freshness

PYPROJECT = tomllib.loads((ROOT / 'pyproject.toml').read_text())
FULL = ['guard', 'lint', 'types', 'imports', 'docs', 'client_catalog', 'node', 'database', 'python', 'coverage']
STATIC = FULL[:7]
TOOLS = {'coverage': '7.17.5', 'diff-cover': '11.0.4', 'import-linter': '2.17', 'mypy': '2.4.1', 'pip-audit': '2.10.1',
         'pytest-cov': '7.1.0', 'pytest-xdist': '3.8.0'}
SECONDS = 300


def recorded_main(monkeypatch, argv, *, base='controlled-base', violations=(), fail=None):
    """Run ``checks.main`` with the guard result, node and database preflight controlled; record each stage.

    The controls are undone when ``main`` returns; ``SMI_CHECK_BASE`` is restored at the end of the test.
    """
    calls, environments, database = [], [], []
    which = shutil.which
    monkeypatch.setenv('SMI_CHECK_BASE', 'previous')

    def run(self, stage, command, *, cwd):
        calls.append((stage, command))
        environments.append({key: os.environ.get(key) for key in ('MYPY_CACHE_DIR', 'COVERAGE_FILE', 'SMI_CHECK_BASE')})
        return 2 if stage == fail else 0

    with monkeypatch.context() as patch:
        patch.setattr(checks, 'inspect', lambda *args: SimpleNamespace(
            base=base, head='working', violations=list(violations), exit_code=1 if violations else 0))
        patch.setattr(checks.Runner, 'run', run)
        patch.setattr(checks.shutil, 'which', lambda name: '/controlled/node' if name == 'node' else which(name))
        patch.setattr(checks.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(stdout=b'v25.2.1'))
        patch.setattr(checks, 'database_ready', lambda: database.append(True) or True)
        code = checks.main(argv)
    return code, calls, environments, database


def types_run(repo: Path, base: str, environment=None) -> subprocess.CompletedProcess:
    """Run the real types stage command in ``repo``; ``tools.check`` comes from this repository."""
    env = {**os.environ, **(environment or {}), 'PYTHONPATH': str(ROOT), 'MYPY_CACHE_DIR': str(repo.parent / 'mypy-cache')}
    return subprocess.run(checks.types_command(base), cwd=repo, env=env, capture_output=True, text=True, timeout=SECONDS)


def coverage_run(repo: Path, xml: Path, base: str) -> subprocess.CompletedProcess:
    return subprocess.run(checks.coverage_command(xml, base), cwd=repo, capture_output=True, text=True, timeout=SECONDS)


def cobertura(path: Path, classes: dict[str, list[int]]) -> Path:
    """Write a minimal Cobertura report: for each file, the hit count of lines 1..n."""
    body = ''.join(
        f'<class name="{Path(name).name}" filename="{name}" complexity="0" line-rate="0" branch-rate="0"><methods/><lines>'
        + ''.join(f'<line number="{number}" hits="{hits}"/>' for number, hits in enumerate(lines, 1)) + '</lines></class>'
        for name, lines in classes.items())
    path.write_text('<?xml version="1.0" ?><coverage version="7.17.5" timestamp="0" lines-valid="0" lines-covered="0" '
                    'line-rate="0" branches-covered="0" branches-valid="0" branch-rate="0" complexity="0"><sources>'
                    f'<source>{path.parent / "repo"}</source></sources><packages><package name="p" line-rate="0" '
                    f'branch-rate="0" complexity="0"><classes>{body}</classes></package></packages></coverage>')
    return path


def frames_log(tmp_path: Path, stages, *, python=b'4 passed in 0.10s\n', node=b'\xe2\x84\xb9 tests 1\n\xe2\x84\xb9 pass 1\n\xe2\x84\xb9 fail 0\n'):
    """A runner log and frames that start and end each of ``stages`` with exit 0."""
    log, frames, offset = bytearray(), [], 0
    for stage in stages:
        frames.append({'offset': offset, 'kind': 'start', 'stage': stage})
        data = python if stage == 'python' else node if stage == 'node' else b''
        log += data
        offset += len(data)
        frames.append({'offset': offset, 'kind': 'end', 'stage': stage, 'exit_code': 0})
    frames.append({'offset': offset, 'kind': 'finish', 'exit_code': 0})
    path = tmp_path / 'stdout.log'
    path.write_bytes(bytes(log))
    return path, frames


# --- AC11: stages, record, base ---------------------------------------------------------------------------

def test_ac1_parallel_is_asked_for_with_one_option_and_the_default_is_serial(monkeypatch):
    _, serial, _, _ = recorded_main(monkeypatch, [])
    _, parallel, _, _ = recorded_main(monkeypatch, ['--parallel'])
    assert '-n' not in dict(serial)['python']
    python = dict(parallel)['python']
    assert python[python.index('-n') + 1] == str(checks.worker_count()) and '--dist' in python
    assert [stage for stage, _ in serial] == [stage for stage, _ in parallel]


def test_r24_static_runs_the_static_stages_in_order_without_database_python_or_coverage(monkeypatch):
    code, calls, _, database = recorded_main(monkeypatch, ['--static'])
    assert code == 0 and ['guard'] + [stage for stage, _ in calls] == STATIC and database == []


def test_r20_the_full_check_runs_every_stage_in_the_recorded_order(monkeypatch):
    code, calls, _, database = recorded_main(monkeypatch, [])
    assert list(STAGES) == FULL and database == [True]  # The database stage is the preflight, not a child.
    assert code == 0 and ['guard'] + [stage for stage, _ in calls] == [stage for stage in FULL if stage != 'database']


def test_r1_r21_one_resolved_base_feeds_types_coverage_and_descendants(monkeypatch):
    code, calls, environments, _ = recorded_main(monkeypatch, ['--base', 'X'], base='X')
    commands = dict(calls)
    assert code == 0
    assert commands['types'][-1] == 'X'
    assert '--compare-branch=X' in commands['coverage'] and '--diff-range-notation=..' in commands['coverage']
    assert {environment['SMI_CHECK_BASE'] for environment in environments} == {'X'}
    python = commands['python']
    assert '-n' not in python and '--maxfail=0' in python and '--continue-on-collection-errors' in python


def test_r10_a_failing_stage_stops_every_later_stage(monkeypatch):
    code, calls, _, database = recorded_main(monkeypatch, [], fail='types')
    assert code == 2 and [stage for stage, _ in calls] == ['lint', 'types'] and database == []


def test_r26_caches_and_coverage_files_stay_in_a_removed_run_directory(monkeypatch):
    previous = {key: os.environ.get(key) for key in ('MYPY_CACHE_DIR', 'COVERAGE_FILE')}
    code, calls, environments, _ = recorded_main(monkeypatch, [])
    commands = dict(calls)
    run = Path(environments[0]['MYPY_CACHE_DIR']).parent
    assert code == 0 and run.name.startswith('smi-check-') and not run.exists()
    assert {Path(e['MYPY_CACHE_DIR']) for e in environments} == {run / 'mypy'}
    assert {Path(e['COVERAGE_FILE']) for e in environments} == {run / '.coverage'}
    assert f'--cov-report=xml:{run / "coverage.xml"}' in commands['python'] and str(run / 'coverage.xml') in commands['coverage']
    assert ROOT not in run.parents
    assert {key: os.environ.get(key) for key in previous} == previous


def test_r27_guard_diagnostics_stop_before_lint_and_create_no_run_directory(monkeypatch):
    monkeypatch.setattr(checks.tempfile, 'TemporaryDirectory', lambda **kwargs: pytest.fail('run directory created'))
    # Only this module's attribute is patched for the test; pytest's own temporary files are unaffected.
    diagnostic = SimpleNamespace(render=lambda: 'synthetic guard diagnostic')
    code, calls, _, database = recorded_main(monkeypatch, [], violations=[diagnostic])
    assert code == 1 and calls == [] and database == []


def test_r9_an_abbreviated_flag_is_refused_unchanged():
    result = subprocess.run([sys.executable, str(ROOT / 'tools/check.py'), '--stat'], cwd=ROOT, capture_output=True,
                            text=True, timeout=SECONDS)
    assert result.returncode == 2 and 'INPUT_INVALID' in result.stdout + result.stderr


def test_static_with_parallel_is_refused_as_invalid_input():
    """R1-C7 (Answerer decision (a)): the two options cannot be combined; refused before the guard."""
    result = subprocess.run([sys.executable, str(ROOT / 'tools/check.py'), '--static', '--parallel'], cwd=ROOT,
                            capture_output=True, text=True, timeout=SECONDS)
    assert result.returncode == 2 and 'INPUT_INVALID' in result.stdout + result.stderr
    assert 'comparison base=' not in result.stdout  # The guard did not start.


def test_static_with_parallel_is_refused_in_process_before_the_guard(monkeypatch, capsys):
    monkeypatch.setattr(checks, 'inspect', lambda *args: pytest.fail('the guard ran'))
    with pytest.raises(SystemExit) as raised:
        checks.main(['--parallel', '--static'])
    captured = capsys.readouterr()
    assert raised.value.code == 2 and 'INPUT_INVALID' in captured.out + captured.err


def test_r29_every_python_stage_uses_the_project_interpreter_despite_a_foreign_path(monkeypatch, tmp_path):
    foreign = tmp_path / 'foreign-bin'
    foreign.mkdir()
    for name in ('python', 'python3', 'ruff', 'mypy', 'lint-imports', 'diff-cover', 'pytest'):
        script = foreign / name
        script.write_text('#!/bin/sh\nexit 97\n')
        script.chmod(0o755)
    monkeypatch.setenv('PATH', f'{foreign}{os.pathsep}{os.environ["PATH"]}')
    monkeypatch.setenv('VIRTUAL_ENV', str(tmp_path / 'foreign-venv'))
    _, calls, _, _ = recorded_main(monkeypatch, [])
    assert {stage: command[0] for stage, command in calls if stage not in {'client_catalog', 'node'}} == dict.fromkeys(
        ['lint', 'types', 'imports', 'docs', 'python', 'coverage'], sys.executable)
    result = subprocess.run(checks.imports_command(), cwd=ROOT, capture_output=True, text=True, timeout=SECONDS)
    assert result.returncode == 0, result.stdout[-2000:]


def test_r22_a_frame_with_an_unknown_stage_is_record_invalid(tmp_path):
    log, frames = frames_log(tmp_path, ['guard', 'lint', 'mutation'])
    with pytest.raises(Invalid) as raised:
        outcomes(log, frames, 0)
    assert raised.value.args[0] == 'RECORD_INVALID'


def test_r20_frames_out_of_the_stage_order_are_record_invalid(tmp_path):
    log, frames = frames_log(tmp_path, ['guard', 'types', 'lint'])
    with pytest.raises(Invalid):
        outcomes(log, frames, 0)


def test_r23_a_complete_ten_stage_run_is_a_valid_success_and_seven_stages_are_not(tmp_path):
    log, frames = frames_log(tmp_path, FULL)
    counts, states, valid = outcomes(log, frames, 0)
    assert valid and states == {'python': 'completed', 'node': 'completed'} and counts['python']['passed'] == 4
    old = ['guard', 'lint', 'docs', 'client_catalog', 'node', 'database', 'python']
    log, frames = frames_log(tmp_path, old[:2])
    assert outcomes(log, frames, 0)[2] is False  # A success needs all ten stages; the recorder stays strict.


# --- R1-C1: the stage paths that end the check early ----------------------------------------------------

def controlled_main(monkeypatch, capfd, argv, *, node='/controlled/node', ready=True, file=None):
    """Run ``checks.main`` with the guard, the stage children and the node version controlled.

    Unlike ``recorded_main`` it can remove ``node``, make the database unavailable or move ``tools/check.py``.
    Returns the exit code, the stages that started and the captured standard error.
    """
    calls = []
    monkeypatch.setenv('SMI_CHECK_BASE', 'previous')
    which = shutil.which
    with monkeypatch.context() as patch:
        patch.setattr(checks, 'inspect', lambda *args: SimpleNamespace(base='b', head='h', violations=[], exit_code=0))
        patch.setattr(checks.Runner, 'run', lambda self, stage, command, *, cwd: calls.append(stage) or 0)
        patch.setattr(checks.shutil, 'which', lambda name: node if name == 'node' else which(name))
        patch.setattr(checks.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(stdout=b'v25.2.1'))
        patch.setattr(checks, 'database_ready', lambda: ready)
        if file is not None:
            patch.setattr(checks, '__file__', str(file))
        code = checks.main(argv)
    return code, calls, capfd.readouterr().err


def test_changed_python_files_without_git_raises_oserror(monkeypatch, tmp_path):
    monkeypatch.setattr(checks.shutil, 'which', lambda name: None)
    with pytest.raises(OSError):
        checks.changed_python_files(tmp_path, 'HEAD')


def test_environment_removes_a_key_that_was_absent(monkeypatch):
    monkeypatch.delenv('H5_PROBE', raising=False)
    with checks._environment(H5_PROBE='x'):
        assert os.environ['H5_PROBE'] == 'x'
    assert 'H5_PROBE' not in os.environ


def test_a_failing_lint_stops_every_later_stage(monkeypatch):
    code, calls, _, database = recorded_main(monkeypatch, [], fail='lint')
    assert code == 2 and [stage for stage, _ in calls] == ['lint'] and database == []


def test_a_failing_client_catalog_stops_before_node(monkeypatch):
    code, calls, _, database = recorded_main(monkeypatch, [], fail='client_catalog')
    assert code == 2 and [stage for stage, _ in calls][-1] == 'client_catalog' and database == []


def test_a_missing_node_stops_the_check_with_its_message(monkeypatch, capfd):
    code, calls, err = controlled_main(monkeypatch, capfd, [], node=None)
    assert code == 1 and 'Node.js 22 or newer is required' in err
    assert calls == ['lint', 'types', 'imports', 'docs']


def test_missing_client_module_tests_stop_the_check(monkeypatch, capfd, tmp_path):
    (tmp_path / 'tools').mkdir()
    code, calls, err = controlled_main(monkeypatch, capfd, [], file=tmp_path / 'tools/check.py')
    assert code == 1 and 'Client module tests are missing.' in err
    assert calls == ['lint', 'types', 'imports', 'docs']


def test_an_unavailable_database_stops_before_the_python_stage(monkeypatch, capfd):
    code, calls, _ = controlled_main(monkeypatch, capfd, [], ready=False)
    assert code == 1 and calls == ['lint', 'types', 'imports', 'docs', 'client_catalog', 'node']


# --- AC5: ruff rule sets and baseline -------------------------------------------------------------------

def ruff_stdin(path: str, source: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, '-m', 'ruff', 'check', '--no-cache', '--stdin-filename', path, '-'], cwd=ROOT,
                          input=source, capture_output=True, text=True, timeout=SECONDS)


def test_ac5_the_rule_sets_and_one_baseline_entry_per_file_with_exact_codes():
    lint = PYPROJECT['tool']['ruff']['lint']
    assert lint['select'] == ['E9', 'F', 'B', 'S', 'UP', 'SIM', 'PERF']
    entries = lint['per-file-ignores']
    assert entries.pop('tests/**/*.py') == ['S101', 'S603']  # H5-C5: the one path-scoped test entry.
    assert all(not any(c in path for c in '*?[]') and (ROOT / path).is_file() for path in entries)
    assert all(codes == sorted(set(codes)) and all(re.fullmatch(r'[A-Z]+\d+', code) for code in codes) for codes in entries.values())
    result = subprocess.run([sys.executable, '-m', 'ruff', 'check', '--no-cache', 'src', 'tests', 'tools'], cwd=ROOT,
                            capture_output=True, text=True, timeout=SECONDS)
    assert result.returncode == 0, result.stdout[-2000:]


def test_r3_a_new_code_in_a_baselined_file_fails_and_its_removal_passes():
    entries = PYPROJECT['tool']['ruff']['lint']['per-file-ignores']
    path = next(path for path, codes in entries.items() if '*' not in path and not any(code.startswith('B') for code in codes))
    source = (ROOT / path).read_text()
    added = ruff_stdin(path, source + '\n\ndef h5_probe(values=[]):\n    return values\n')
    assert added.returncode == 1 and 'B006' in added.stdout
    assert ruff_stdin(path, source).returncode == 0


def test_r4_a_listed_code_in_its_file_passes_the_documented_coarse_limit():
    entries = PYPROJECT['tool']['ruff']['lint']['per-file-ignores']
    path = next(path for path, codes in entries.items() if path.startswith('src/') and 'S608' in codes)
    probe = '\n\ndef h5_probe(table):\n    return f"SELECT id FROM {table} WHERE id = 1"\n'
    assert ruff_stdin(path, (ROOT / path).read_text() + probe).returncode == 0
    assert 'src/h5_new_module.py' not in entries
    unlisted = ruff_stdin('src/h5_new_module.py', probe)
    assert unlisted.returncode == 1 and 'S608' in unlisted.stdout


def test_r11_an_entry_for_a_missing_file_is_ignored_by_ruff_and_by_the_docs_check(tmp_path):
    (tmp_path / 'src').mkdir()
    (tmp_path / 'src/ok.py').write_text('VALUE = 1\n')
    (tmp_path / 'pyproject.toml').write_text('[tool.ruff.lint]\nselect = ["F", "S"]\n\n[tool.ruff.lint.per-file-ignores]\n'
                                             '"src/missing.py" = ["S101"]\n')
    result = subprocess.run([sys.executable, '-m', 'ruff', 'check', '--no-cache', 'src'], cwd=tmp_path,
                            capture_output=True, text=True, timeout=SECONDS)
    assert result.returncode == 0, result.stdout
    assert 'pyproject.toml' not in freshness.checked_documents(freshness.read_listing(ROOT))


# --- AC6: mypy on changed files ---------------------------------------------------------------------------

def test_r45_an_untracked_file_with_a_type_error_fails_the_types_stage(tmp_path):
    repo = Repo(tmp_path / 'repo', {'src/pkg/__init__.py': '', 'tools/keep.py': 'VALUE: int = 1\n'})
    repo.write('tools/h5_probe.py', 'value: int = "bad"\n')
    assert checks.changed_python_files(repo.path, repo.base) == ['tools/h5_probe.py']
    result = types_run(repo.path, repo.base)
    assert result.returncode == 1 and 'mypy 2.4.1: 1 changed Python files' in result.stdout
    assert 'tools/h5_probe.py:1: error' in result.stdout


def test_r46_a_deleted_file_is_left_out_and_no_file_passes_with_zero(tmp_path):
    repo = Repo(tmp_path / 'repo', {'tools/benchmark_retrieval.py': 'VALUE = 1\n', 'README.md': 'base\n'})
    repo.write('tools/benchmark_retrieval.py', None)
    assert checks.changed_python_files(repo.path, repo.base) == []
    result = types_run(repo.path, repo.base)
    assert result.returncode == 0 and result.stdout.strip() == 'mypy 2.4.1: 0 changed Python files'


def test_r6_a_docs_only_change_checks_no_file_and_no_line(tmp_path):
    repo = Repo(tmp_path / 'repo', {'README.md': 'base\n', 'src/m.py': 'VALUE = 1\n'})
    repo.write('README.md', 'changed\n')
    result = types_run(repo.path, repo.base)
    assert result.returncode == 0 and '0 changed Python files' in result.stdout
    coverage = coverage_run(repo.path, cobertura(tmp_path / 'coverage.xml', {'src/m.py': [1]}), repo.base)
    assert coverage.returncode == 0, coverage.stdout + coverage.stderr


def test_r8_tests_are_not_changed_files_and_coverage_measures_only_src_and_tools(tmp_path):
    repo = Repo(tmp_path / 'repo', {'tests/test_a.py': 'def test_a():\n    pass\n', 'src/m.py': 'VALUE = 1\n'})
    repo.write('tests/test_a.py', 'def test_a():\n    value: int = "bad"\n')
    repo.write('tests/test_new.py', 'X = 1\n')
    assert checks.changed_python_files(repo.path, repo.base) == []
    assert PYPROJECT['tool']['coverage']['run']['source'] == ['src', 'tools']


def test_r13_a_base_that_is_not_an_ancestor_is_compared_directly(tmp_path):
    repo = Repo(tmp_path / 'repo', {'src/side.py': 'VALUE = 1\n', 'src/main.py': 'VALUE = 1\n'})
    root = repo.base
    git = shutil.which('git')
    subprocess.run([git, '-C', str(repo.path), 'checkout', '-qb', 'side'], check=True)
    repo.write('src/side.py', 'VALUE = 2\n')
    side = repo.commit()
    subprocess.run([git, '-C', str(repo.path), 'checkout', '-q', root], check=True)
    repo.write('src/main.py', 'VALUE = 3\n')
    repo.commit()
    # A merge-base diff (side...HEAD) would show only main.py; the direct diff also shows side.py.
    assert checks.changed_python_files(repo.path, side) == ['src/main.py', 'src/side.py']
    assert '--diff-range-notation=..' in checks.coverage_command(tmp_path / 'c.xml', side)


def test_r10_an_unknown_mypy_option_fails_the_types_stage_with_its_message(tmp_path):
    repo = Repo(tmp_path / 'repo', {'pyproject.toml': '[tool.mypy]\nno_such_option = true\n', 'src/m.py': 'VALUE = 1\n'})
    repo.write('src/m.py', 'VALUE: int = 2\n')
    result = types_run(repo.path, repo.base)
    assert result.returncode == 2 and 'Unrecognized option: no_such_option' in result.stderr


@pytest.mark.parametrize(('line', 'message'), [('follow_imports = "bogus"', 'invalid choice'),
                                              ('ignore_missing_imports = "maybe"', 'Not a boolean')])
def test_r10_an_invalid_mypy_option_value_fails_the_types_stage(tmp_path, line, message):
    """R1-C4: any mypy configuration diagnostic fails the stage with exit 2 and keeps mypy's message."""
    repo = Repo(tmp_path / 'repo', {'pyproject.toml': '[tool.mypy]\n' + line + '\n', 'src/m.py': 'VALUE = 1\n'})
    repo.write('src/m.py', 'VALUE: int = 2\n')
    result = types_run(repo.path, repo.base)
    assert result.returncode == 2 and message in result.stderr, result.stdout + result.stderr


def test_ac6_the_mypy_configuration_is_the_contract_configuration():
    mypy = PYPROJECT['tool']['mypy']
    assert (mypy['follow_imports'], mypy['ignore_missing_imports']) == ('silent', True)


# --- AC8: changed-line coverage -------------------------------------------------------------------------

@pytest.mark.parametrize(('covered', 'code'), [(899, 1), (900, 0)])
def test_r5_the_threshold_is_ninety_percent_of_the_changed_lines(tmp_path, covered, code):
    repo = Repo(tmp_path / 'repo', {'README.md': 'base\n'})
    repo.write('src/m.py', ''.join(f'v{n} = {n}\n' for n in range(1000)))
    repo.commit()
    xml = cobertura(tmp_path / 'coverage.xml', {'src/m.py': [1] * covered + [0] * (1000 - covered)})
    result = coverage_run(repo.path, xml, repo.base)
    assert result.returncode == code, result.stdout + result.stderr
    assert f'{covered / 10:.2f}%' in result.stdout or f'{covered / 10:.1f}%' in result.stdout


def test_ac8_coverage_configuration_counts_subprocesses_and_skips_static(monkeypatch):
    run = PYPROJECT['tool']['coverage']['run']
    assert run['patch'] == ['subprocess'] and run['relative_files'] is True
    assert checks.COVERAGE_FAIL_UNDER == 90
    _, calls, _, _ = recorded_main(monkeypatch, ['--static'])
    assert all('--cov' not in command for _, command in calls)


def test_r12_the_coverage_report_is_written_in_the_run_directory_not_the_tree(tmp_path):
    command = checks.pytest_command(ROOT, tmp_path / 'run' / 'coverage.xml')
    assert '--cov' in command and f'--cov-report=xml:{tmp_path / "run" / "coverage.xml"}' in command
    assert '-p' in checks.pytest_command(tmp_path, tmp_path / 'c.xml') and 'worker_databases' not in checks.pytest_command(
        tmp_path, tmp_path / 'c.xml')  # A checked tree without the plugin file (a synthetic repository) does not load it.
    assert not (ROOT / 'coverage.xml').exists() and not (ROOT / '.coverage').exists()


# --- AC7: import contracts --------------------------------------------------------------------------------

def lint_imports(copy: Path) -> subprocess.CompletedProcess:
    env = {**os.environ, 'PYTHONPATH': str(copy / 'src')}
    return subprocess.run(checks.imports_command(), cwd=copy, env=env, capture_output=True, text=True, timeout=SECONDS)


def copy_sources(root: Path, target: Path) -> None:
    """Copy ``root``'s ``src/`` and ``pyproject.toml`` to ``target`` for the import-contract rows.

    File contents are copied without their modes, and every copied path gets the owner's write bit, so a copy
    from a read-only review reader can be changed by the tests.
    """
    shutil.copytree(root / 'src', target / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'),
                    copy_function=shutil.copyfile)
    shutil.copyfile(root / 'pyproject.toml', target / 'pyproject.toml')
    for path in [target, *target.rglob('*')]:
        path.chmod(path.stat().st_mode | stat.S_IWUSR)


@pytest.fixture
def source_copy(tmp_path):
    copy = tmp_path / 'copy'
    copy_sources(ROOT, copy)
    return copy


def append(copy: Path, module: str, text: str) -> None:
    path = copy / 'src' / module
    path.write_text(path.read_text() + '\n' + text + '\n')


def test_source_copy_is_writable_from_a_read_only_tree(tmp_path):
    """R1-C2: a review reader's tree is read-only; the copy must still be owner-writable."""
    source, target = tmp_path / 'reader', tmp_path / 'copy'
    (source / 'src/pkg').mkdir(parents=True)
    (source / 'src/pkg/m.py').write_text('VALUE = 1\n')
    (source / 'pyproject.toml').write_text('[project]\nname = "probe"\n')
    files, directories = [source / 'src/pkg/m.py', source / 'pyproject.toml'], [source / 'src/pkg', source / 'src', source]
    for path in files:
        path.chmod(0o444)
    for path in directories:
        path.chmod(0o555)
    try:
        copy_sources(source, target)
        assert os.access(target / 'src/pkg/m.py', os.W_OK) and os.access(target / 'pyproject.toml', os.W_OK)
        append(target, 'pkg/m.py', 'ADDED = 2')
        assert (target / 'src/pkg/m.py').read_text().endswith('ADDED = 2\n')
    finally:
        for path in [*directories, *(p for p in (target, target / 'src', target / 'src/pkg') if p.exists())]:
            path.chmod(0o755)
        for path in [*files, *(p for p in (target / 'src/pkg/m.py', target / 'pyproject.toml') if p.exists())]:
            path.chmod(0o644)


def broken(result: subprocess.CompletedProcess) -> list[str]:
    return re.findall(r'^(I\d+) .*?BROKEN\b', result.stdout, flags=re.MULTILINE)


def test_ac7_the_real_tree_keeps_all_eleven_contracts(source_copy):
    contracts = PYPROJECT['tool']['importlinter']['contracts']
    assert [contract['name'].split()[0] for contract in contracts] == [f'I{n}' for n in range(1, 12)]
    assert PYPROJECT['tool']['importlinter']['exclude_type_checking_imports'] is True
    result = lint_imports(source_copy)
    assert result.returncode == 0 and 'Contracts: 11 kept, 0 broken.' in result.stdout, result.stdout[-3000:]


def test_r37_an_import_that_breaks_a_contract_fails_and_names_it(source_copy):
    append(source_copy, 'smi_costs/codes.py', 'import smi_tasks')
    result = lint_imports(source_copy)
    assert result.returncode == 1 and broken(result)[0] == 'I1'  # I2 and I3 also break: they import accounting.


@pytest.mark.parametrize(('module', 'target', 'expected'), [
    ('smi_monitoring/store.py', 'smi_campaigns.responses', []), ('smi_monitoring/store.py', 'smi_campaigns.store', ['I5']),
    ('smi_monitoring/__init__.py', 'smi_campaigns.responses', []),  # R1-C5: the package module too.
    ('smi_monitoring/__init__.py', 'smi_campaigns.store', ['I5'])])
def test_r38_monitoring_may_import_only_the_shared_responses_transport(source_copy, module, target, expected):
    append(source_copy, module, f'import {target}')
    result = lint_imports(source_copy)
    assert broken(result) == expected and result.returncode == (1 if expected else 0)


def test_r47_ingestion_to_monitoring_checks_direct_imports_only(source_copy):
    assert lint_imports(source_copy).returncode == 0  # The cli -> runtime -> monitoring chain exists and passes.
    append(source_copy, 'smi_ingestion/evidence.py', 'from smi_monitoring.recent import codes as _h5_codes')
    result = lint_imports(source_copy)
    assert result.returncode == 1 and broken(result) == ['I9']


@pytest.mark.parametrize(('target', 'expected'), [('smi_review.configuration.simulation', []),
                                                  ('smi_review.configuration.settings', ['I10']),
                                                  ('smi_review.configuration.entrypoints', ['I10'])])
def test_r48_review_app_must_not_import_the_parser_or_cli_adapters(source_copy, target, expected):
    append(source_copy, 'smi_review/app.py', f'import {target}')
    result = lint_imports(source_copy)
    assert broken(result) == expected and result.returncode == (1 if expected else 0)


@pytest.mark.parametrize(('text', 'expected'), [
    ('from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from smi_tasks.store import AcquisitionTasks', []),
    ('from smi_tasks.store import AcquisitionTasks', ['I11'])])
def test_r49_schedules_may_import_task_modules_for_type_checking_only(source_copy, text, expected):
    append(source_copy, 'smi_tasks/schedules/allowance.py', text)
    result = lint_imports(source_copy)
    assert broken(result) == expected and result.returncode == (1 if expected else 0)


def test_r10_an_unknown_module_in_the_import_contracts_fails_the_imports_stage(source_copy):
    text = (source_copy / 'pyproject.toml').read_text()
    (source_copy / 'pyproject.toml').write_text(text.replace('source_modules = ["smi_costs"]\n',
                                                             'source_modules = ["smi_costs_h5_missing"]\n', 1))
    result = lint_imports(source_copy)
    assert result.returncode == 1 and "smi_costs_h5_missing" in result.stdout + result.stderr


# --- AC9, AC10: scans, locked tools, versions ------------------------------------------------------------

def test_r39_ci_audits_the_lock_in_a_separate_step_before_the_shared_check():
    workflow = (ROOT / '.github/workflows/checks.yml').read_text()
    audit = workflow.index('- name: Audit locked Python dependencies')
    shared = workflow.index('- name: Select comparison and run checks')
    step = workflow[audit:shared]
    assert audit < shared and 'timeout-minutes: 30' in workflow
    assert 'uv export --locked --no-emit-project --format requirements-txt' in step
    assert 'uv run --locked pip-audit --disable-pip --require-hashes --requirement' in step
    assert 'SMI_CHECK_BASE="$comparison" uv run --locked python tools/check.py' in workflow[shared:]


def test_r40_the_shared_check_and_the_recorder_run_no_audit(monkeypatch):
    sources = [ROOT / 'tools/check.py', ROOT / 'tools/check_record.py', *sorted((ROOT / 'tools/h1').glob('*.py'))]
    assert not any(re.search(r'pip[-_]audit', path.read_text()) for path in sources)
    _, calls, _, _ = recorded_main(monkeypatch, [])
    assert not any('audit' in ' '.join(command) for _, command in calls)


def test_r33_r34_every_new_tool_is_an_exact_locked_dev_dependency():
    lock = tomllib.loads((ROOT / 'uv.lock').read_text())
    locked = {package['name']: package['version'] for package in lock['package']}
    declared = PYPROJECT['dependency-groups']['dev']
    for name, version in TOOLS.items():
        assert f'{name}=={version}' in declared and locked[name] == version
        assert importlib.metadata.version(name) == version


def test_r31_each_tool_stage_prints_its_locked_version_once(tmp_path):
    repo = Repo(tmp_path / 'repo', {'README.md': 'base\n'})
    types = types_run(repo.path, repo.base)
    imports = subprocess.run(checks.imports_command(), cwd=ROOT, capture_output=True, text=True, timeout=SECONDS)
    coverage = coverage_run(repo.path, tmp_path / 'missing.xml', repo.base)
    assert types.stdout.count('mypy 2.4.1') == 1
    assert imports.stdout.count('import-linter 2.17') == 1
    assert coverage.stdout.splitlines()[0] == 'diff-cover 11.0.4'


# --- AC12: documentation ----------------------------------------------------------------------------------

DEVELOPMENT = (ROOT / 'docs/development.md').read_text()


def test_r17_the_docs_name_each_command_configuration_and_failure_rule():
    for item in ('tools/check.py --parallel', 'min(3, max(1, cpu_count // 4))', 'runs serially', '`tests/worker_databases.py`', 'CREATEDB', '[tool.ruff.lint.per-file-ignores]', '[tool.mypy]',
                 '0 changed Python files', '[tool.importlinter]', 'names the contract', '--fail-under=90',
                 '--diff-range-notation=..', 'pip-audit --disable-pip --require-hashes', 'gitleaks', 'Known limit'):
        assert item in DEVELOPMENT, item


def test_r18_the_docs_show_the_configured_values():
    select = PYPROJECT['tool']['ruff']['lint']['select']
    assert 'selects the rule sets ' + ', '.join(f'`{code}`' for code in select[:-1]) + f' and `{select[-1]}`' in DEVELOPMENT
    listed = re.findall(r'^\d+\. ((?:`\w+`(?:, | and )?)+):', DEVELOPMENT, flags=re.MULTILINE)
    assert [stage for item in listed for stage in re.findall(r'`(\w+)`', item)] == list(STAGES)
    assert f'Below {checks.COVERAGE_FAIL_UNDER} %' in DEVELOPMENT
    assert all(f'| I{n} |' in DEVELOPMENT for n in range(1, 12))


def test_r19_old_sentences_are_rescoped():
    runtime = (ROOT / 'src/smi_runtime/AGENTS.md').read_text()
    assert 'this package imports no review code.' not in runtime and 'except that the `smi_runtime.cli` entry point' in runtime
    assert 'It runs all collectable pytest tests with short tracebacks.' not in DEVELOPMENT
    assert 'Thus suite processes that run in parallel can interfere.' not in DEVELOPMENT
    for path in ('tools/AGENTS.md', 'tools/h1/AGENTS.md'):
        assert '`types`, `imports`' in (ROOT / path).read_text(), path


def test_r19_docs_state_the_current_check_and_options():
    """R1-C6: no stale stage list or tool list; the synopsis names --parallel; the --static sentence is whole."""
    guide = (ROOT / 'docs/user-guide.md').read_text()
    assert 'Ruff lint for correctness and syntax' not in guide
    assert 'The development tools add pytest and Ruff.' not in guide
    development = (ROOT / 'docs/development.md').read_text()
    assert '[--static] [--parallel]' in development
    line = next(text for text in development.splitlines() if 'tools/check.py --static`' in text)
    if '`--parallel`' in line:
        after = line[line.index('`--parallel`'):].split('. ', 1)[1] if '. ' in line[line.index('`--parallel`'):] else ''
        assert not after.startswith('It does not run'), line


def test_r12_the_documented_python_stage_command_keeps_coverage_out_of_the_tree():
    """R1-C8: the printed stage command sets COVERAGE_FILE outside the tree (.gitignore stays unchanged)."""
    blocks = re.findall(r'```bash\n(.*?)```', (ROOT / 'docs/development.md').read_text(), flags=re.DOTALL)
    block = next(block for block in blocks if '-p worker_databases' in block)
    match = re.search(r'COVERAGE_FILE="\$\(mktemp -d\)/\.coverage"\s+uv run --locked pytest', block)
    assert match, block
