"""The rows P1 to P34 of S29 AC20: the recorded base renders against the N1 render over the same database rows (E153, E157).

`tests/fixtures/s29/make_legacy.py` wrote the pages of `tests/fixtures/s29` from the real owners at the base commit. Each case is
built again here by the same builder, so the stable names give equal identities on both sides. The N1 side is the shell and the
reads of the real server, rendered by the real client modules.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

from s29_support import CASES, OWNER_KINDS, build_case, inbox_app, open_inbox
from test_review import running

FIXTURES = Path(__file__).parent / 'fixtures' / 's29'
UNKNOWN = '00000000-0000-4000-8000-000000000029'
SEEN: set[str] = set()
pytestmark = pytest.mark.xdist_group('s29_parity')  # the last test compares what the cases of this process checked
KINDS = {'X volume alert': 'volume', 'Semantic X alert': 'controversy', 'X engagement alert': 'engagement', 'Semantic shift X alert': 'semantic_shift'}


def row(name: str, condition: bool, detail: object = '') -> None:
    """One parity row holds for one entry."""
    assert condition, f'{name} {json.dumps(detail, ensure_ascii=False)}'
    SEEN.add(name)


def text_of(markup: str) -> str:
    """The visible text of base markup: tags removed, entities decoded, white space joined."""
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', markup))).strip()


def links_of(markup: str) -> list[tuple[str, str]]:
    return [(html.unescape(href), text_of(label)) for href, label in re.findall(r'<a [^>]*?href="([^"]*)"[^>]*>(.*?)</a>', markup, re.DOTALL)]


def shown_time(value: str) -> str:
    """The N1 form of a base time."""
    return re.sub(r'^(\d{4}-\d\d-\d\d)T(\d\d:\d\d:\d\d)\+00:00$', r'\1 \2 (UTC)', value)


@dataclass
class Item:
    """One item of the N1 list: its texts and links with stable identities."""

    text: list[str]
    links: list[tuple[str, str]]

    def after(self, label: str) -> str | None:
        return self.text[self.text.index(label) + 1] if label in self.text else None


def items_of(page: dict) -> dict[str, Item]:
    """The items of a list by the address of their heading, which is the address of the base entry."""
    items = [Item(entry['text'], [tuple(link) for link in entry['links']]) for entry in page['items']]
    return {item.links[0][0]: item for item in items}


def check_task(message: str, links: list[tuple[str, str]], item: Item) -> None:
    """P22 to P34 for the text and the links of one base completion."""
    hrefs = [href for href, _ in item.links]
    [outcome] = re.findall(r'(Usable update completed|Partial update completed|No usable update|Task failed)\.', message)
    row('P22', item.after('Outcome') == outcome, (message, item.text))
    if found := re.search(r'Published members: (\d+); currently available: (\d+)\.', message):
        row('P23', (item.after('Published members'), item.after('Currently available')) == found.groups(), item.text)
    else:
        row('P23', 'No new publication.' in message and 'No new publication.' in item.text, item.text)
    row('P24', item.after('Remaining inputs') == re.search(r'Remaining inputs: (\w+)\.', message)[1], item.text)
    if found := re.search(r'Failure: (\w+) / (\w+)\.', message):
        phase, code = found.groups()
        assert (phase, code) == ('ingestion', 'normalization_failed')
        row('P25', item.after('Failure phase') == 'Ingestion' and item.after('Reason code') == 'The records could not be normalized.', item.text)
    if found := re.search(r'Support unavailable: (\d+) member\(s\)\.', message):
        row('P26', f'Support unavailable: {found[1]} member(s).' in item.text, item.text)
    for href, label in links:
        if href.startswith('/tasks/'):
            row('P27', (href, label) in item.links, item.links)
    [(code, completed)] = re.findall(r'Outcome: (\w+) · Completed: (\S+)', message)
    row('P28', item.after('Time') == shown_time(completed) and code not in item.text, item.text)
    counts = re.search(r'Requested inputs: (\w+) · Collected: (\w+) · Ingested: (\w+) · Quarantined: (\w+)', message).groups()
    row('P29', [item.after(label) for label in ('Requested inputs', 'Collected', 'Ingested', 'Quarantined')] == list(counts), item.text)
    row('P30', 'Coverage is limited to requested inputs. ' in message and 'Coverage is limited to requested inputs.' in item.text)
    row('P19', 'Market coverage is unknown.' in message and 'Market coverage is unknown.' in item.text)
    for href, label in links:
        if href.startswith('/knowledge/publications/'):
            row('P31', href.endswith('?include_synthetic=yes') and (href, label) in item.links, item.links)
        elif label in ('Campaign', 'Original saved shortlist'):
            row('P32', (href, label) in item.links, item.links)
        elif label == 'Offer to regenerate':
            sentence = 'New published support is available. Saved recommendations stay unchanged.'
            row('P33', (href, label) in item.links and sentence in message and sentence in item.text, item.links)
    for lost in re.findall(r'Publication \S+: current support unavailable\.', message):
        row('P31', lost in item.text and not any(href.startswith('/knowledge/publications/') for href in hrefs), item.text)
    if found := re.search(r'Regeneration offer unavailable: (\w+)\. (This completion offers no new currently usable evidence\.)', message):
        [shown] = [line for line in item.text if line.startswith('Regeneration offer unavailable: ')]
        row('P34', shown == 'Regeneration offer unavailable: ' + REASONS[found[1]] and found[2] in item.text and not any('offer' in href for href in hrefs), item.text)


REASONS = {'published_support_unavailable': 'The published support is not available now.', 'no_new_usable_evidence': 'The task published no new usable evidence.'}


def check_alert(kind: str, message: str, item: Item) -> None:
    """P12 to P19 for the sentence of one base alert."""
    lost = 'unavailable' in message
    if lost:
        name = {'volume': 'P15', 'controversy': 'P16', 'engagement': 'P17', 'semantic_shift': 'P18'}[kind]
        row(name, 'Current support unavailable; no current claim' in item.text and 'Sample' not in item.text, item.text)
        return
    if message.endswith('cannot be read.'):
        row('P18', 'The current finding of this alert cannot be read.' in item.text and 'Sample' not in item.text, item.text)
        return
    supplied = 'X recent-search sample' in message or 'Supplied X sample' in message or 'supplied X sample' in message
    sample = item.after('Sample') == ('Supplied X sample' if supplied else 'Synthetic sample')
    if kind == 'volume':
        baseline, bound, detection = re.search(r'(\d+) → (at least )?(\d+) distinct X posts', message).groups()
        counts = (item.after('Baseline window, distinct X posts'), item.after('Detection window, distinct X posts'))
        row('P14' if supplied else 'P12', counts == (baseline, detection) and sample, item.text)
        text = 'At least this number (lower bound); more provider results were not collected' if bound else 'Exact count'
        assert item.after('Detection count') == text
        if bound:
            row('P13', 'more provider results were not collected' in message, message)
    elif kind == 'controversy':
        note = next(line for line in item.text if 'provisional automated signal' in line)
        row('P16', sample and 'not a verified controversy' in note and 'no change over time is claimed' in note, item.text)
    elif kind == 'engagement':
        medians = re.search(r'median likes (\d+(?:\.\d+)?) → (\d+(?:\.\d+)?)', message).groups()
        age = 'Young posts; the age is an upper bound from the receipt time' if 'upper bound' in message else 'Measured post age'
        row('P17', sample and (item.after('Baseline window, median likes'), item.after('Detection window, median likes')) == medians
            and item.after('Post age') == age, item.text)
    else:
        verb, *values = re.search(r'share (\w+) from ([\d.]+)% \((\d+)/(\d+) posts\) to ([\d.]+)% \((\d+)/(\d+) posts\)', message).groups()
        labels = ('coded negative share (%)', 'posts coded negative', 'posts with a valid code')
        shown = [item.after(f'{window} window, {label}') for window in ('Baseline', 'Detection') for label in labels]
        row('P18', sample and item.after('Coded negative share') == verb.capitalize() and shown == values
            and any('not verified public opinion' in line for line in item.text), item.text)
    # The base controversy sentence did not state the market coverage; N1 states it on each item.
    row('P19', (kind == 'controversy' or 'Market coverage is unknown.' in message) and 'Market coverage is unknown.' in item.text)


@pytest.mark.parametrize('key', list(CASES))
def test_e153_the_n1_list_and_page_hold_each_fact_of_the_base_pages(stack, tmp_path, monkeypatch, key):
    case = build_case(key, stack, tmp_path, monkeypatch)
    app = inbox_app(case.app)
    events = case.app.inbox.list(case.app.actor)
    with running(app) as url:
        listed = open_inbox(url)
        korean = open_inbox(url, locale='ko')
        detail = open_inbox(url, '/inbox/' + events[0]['event_id']) if events else None
    assert listed.status == 200
    page = json.loads(case.stable(json.dumps(listed.page, ensure_ascii=False)))
    base = (FIXTURES / f'legacy-{key}.html').read_text(encoding='utf-8')
    main = base[base.index('<main'):base.index('</main>')]
    items = items_of(page)
    # P1, P2, P5, P6, P7: the heading, the two sentences of the list and the empty state.
    row('P1', '<h1>Completion inbox</h1>' in main and page['title'] == 'Completion inbox')
    row('P2', 'Publication availability is checked when reopened.' in text_of(main)
        and any('Publication availability is checked when reopened.' in line for line in page['text']))
    assert not any('Latest 100' in line for line in page['text'])  # P2: "Load more" replaces the bound; `inbox-screen.test.mjs` opens the next page
    row('P7', 'current source support is checked when reopened.' in text_of(main)
        and any('Current source support of an alert is checked when reopened.' in line for line in page['text']))
    if 'No completed tasks yet.' in text_of(main) and not items:
        row('P5', 'No completed tasks and no monitoring alerts yet.' in page['text'])
    row('P6', 'Monitoring alerts' in text_of(main) and all(text[0].startswith(tuple(KINDS)) for text in
        (item.text for href, item in items.items() if href.startswith('/monitoring/'))))
    # P3: one item for each base entry, newest first.
    entries = re.findall(r'<section class="panel">.*?</section>', main, re.DOTALL)
    found: list[str] = []
    for entry in entries:
        links, message = links_of(entry), text_of(entry)
        [(href, label)] = [link for link in links if link[0].startswith(('/inbox/', '/monitoring/'))]
        found.append(href)
        item = items[href]
        name, stamp = label.rsplit(' ', 1)
        kind = KINDS.get(name)
        place = {None: 'P4', 'volume': 'P8', 'controversy': 'P9', 'engagement': 'P10', 'semantic_shift': 'P11'}[kind]
        row(place, item.links[0] == (href, f'{name} {shown_time(stamp)}'), item.links)
        if kind is None:
            check_task(message, links, item)
        else:
            check_alert(kind, message, item)
    row('P3', set(found) == set(items) and len(found) == len(page['items']), (found, list(items)))
    times = [item['created_at'] for item in listed.items]
    assert times == sorted(times, reverse=True)
    if key == 'each-kind':
        assert {item['owner_kind'] for item in listed.items} == set(OWNER_KINDS)
    # P20, P21 and the rows of both pages: the page of the first completion.
    if detail is not None:
        shown = json.loads(case.stable(json.dumps(detail.page, ensure_ascii=False)))
        base = (FIXTURES / f'legacy-{key}-detail.html').read_text(encoding='utf-8')
        main = base[base.index('<main'):base.index('</main>')]
        row('P20', '<h1>Task completion</h1>' in main and shown['title'] == 'Task completion')
        row('P21', ('/inbox', 'Completion inbox') in [tuple(link) for link in shown['links']] and '/inbox' in [href for href, _ in links_of(main)])
        check_task(text_of(main), links_of(main), Item(shown['text'], [tuple(link) for link in shown['links']]))
    # KO: the same values, links and places with the KO texts.
    assert korean.page['values'] == listed.page['values'] and korean.hrefs == listed.hrefs
    assert len(korean.page['text']) == len(listed.page['text']) and korean.page['title'] != listed.page['title']
    catalog = english_texts()
    assert [line for line in korean.page['text'] if line in catalog] == []


def english_texts() -> set[str]:
    """The EN texts of the inbox catalog that hold an English word and differ from the KO text of the key."""
    source = (Path(__file__).parents[1] / 'src/smi_review/static/client/catalogs.mjs').read_text(encoding='utf-8')
    pairs: dict[str, list[str]] = {}
    for key, single, double in re.findall(r"^\s*'(inbox\.[^']+)': (?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"),?$", source, re.MULTILINE):
        pairs.setdefault(key, []).append(single or double)
    assert len(pairs) > 300 and all(len(texts) == 2 for texts in pairs.values())
    return {texts[0] for texts in pairs.values() if texts[0] != texts[1]}


def test_each_parity_row_was_checked(request):
    """Runs after the cases of this file, in one worker; a run of a part of the file can only show rows of the table."""
    table = {f'P{index}' for index in range(1, 35)}
    part = len([item for item in request.session.items if item.name.startswith('test_e153_')]) != len(CASES)
    assert table >= SEEN if part else table == SEEN


def test_e157_the_recorded_pages_are_the_files_of_the_manifest():
    first, *lines = (FIXTURES / 'MANIFEST.sha256').read_text(encoding='utf-8').splitlines()
    assert re.fullmatch(r'# base [0-9a-f]{40}', first)
    assert first.removeprefix('# base ') in (FIXTURES / 'make_legacy.py').read_text(encoding='utf-8')
    listed = {name: digest for digest, name in (line.split('  ', 1) for line in lines)}
    assert set(listed) == {path.name for path in FIXTURES.iterdir() if path.suffix in {'.html', '.json'}}
    assert {name for name, digest in listed.items() if hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest() != digest} == set()
    page = text_of((FIXTURES / 'legacy-each-kind.html').read_text(encoding='utf-8'))
    assert [page.count(label) for label in ('Completion 2026', *(name + ' 2026' for name in KINDS))] == [1] * 5
