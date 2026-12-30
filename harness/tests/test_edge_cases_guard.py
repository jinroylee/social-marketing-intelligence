"""Edge-case catalog class C3 (hostile-input) for the guard: its arguments and its repository paths."""

import argparse
import subprocess
import sys
from pathlib import PurePosixPath

import pytest

from h1_support import ROOT, Repo
from edge_cases import hostile, run_property
from harness.tools.h1.git_inputs import _path

GUARD = ROOT / 'harness' / 'tools' / 'check_test_integrity.py'
ABBREVIATION_LINE = '"<arguments>":1: INPUT_INVALID: Use complete documented flags and valid commits.'


def guard_launch(cwd):
    def launch(argv):
        child = subprocess.run([sys.executable, str(GUARD), *argv], cwd=cwd, capture_output=True, text=True, timeout=120)
        return child.returncode, child.stdout + child.stderr
    return launch


class _AbbreviatingParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def abbreviating_guard(argv):
    """Wrong: the guard parser with argparse prefix matching left on."""
    parser = _AbbreviatingParser(allow_abbrev=True)
    for flag in hostile.GUARD_FLAGS:
        parser.add_argument(flag)
    try:
        parser.parse_args(argv)
    except ValueError:
        return 2, ABBREVIATION_LINE
    return 0, ''


def abbreviation_refused(launch, argv):
    code, output = launch(argv)
    assert code == 2, argv
    assert ABBREVIATION_LINE in output.splitlines(), argv


def test_e19_abbreviated_flags_are_refused(tmp_path):
    repo = Repo(tmp_path / 'repo')
    run_property(hostile.abbreviations(), abbreviation_refused, guard_launch(repo.path))


def test_e19_near_miss_abbreviating_parser():
    with pytest.raises(AssertionError):
        run_property(hostile.abbreviations(), abbreviation_refused, abbreviating_guard)


@pytest.mark.parametrize('argv', [['--rep', '.'], ['--approval', 'x'], ['--approval-r', 'x']])
def test_e19_fixed_prefixes(tmp_path, argv):
    repo = Repo(tmp_path / 'repo')
    abbreviation_refused(guard_launch(repo.path), ['--base', 'HEAD', '--head', 'HEAD', *argv])


def test_e19_fixed_control_complete_flags(tmp_path):
    repo = Repo(tmp_path / 'repo')
    code, _ = guard_launch(repo.path)(['--base', 'HEAD', '--head', 'HEAD'])
    assert code == 0


def no_dot_dot_check(path):
    """Wrong: the path check without the '.', '..' and empty part rule."""
    return bool(path) and not path.startswith('/') and not any(c in path for c in '*?[]\x00') and path[1:2] != ':'


def lexical_path(check, case):
    path, valid = case
    assert bool(check(path)) is valid, path


def test_e21_hostile_paths():
    run_property(hostile.hostile_paths(), lexical_path, _path)


def test_e21_near_miss_without_dot_dot():
    with pytest.raises(AssertionError):
        run_property(hostile.hostile_paths(), lexical_path, no_dot_dot_check)


@pytest.mark.parametrize('path', ['../a', 'a/../b', '/a', 'C:a', 'a*', 'a?', '[a]', 'a\x00', './a', 'a/./b', ''])
def test_e21_fixed_refused(path):
    assert not _path(path)


@pytest.mark.parametrize('path', ['a/b', 'é/x', 'a' * 300 + '/' + 'b' * 300])
def test_e21_fixed_accepted(path):
    assert _path(path) is True


@pytest.mark.parametrize('path', ['café/x', '한국/x', 'a.b/x', '.git/x', 'a b/x', '~/x'])
def test_e21_fixed_names_outside_generated_alphabet(path):
    assert _path(path) is True


@pytest.mark.parametrize('path', ['A/B', 'é/x', '..\\a'])
def test_e21_fixed_aliases_kl11(path):
    assert _path(path) is True


def normalizing_path(path):
    """Wrong: the path is normalized before it is checked."""
    return _path(PurePosixPath(path).as_posix())


def near_miss_refused(check, case):
    valid, near = case
    assert check(valid) is True, valid
    assert not check(near), near


def test_e25_near_miss_paths_refused():
    run_property(hostile.near_miss_paths(), near_miss_refused, _path)


def test_e25_near_miss_normalized():
    with pytest.raises(AssertionError):
        run_property(hostile.near_miss_paths(), near_miss_refused, normalizing_path)


@pytest.mark.parametrize('path', ['a/b/', 'a//b', './a/b', 'a/b/.', 'a/b*'])
def test_e25_fixed_near_misses(path):
    assert _path('a/b') is True
    assert not _path(path)
