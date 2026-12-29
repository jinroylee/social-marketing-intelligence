"""Shared L1 helpers: the real field shape of one returned keyword row with invented values. No helper calls a live provider."""

from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from s27_support import query
from s28_support import Raw, changed, scripted
from smi_ingestion.adapters.tiktok_keyword import TikTokKeywordMapper
from smi_ingestion.contracts import RunLimits
from smi_ingestion.evidence import EvidenceError
from smi_knowledge import KnowledgePublications
from smi_tasks import AcquisitionTasks, OfflineTaskWorker
from test_keyword_discovery import approved_task
from test_live_discovery import enabled, live_costs, live_setup
from test_tasks import HUMAN, WORKER

V1, V2 = 'brightdata-tiktok-keyword:v1', 'brightdata-tiktok-keyword:v2'
DATASET = 'gd_lu702nij2f790tmv9h'
SNAPSHOT = 'sd_example1'
DISPLAY_NAME = '試験 スタジオ ✿'
ROW = {'url': 'https://www.tiktok.com/@example/video/1234', 'post_id': '1234', 'profile_id': '9876', 'account_id': 'example',
       'profile_username': DISPLAY_NAME, 'profile_url': 'https://www.tiktok.com/@example', 'description': 'Daily sunscreen review',
       'create_time': '2026-10-03T00:00:00Z', 'play_count': 42, 'digg_count': 5, 'comment_count': 2, 'collect_count': 1, 'share_count': '3',
       'num_share_count': 3, 'profile_followers': 1200, 'region': 'JP', 'is_verified': False, 'post_type': 'video',
       'timestamp': '2026-10-23T04:00:00.000Z', **{f'invented_{number:02}': f'value {number}' for number in range(1, 27)}}
assert len(ROW) == 45


def row(**changes):
    """Row R with changed keys; the value ``...`` removes a key."""
    return changed(ROW, changes)


def reply(**changes):
    return 200, [row(**changes)]


def padded(size, **changes):
    """The reply of row R with filler to ``size`` bytes."""
    empty = len(json.dumps([row(filler='', **changes)]).encode())
    body = json.dumps([row(filler='x' * (size - empty), **changes)]).encode()
    assert len(body) == size
    return 200, Raw(body)


def started(**headers):
    """The 202 reply of the start request."""
    return 202, {'snapshot_id': SNAPSHOT}, headers


def progress(status, headers=None):
    return 200, {'snapshot_id': SNAPSHOT, 'dataset_id': DATASET, 'status': status}, headers or {}


def building(headers=None):
    """The 202 reply of a download request."""
    return 202, {'status': 'building'}, headers or {}


@contextmanager
def v1_state(monkeypatch, *, conflict=False):
    """The mapper has the version v1 in this block. With ``conflict`` it refuses the row as v1 refused a display name."""
    with monkeypatch.context() as patch:
        patch.setattr(TikTokKeywordMapper, 'version', 'v1')
        if conflict:
            def refuse(self, observation, payload):
                raise EvidenceError('discovery_identity_conflict')
            patch.setattr(TikTokKeywordMapper, 'normalize', refuse)
        yield


class Keyword:
    """Task T: approved live keyword tasks with no profile target, one declared unit for each request and a worker clock."""

    def __init__(self, stack, tmp_path, monkeypatch, *replies, ceiling='100', max_requests=10):
        tasks, self.evidence = live_setup(stack, tmp_path)
        self.tasks = AcquisitionTasks(tasks.db, route=replace(tasks.route, limits=RunLimits(max_requests, 10, 10)), authority=tasks.authority,
                                      live_discovery_enabled=True)
        self.db = self.tasks.db
        self.costs = live_costs(self.tasks, ceiling)
        self.replies = list(replies)
        self.calls = scripted(monkeypatch, self.replies)
        self.at = datetime(2026, 10, 23, 4, tzinfo=UTC)

    def wait(self, seconds):
        self.at += timedelta(seconds=seconds)

    def submit(self, request_id='discovery'):
        return approved_task(self.tasks, request_id=request_id)

    def work(self, task_id, **options):
        return OfflineTaskWorker(self.db, self.evidence.root, live_discovery=enabled(), clock=lambda: self.at, **options).run_one(task_id, WORKER)

    def run(self, request_id='discovery', **options):
        return self.work(self.submit(request_id), **options)

    def outstanding(self):
        return self.costs.allowance('live-oct', HUMAN)['outstanding_amount']

    def operations(self, task_id):
        return len(self.costs.list(HUMAN, task_id=task_id))

    def delay(self):
        """The seconds from the worker clock to the saved not-before time of the newest run."""
        [found] = query(self, "SELECT checkpoint->>'not_before' AS due FROM ingestion_runs ORDER BY created_at DESC LIMIT 1")
        return (datetime.fromisoformat(found['due']) - self.at).total_seconds()


def derivations(owner):
    """The mapper key of each derivation of a keyword observation, oldest first."""
    return [found['mapper_key'] for found in query(owner, 'SELECT d.mapper_key FROM derivations d JOIN source_observations o ON o.id=d.observation_id '
                                                          "WHERE o.adapter_id='brightdata-tiktok-keyword' ORDER BY d.created_at,d.id")]


def published(owner, done):
    """The task published one publication with one member; return its assertions."""
    assert (done['outcome'], done['failure'], len(done['publication_ids'])) == ('usable_update', None, 1)
    assert len(KnowledgePublications(owner.db).read(done['publication_ids'][0], HUMAN)['members']) == 1
    return assertions(owner)


def failed(done, code):
    assert (done['outcome'], done['failure']['code'], done['publication_ids']) == ('failure', code, [])
    assert done['coverage']['failed_records'] == 1


def assertions(owner):
    """``{field: (state, value, locator)}`` of the newest keyword derivation."""
    found = query(owner, 'SELECT field,state,value,source_locator FROM field_assertions WHERE derivation_id=(SELECT d.id FROM derivations d '
                         "JOIN source_observations o ON o.id=d.observation_id WHERE o.adapter_id='brightdata-tiktok-keyword' "
                         'ORDER BY d.created_at DESC LIMIT 1)')
    fields = {item['field']: (item['state'], item['value'], item['source_locator']) for item in found}
    assert len(fields) == len(found)
    return fields
