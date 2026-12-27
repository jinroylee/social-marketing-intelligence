"""S23 AC1 and AC8: the `[monitoring.engagement]` table, its digest rule, the runtime check and the composed owners.

No test here opens a database connection: loading and composition are pure.
"""

from dataclasses import asdict
from pathlib import Path
import tomllib

import pytest

from smi_monitoring.engagement import LIVE_PAGE, EngagementDefinition
from smi_review.app import ReviewApp
from smi_review.configuration import ConfigurationError, PilotConfig, compose

ENGAGEMENT = """[monitoring.engagement]
metric = "like_count"
unit = "likes"
statistic = "median"
reference_age_seconds = 3600
age_tolerance_seconds = 900
indexing_delay_seconds = 600
minimum_sample_posts = 3
minimum_increase = 5
minimum_ratio = 2
missing_value_policy = "exclude"
"""
VOLUME = """[monitoring.volume]
minimum_baseline_posts = 2
minimum_increase_posts = 3
minimum_ratio = 2
"""
RUNTIME = """[runtime]
automation_id = "local-runtime"
components = ["schedule", "tasks", "polling", "volume", "maintenance"]
restart_policy = "on-failure"
max_backoff_seconds = 600
[runtime.tick]
max_tasks = 3
max_polls = 2
max_concurrency = 2
max_seconds = 30
[runtime.maintenance]
cadence_seconds = 3600
max_items = 10
"""
D_FIELDS = {'platform': 'x', 'metric': 'like_count', 'unit': 'likes', 'statistic': 'median', 'reference_age_seconds': 3600,
            'age_tolerance_seconds': 900, 'indexing_delay_seconds': 600, 'minimum_sample_posts': 3, 'minimum_increase': 5,
            'minimum_ratio': 2, 'missing_value_policy': 'exclude'}
# The digests of these two files, computed at the ticket base 03400ef7 (before S23) with
# `PilotConfig.from_document(tomllib.loads(text), base=Path('/smi-s23-digest')).digest` and that commit's `src/`.
BASE_DIGESTS = {
    'minimal': '61e3c0e3f1a245a851bccd4635c183d44284a93e45024353dd41991e361cdd80',
    'volume_runtime': 'b403ba34570541c204f9da0bd5ea896a269e516264ee55c4015ae62d003c3315',
}


def load(tmp_path, text):
    path = tmp_path / 'pilot.toml'
    path.write_text(text)
    return PilotConfig.load(path)


def refused(tmp_path, text):
    with pytest.raises(ConfigurationError) as caught:
        load(tmp_path, text)
    return caught.value.code, caught.value.prerequisite


def engagement(**changes):
    """Return the `[monitoring.engagement]` table of definition D with changed lines (None removes the key)."""
    lines = ENGAGEMENT.splitlines()
    for key, value in changes.items():
        lines = [line for line in lines if not line.startswith(key + ' =')]
        if value is not None:
            lines.append(f'{key} = {value}')
    return 'version = 1\n' + '\n'.join(lines) + '\n'


def key_error(key):
    return ('invalid_engagement_definition', 'monitoring.engagement.' + key)


# AC1: the table loads into the owner definition.

def test_ac1_the_table_loads_definition_d(tmp_path):
    config = load(tmp_path, engagement())
    assert config.engagement_definition == EngagementDefinition(**D_FIELDS)
    assert asdict(config.engagement_definition) == D_FIELDS


def test_e73_volume_without_engagement_is_unchanged_and_engagement_is_unconfigured(tmp_path):
    with_volume = load(tmp_path, 'version = 1\n' + VOLUME)
    assert with_volume.engagement_definition is None
    both = load(tmp_path, 'version = 1\n' + VOLUME + ENGAGEMENT)
    assert both.volume_threshold == with_volume.volume_threshold
    assert (with_volume.volume_threshold.minimum_baseline_posts, with_volume.volume_threshold.minimum_increase_posts,
            with_volume.volume_threshold.minimum_ratio) == (2, 3, 2)
    # Each volume bound keeps its installed refusal; the engagement table widens no bound.
    assert refused(tmp_path, 'version = 1\n' + VOLUME.replace('minimum_ratio = 2', 'minimum_ratio = 1') + ENGAGEMENT) == (
        'invalid_owner_configuration', 'monitoring.volume')


# AC1: missing keys, wrong types and values outside the sets.

def test_e74_a_missing_key_names_that_key(tmp_path):
    assert refused(tmp_path, engagement(minimum_sample_posts=None)) == key_error('minimum_sample_posts')


@pytest.mark.parametrize('value', ['true', 'false', '"3"', '3.0', '[3]', '{a = 3}'])
def test_e75_a_bool_or_other_type_for_an_integer_names_the_key(tmp_path, value):
    assert refused(tmp_path, engagement(minimum_sample_posts=value)) == key_error('minimum_sample_posts')


def test_e76_values_outside_the_set_and_a_4301_digit_integer(tmp_path):
    assert refused(tmp_path, engagement(reference_age_seconds='-1')) == key_error('reference_age_seconds')
    assert refused(tmp_path, engagement(minimum_ratio='1')) == key_error('minimum_ratio')
    assert refused(tmp_path, engagement(minimum_increase='9' * 4301)) == ('configuration_unreadable', 'configuration')
    assert refused(tmp_path, engagement(minimum_increase='-' + '9' * 4301)) == ('configuration_unreadable', 'configuration')


@pytest.mark.parametrize('key,value', [
    ('metric', '"view_count"'), ('statistic', '"mean"'), ('missing_value_policy', '"drop"'), ('unit', '"like"'),
    ('metric', '"Like_count"'), ('missing_value_policy', '"Exclude"'), ('statistic', '5'), ('unit', '""'),
])
def test_e77_texts_outside_their_sets_name_the_key(tmp_path, key, value):
    assert refused(tmp_path, engagement(**{key: value})) == key_error(key)


def test_e78_a_tolerance_above_the_reference_names_the_tolerance(tmp_path):
    assert refused(tmp_path, engagement(age_tolerance_seconds='3601')) == key_error('age_tolerance_seconds')
    assert load(tmp_path, engagement(age_tolerance_seconds='3600')).engagement_definition.age_tolerance_seconds == 3600


def test_e79_an_extra_key_names_the_extra_key(tmp_path):
    assert refused(tmp_path, engagement(alpha='0.05')) == key_error('alpha')


def test_e79_variant_extra_keys_come_after_the_fields_in_sorted_order(tmp_path):
    # Two extra keys: the first in sorted order.
    assert refused(tmp_path, engagement(zeta='1', beta='2')) == key_error('beta')
    # A missing field and a bad field come before any extra key.
    assert refused(tmp_path, engagement(alpha='1', minimum_ratio=None)) == key_error('minimum_ratio')
    assert refused(tmp_path, engagement(alpha='1', unit='"x"')) == key_error('unit')
    # Two bad fields: the first in definition order.
    assert refused(tmp_path, engagement(missing_value_policy='"drop"', metric='"view_count"')) == key_error('metric')
    assert refused(tmp_path, engagement(minimum_ratio='1', minimum_increase='0')) == key_error('minimum_increase')
    # `platform` is an extra key, also beside another one.
    assert refused(tmp_path, engagement(platform='"x"', zeta='1')) == key_error('platform')
    assert refused(tmp_path, engagement(platform='"x"', alpha='1')) == key_error('alpha')


@pytest.mark.parametrize('duplicate', ['metric = "like_count"', 'minimum_ratio = 2'])
def test_e80_a_duplicate_key_is_a_toml_error(tmp_path, duplicate):
    assert refused(tmp_path, engagement() + duplicate + '\n') == ('configuration_unreadable', 'configuration')


# E155: the edges of every integer field, `platform`, a value that is not a table and an empty table.

@pytest.mark.parametrize('key,value,loads', [
    ('reference_age_seconds', 59, False), ('reference_age_seconds', 60, True), ('reference_age_seconds', 604_800, True),
    ('reference_age_seconds', 604_801, False),
    ('indexing_delay_seconds', 0, True), ('indexing_delay_seconds', 3_600, True), ('indexing_delay_seconds', 3_601, False),
    ('indexing_delay_seconds', -1, False),
    ('minimum_sample_posts', 0, False), ('minimum_sample_posts', 1, True), ('minimum_sample_posts', 100, True),
    ('minimum_sample_posts', 101, False),
    ('minimum_increase', 0, False), ('minimum_increase', 1, True), ('minimum_increase', 10**15, True),
    ('minimum_increase', 10**15 + 1, False),
    ('minimum_ratio', 1, False), ('minimum_ratio', 2, True), ('minimum_ratio', 100, True), ('minimum_ratio', 101, False),
])
def test_e155_integer_edges(tmp_path, key, value, loads):
    # A reference of 60 needs a tolerance of at most 60, so that edge uses the tolerance 0.
    changes = {key: str(value), **({'age_tolerance_seconds': '0'} if key == 'reference_age_seconds' and value == 60 else {})}
    if loads:
        assert getattr(load(tmp_path, engagement(**changes)).engagement_definition, key) == value
    else:
        assert refused(tmp_path, engagement(**changes)) == key_error(key)


@pytest.mark.parametrize('tolerance', ['0', '3600'])
def test_e155_tolerance_edges_zero_and_equal_to_the_reference(tmp_path, tolerance):
    assert load(tmp_path, engagement(age_tolerance_seconds=tolerance)).engagement_definition.age_tolerance_seconds == int(tolerance)


def test_e155_tolerance_below_zero_is_refused(tmp_path):
    assert refused(tmp_path, engagement(age_tolerance_seconds='-1')) == key_error('age_tolerance_seconds')


def test_e155_platform_in_the_table_is_refused(tmp_path):
    assert refused(tmp_path, engagement(platform='"x"')) == key_error('platform')


@pytest.mark.parametrize('value', ['5', '"engagement"', '[1, 2]', 'true'])
def test_e155_a_value_that_is_not_a_table_is_invalid_table(tmp_path, value):
    assert refused(tmp_path, f'version = 1\n[monitoring]\nengagement = {value}\n') == ('invalid_table', 'monitoring.engagement')


def test_e155_an_empty_table_names_the_first_field(tmp_path):
    assert refused(tmp_path, 'version = 1\n[monitoring]\nengagement = {}\n') == key_error('metric')
    assert refused(tmp_path, 'version = 1\n[monitoring.engagement]\n') == key_error('metric')


def test_e155_an_unknown_monitoring_table_stays_unknown_key(tmp_path):
    assert refused(tmp_path, 'version = 1\n[monitoring.likes]\na = 1\n') == ('unknown_key', 'monitoring')


# AC1 (G36): the effective configuration and the digest.

@pytest.mark.parametrize('name,text', [('minimal', 'version = 1\n'), ('volume_runtime', 'version = 1\n' + VOLUME + RUNTIME)])
def test_e155_a_file_without_the_table_keeps_its_digest_from_before_s23(name, text):
    config = PilotConfig.from_document(tomllib.loads(text), base=Path('/smi-s23-digest'))
    assert config.digest == BASE_DIGESTS[name]
    assert config.engagement_definition is None


def test_ac1_the_table_enters_the_digest_with_its_fields(tmp_path):
    plain = load(tmp_path, 'version = 1\n')
    configured = load(tmp_path, engagement())
    assert configured.digest != plain.digest
    assert load(tmp_path, engagement(minimum_increase='6')).digest not in (configured.digest, plain.digest)
    assert load(tmp_path, engagement()).digest == configured.digest
    # The key order of the table does not change the digest.
    reordered = 'version = 1\n[monitoring.engagement]\n' + '\n'.join(reversed(ENGAGEMENT.splitlines()[1:])) + '\n'
    assert load(tmp_path, reordered).digest == configured.digest


# AC8: the runtime cross-table check.

def test_e81_runtime_engagement_without_the_table_is_unconfigured(tmp_path):
    text = 'version = 1\n' + RUNTIME.replace('"volume", "maintenance"]', '"volume", "engagement", "maintenance"]')
    assert refused(tmp_path, text) == ('engagement_definition_unconfigured', 'runtime.components')
    only = text.replace('components = ["schedule", "tasks", "polling", "volume", "engagement", "maintenance"]',
                        'components = ["engagement"]').split('[runtime.maintenance]')[0]
    assert refused(tmp_path, only) == ('engagement_definition_unconfigured', 'runtime.components')


def test_e81_variant_runtime_engagement_with_the_table_loads(tmp_path):
    text = engagement() + RUNTIME.replace('"volume", "maintenance"]', '"volume", "engagement", "maintenance"]')
    runtime = load(tmp_path, text).runtime
    assert runtime.components == ('schedule', 'tasks', 'polling', 'volume', 'engagement', 'maintenance')
    # The table alone does not need the component.
    assert load(tmp_path, engagement() + RUNTIME).runtime.components == ('schedule', 'tasks', 'polling', 'volume', 'maintenance')


def test_e81_variant_a_bad_table_is_named_before_the_runtime_check(tmp_path):
    text = engagement(minimum_ratio='1') + RUNTIME.replace('"volume", "maintenance"]', '"volume", "engagement", "maintenance"]')
    assert refused(tmp_path, text) == key_error('minimum_ratio')


# AC1: ReviewApp and PilotComposition.runtime construct the owner (G23).

def test_ac1_review_app_and_runtime_construct_the_engagement_owner(tmp_path):
    text = engagement() + RUNTIME.replace('"volume", "maintenance"]', '"volume", "engagement", "maintenance"]')
    composed = compose(load(tmp_path, text), environ={})
    owner = composed.app.engagement_alerts
    assert (owner.definition, owner.method_version, owner.automations) == (EngagementDefinition(**D_FIELDS), LIVE_PAGE, frozenset())
    assert owner.recent is composed.app.recent
    runtime = composed.runtime()
    assert runtime.engagement.definition == EngagementDefinition(**D_FIELDS)
    assert runtime.engagement.method_version == LIVE_PAGE
    assert runtime.engagement.automations == frozenset({'local-runtime'})
    assert runtime.engagement.recent is runtime.recent
    assert runtime.alerts.automations == frozenset({'local-runtime'})


def test_ac1_without_the_table_both_owners_are_unconfigured(tmp_path):
    composed = compose(load(tmp_path, 'version = 1\n' + RUNTIME), environ={})
    assert composed.app.engagement_alerts.definition is None
    assert composed.app.engagement_alerts.method_version == LIVE_PAGE
    runtime = composed.runtime()
    assert runtime.engagement.definition is None
    assert runtime.engagement.automations == frozenset({'local-runtime'})


def test_ac1_review_app_takes_the_definition_as_a_constructor_argument(stack):
    plain = ReviewApp(stack[0])
    assert (plain.engagement_alerts.definition, plain.engagement_alerts.method_version) == (None, LIVE_PAGE)
    configured = ReviewApp(stack[0], monitoring_engagement_definition=EngagementDefinition(**D_FIELDS))
    assert configured.engagement_alerts.definition == EngagementDefinition(**D_FIELDS)
