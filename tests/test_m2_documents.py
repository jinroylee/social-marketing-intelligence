"""M2 AC10, part B: the shared documents. Rows: E58, E59, E60, E61, E62, and E63 for the two document checks. Part A has `test_m2_docs.py`."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from m2_support import N, V, W
from smi_campaigns.responses import DEFAULT_ENDPOINT, OPERATOR_DECLARED, VERIFIED_CONTRACT_VERSION, VERIFIED_MODEL
from smi_campaigns.responses.http import MAX_ENDPOINT, endpoint_text
from smi_ingestion.evidence import EvidenceError
from smi_review.configuration import PilotConfig, compose, readiness
from smi_review.configuration.settings import ModelReferences

ROOT = Path(__file__).parents[1]
DOCUMENTS = {name: (ROOT / f'docs/{name}.md').read_text() for name in
             ('development', 'user-guide', 'campaigns', 'costs', 'monitoring', 'source-integrations', 'local-review', 'architecture')}
CODES = ('missing_model_setting', 'secret_in_model_setting', 'invalid_model_name', 'invalid_model_endpoint', 'incompatible_model_source')
CONTRACT_KEYS = ('scope_id', 'rate_version', 'input_weight', 'cached_weight', 'cache_write_weight', 'output_weight', 'max_input_tokens', 'max_output_tokens',
                 'max_request_bytes', 'max_response_bytes', 'timeout_seconds', 'measurement_policy')


def section(name: str, heading: str) -> str:
    """The text of one heading up to the next heading of the same or a higher level."""
    text = DOCUMENTS[name]
    assert text.count(f'\n{heading}\n') == 1, heading
    level = len(heading) - len(heading.lstrip('#'))
    return re.split(rf'\n#{{1,{level}}} ', text.split(f'\n{heading}\n')[1])[0]


def example() -> dict:
    """The provider example of `docs/development.md`."""
    (block,) = [block for block in re.findall(r'```toml\n(.*?)```', DOCUMENTS['development'], re.S) if 'model_env' in block]
    return tomllib.loads(block)


def test_e58_the_old_name_is_in_no_document_example_or_template():
    git = shutil.which('git')
    assert git
    paths = ['docs/', 'README.md', 'GLOSSARY.md', 'examples/', '.env.example', 'src/', 'tools/']
    # `-l` prints a path and no line, so that the check shows no content of the template.
    found = subprocess.run([git, 'grep', '-l', 'OPENAI_API_KEY', '--', *paths], cwd=ROOT, capture_output=True, text=True, check=False)
    assert (found.returncode, found.stdout) == (1, '')
    # The control: the same search finds the new name.
    found = subprocess.run([git, 'grep', '-l', 'LLM_API_KEY', '--', *paths], cwd=ROOT, capture_output=True, text=True, check=False)
    assert {'docs/development.md', 'docs/user-guide.md', '.env.example'} <= set(found.stdout.split())


@pytest.mark.parametrize(('name', 'sentence'), [
    ('development', 'Provider configuration uses the exact supported snapshot'), ('development', 'Configuration cannot make it broader'),
    ('development', 'fields, except `execution_mode`, which comes from `mode`'), ('user-guide', 'The installed allowlist of verified contracts'),
    ('user-guide', 'Other provider models or aliases need a change to the code or the contract'), ('user-guide', 'The fixed HTTPS transport'),
    ('user-guide', 'This records what **this code accepts**'), ('costs', 'configured weights. Cache writes stay an input detail at the price'),
    ('costs', 'Provider mode pins the maximum input of the official snapshot and'), ('source-integrations', 'The exact supported contracts'),
    ('local-review', '`GET /readiness` returns only'),
    # C4: a provider route can have the mark `operator_declared`.
    ('user-guide', 'or the verified provider contract that exists'), ('local-review', 'provider configuration with verified model bounds'),
    ('costs', 'with verified model input and output bounds')])
def test_e59_a_false_sentence_is_gone(name, sentence):
    assert sentence not in DOCUMENTS[name]


def test_e60_the_provider_example_loads_and_starts():
    document = example()
    config = PilotConfig.from_document(document, base=ROOT)
    assert config.model_references == ModelReferences('LLM_MODEL', 'LLM_ENDPOINT') and config.route('model').credential_env == 'LLM_API_KEY'
    assert tuple(document['routes']['model']['contract']) == CONTRACT_KEYS
    environ = {**V, 'SMI_DATABASE_URL': 'postgresql://127.0.0.1:1/absent'}
    composed = compose(config, environ=environ)
    assert composed.app.campaigns.model_route.model == 'gpt-5.5' and composed.config.model_endpoint == N
    row = readiness(config, environ=environ)['routes']['model']
    assert row['missing_prerequisites'] == ['catalog_not_bound', 'database_unavailable_or_unmigrated']
    # With the installed name and the default address, the bounds of the example are those of the verified contract.
    assert readiness(config, environ={**environ, **W})['routes']['model']['model_contract'] == 'verified'


def test_e61_the_documents_state_the_values_of_the_code():
    keys = section('development', '### Model name and endpoint from the environment')
    for fact in (f'at most {MAX_ENDPOINT} characters', f'`{DEFAULT_ENDPOINT}`', f'`{OPERATOR_DECLARED}`', '`verified`', '`model_env = "LLM_MODEL"`',
                 '`endpoint_env = "LLM_ENDPOINT"`', '`incompatible_simulation:routes.model`', '`model_contract_required:routes.model`',
                 '1 to 200 characters', *(f'`{code}' for code in CODES), *(f'`{key}`' for key in CONTRACT_KEYS)):
        assert fact in keys, fact
    accepted, refused = 'https://api.openai.com/v1', 'https://api.openai.com/v1/responses'
    assert f'| `{accepted}` | Accepted' in keys and f'| `{refused}` | Refused' in keys
    assert endpoint_text(accepted) == accepted
    with pytest.raises(EvidenceError):
        endpoint_text(refused)
    review = section('local-review', '## Shared pilot configuration and readiness')
    for key in ('model', 'endpoint', 'endpoint_default', 'model_contract'):
        assert f'| `{key}` |' in review, key
    whole = DOCUMENTS['local-review']
    assert 'MR8 of the controversy method and of the semantic shift method gives two more keys in `configuration`' in whole
    assert '`model_http_status_<number>`' in whole and 'A quality packet of an answer can hold the endpoint address.' in ' '.join(whole.split())
    guide = section('user-guide', '### 24.2 Provider model boundary')
    assert f'`{VERIFIED_MODEL}`' in guide and f'"{VERIFIED_CONTRACT_VERSION}"' in guide and f'`{DEFAULT_ENDPOINT}`' in guide
    assert 'resolved digest' in DOCUMENTS['architecture']
    assert 'the configured base address' in section('source-integrations', '## Shared model transport contract')
    assert 'the configured base address' in section('source-integrations', '## Pilot file credentials')


def test_e62_the_paid_failure_the_reported_fields_and_the_new_cost_scope():
    guide = ' '.join(section('user-guide', '### 24.2 Provider model boundary').split())
    costs = ' '.join(section('costs', '## Responses token measurement and provider provenance').split())
    for name in ('LLM_API_KEY', 'LLM_MODEL', 'LLM_ENDPOINT'):
        assert f'`{name}`' in guide
    for text in (guide, costs):
        for fact in ('`meter_failure`', '`cache_write_tokens`', '`service_tier`', '`cost_coverage_unavailable`', 'reconciles', 'recovers the meter', 'new cost scope',
                     '`rate_version`'):
            assert fact in text, fact
    for fact in ('exact dated name', '`unit_rate`', 'Do not put a secret in the address', 'the call can have a cost', '`service_tier` with the value `default`'):
        assert fact in guide, fact
    assert '`provider_reported` is the usage that the configured endpoint reports' in costs


def test_the_new_text_has_no_strong_word():
    """AC10: the closed sentence lists of S24 and S29 stay as they are."""
    parts = [section('development', '### Model name and endpoint from the environment'), section('user-guide', '#### Change the model and the endpoint')]
    assert not [word for part in parts for word in re.findall(r'\b(?:every|never|always|both)\b', part, re.I)]


@pytest.mark.parametrize('tool', ['tools/docs_freshness.py', 'tools/check_docs.py'])
def test_e63_the_document_checks_pass(tool):
    result = subprocess.run([sys.executable, tool], cwd=ROOT, capture_output=True, text=True, timeout=120, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
