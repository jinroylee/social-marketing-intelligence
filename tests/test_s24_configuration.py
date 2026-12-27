"""S24 AC1 and AC2: the `[monitoring.semantic_shift]` table, its digest rule and the composed owners.

No test here opens a database connection: loading, composition and the application start are pure.
"""

import ast
import tomllib
from dataclasses import asdict
from pathlib import Path

import pytest

from smi_monitoring.semantic.shift import LIVE_PAGE, SemanticShiftDefinition
from smi_monitoring.semantic.shift.method import DEFINITION_BOUNDS
from smi_review.app import ReviewApp
from smi_review.configuration import ConfigurationError, PilotConfig, compose
from smi_runtime import codes as runtime_codes
from test_pilot_configuration import config_document, write_config

SHIFT = """[monitoring.semantic_shift]
minimum_resolved_posts = 5
maximum_unresolved_percent = 25
minimum_change_points = 20
maximum_language_difference_points = 10
"""
CONTROVERSY = """[monitoring.controversy]
minimum_concern_posts = 2
minimum_counterposition_posts = 2
"""
VOLUME = """[monitoring.volume]
minimum_baseline_posts = 2
minimum_increase_posts = 3
minimum_ratio = 2
"""
# Definition D of the contract as the four fields of the table.
D_FIELDS = {'minimum_resolved_posts': 5, 'maximum_unresolved_percent': 25, 'minimum_change_points': 20, 'maximum_language_difference_points': 10}
# The digests of these files at the ticket base b552ca93 (before S24), computed with
# `PilotConfig.from_document(tomllib.loads(text), base=Path('/smi-s24-digest')).digest` and that commit's `src/`.
BASE_DIGESTS = {
    'minimal': 'bcb723352115ef11dcbca993fb658cb617a3353d0866ed384c763512fdc38b40',
    'controversy': 'a74ff20b844dae33f0913b119725cbdd02a1aa9bafe5136caec648f42cbec9c6',
    'volume_controversy': '776b0886ddb779402684ab3f85916010f99598ea524a9c72b297b7d4ce54176e',
}
FILES = {'minimal': 'version = 1\n', 'controversy': 'version = 1\n' + CONTROVERSY, 'volume_controversy': 'version = 1\n' + VOLUME + CONTROVERSY}


def load(tmp_path, text):
    path = tmp_path / 'pilot.toml'
    path.write_text(text)
    return PilotConfig.load(path)


def refused(tmp_path, text):
    with pytest.raises(ConfigurationError) as caught:
        load(tmp_path, text)
    return caught.value.code, caught.value.prerequisite


def shift(**changes):
    """Return a file with the table of definition D with changed lines (None removes the key)."""
    lines = SHIFT.splitlines()
    for key, value in changes.items():
        lines = [line for line in lines if not line.startswith(key + ' =')]
        if value is not None:
            lines.append(f'{key} = {value}')
    return 'version = 1\n' + '\n'.join(lines) + '\n'


def key_error(key):
    return 'invalid_semantic_shift_definition', 'monitoring.semantic_shift.' + key


def effective_of(tmp_path, monkeypatch, text):
    """Return the effective configuration that the digest of `text` hashes (the one `json.dumps` call of the loader)."""
    from smi_review.configuration import settings
    seen = []
    original = settings.json.dumps

    def dumps(value, *args, **kwargs):
        if isinstance(value, dict) and 'actor' in value:
            seen.append(value)
        return original(value, *args, **kwargs)
    monkeypatch.setattr(settings.json, 'dumps', dumps)
    load(tmp_path, text)
    monkeypatch.setattr(settings.json, 'dumps', original)
    [effective] = seen
    return effective


def test_ac1_the_table_loads_definition_d(tmp_path, monkeypatch):
    assert load(tmp_path, shift()).semantic_shift_definition == SemanticShiftDefinition(**D_FIELDS)
    assert effective_of(tmp_path, monkeypatch, shift())['semantic_shift'] == D_FIELDS


# E67: a missing key, a bool, the bounds, an extra key, a value that is not a table, the edges of `minimum_resolved_posts`.

def test_e67_a_missing_key_names_that_key(tmp_path):
    assert refused(tmp_path, shift(minimum_change_points=None)) == key_error('minimum_change_points')


@pytest.mark.parametrize('value', ['true', 'false', '"20"', '20.0', '[20]'])
def test_e67_a_bool_or_other_type_names_the_key(tmp_path, value):
    assert refused(tmp_path, shift(minimum_change_points=value)) == key_error('minimum_change_points')


@pytest.mark.parametrize('value', ['0', '101'])
def test_e67_values_outside_the_bound_name_the_key(tmp_path, value):
    assert refused(tmp_path, shift(minimum_change_points=value)) == key_error('minimum_change_points')


def test_e67_an_extra_key_names_the_extra_key(tmp_path):
    assert refused(tmp_path, shift(threshold='1')) == key_error('threshold')


def test_e67_variant_the_order_of_the_errors(tmp_path):
    # Two extra keys: the first in sorted order.
    assert refused(tmp_path, shift(zeta='1', beta='2')) == key_error('beta')
    # A missing field and a bad field come before any extra key.
    assert refused(tmp_path, shift(alpha='1', maximum_language_difference_points=None)) == key_error('maximum_language_difference_points')
    assert refused(tmp_path, shift(alpha='1', minimum_change_points='true')) == key_error('minimum_change_points')
    # Two bad fields: the first in field order.
    assert refused(tmp_path, shift(maximum_language_difference_points='101', minimum_resolved_posts='0')) == key_error('minimum_resolved_posts')
    assert refused(tmp_path, 'version = 1\n[monitoring.semantic_shift]\n') == key_error('minimum_resolved_posts')


@pytest.mark.parametrize('value', ['5', '"semantic_shift"', '[1, 2]', 'true'])
def test_e67_a_value_that_is_not_a_table_is_invalid_table(tmp_path, value):
    assert refused(tmp_path, f'version = 1\n[monitoring]\nsemantic_shift = {value}\n') == ('invalid_table', 'monitoring.semantic_shift')


@pytest.mark.parametrize('value,loads', [(0, False), (1, True), (20, True), (21, False)])
def test_e67_the_edges_of_minimum_resolved_posts(tmp_path, value, loads):
    if loads:
        assert load(tmp_path, shift(minimum_resolved_posts=str(value))).semantic_shift_definition.minimum_resolved_posts == value
    else:
        assert refused(tmp_path, shift(minimum_resolved_posts=str(value))) == key_error('minimum_resolved_posts')


@pytest.mark.parametrize('key,low,high', [('maximum_unresolved_percent', 0, 100), ('minimum_change_points', 1, 100),
                                          ('maximum_language_difference_points', 0, 100)])
def test_e67_variant_the_edges_of_the_other_fields(tmp_path, key, low, high):
    # The bounds are literals of the contract (Definitions), checked against the one owner table.
    assert DEFINITION_BOUNDS[key] == (low, high)
    for value in (low, high):
        assert getattr(load(tmp_path, shift(**{key: str(value)})).semantic_shift_definition, key) == value
    for value in (low - 1, high + 1):
        assert refused(tmp_path, shift(**{key: str(value)})) == key_error(key)


def test_e67_the_installed_tables_keep_their_error_style(tmp_path):
    assert refused(tmp_path, 'version = 1\n' + CONTROVERSY.replace('= 2\n', '= 0\n', 1)) == ('invalid_owner_configuration', 'monitoring.controversy')
    assert refused(tmp_path, 'version = 1\n' + VOLUME.replace('minimum_ratio = 2', 'minimum_ratio = 0')) == ('invalid_owner_configuration', 'monitoring.volume')
    # The two styles in one file: each table keeps its own.
    assert refused(tmp_path, shift(minimum_change_points='0') + CONTROVERSY) == key_error('minimum_change_points')


# E68: the installed TOML errors.

def test_e68_a_4301_digit_integer_is_the_installed_unreadable_configuration(tmp_path):
    assert refused(tmp_path, shift(maximum_unresolved_percent='9' * 4301)) == ('configuration_unreadable', 'configuration')


@pytest.mark.parametrize('duplicate', ['minimum_change_points = 20', 'minimum_resolved_posts = 6'])
def test_e68_a_duplicate_key_is_the_installed_unreadable_configuration(tmp_path, duplicate):
    assert refused(tmp_path, shift() + duplicate + '\n') == ('configuration_unreadable', 'configuration')


# E69: each method is configured alone, and a file without the table keeps its digest.

@pytest.mark.parametrize('name', list(FILES))
def test_e69_a_file_without_the_table_keeps_its_digest_from_before_s24(name):
    config = PilotConfig.from_document(tomllib.loads(FILES[name]), base=Path('/smi-s24-digest'))
    assert config.digest == BASE_DIGESTS[name]
    assert config.semantic_shift_definition is None


def test_e69_controversy_alone_and_shift_alone(tmp_path):
    controversy = load(tmp_path, 'version = 1\n' + CONTROVERSY)
    assert controversy.controversy_threshold is not None and controversy.semantic_shift_definition is None
    alone = load(tmp_path, shift())
    assert alone.controversy_threshold is None and alone.semantic_shift_definition == SemanticShiftDefinition(**D_FIELDS)
    both = load(tmp_path, shift() + CONTROVERSY)
    assert both.controversy_threshold is not None and both.semantic_shift_definition == SemanticShiftDefinition(**D_FIELDS)


def test_ac1_the_table_enters_the_digest_with_its_fields(tmp_path):
    plain = load(tmp_path, 'version = 1\n')
    configured = load(tmp_path, shift())
    assert configured.digest != plain.digest
    assert load(tmp_path, shift(minimum_change_points='21')).digest not in (configured.digest, plain.digest)
    # The key order of the table does not change the digest.
    reordered = 'version = 1\n[monitoring.semantic_shift]\n' + '\n'.join(reversed(SHIFT.splitlines()[1:])) + '\n'
    assert load(tmp_path, reordered).digest == configured.digest


def test_ac1_the_effective_configuration_has_the_key_only_with_the_table(tmp_path, monkeypatch):
    with_table = effective_of(tmp_path, monkeypatch, shift() + CONTROVERSY)
    without = effective_of(tmp_path, monkeypatch, 'version = 1\n' + CONTROVERSY)
    assert with_table == {**without, 'semantic_shift': D_FIELDS}
    assert 'semantic_shift' not in without


# AC1 and E129 (b): the composition passes the definition; the composed simulated pilot has no model route for the shift owner.

def test_ac1_compose_passes_the_definition_to_review_app(tmp_path):
    document = config_document()
    document['monitoring'] = {'semantic_shift': D_FIELDS}
    composed = compose(PilotConfig.load(write_config(tmp_path, document)), environ={})
    owner = composed.app.semantic_shift
    assert (owner.definition, owner.method_version) == (SemanticShiftDefinition(**D_FIELDS), LIVE_PAGE)
    assert owner.recent is composed.app.recent
    # E129 (b), S24-D1: the simulated model route reaches no semantic owner, so both are not ready.
    assert owner.model_route is None and owner.model_ready is False
    assert composed.app.semantic_alerts.model_route is None and composed.app.semantic_alerts.model_ready is False


def test_ac1_without_the_table_the_owner_is_unconfigured(tmp_path):
    composed = compose(PilotConfig.load(write_config(tmp_path, config_document())), environ={})
    assert composed.app.semantic_shift.definition is None
    assert composed.app.semantic_shift.method_version == LIVE_PAGE


def test_ac1_review_app_gives_the_shift_owner_the_model_of_the_controversy_owner():
    from s24_support import D, route
    from smi_ingestion.db import Database
    from test_semantic_alerts import Model
    transport = Model()
    # The start opens no connection (S20 E64), so a database that does not exist is enough.
    db = Database('postgresql://127.0.0.1:9/no-database', 'no_schema')
    app = ReviewApp(db, model_route=route(), model_transport=transport, model_credential='synthetic-test-key', monitoring_semantic_shift_definition=D)
    owner, controversy = app.semantic_shift, app.semantic_alerts
    assert (owner.definition, owner.method_version) == (D, LIVE_PAGE)
    assert (owner.model_route, owner.model_transport, owner.model_credential) == (
        controversy.model_route, controversy.model_transport, controversy.model_credential) == (route(), transport, 'synthetic-test-key')
    assert owner.clock is app.recent.clock
    off = ReviewApp(db, model_route=route(), model_transport=transport, model_credential='synthetic-test-key', semantic_model_enabled=False,
                    monitoring_semantic_shift_definition=D)
    assert off.semantic_shift.model_route is None and off.semantic_shift.model_ready is False
    # E58, AC2: the application start makes no model call.
    assert transport.calls == []


def test_ac1_review_app_imports_no_configuration_parser():
    tree = ast.parse(Path('src/smi_review/app.py').read_text())
    imported = {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module} | {
        alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    assert not any('configuration' in name or 'cli' in name.split('.') for name in imported), imported


# AC2 (E57): the runtime components stay those of the base, and the runtime gets no shift owner.

def test_e57_the_runtime_has_no_shift_component_or_owner(tmp_path):
    assert runtime_codes.COMPONENTS == ('schedule', 'tasks', 'polling', 'volume', 'engagement', 'notifications', 'maintenance')
    document = config_document()
    document['monitoring'] = {'semantic_shift': D_FIELDS}
    document['runtime'] = {'automation_id': 'local-runtime', 'components': ['polling', 'volume'], 'restart_policy': 'on-failure',
                           'max_backoff_seconds': 600, 'tick': {'max_tasks': 3, 'max_polls': 2, 'max_concurrency': 2, 'max_seconds': 30}}
    runtime = compose(PilotConfig.load(write_config(tmp_path, document)), environ={}).runtime()
    assert not any(type(value).__name__ == 'SemanticShift' for value in vars(runtime).values())
    document['runtime']['components'] = ['semantic_shift']
    with pytest.raises(ConfigurationError):
        PilotConfig.load(write_config(tmp_path, document))
    assert asdict(SemanticShiftDefinition(**D_FIELDS)) == D_FIELDS
