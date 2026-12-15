"""S15 AC13 display with real owner output (E38 real values, E61 stubs).

Every value comes from the real K1 reads and commands (``Conversations`` and ``KnowledgeAssistant.ask`` with the fixture
model). The bundled client display function (``conversationDisplay`` of ``catalogs.mjs``) shows each body in EN and KO
(``tests/client/conversation-display-values.mjs``). The keys of each client stub of ``tests/client/conversation-values.mjs``
must equal the keys of the real body, so the Node tests use the wire shape (C8.6, IMPLEM-022).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from conversation_support import Journey, rid

pytestmark = pytest.mark.clock_sensitive

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'


def _show(tmp_path: Path, values: dict) -> dict:
    path = tmp_path / 'values.json'
    path.write_text(json.dumps(values), encoding='utf-8')
    process = subprocess.run([NODE, str(ROOT / 'tests/client/conversation-display-values.mjs'), str(path)], capture_output=True, text=True,
                             timeout=120, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout.strip().splitlines()[-1].removeprefix('REPORT '))


def real_bodies(journey) -> tuple[dict, list[dict]]:
    """CR1-CR4 bodies and one receipt of each status, all from the real routes."""
    journey.publish('account-1', 'Aster skincare')
    receipts = []
    status, body = journey.create(title='Aster questions')
    receipts.append(body['data'])
    conversation_id = body['data']['conversation_id']
    first, answer_id = journey.answered(conversation_id, 'Aster skincare reviews', 0)
    status, body = journey.send(conversation_id, 'What about Aster prices?', 1)
    receipts.append(body['data'])
    second = body['data']['turn_id']
    receipts.append(journey.prepare(second)[1]['data'])
    cancelled = journey.turn(conversation_id, 'Never mind', 2)
    receipts.append(journey.cancel(cancelled)[1]['data'])
    receipts.append(journey.save(conversation_id, 'A draft 초안', 0)[1]['data'])
    request_id = rid()
    other = journey.conversation()
    receipts.append(journey.delete(other, request_id=request_id)[1]['data'])
    receipts.append(journey.delete(other, request_id=request_id)[1]['data'])
    bodies = {
        'item': journey.api.get('/conversations')[1]['data']['conversations'][0],
        'log': journey.api.get(f'/conversations/{conversation_id}')[1]['data'],
        'sources': journey.api.get(f'/conversation-turns/{second}')[1]['data'],
        'answer': journey.api.get(f'/answers/{answer_id}')[1]['data'],
    }
    assert bodies['sources']['context']['members'] and bodies['sources']['answer']['findings']
    del first
    return bodies, receipts


def test_e61_every_client_stub_has_the_keys_of_the_real_body(stack, tmp_path):
    bodies, receipts = real_bodies(Journey(stack))
    stubs = _show(tmp_path, {})['stubs']
    log = bodies['log']
    real = {'item': bodies['item'], 'log': log, 'turn': log['turns'][0], 'draft': log['draft'], 'sources': bodies['sources'],
            'context': bodies['sources']['context'], 'member': bodies['sources']['context']['members'][0],
            'answer': bodies['sources']['answer'], 'finding': bodies['sources']['answer']['findings'][0], 'page': bodies['answer'],
            'receipt': receipts[0]}
    for name, value in real.items():
        assert stubs[name] == sorted(value), name
    assert {receipt['status'] for receipt in receipts} == {'created', 'accepted', 'prepared', 'cancelled', 'saved', 'deleted', 'duplicate'}


def test_e38_real_k1_bodies_show_as_text_in_en_and_ko(stack, tmp_path):
    bodies, receipts = real_bodies(Journey(stack))
    report = _show(tmp_path, {**{root: [value] for root, value in bodies.items()}, 'receipt': receipts})
    for locale in ('en', 'ko'):
        texts = report[locale]
        for root, shown in texts['shown'].items():
            for item in shown:
                where = f'{locale} {root}: {item["text"][:300]}'
                assert item['text'] and texts['unreadable'] not in item['text'], where
                # `fee` is a declared field of the test fixture `ingest_account` only; no adapter declares it, so it shows the
                # fallback text (row E35). Every other value has its catalog text.
                fixture_only = 1 if root in {'sources', 'answer'} else 0
                assert item['text'].count(texts['unknown']) == fixture_only, where
                assert fixture_only == 0 or 'fee' in item['codes'], where
                assert '{' not in item['text'], where
        log = texts['shown']['log'][0]
        assert 'Aster questions' in log['text'] and 'A draft 초안' in log['text']
        assert {'active', 'saved', 'complete', 'cancelled'} <= set(log['codes'])
        sources = texts['shown']['sources'][0]
        assert 'What about Aster prices?' in sources['text'] and 'Aster skincare reviews' in sources['text']
        assert 'included' in sources['codes']
        assert {receipt['status'] for receipt in receipts} <= {code for item in texts['shown']['receipt'] for code in item['codes']}
