"""S23 engagement owner: the definition, the versions, the method document and the number form (no database)."""

import ast
from dataclasses import asdict, fields, replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from s23_support import D, D_FIELDS
from smi_ingestion.evidence import EvidenceError
from smi_monitoring.engagement import LIVE_PAGE, METHOD_VERSIONS, PRODUCT_METHOD_VERSION, V1, EngagementAlerts, EngagementDefinition
from smi_monitoring.engagement import codes
from smi_monitoring.engagement.method import invalid_field, method_document, number, stored_definition, stored_version

RECENT = SimpleNamespace(db=None, workspace_id='local')


def test_versions_and_the_product_version():
    assert (V1, LIVE_PAGE) == ('matched-age-engagement-v1', 'matched-age-engagement-live-page-v1')
    assert METHOD_VERSIONS == (V1, LIVE_PAGE) and PRODUCT_METHOD_VERSION == LIVE_PAGE


@pytest.mark.parametrize('version', [None, '', 'distinct-post-volume-v1', 'MATCHED-AGE-ENGAGEMENT-V1', 1, b'matched-age-engagement-v1'])
def test_the_constructor_refuses_each_other_version(version):
    with pytest.raises(EvidenceError) as raised:
        EngagementAlerts(RECENT, method_version=version)
    assert raised.value.code == 'unsupported_engagement_method_version'


def test_the_constructor_defaults():
    owner = EngagementAlerts(RECENT)
    assert (owner.method_version, owner.definition, owner.automations) == (V1, None, frozenset())
    assert EngagementAlerts(RECENT, method_version=LIVE_PAGE, definition=D, automations={'a'}).automations == frozenset({'a'})
    with pytest.raises(EvidenceError):
        EngagementAlerts(RECENT, definition=D_FIELDS)


def test_the_definition_has_exactly_eleven_fields_and_no_default():
    assert [field.name for field in fields(EngagementDefinition)] == list(D_FIELDS)
    assert asdict(D) == D_FIELDS
    with pytest.raises(TypeError):
        EngagementDefinition(**{key: value for key, value in D_FIELDS.items() if key != 'minimum_ratio'})
    frozen_field = 'minimum_ratio'
    with pytest.raises(AttributeError):
        setattr(D, frozen_field, 3)


@pytest.mark.parametrize(('field', 'inner', 'outer'), [
    ('reference_age_seconds', (60, 604_800), (59, 604_801, -1, True, 3600.0, '3600')),
    ('indexing_delay_seconds', (0, 3_600), (-1, 3_601, False)),
    ('minimum_sample_posts', (1, 100), (0, 101, True)),
    ('minimum_increase', (1, 10**15), (0, 10**15 + 1, True)),
    ('minimum_ratio', (2, 100), (1, 101, True)),
    ('platform', ('x',), ('X', 'tiktok', None)),
    ('metric', ('like_count',), ('view_count', 'repost_count')),
    ('unit', ('likes',), ('like',)),
    ('statistic', ('median',), ('mean',)),
    ('missing_value_policy', ('exclude', 'withhold'), ('drop', '', None)),
])
def test_definition_edges(field, inner, outer):
    base = replace(D, age_tolerance_seconds=0)  # A reference age of 60 s needs a tolerance of at most 60 s.
    for value in inner:
        assert getattr(replace(base, **{field: value}), field) == value
    for value in outer:
        with pytest.raises(EvidenceError) as raised:
            replace(base, **{field: value})
        assert raised.value.code == codes.INVALID_ENGAGEMENT_DEFINITION
        assert invalid_field({**asdict(base), field: value}) == field


def test_the_tolerance_is_bounded_by_the_reference_age():
    assert replace(D, age_tolerance_seconds=0).age_tolerance_seconds == 0
    assert replace(D, age_tolerance_seconds=3600).age_tolerance_seconds == 3600
    for value in (3601, -1, True):
        with pytest.raises(EvidenceError):
            replace(D, age_tolerance_seconds=value)
    assert invalid_field({**D_FIELDS, 'age_tolerance_seconds': 3601}) == 'age_tolerance_seconds'


def test_invalid_field_names_the_first_field_in_definition_order():
    assert invalid_field(D_FIELDS) is None
    assert invalid_field({}) == 'platform'
    assert invalid_field({**D_FIELDS, 'minimum_ratio': 1, 'metric': 'view_count'}) == 'metric'
    missing = dict(D_FIELDS)
    del missing['minimum_sample_posts']
    assert invalid_field(missing) == 'minimum_sample_posts'
    # A bad reference age is named before the tolerance that depends on it.
    assert invalid_field({**D_FIELDS, 'reference_age_seconds': 'x'}) == 'reference_age_seconds'


def test_the_method_document_of_ac4():
    assert method_document(LIVE_PAGE, D) == {'name': 'matched_age_native_engagement', 'version': LIVE_PAGE, 'definition': D_FIELDS,
                                             'significance': 'configured_threshold_signal', 'uncertainty': 'sample_not_population'}


@pytest.mark.parametrize('definition', [
    {**D_FIELDS, 'reference_age_seconds': 0}, {**D_FIELDS, 'age_tolerance_seconds': 3601}, {**D_FIELDS, 'minimum_ratio': 1},
    {**D_FIELDS, 'metric': 'view_count'}, {**D_FIELDS, 'missing_value_policy': 'drop'}, {**D_FIELDS, 'minimum_sample_posts': 0},
    {**D_FIELDS, 'reference_age_seconds': '3600'}, {**D_FIELDS, 'extra': 1}, {key: D_FIELDS[key] for key in list(D_FIELDS)[:-1]}, [], 'x', None])
def test_e154_g35_a_stored_definition_that_the_dataclass_refuses_reads_as_none(definition):
    assert stored_definition({**method_document(V1, D), 'definition': definition}) is None
    assert stored_definition(method_document(V1, D)) == D


@pytest.mark.parametrize('method', [True, {}, [], None, {'version': 'distinct-post-volume-v1'}, {'version': 5}, 'matched-age-engagement-v1'])
def test_a_stored_version_outside_the_registered_versions(method):
    assert stored_version(method) is None
    assert stored_version({'version': V1}) == V1


@pytest.mark.parametrize(('twice', 'divisor', 'expected'), [(6, 2, 3), (5, 2, 2.5), (21, 2, 10.5), (0, 2, 0), (30, 6, 5), (21, 5, 4.2),
                                                             (7_200_000_000, 2_000_000, 3600), (2 * 10**15, 2, 10**15)])
def test_g11_the_number_form(twice, divisor, expected):
    value = number(twice, divisor)
    assert value == expected and type(value) is type(expected)


def test_the_code_registry():
    assert codes.WINDOW_LIMITATIONS | {'assessment_input_changed', 'baseline_missing', 'method_version_unsupported',
                                                                         'native_publication_incomparable', 'topic_incomparable', 'windows_incomparable',
                                                                         'route_incomparable', 'route_unrecorded'} <= codes.ENGAGEMENT_LIMITATIONS
    assert {'source_support_unavailable', 'collection_incomplete', 'collection_saturated', 'measurement_time_unknown',
                                        'metric_capability_absent', 'age_tolerance_exceeds_cadence', 'metric_value_missing',
                                        'engagement_sample_below_minimum'} == codes.WINDOW_LIMITATIONS
    assert 'baseline_below_minimum' not in codes.ENGAGEMENT_LIMITATIONS
    assert 'engagement_definition_unconfigured' in codes.ENGAGEMENT_ASSESS_REFUSAL_CODES <= codes.ENGAGEMENT_CODES


def test_r69_class_only_the_method_module_names_the_engagement_live_page_version():
    # S23 sign-off, lost check of tests/test_s19_live_volume.py:449 (S23-D7): that allow-list now admits the whole engagement
    # package. This test keeps the base strictness for the new package: one module names the version, and each construction in
    # the source passes no version or `PRODUCT_METHOD_VERSION`.
    root = Path(__file__).parents[1] / 'src'
    named = sorted(str(path.relative_to(root)) for path in root.rglob('*.py') if LIVE_PAGE in path.read_text())
    assert named == ['smi_monitoring/engagement/method.py']
    package = root / 'smi_monitoring' / 'engagement'
    assert sorted(path.name for path in package.rglob('*.py') if 'live-page-v1' in path.read_text()) == ['method.py']
    calls = []
    for path in root.rglob('*.py'):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Call) and getattr(node.func, 'id', getattr(node.func, 'attr', None)) == 'EngagementAlerts':
                versions = [ast.unparse(keyword.value) for keyword in node.keywords if keyword.arg == 'method_version']
                calls.append(str(path.relative_to(root)))
                assert all(value.rsplit('.', 1)[-1] == 'PRODUCT_METHOD_VERSION' for value in versions), path
    assert sorted(calls) == ['smi_monitoring/store.py', 'smi_review/app.py', 'smi_review/configuration/composition.py', 'smi_review/monitoring_reads.py']
