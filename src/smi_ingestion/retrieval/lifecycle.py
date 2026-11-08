"""Index writes share canonical source locks and the caller's transaction."""

from psycopg.types.json import Jsonb

from ..evidence import policy_allows, policy_from_json
from .terms import INDEX_VERSION, index_terms


def purge(connection, observation_id):
    """Permanently remove retained index terms for one already locked observation."""
    connection.execute('UPDATE source_observations SET retrieval_purged=TRUE WHERE id=%s', (observation_id,))
    for table in ('field_assertions', 'metric_observations'):
        connection.execute(f"UPDATE {table} SET retrieval_terms='{{}}',retrieval_version=%s,retrieval_limited=FALSE "
                           'WHERE derivation_id IN (SELECT id FROM derivations WHERE observation_id=%s)', (INDEX_VERSION, observation_id))


def rebuild(connection, *, observation_ids=None, workspace_id=None):
    """Idempotently backfill eligible rows; tombstones survive restoration/remapping.

    Exactly one owner scope is required. Source locks precede canonical/index writes;
    this operation never commits a supplied connection or invokes another owner.
    """
    if (observation_ids is None) == (workspace_id is None):
        raise ValueError('retrieval_rebuild_scope_required')
    predicate, params = ('o.id=ANY(%s::uuid[])', (list(observation_ids),)) if observation_ids is not None else ('r.workspace_id=%s', (workspace_id,))
    rows = connection.execute('SELECT o.id,o.policy,o.retrieval_purged FROM source_observations o JOIN ingestion_runs r ON r.id=o.run_id '
                              'WHERE ' + predicate + ' ORDER BY o.id FOR UPDATE OF o', params).fetchall()
    from ..dependencies import SourceDependencies

    SourceDependencies().reconcile(connection, observation_ids=[r['id'] for r in rows])
    rows = connection.execute('SELECT id,policy,retrieval_purged FROM source_observations WHERE id=ANY(%s::uuid[]) ORDER BY id', ([r['id'] for r in rows],)).fetchall()
    result = {'observations': len(rows), 'indexed_rows': 0, 'limited_rows': 0, 'purged_observations': 0}
    for row in rows:
        policy = policy_from_json(row['policy'])
        if row['retrieval_purged'] or not policy_allows(policy, 'retain'):
            purge(connection, row['id'])
            result['purged_observations'] += 1
            continue
        if not policy_allows(policy, 'process'):
            continue
        for table, column in (('field_assertions', 'value'), ('metric_observations', 'NULL')):
            items = connection.execute(f'SELECT f.id,{column if column == "NULL" else "f." + column} AS value,e.native_id'
                                       + (',f.state' if table == 'field_assertions' else '')
                                       + f' FROM {table} f JOIN derivations d ON d.id=f.derivation_id JOIN external_identities e ON e.entity_id=f.entity_id '
                                       'WHERE d.observation_id=%s AND d.active AND f.retrieval_version IS DISTINCT FROM %s', (row['id'], INDEX_VERSION)).fetchall()
            updates = []
            for item in items:
                values = [item['native_id']]
                if table == 'field_assertions' and item['state'] == 'observed':
                    values.append(item['value'])
                terms, limited = index_terms(values)
                updates.append({'id': str(item['id']), 'terms': terms, 'limited': limited})
                result['limited_rows'] += int(limited)
            if updates:
                connection.execute(f'UPDATE {table} f SET retrieval_terms=x.terms,retrieval_limited=x.limited,retrieval_version=%s '
                                   'FROM jsonb_to_recordset(%s) AS x(id uuid,terms text[],limited boolean) WHERE f.id=x.id', (INDEX_VERSION, Jsonb(updates)))
            result['indexed_rows'] += len(updates)
    return result
