"""H4 catalog class C3 (hostile-input): JSON bytes, guard argv, paths, documents, sizes and stored policy text."""

import argparse
import json
import subprocess
import sys
from pathlib import PurePosixPath

import pytest

from edge_cases import hostile, run_property
from h1_support import ROOT, Repo
from smi_ingestion.contracts import SourcePolicy
from smi_ingestion.evidence import _policy_json, readable_policy
from smi_review.configuration.settings import ConfigurationError, PilotConfig
from tools.h1.common import FILE_LIMIT, Invalid, strict_json
from tools.h1.git_inputs import _path

GUARD = ROOT / 'tools' / 'check_test_integrity.py'
ABBREVIATION_LINE = '"<arguments>":1: INPUT_INVALID: Use complete documented flags and valid commits.'
POLICY = json.dumps(_policy_json(SourcePolicy('c', True, True, True)))


def refused(decode, data):
    try:
        decode(data)
    except Invalid:
        return True
    return False


def plain_json(data):
    """Wrong: json.loads without the depth, key and number rules of strict JSON."""
    return json.loads(data.decode('utf-8'))


# E18 (C3.1)

def depth_limit(decode, case):
    data, depth = case
    if depth <= hostile.JSON_DEPTH_LIMIT:
        assert decode(data) == hostile.nested(depth), depth
    else:
        assert refused(decode, data), depth


def test_e18_depth_limit():
    run_property(hostile.deep_json(), depth_limit, strict_json)


def test_e18_near_miss_plain_json():
    with pytest.raises(AssertionError):
        run_property(hostile.deep_json(), depth_limit, plain_json)


def test_e18_fixed_depths():
    assert strict_json(b'[' * 64 + b']' * 64) == hostile.nested(64)
    with pytest.raises(Invalid) as error:
        strict_json(b'[' * 65 + b']' * 65)
    assert error.value.rule == 'INPUT_INVALID'
    for depth in (5000, 10000):
        assert readable_policy(POLICY.replace('true', '[' * depth + ']' * depth, 1)) is None


# E19 and E35 (C3.2, C7.3, C7.5)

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


# E20 (C3.3)

def decode_ints_as_float(data):
    """Wrong: integers are decoded as floats, so there is no digit bound."""
    return json.loads(data.decode('utf-8'), parse_int=float)


def digit_bound(decode, case):
    data, digits, negative = case
    if digits <= hostile.INTEGER_DIGIT_LIMIT:
        assert decode(data) == (-1 if negative else 1) * 10 ** (digits - 1), digits
    else:
        assert refused(decode, data), (digits, negative)


def test_e20_integer_digit_bound():
    run_property(hostile.huge_integers(), digit_bound, strict_json)


def test_e20_near_miss_float_integers():
    with pytest.raises(AssertionError):
        run_property(hostile.huge_integers(), digit_bound, decode_ints_as_float)


def test_e20_fixed_strict_json_numbers():
    assert strict_json(b'1' + b'0' * 4299) == 10**4299
    for data in (b'1' + b'0' * 4300, b'-1' + b'0' * 4299, b'1e400', b'NaN'):
        assert refused(strict_json, data), data[:8]


@pytest.mark.parametrize('value', ['1' + '0' * 4999, '-1' + '0' * 4999, '1' + '0' * 400, '-1' + '0' * 400, '1e400'])
def test_e20_fixed_policy_numbers(value):
    assert readable_policy(POLICY.replace('true', value, 1)) is None


# E21 (C3.4)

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


# E22 (C3.5)

def duplicate_refused(decode, case):
    data, duplicate = case
    assert refused(decode, data) is duplicate, data


def test_e22_duplicate_keys_refused():
    run_property(hostile.malformed_documents(), duplicate_refused, strict_json)


def test_e22_near_miss_plain_json():
    with pytest.raises(AssertionError):
        run_property(hostile.malformed_documents(), duplicate_refused, plain_json)


def test_e22_fixed_json_documents():
    for data in (b'', b'{"a":1,"a":2}', b'\xef\xbb\xbf{}'):
        assert refused(strict_json, data), data


@pytest.mark.parametrize(('data', 'code', 'prerequisite'), [
    (b'', 'unsupported_version', None), (b'version = 1\nversion = 1\n', 'configuration_unreadable', None),
    (b'version = "1"\n', 'unsupported_version', None), (b'version = 1\n[review]\nport = "x"\n', 'invalid_bound', 'review.port')])
def test_e22_fixed_toml_documents(tmp_path, data, code, prerequisite):
    path = tmp_path / 'pilot.toml'
    path.write_bytes(data)
    with pytest.raises(ConfigurationError) as error:
        PilotConfig.load(path)
    assert error.value.code == code
    if prerequisite:
        assert error.value.prerequisite == prerequisite


# E23 (C3.6)

def product_size_check(tmp_path):
    def accepts(case):
        size, limit = case
        if limit == hostile.JSON_FILE_LIMIT:
            return not refused(strict_json, b' ' * (size - 2) + b'{}')
        path = tmp_path / 'pilot.toml'
        line = b'version = 1\n'
        path.write_bytes(line + b'#' + b'x' * (size - len(line) - 2) + b'\n')
        try:
            PilotConfig.load(path)
        except ConfigurationError as error:
            assert error.code == 'configuration_too_large', error.code
            return False
        return True
    return accepts


def refuses_at_limit(case):
    """Wrong: an input of exactly the limit is refused."""
    size, limit = case
    return size < limit


def size_bound(accepts, case):
    size, limit = case
    assert accepts(case) is (size <= limit), case


def test_e23_size_limits(tmp_path):
    run_property(hostile.oversized_input(), size_bound, product_size_check(tmp_path))


def test_e23_near_miss_refuses_at_limit():
    with pytest.raises(AssertionError):
        run_property(hostile.oversized_input(), size_bound, refuses_at_limit)


def test_e23_fixed_limits(tmp_path):
    assert hostile.JSON_FILE_LIMIT == FILE_LIMIT == 8388608
    assert strict_json(b' ' * (FILE_LIMIT - 2) + b'{}') == {}
    assert refused(strict_json, b' ' * (FILE_LIMIT - 1) + b'{}')
    accepts = product_size_check(tmp_path)
    assert accepts((65536, hostile.CONFIG_FILE_LIMIT)) is True
    assert accepts((65537, hostile.CONFIG_FILE_LIMIT)) is False


# E24 (C3.7, pure part; the PostgreSQL part is in test_edge_cases_database.py)

READABLE = {('context_id', name) for name in ('instant_late', 'instant_early', 'string')}
READABLE |= {(field, 'boolean') for field in ('can_process', 'can_retain', 'can_display', 'revoked')}


def coerces_flags(raw):
    """Wrong: the flags are coerced with bool() and the context with str(), without type checks."""
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        return None
    return SourcePolicy(str(data.get('context_id')), bool(data.get('can_process')), bool(data.get('can_retain')),
                        bool(data.get('can_display')), revoked=bool(data.get('revoked')))


def tamper_read(read, case):
    field, name, raw = case
    policy = read(raw)
    if (field, name) in READABLE:
        assert isinstance(policy, SourcePolicy), (field, name)
    else:
        assert policy is None, (field, name)


def test_e24_tampered_policy_is_unreadable():
    run_property(hostile.stored_json_tamper(), tamper_read, readable_policy)


def test_e24_near_miss_coerced_flags():
    with pytest.raises(AssertionError):
        run_property(hostile.stored_json_tamper(), tamper_read, coerces_flags)


def test_e24_fixed_every_field_and_value():
    cases = [(field, name) for field in hostile.POLICY_FIELDS for name in hostile.TAMPER_VALUES]
    assert len(cases) == 78
    for field, name in cases:
        document = POLICY.replace(f'"{field}": ' + json.dumps(json.loads(POLICY)[field]), f'"{field}": ' + hostile.TAMPER_VALUES[name])
        tamper_read(readable_policy, (field, name, document))


# E25 (C3.9)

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
