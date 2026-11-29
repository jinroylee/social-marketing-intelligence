"""H4 library contract: registry, profile, storage, metamorphic helpers, instructions and docs section."""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
from hypothesis import settings
from hypothesis.configuration import storage_directory

import edge_cases
from edge_cases import CATALOG_ROWS, NotApplicable, profile
from edge_cases.metamorphic import assert_cap_after_filter, assert_never_adds
from h1_support import ROOT, Repo

PROFILE_VALUES = {'max_examples': 100, 'deadline': None, 'derandomize': True, 'database': None, 'print_blob': True,
                  'report_multiple_bugs': False}
CATALOG_IDS = {f'C1.{n}' for n in range(1, 9)} | {f'C2.{n}' for n in range(1, 9)} | {f'C3.{n}' for n in range(1, 10)}
SECTION = '## Hypothesis strategy library'


# AC4

def test_ac4_catalog_rows_key_set():
    assert set(CATALOG_ROWS) == CATALOG_IDS
    assert len(CATALOG_ROWS) == 25


def test_ac4_catalog_row_values():
    not_applicable = {key for key, value in CATALOG_ROWS.items() if isinstance(value, NotApplicable)}
    assert not_applicable == {'C3.8'}
    assert len(CATALOG_ROWS['C3.8'].reason.split()) <= 12
    for key, value in CATALOG_ROWS.items():
        if key not in not_applicable:
            assert callable(value), key
            assert value.__module__.startswith('edge_cases.'), (key, value.__module__)


# AC2, E27

def test_ac2_profile_is_loaded():
    current = settings.default
    for name, value in PROFILE_VALUES.items():
        assert getattr(current, name) == value, name
    registered = settings.get_profile(profile.PROFILE)
    assert profile.PROFILE == 'smi-check'
    for name, value in PROFILE_VALUES.items():
        assert getattr(registered, name) == value, name


def test_ac2_storage_is_a_temporary_directory_outside_the_repository():
    home = Path(storage_directory('h4', intent_to_write=False).home_directory).resolve()
    assert home == Path(profile.STORAGE).resolve()
    assert home.is_relative_to(Path(tempfile.gettempdir()).resolve())
    assert not home.is_relative_to(ROOT.resolve())


# E31 (C6.2), AC3

def test_e31_import_creates_no_repository_directory():
    assert not (ROOT / '.hypothesis').exists()
    assert not (ROOT / 'tests' / '.hypothesis').exists()
    assert not (Path.cwd() / '.hypothesis').exists()


# AC5

def test_ac5_never_adds_names_extra_items():
    assert assert_never_adds(['a', 'b'], ['a']) == ['a']
    with pytest.raises(AssertionError, match=r"\['c'\]"):
        assert_never_adds(['a', 'b'], ['a', 'c'])
    with pytest.raises(AssertionError, match='empty'):
        assert_never_adds([], [])


def test_ac5_cap_after_filter_names_missing_and_extra_items():
    items = [0, 1, 2, 3, 4]
    assert assert_cap_after_filter([2, 3], items, lambda n: n >= 2, 2) == []
    with pytest.raises(AssertionError, match=r"missing \[3\], extra \[0\]"):
        assert_cap_after_filter([2, 0], items, lambda n: n >= 2, 2)
    with pytest.raises(AssertionError, match='missing'):
        assert_cap_after_filter([3, 2], items, lambda n: n >= 2, 2)
    with pytest.raises(AssertionError, match='keeps no item'):
        assert_cap_after_filter([], items, lambda n: n > 9, 2)


# AC9

def test_ac9_instructions_symlink():
    directory = Path(edge_cases.__file__).parent
    assert (directory / 'AGENTS.md').is_file()
    assert (directory / 'CLAUDE.md').is_symlink()
    assert os.readlink(directory / 'CLAUDE.md') == 'AGENTS.md'


# E26, E27 (C4.1, C4.2)

def section_text(root=ROOT):
    text = (root / 'docs' / 'development.md').read_text(encoding='utf-8')
    start = text.index(SECTION + '\n')
    end = text.find('\n## ', start + len(SECTION))
    return text[start:end]


def test_e26_docs_section_items():
    section = section_text()
    for item in ('`tests/edge_cases/`', '`edge_cases.<module>.<name>`', 'Input column', 'catalog row ID',
                 'temporary directory outside the repository', 'uv run --locked pytest <node_id>', '@reproduce_failure'):
        assert item in section, item


def test_e27_docs_profile_values_equal_the_profile():
    section = section_text()
    for name, value in PROFILE_VALUES.items():
        assert f'`{name}={value}`' in section, name
        assert getattr(settings.get_profile('smi-check'), name) == value, name


def reproduction_text():
    section = section_text()
    return section[section.index('### Reproduce a failing example'):]


def test_e26_reproduction_step_names_run_property():
    text = reproduction_text()
    assert 'run_property' in text
    assert 'as a decorator on the test function' not in text


def test_e26_reproduction_names_collection_limit():
    section = section_text()
    assert 'each run generates the same examples' not in section
    assert 'runs the same examples again and gets the same failure' not in section
    assert 'same collected test files' in section

# E29 (C4.4)

def e29_violations(root):
    pattern = 'hypothesis\\|property-based\\|property based\\|generated input\\|metamorphic'
    git = shutil.which('git')
    assert git
    output = subprocess.run([git, 'grep', '-n', '-i', pattern, '--', 'docs', '*AGENTS.md'], cwd=root,
                            capture_output=True, text=True, check=True).stdout
    text = (root / 'docs' / 'development.md').read_text(encoding='utf-8')
    first = text[:text.index(SECTION + '\n')].count('\n') + 1
    last = first + section_text(root).count('\n')
    hits = [re.match(r'([^:]+):(\d+):', line) for line in output.splitlines()]
    if not hits:
        return [('no hit', 0)]
    violations = []
    for hit in hits:
        assert hit is not None
        path, number = hit.group(1), int(hit.group(2))
        if not (path == 'tests/edge_cases/AGENTS.md' or (path == 'docs/development.md' and first <= number <= last)):
            violations.append((path, number))
    return violations


def test_e29_absence_phrases_only_in_new_section_and_library_instructions():
    assert e29_violations(ROOT) == []


def test_e29_owner_agents_mention_is_outside_scope(tmp_path):
    files = {name: (ROOT / name).read_text(encoding='utf-8') for name in ('docs/development.md', 'tests/edge_cases/AGENTS.md')}
    files['src/owner/AGENTS.md'] = 'Owner rules.\nUse the Hypothesis strategies of tests/edge_cases for generated input.\n'
    files['docs/owner.md'] = 'A later ticket adds metamorphic tests for this owner.\n'
    repo = Repo(tmp_path / 'repo', files)
    assert (repo.path / 'docs/development.md').is_file()
    assert e29_violations(repo.path) == []
