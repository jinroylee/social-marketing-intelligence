"""S15 `[conversations]` configuration: every key required, explicit bounds, digest only when present (AC2, E15, E16)."""

import pytest

from smi_assistant.conversations import ConversationSettings
from smi_review.configuration import ConfigurationError, PilotConfig
from smi_review.configuration.readiness import readiness

SECTION = {'enabled': True, 'retention_days': 30, 'draft_retention_days': 7, 'max_context_turns': 10, 'max_context_bytes': 16_384}


def load(**section):
    return PilotConfig.from_document({'version': 1, 'conversations': section})


def test_ac2_a_valid_section_parses_into_settings_and_enters_the_digest_only_when_present():
    config = load(**SECTION)
    assert config.conversations == ConversationSettings(**SECTION)
    plain = PilotConfig.from_document({'version': 1})
    assert plain.conversations is None
    assert config.digest != plain.digest
    assert PilotConfig.from_document({'version': 1}).digest == plain.digest
    assert set(readiness(config)) == set(readiness(plain))
    for bounds in ({'retention_days': 1, 'draft_retention_days': 1}, {'retention_days': 3650, 'draft_retention_days': 3650},
                   {'max_context_turns': 0, 'max_context_bytes': 0}, {'enabled': False}):
        assert load(**{**SECTION, **bounds}).conversations == ConversationSettings(**{**SECTION, **bounds})


@pytest.mark.parametrize(('changes', 'code', 'field'), [
    ({'max_context_turns': 11}, 'invalid_bound', 'conversations.max_context_turns'),
    ({'max_context_turns': -1}, 'invalid_bound', 'conversations.max_context_turns'),
    ({'max_context_bytes': 16_385}, 'invalid_bound', 'conversations.max_context_bytes'),
    ({'retention_days': 0}, 'invalid_bound', 'conversations.retention_days'),
    ({'retention_days': 3651}, 'invalid_bound', 'conversations.retention_days'),
    ({'retention_days': 30, 'draft_retention_days': 31}, 'invalid_bound', 'conversations.draft_retention_days'),
    ({'draft_retention_days': 0}, 'invalid_bound', 'conversations.draft_retention_days'),
    ({'retention_days': True}, 'invalid_bound', 'conversations.retention_days'),
    ({'retention_days': '30'}, 'invalid_bound', 'conversations.retention_days'),
    ({'enabled': 'true'}, 'invalid_boolean', 'conversations.enabled'),
    ({'enabled': 1}, 'invalid_boolean', 'conversations.enabled'),
    ({'other': 1}, 'unknown_key', 'conversations'),
])
def test_e15_each_bound_is_refused_with_its_field(changes, code, field):
    with pytest.raises(ConfigurationError) as raised:
        load(**{**SECTION, **changes})
    assert (raised.value.code, raised.value.prerequisite) == (code, field)


@pytest.mark.parametrize(('missing', 'code'), [('enabled', 'invalid_boolean'), ('retention_days', 'invalid_bound'),
                                                ('draft_retention_days', 'invalid_bound'), ('max_context_turns', 'invalid_bound'),
                                                ('max_context_bytes', 'invalid_bound')])
def test_e16_every_key_is_required_and_has_no_default(missing, code):
    with pytest.raises(ConfigurationError) as raised:
        load(**{key: value for key, value in SECTION.items() if key != missing})
    assert (raised.value.code, raised.value.prerequisite) == (code, 'conversations.' + missing)


def test_ac2_the_settings_type_refuses_values_outside_the_bounds():
    for changes in ({'retention_days': 0}, {'draft_retention_days': 31}, {'max_context_turns': 11}, {'max_context_bytes': 16_385},
                    {'enabled': 1}, {'max_context_turns': True}):
        with pytest.raises(ValueError, match='invalid_conversation_settings'):
            ConversationSettings(**{**SECTION, **changes})
