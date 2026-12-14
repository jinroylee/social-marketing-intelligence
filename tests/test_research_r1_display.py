"""S14 review round 1 (C2, C5): every A1 value that the owners produce shows as text through the one S14 display function.

The values come from real owner output: F12-tiktok publishes posts with an author account key and caption
interpretations (S06), the assistant answers with a simulated model that selects every published fact, the
journey owner saves its gap purpose, and the A1 reads AR1, AR2, AR4 and AR5 return them. The bundled
client display function (``researchDisplay`` of ``catalogs.mjs``) then shows each value in EN and KO
(``tests/client/research-values.mjs``). No fixture value is invented.
"""

from __future__ import annotations

import ast
import dataclasses
import json
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from decisions_support import Api, build_f12, make_app
from test_research_commands import enrich, rid
from test_research_reads import _claim_without_proposal

pytestmark = pytest.mark.clock_sensitive

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'
# The purpose template of the journey owner (``AssistantEnrichment.propose``), as a literal.
GAP_PURPOSE = 'Investigate assistant knowledge gap: '


def _show(tmp_path: Path, values: dict) -> dict:
    path = tmp_path / 'values.json'
    path.write_text(json.dumps(values), encoding='utf-8')
    process = subprocess.run([NODE, str(ROOT / 'tests/client/research-values.mjs'), str(path)], capture_output=True, text=True,
                             timeout=120, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout.strip().splitlines()[-1].removeprefix('REPORT '))


def _leaves(value) -> list:
    """The string and number leaves of a JSON value."""
    if isinstance(value, dict):
        return [leaf for item in value.values() for leaf in _leaves(item)]
    if isinstance(value, list):
        return [leaf for item in value for leaf in _leaves(item)]
    return [value] if isinstance(value, (str, int, float)) and not isinstance(value, bool) else []


def test_c2_c5_real_owner_values_show_as_text_in_en_and_ko(stack, tmp_path):
    from smi_knowledge import QueryScope
    from test_assistant import configured
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    assistant, _, model = configured(fixture.db)
    assistant.model_route = replace(assistant.model_route, max_input_tokens=200_000, max_request_bytes=400_000)

    def select_every_fact():
        facts = json.loads(model.calls[-1]['input'][0]['content'][0]['text'])['support']
        model.output = {'support_ids': [fact['support_id'] for fact in facts][:20], 'limitation': 'bounded_support'}
    model.on_call = select_every_fact
    answer = assistant.ask('Which skincare posts are known?', app.actor, request_id='real-values',
                           scope=QueryScope(text='skincare', limit=20, max_age_seconds=1))
    app.enrichment.assistant = assistant
    app.enrichment.migrate()
    api = Api(app)
    gap = app.enrichment.context(answer['answer_id'], app.actor)['gap']
    assert gap is not None
    pending_id = _claim_without_proposal(app.enrichment, api, answer, rid())
    pending = api.get(f'/assistant-enrichments/{pending_id}')[1]['data']
    receipt = enrich(api, answer['answer_id'], synthetic=False, search_query='second')[1]['receipt']
    proposals = api.get('/proposals')[1]['data']['proposals']
    proposal = api.get(f'/proposals/{receipt["proposal_id"]}')[1]['data']
    journey = api.get(f'/assistant-enrichments/{receipt["journey_id"]}')[1]['data']
    status, body = api.get(f'/proposals/{receipt["proposal_id"]}/evidence')
    assert status == 200 and body['content_state'] == 'governed'
    evidence = body['data']
    # The owner values of the class: the stored scope version string, the gap purpose and each finding value shape.
    assert isinstance(proposal['scope_version'], str) and proposal['purpose'] == GAP_PURPOSE + gap
    assert pending['pending_scope']['purpose'] == GAP_PURPOSE + gap
    values = [finding['value'] for finding in evidence['findings']]
    shapes = {tuple(sorted(value)) if isinstance(value, dict) else type(value).__name__ for value in values}
    assert ('kind', 'namespace', 'native_id', 'platform') in shapes, shapes
    assert any(isinstance(shape, tuple) and 'interpretation' in shape for shape in shapes), shapes
    assert 'str' in shapes, shapes
    report = _show(tmp_path, {'list': proposals, 'proposal': [proposal], 'journey': [pending, journey], 'evidence': [evidence]})
    for locale in ('en', 'ko'):
        texts = report[locale]
        for root, shown in texts['shown'].items():
            for item in shown:
                where = f'{locale} {root}: {item["text"][:300]}'
                assert texts['unreadable'] not in item['text'] and texts['unknown'] not in item['text'], where
                assert '{' not in item['text'] and GAP_PURPOSE.strip() not in item['text'], where
        assert proposal['scope_version'] in texts['shown']['proposal'][0]['text']
        for shown in (texts['shown']['list'][0], texts['shown']['proposal'][0], texts['shown']['journey'][0]):
            assert texts['gaps'][gap] in shown['text'] and gap in shown['codes']
        evidence_text = texts['shown']['evidence'][0]['text']
        for value in values:
            for leaf in _leaves(value):
                if isinstance(value, dict) and leaf in set(_leaves({k: v for k, v in value.items() if k.endswith('_id') or k in (
                        'kind', 'platform', 'namespace')})):
                    assert str(leaf) in evidence_text, (locale, leaf)
            if not isinstance(value, dict):
                assert str(value) in evidence_text, (locale, value)


def _interpretation_values() -> tuple[set[str], dict[str, set[str]]]:
    """The keys and the code values of a caption interpretation value, from an ``ast`` read of ``smi_knowledge/extraction.py``.

    Keys: the ``required`` sets and the ``ambiguity`` key of ``validate_support``. Codes: each string constant that the writer puts
    at a key (a dict literal or ``value[key] = ...``) or that the validation compares with the value at a key.
    """
    tree = ast.parse((ROOT / 'src/smi_knowledge/extraction.py').read_text(encoding='utf-8'))
    keys: set[str] = {'ambiguity'}
    codes: dict[str, set[str]] = {}

    def strings(node) -> list[str]:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return [node.value]
        return [item.value for item in getattr(node, 'elts', []) if isinstance(item, ast.Constant) and isinstance(item.value, str)]

    def key_of(node) -> str | None:
        return node.slice.value if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant) else None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == 'required' for target in node.targets):
            table = node.value.value if isinstance(node.value, ast.Subscript) else node.value  # ``{...}[claim.predicate]``
            for item in table.values:
                keys.update(strings(item))
        if isinstance(node, ast.Dict):
            for key, item in zip(node.keys, node.values, strict=True):
                if isinstance(key, ast.Constant) and isinstance(key.value, str) and isinstance(item, ast.Constant) and isinstance(item.value, str):
                    codes.setdefault(key.value, set()).add(item.value)
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and key_of(node.targets[0]) and strings(node.value):
            codes.setdefault(key_of(node.targets[0]), set()).update(strings(node.value))
        if isinstance(node, ast.Compare) and key_of(node.left):
            for comparator in node.comparators:
                codes.setdefault(key_of(node.left), set()).update(strings(comparator))
    return keys, {key: values for key, values in codes.items() if key in keys}


def test_c2_finding_value_schema_equals_the_owner_value_shapes(tmp_path):
    from smi_ingestion.contracts import ExternalKey
    keys, codes = _interpretation_values()
    assert {'brand_id', 'product_id', 'topic_id', 'interpretation', 'stance', 'specificity', 'script', 'language', 'marker'} <= keys
    schema = _show(tmp_path, {})['schema']
    account = {field.name for field in dataclasses.fields(ExternalKey)}
    assert set(schema['fields']) == account | keys
    # Each code that the writer puts or compares at a key is in the client map of that key, and each map entry is such a code.
    coded = {key: values for key, values in codes.items() if key in schema['codes']}
    assert {key: set(values) for key, values in schema['codes'].items()} == coded
    assert set(schema['codes']) == {'interpretation', 'stance', 'specificity', 'ambiguity', 'script', 'language', 'marker'}
