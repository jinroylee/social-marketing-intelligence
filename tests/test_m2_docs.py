"""M2 AC10, part A: the sentences of `docs/campaigns.md` and `docs/monitoring.md` that M2 makes false (E59), and the facts that equal the code (E61)."""

from __future__ import annotations

from pathlib import Path

import pytest

from smi_campaigns.responses import DEFAULT_ENDPOINT, OPERATOR_DECLARED, VERIFIED_CONTRACT_VERSION, VERIFIED_MODEL, ResponsesRoute
from smi_campaigns.responses.http import MAX_ENDPOINT, ResponseStatusError

ROOT = Path(__file__).parents[1]
CAMPAIGNS = (ROOT / 'docs/campaigns.md').read_text()
MONITORING = (ROOT / 'docs/monitoring.md').read_text()
RESPONSES = (ROOT / 'src/smi_campaigns/responses/AGENTS.md').read_text()
ADR = (ROOT / 'docs/adr/0008-generated-criteria-preserve-human-constraints.md').read_text()
ROUTE = ResponsesRoute.__doc__ or ''
INTERPRETATION = (ROOT / 'src/smi_campaigns/interpretation/AGENTS.md').read_text()
CONFIGURATION = (ROOT / 'src/smi_review/configuration/AGENTS.md').read_text()


@pytest.mark.parametrize(('document', 'sentence'), [
    (CAMPAIGNS, 'with a fixed endpoint'), (CAMPAIGNS, 'supports the explicitly selected snapshot'), (CAMPAIGNS, 'The route must declare the full 272,000'),
    (CAMPAIGNS, 'an unsupported model'), (CAMPAIGNS, 'There is no lookup of environment keys'), (CAMPAIGNS, 'It fixes the host'),
    (MONITORING, 'the exact verified provider snapshot contract'), (RESPONSES, 'Preserve the verified exact snapshot'), (RESPONSES, 'fixed TLS endpoint'),
    # C4: a provider route can have the mark `operator_declared`.
    (ADR, 'Provider dispatch pins a verified contract'), (ROUTE, 'Provider mode instead pins a verified model input cap'),
    (INTERPRETATION, 'the verified snapshot contract/input cap')])
def test_e59_a_false_sentence_is_gone(document, sentence):
    assert sentence not in ' '.join(document.split())


@pytest.mark.parametrize('document', ['ADR', 'ROUTE', 'INTERPRETATION'])
def test_e59_the_new_sentence_names_the_two_marks(document):
    text = ' '.join(globals()[document].split())
    (sentence,) = [part for part in text.split('. ') if 'verified' in part and OPERATOR_DECLARED in part and 'bound' in part]
    assert 'file' in sentence


def test_e61_the_documents_state_the_values_of_the_code():
    section = CAMPAIGNS.split('## Bounded natural-language interpretation')[1].split('\n## ')[0]
    for fact in (f'`{DEFAULT_ENDPOINT}`', f'at most {MAX_ENDPOINT} characters', f'`{OPERATOR_DECLARED}`', '`verified`', f'`{VERIFIED_MODEL}`',
                 f'`{VERIFIED_CONTRACT_VERSION}`', '`model_env`', '`endpoint`', '`model_contract`', '`model_endpoint_invalid`', '`model_http_status_<number>`'):
        assert fact in section, fact
    assert str(ResponseStatusError(429)) == 'model_http_status_429'
    assert MONITORING.count('model_http_status_<number>') == 2 and f'`{OPERATOR_DECLARED}`' in MONITORING
    for code in ('missing_model_setting', 'secret_in_model_setting', 'invalid_model_name', 'invalid_model_endpoint', 'model_env', 'endpoint_env'):
        assert f'`{code}`' in CONFIGURATION, code


def test_the_installed_text_of_the_shift_statuses_stays_a_prefix():
    assert '- `transport_uncertain`: `model_transport_outcome_unknown`. The liability stays. A status' in MONITORING
