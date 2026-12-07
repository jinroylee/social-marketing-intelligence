"""S12 row E59 through the real server: after a support withdrawal, R14 no longer returns the dependent
values, and the next revalidation of the real client modules removes them from the shortlist view."""

from __future__ import annotations

import json
import select
import shutil
import subprocess
from pathlib import Path

import pytest

from decisions_support import build_f12, by_native, deny, make_app, recommend, served, start

ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / 'tests/client/decisions-http.mjs'
DEPENDENT = ('reason', 'rationale', 'gaps', 'evidence')
pytestmark = pytest.mark.skipif(shutil.which('node') is None, reason='node is required for the client revocation check')


def item(elements: list[dict], candidate_id: str) -> list[dict]:
    """The elements of one selected item: its `li` and every element inside it, in document order."""
    start = next(i for i, node in enumerate(elements) if node['attrs'].get('data-selected-id') == candidate_id)
    end = next((i for i in range(start + 1, len(elements)) if 'data-selected-id' in elements[i]['attrs']
                or elements[i]['attrs'].get('data-coverage') is not None), len(elements))
    return elements[start:end]


def fields(nodes: list[dict]) -> dict[str, str]:
    return {node['attrs']['data-field']: node['own'] for node in nodes if 'data-field' in node['attrs']}


def test_e59_withdrawal_removes_dependent_values_from_r14_and_from_the_client_on_revalidation(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    with served(app) as client:
        campaign = start(client, fixture.brief())
        status, saved = recommend(client, campaign)
        assert status == 200, saved
        shortlist_id = saved['receipt']['shortlist_id']
        status, before = client.get(f'/shortlists/{shortlist_id}')
        selected = by_native(before['data']['selected'])
        a1, a2 = selected['a1-creator'], selected['a2-creator']
        assert status == 200 and a1['reason'] and a1['evidence'] and a1['gaps'], a1
        process = subprocess.Popen([shutil.which('node'), str(SCRIPT), client.url,
                                    f"?view=shortlist&campaign={campaign['campaign_id']}&shortlist={shortlist_id}",
                                    json.dumps([['snapshot'], ['pause'], ['focus']])],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            lines = []
            while not lines or lines[-1] != 'READY':
                ready, _, _ = select.select([process.stdout], [], [], 60)
                line = process.stdout.readline().strip() if ready else ''
                assert line, process.stderr.read() if process.poll() is not None else 'no output'
                lines.append(line)
            shown = json.loads(lines[-2].removeprefix('SNAPSHOT '))['elements']
            deny(fixture.db, fixture.posts['a1']['observation_id'])
            status, after = client.get(f'/shortlists/{shortlist_id}')
            process.stdin.write('GO\n')
            process.stdin.flush()
            stdout, stderr = process.communicate(timeout=60)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=5)
    assert process.returncode == 0, stdout + stderr
    final = json.loads(stdout.strip().splitlines()[-1].removeprefix('REPORT '))['elements']
    by_id = {entry['candidate_id']: entry for entry in after['data']['selected']}
    withdrawn = by_id[a1['candidate_id']]
    assert status == 200 and withdrawn['candidate_id'] == a1['candidate_id'] and withdrawn['position'] == a1['position']
    assert [withdrawn[key] for key in ('reason', 'rationale', 'gaps', 'evidence')] == [None, None, None, None]
    assert by_id[a2['candidate_id']]['reason'] == a2['reason'], 'the other item is unchanged'
    before_a1, after_a1 = item(shown, a1['candidate_id']), item(final, a1['candidate_id'])
    assert set(DEPENDENT) <= set(fields(before_a1)), fields(before_a1)
    assert after_a1[0]['attrs']['data-position'] == str(a1['position']), 'the ID and position stay'
    assert not set(DEPENDENT) & set(fields(after_a1)), fields(after_a1)
    assert any('data-review-required' in node['attrs'] for node in after_a1)
    removed = [fields(before_a1)['reason'], *(node['own'] for node in before_a1 if 'data-evidence-id' in node['attrs'])]
    assert removed and not any(value in node['own'] for node in after_a1 for value in removed if value)
    assert fields(item(final, a2['candidate_id']))['reason'] == a2['reason']
