"""S15 deletion and expiry: human text leaves every table, answers keep their lineage (AC2, AC6, AC10).

The prose search reads every table of the test schema as row text: after a deletion and after an
expiry no row holds the removed words (only the answer request digest, a hash, stays).
SQL appears only in the stored-date rows (E19, E74, E80, E102) to move dates into the past.
"""

import json

import pytest

from smi_assistant import KnowledgeAssistant
from smi_ingestion.cli import main

from conversation_support import MARKETER, Journey, reason, rid, settings, text_hits
from decisions_support import snapshot, sql

pytestmark = pytest.mark.clock_sensitive

WORDS = ('jiyeon', 'rash after cushion', 'private title', 'secret draft')


def private_thread(journey):
    """A conversation whose title, turn input and draft hold the words of ``WORDS``; the turn is answered."""
    conversation_id = journey.conversation(title='private title')
    turn_id, answer_id = journey.answered(conversation_id, 'Jiyeon rash after cushion', 0)
    journey.save(conversation_id, 'secret draft', 0)
    return conversation_id, turn_id, answer_id


def scope_row(journey, answer_id):
    return journey.sql('SELECT r.query_scope, r.coverage FROM knowledge_query_results r JOIN knowledge_answers a ON a.query_result_id = r.id '
                       'WHERE a.id = %s', (answer_id,))[0]


def assert_removed(journey, answer_id, scope_before):
    """The question words leave every table; the pinned query keeps every other key and its digest."""
    assert text_hits(journey.db, WORDS) == []
    row = journey.sql('SELECT question, question_removed_at, status, selected_support_ids, operation_id FROM knowledge_answers WHERE id = %s',
                      (answer_id,))[0]
    assert row['question'] == '' and row['question_removed_at'] is not None
    after = scope_row(journey, answer_id)
    assert after['query_scope']['text'] == '' and after['query_scope']['logical_terms'] == []
    assert set(after['query_scope']) == set(scope_before['query_scope'])
    assert {k: v for k, v in after['query_scope'].items() if k not in {'text', 'logical_terms'}} == {
        k: v for k, v in scope_before['query_scope'].items() if k not in {'text', 'logical_terms'}}
    assert after['coverage'] == scope_before['coverage']
    read = KnowledgeAssistant(journey.db).read(answer_id, MARKETER)
    assert (read['question'], read['question_state']) == (None, 'removed')
    result = journey.app.handle('GET', f"/knowledge/results/{read['knowledge_query']['result_id']}")
    assert result.status == 200 and not any(word in result.body.decode().lower() for word in ('jiyeon', 'rash', 'cushion'))


def test_e79_ac10_deletion_removes_the_prose_from_every_table(stack):
    journey = Journey(stack)
    journey.publish('account-1', 'Aster skincare')
    conversation_id, turn_id, answer_id = private_thread(journey)
    assert text_hits(journey.db, WORDS)
    scope_before = scope_row(journey, answer_id)
    usage = journey.count('cost_operations')
    assert journey.delete(conversation_id)[1]['data']['status'] == 'deleted'
    assert_removed(journey, answer_id, scope_before)
    assert journey.count('cost_operations') == usage
    data = journey.api.get(f'/answers/{answer_id}')[1]['data']
    assert (data['question'], data['question_state'], data['turn']) == (None, 'removed', None)
    del turn_id


def test_e79_ac10_expiry_removes_the_prose_from_every_table(stack):
    journey = Journey(stack)
    journey.publish('account-1', 'Aster skincare')
    conversation_id, _, answer_id = private_thread(journey)
    scope_before = scope_row(journey, answer_id)
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (conversation_id,))
    assert journey.owner.expire() == {'conversations': 1, 'drafts': 0, 'answers': 1}
    assert_removed(journey, answer_id, scope_before)
    assert journey.log(conversation_id)['state'] == 'expired'
    assert journey.owner.expire() == {'conversations': 0, 'drafts': 0, 'answers': 0}


def test_e73_e105_e81_deletion_confirmation_replays_and_removed_turns(stack):
    journey = Journey(stack)
    journey.publish()
    create_request = rid()
    conversation_id = journey.conversation(title='Aster', request_id=create_request)
    send_request = rid()
    turn_id = journey.turn(conversation_id, 'Aster', 0, request_id=send_request)
    journey.prepare(turn_id)
    before = snapshot(journey.db)
    assert reason(journey.delete(conversation_id, confirmed=False)[1]) == ('invalid_request', 'deletion_confirmation_required')
    assert reason(journey.delete(conversation_id, confirmed='true')[1]) == ('invalid_request', 'invalid_conversation_request')
    assert snapshot(journey.db) == before
    deletion = rid()
    assert journey.delete(conversation_id, request_id=deletion)[1]['data']['status'] == 'deleted'
    log = journey.log(conversation_id)
    assert (log['state'], log['title'], log['turns']) == ('deleted', None, [])
    assert journey.api.get('/conversations')[1]['data']['conversations'] == []
    calls, operations = len(journey.model.calls), journey.count('cost_operations')
    assert reason(journey.send(conversation_id, 'Aster', 0, request_id=send_request)[1]) == ('conflict', 'conversation_deleted')
    assert reason(journey.send(conversation_id, 'Birch', 1)[1]) == ('conflict', 'conversation_deleted')
    assert (len(journey.model.calls), journey.count('cost_operations')) == (calls, operations)
    assert journey.delete(conversation_id, request_id=deletion)[1]['data']['status'] == 'duplicate'
    assert journey.create(title='Aster', request_id=create_request)[1]['data'] == {
        'status': 'duplicate', 'conversation_id': conversation_id, 'turn_id': None, 'answer_id': None, 'head': 1, 'draft_version': None, 'state': None}
    removed = journey.sql('SELECT state, removed_at FROM assistant_conversations WHERE id = %s', (conversation_id,))[0]
    status, body = journey.delete(conversation_id)
    assert (status, reason(body)) == (409, ('conflict', 'conversation_deleted'))
    assert journey.sql('SELECT state, removed_at FROM assistant_conversations WHERE id = %s', (conversation_id,))[0] == removed
    for call in (journey.prepare, journey.cancel, journey.sources):
        assert reason(call(turn_id)[1]) == ('not_found', 'conversation_turn_not_found')
    # E105: a new deletion request on an expired conversation.
    expired = journey.conversation()
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (expired,))
    journey.owner.expire()
    stored = journey.sql('SELECT state, removed_at FROM assistant_conversations WHERE id = %s', (expired,))[0]
    assert reason(journey.delete(expired)[1]) == ('conflict', 'conversation_expired')
    assert journey.sql('SELECT state, removed_at FROM assistant_conversations WHERE id = %s', (expired,))[0] == stored


def test_e51_a_deletion_during_preparation_removes_the_question_of_the_new_answer(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    turn_id = journey.turn(conversation_id, 'Aster Jiyeon', 0)
    journey.model.on_call = lambda: journey.owner.delete(conversation_id, MARKETER, request_id=rid(), confirmed=True)
    status, body = journey.prepare(turn_id)
    assert (status, reason(body)) == (404, ('not_found', 'conversation_turn_not_found'))
    row = journey.sql("SELECT a.question, a.question_removed_at, a.operation_id, r.query_scope FROM knowledge_answers a "
                      "JOIN knowledge_query_results r ON r.id = a.query_result_id WHERE a.request_id = %s", ('k1:turn:' + turn_id,))[0]
    assert row['question'] == '' and row['question_removed_at'] is not None and row['operation_id'] is not None
    assert row['query_scope']['logical_terms'] == [] and row['query_scope']['text'] == ''
    assert journey.count('conversation_turns') == 0 and text_hits(journey.db, ('jiyeon',)) == []


def test_ac10_answers_can_exceed_the_limit(stack):
    """C5: the limit bounds the removed conversations; `answers` also counts every answer of a removed conversation."""
    journey = Journey(stack)
    journey.publish('account-1', 'Aster skincare')
    conversation_id = journey.conversation()
    journey.answered(conversation_id, 'Aster skincare', 0)
    journey.answered(conversation_id, 'Aster price', 1)
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (conversation_id,))
    assert journey.owner.expire(limit=1) == {'conversations': 1, 'drafts': 0, 'answers': 2}


def test_e74_e80_e109_each_command_expires_first_and_a_refusal_keeps_the_expiry(stack):
    journey = Journey(stack)
    journey.publish()
    expired = [journey.conversation() for _ in range(101)]
    _, answer_id = journey.answered(expired[0], 'Aster', 0)
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = ANY(%s::uuid[])", (expired,))
    assert journey.log(expired[0])['state'] == 'expired' and journey.count('conversation_turns') == 1
    assert journey.create()[1]['data']['status'] == 'created'
    assert journey.sql("SELECT count(*) AS n FROM assistant_conversations WHERE state = 'expired'")[0]['n'] == 101
    assert journey.count('conversation_turns') == 0
    assert journey.api.get(f'/answers/{answer_id}')[1]['data']['question'] is None
    assert journey.owner.expire() == {'conversations': 0, 'drafts': 0, 'answers': 0}
    # E109: a refused send still expires another conversation and changes nothing of its target.
    target, other = journey.conversation(), journey.conversation()
    journey.turn(target, 'Aster', 0)
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (other,))
    rows = journey.sql('SELECT t::text AS row FROM assistant_conversations t WHERE id = %s UNION ALL '
                       'SELECT t::text FROM conversation_turns t WHERE conversation_id = %s UNION ALL '
                       'SELECT t::text FROM conversation_drafts t WHERE conversation_id = %s', (target, target, target))
    assert reason(journey.send(target, '   ', 1)[1]) == ('invalid_request', 'invalid_conversation_input')
    assert journey.log(other)['state'] == 'expired'
    assert journey.sql('SELECT t::text AS row FROM assistant_conversations t WHERE id = %s UNION ALL '
                       'SELECT t::text FROM conversation_turns t WHERE conversation_id = %s UNION ALL '
                       'SELECT t::text FROM conversation_drafts t WHERE conversation_id = %s', (target, target, target)) == rows


def test_e102_e72_shorter_retention_applies_to_existing_rows_in_database_time(stack):
    journey = Journey(stack, storage=settings(retention_days=90, draft_retention_days=90))
    conversation_id = journey.conversation()
    kept = journey.conversation()
    journey.save(kept, 'old note', 0)
    journey.sql("UPDATE assistant_conversations SET last_activity_at = last_activity_at - interval '10 days' WHERE id = %s", (conversation_id,))
    journey.sql("UPDATE conversation_drafts SET saved_at = saved_at - interval '10 days' WHERE conversation_id = %s", (kept,))
    assert journey.log(conversation_id)['state'] == 'active' and journey.log(kept)['draft']['state'] == 'saved'
    journey.restart(settings(retention_days=7, draft_retention_days=7))
    assert journey.log(conversation_id)['state'] == 'expired'
    assert conversation_id not in [item['conversation_id'] for item in journey.api.get('/conversations')[1]['data']['conversations']]
    draft = journey.log(kept)['draft']
    assert (draft['state'], draft['text']) == ('expired', None)
    assert journey.owner.expire() == {'conversations': 1, 'drafts': 1, 'answers': 0}
    assert journey.log(kept)['draft']['state'] == 'expired'
    # E72: an expired empty draft and a draft never saved read as empty.
    empty = journey.conversation()
    journey.save(empty, '', 0)
    journey.sql("UPDATE conversation_drafts SET expires_at = now() - interval '1 second' WHERE conversation_id = %s", (empty,))
    assert journey.log(empty)['draft']['state'] == 'empty' and journey.log(journey.conversation())['draft']['state'] == 'empty'


def cli_config(tmp_path, db, monkeypatch, conversations=None):
    from test_pilot_configuration import write_config
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    document = {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema},
                'local': {'actor_id': MARKETER.actor_id, 'evidence_dir': str(tmp_path / 'evidence')}}
    if conversations is not None:
        document['conversations'] = conversations
    return write_config(tmp_path, document)


def invoke(capsys, path, *args, expected=0):
    """Run ``smi-ingest``; an argument error exits through ``SystemExit`` with its code."""
    try:
        code = main(['--config', str(path), *args])
    except SystemExit as exit_:
        code = exit_.code
    assert code == expected
    return json.loads(capsys.readouterr().out)


def test_e19_e28_e32_expire_conversations_runs_with_storage_off_and_refuses_bad_limits(stack, tmp_path, monkeypatch, capsys):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    journey.answered(conversation_id, 'Aster', 0)
    journey.save(conversation_id, 'x', 0)
    path = cli_config(tmp_path, journey.db, monkeypatch)
    journey.restart(None)
    assert reason(journey.api.get('/conversations')[1]) == ('configuration_required', 'conversation_persistence_disabled')
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (conversation_id,))
    before = snapshot(journey.db)
    for arguments in (('--lim', '5'), ('--limit', '0'), ('--limit', '10001'), ('--limit', 'x'), ('--limit', '-1')):
        assert invoke(capsys, path, 'expire-conversations', *arguments, expected=2) == {'status': 'failed', 'code': 'invalid_arguments'}
    assert snapshot(journey.db) == before
    assert invoke(capsys, path, 'expire-conversations', '--limit', '10') == {'status': 'expired', 'conversations': 1, 'drafts': 0, 'answers': 1}
    assert invoke(capsys, path, 'expire-conversations') == {'status': 'expired', 'conversations': 0, 'drafts': 0, 'answers': 0}


def test_e80_the_command_without_limit_removes_every_expired_conversation(stack, tmp_path, monkeypatch, capsys):
    journey = Journey(stack)
    expired = [journey.conversation() for _ in range(101)]
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = ANY(%s::uuid[])", (expired,))
    path = cli_config(tmp_path, journey.db, monkeypatch, conversations=dict(settings().document()))
    assert invoke(capsys, path, 'expire-conversations', '--limit', '100')['conversations'] == 100
    assert invoke(capsys, path, 'expire-conversations') == {'status': 'expired', 'conversations': 1, 'drafts': 0, 'answers': 0}


def test_ac1_migrate_installs_the_conversation_tables_after_the_answer_storage(stack, tmp_path, monkeypatch, capsys):
    db = stack[0]
    path = cli_config(tmp_path, db, monkeypatch)
    assert invoke(capsys, path, 'migrate') == {'status': 'migrated'}
    tables = {row['table_name'] for row in sql(db, 'SELECT table_name FROM information_schema.tables WHERE table_schema = current_schema()')}
    assert {'assistant_conversations', 'conversation_turns', 'turn_context_members', 'conversation_drafts'} <= tables
    columns = {row['column_name'] for row in sql(db, "SELECT column_name FROM information_schema.columns WHERE table_name = 'knowledge_answers' "
                                                     'AND table_schema = current_schema()')}
    assert 'question_removed_at' in columns
    assert invoke(capsys, path, 'migrate') == {'status': 'migrated'}


def test_e58_the_installed_command_runs_through_uv_with_a_foreign_virtual_environment(stack, tmp_path, monkeypatch):
    """E58: ``uv run --locked smi-ingest expire-conversations --limit 10`` from the checkout with a foreign ``VIRTUAL_ENV``."""
    import os
    import shutil
    import subprocess
    from pathlib import Path
    journey = Journey(stack)
    expired = journey.conversation()
    journey.sql("UPDATE assistant_conversations SET expires_at = now() - interval '1 second' WHERE id = %s", (expired,))
    path = cli_config(tmp_path, journey.db, monkeypatch)
    foreign = tmp_path / 'foreign-venv'
    (foreign / 'bin').mkdir(parents=True)
    environment = {**os.environ, 'VIRTUAL_ENV': str(foreign), 'PILOT_TEST_DATABASE': journey.db.dsn}
    uv = shutil.which('uv') or 'uv'
    result = subprocess.run([uv, 'run', '--locked', 'smi-ingest', '--config', str(path), 'expire-conversations', '--limit', '10'],
                            cwd=Path(__file__).resolve().parents[1], env=environment, capture_output=True, text=True, timeout=300,
                            stdin=subprocess.DEVNULL)
    assert result.returncode == 0, result.stdout + result.stderr
    lines = result.stdout.strip().splitlines()
    assert len(lines) == 1 and json.loads(lines[0]) == {'status': 'expired', 'conversations': 1, 'drafts': 0, 'answers': 0}
