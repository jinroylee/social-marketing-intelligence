"""S18 AC14 parity with the retired graph pages (rows P01–P72, E85, E121).

`BASE_VIEWS` is the base render of `graph_views.search_form`, `graph_views.detail` (selected, empty, unavailable and without
relationships) and the "Action needs attention" page of `/knowledge/graph` at the S18 base `6ae04fc7`, kept as literal text: each data value is a
marker such as `{created_at}`. The test lists every item of these pages (text, input and its default, link, button, accessible name)
and fails when an item has no parity row. A kept row names its catalog keys: each key has an EN and a KO text, and the screen shows
the text in the stated state of `tests/client/graph-parity.mjs`. A dropped row states its decision; a behaviour row names the test
that proves it.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

from smi_review import views

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which('node') or 'node'

BASE_VIEWS = {
    'form': (
        '<h1>Knowledge graph</h1>'
        '<p>Search permitted published entities, then explicitly traverse bounded relationships and inspect their evidence. Matching handles do not establish a shared Creator.</p>'
        '<p role="alert">{code}. Check the bounded filters and try again.</p>'
        '<form action="/knowledge/graph" method="post"><input type="hidden" name="csrf" value="{csrf}">'
        '<input type="hidden" name="request_id" value="{request_id}">'
        '<label>Literal entity text or native identity<input name="text" value=""></label>'
        '<label>Platforms (comma separated)<input name="platforms" value=""></label>'
        '<label>Native namespaces (comma separated)<input name="namespaces" value=""></label>'
        '<label>Kinds: account, content, brand, product (comma separated)<input name="kinds" value=""></label>'
        '<label>Captured from (inclusive timestamp with timezone)<input name="captured_from" value=""></label>'
        '<label>Captured before (timestamp with timezone)<input name="captured_to" value=""></label>'
        '<label>Maximum source members (1–100)<input name="member_limit" value="100"></label>'
        '<label>Maximum entity matches (1–100)<input name="entity_limit" value="50"></label>'
        '<label>Maximum immediate relationships (1–50)<input name="neighbor_limit" value="20"></label><label>'
        '<input type="checkbox" name="include_synthetic" value="yes">Include synthetic development inputs</label>'
        '<p>The default budget is 5,000 combined metadata and candidate inspections, with up to 100 source members at the configured cap. Seed ranking is limited to the inspected window. Results show actual work, truncation and continuation coverage; this form does not automatically fetch another page. Filters select matches; immediate neighbors retain their own identities and may have other kinds or namespaces. Empty filters explore only that bounded sample.</p>'
        '<button type="submit">Search entities</button></form>'
    ),
    'detail_selected': (
        '<h1>Knowledge graph</h1><p><a href="/knowledge/graph">New entity search</a></p>'
        '<p role="alert">{code}. Check traversal bounds and filters.</p><h2>Bounded traversal</h2>'
        '<p>This is a current exploration over the original support sample. Graph membership is not an immutable campaign decision.</p>'
        '<form method="get" action="/knowledge/graph/{search_id}">'
        '<input type="hidden" name="entity" value="{selected_id}">'
        '<input type="hidden" name="include_synthetic" value="yes">'
        '<input type="hidden" name="previous" value="{previous}">'
        '<label>Maximum hops (1–3)<input name="max_hops" value="2"></label>'
        '<label>Maximum nodes including selection (1–100)<input name="node_limit" value="51"></label>'
        '<label>Maximum relationships (1–50)<input name="relationship_limit" value="50"></label>'
        '<label>Maximum traversal edge inspections (1–5000)<input name="work_limit" value="5000"></label>'
        '<label>Direction: both, incoming, outgoing<input name="direction" value="both"></label>'
        '<label>Neighbor kinds (comma separated)<input name="kinds" value=""></label>'
        '<label>Neighbor platforms (comma separated)<input name="platforms" value=""></label>'
        '<label>Neighbor native namespaces (comma separated)<input name="namespaces" value=""></label>'
        '<label>Relationship predicates (comma separated)<input name="predicates" value=""></label>'
        '<label>Bases: observed, derived, human (comma separated)<input name="bases" value=""></label>'
        '<label>Exact source observation IDs for all displayed facts (comma separated)<input name="observation_ids" value="">'
        '</label>'
        '<p>Entity filters apply at each step; filtered entities cannot bridge a path. Work bounds count edge inspections after the finite saved-support projection is built.</p>'
        '<button type="submit">Apply traversal filters</button></form><p>'
        '<a href="/knowledge/graph/{search_id}?max_hops=2&amp;node_limit=51&amp;relationship_limit=50&amp;work_limit=5000&amp;direction=both&amp;kinds=&amp;platforms=&amp;namespaces=&amp;predicates=&amp;bases=&amp;observation_ids=&amp;entity=%7Bprevious%7D&amp;include_synthetic=yes">Back to previous selection</a>'
        '</p>'
        '<p>Saved {created_at} by {actor_id} ({kind})<br>Saved search method: {method_version}<br>Traversal method: {traversal_method_version}<br>Original selection method: {selection_method_version}</p>'
        '<p><a href="/knowledge/results/{query_result_id}?include_synthetic=yes">Exact original support selection</a>'
        '</p><p>Original coverage: &quot;{coverage}&quot;</p>'
        '<p>Current graph coverage and bounds: {&quot;unavailable_or_superseded_members&quot;: 0}</p>'
        '<p>Traversal coverage and bounds: {&quot;truncated&quot;: true}</p>'
        '<p>Limitations: &quot;{limitations}&quot;</p><p>Original human filters: &quot;{scope}&quot;</p>'
        '<p>Adjacency does not establish identity equivalence. Literal mentions do not establish use or endorsement. Source publication, capture, source-as-of and ingestion dates remain distinct; unknown dates remain unknown.</p>'
        '<p>Synthetic development inputs explicitly enabled.</p>'
        '<p role="status">Traversal truncated at the displayed hop, node, relationship or work bound. This is a partial view.</p>'
        '<h2>Entity matches</h2><ul><li>'
        '<a href="/knowledge/graph/{search_id}?max_hops=2&amp;node_limit=51&amp;relationship_limit=50&amp;work_limit=5000&amp;direction=both&amp;kinds=&amp;platforms=&amp;namespaces=&amp;predicates=&amp;bases=&amp;observation_ids=&amp;entity=%7Bmatch_id%7D&amp;include_synthetic=yes&amp;previous=%7Bselected_id%7D">{match_label}</a> · &quot;{identity}&quot;</li>'
        '</ul><section class="panel"><h3>{selected_label}</h3>'
        '<p>Identity: &quot;{identity}&quot;<br>Label basis: {basis}</p><p>Assertions: &quot;{attributes}&quot;</p>'
        '<p>Metrics: &quot;{metrics}&quot;</p><p>Unknowns: &quot;{unknowns}&quot;</p>'
        '<p>Catalog attribution: &quot;{catalogs}&quot;</p></section><h2>Traversed relationships</h2>'
        '<article class="panel"><div class="graph-edge"><span>'
        '<a href="/knowledge/graph/{search_id}?max_hops=2&amp;node_limit=51&amp;relationship_limit=50&amp;work_limit=5000&amp;direction=both&amp;kinds=&amp;platforms=&amp;namespaces=&amp;predicates=&amp;bases=&amp;observation_ids=&amp;entity=%7Bselected_id%7D&amp;include_synthetic=yes">{selected_label}</a>'
        '</span><span aria-label="directed relationship">→ {predicate} ({edge_basis}) →</span><span>'
        '<a href="/knowledge/graph/{search_id}?max_hops=2&amp;node_limit=51&amp;relationship_limit=50&amp;work_limit=5000&amp;direction=both&amp;kinds=&amp;platforms=&amp;namespaces=&amp;predicates=&amp;bases=&amp;observation_ids=&amp;entity=%7Bneighbor_id%7D&amp;include_synthetic=yes&amp;previous=%7Bselected_id%7D">{neighbor_label}</a>'
        '</span></div><p>Relationship {relationship_id} · basis {edge_basis}</p>'
        '<p>Provisional interpretation: &quot;{interpretation}&quot;</p>'
        '<p>Human catalog configuration: &quot;{catalog}&quot;</p><p>'
        '<a href="https://example.test/e" target="_blank" rel="noopener noreferrer">Open original source ↗</a></p>'
        '<p>Exact support and dates: {&quot;source_reference&quot;: &quot;https://example.test/e&quot;}</p></article>'
        '<h2>Selected entity support</h2><p>'
        '<a href="https://example.test/s" target="_blank" rel="noopener noreferrer">Open original source ↗</a></p>'
        '<p>{&quot;source_reference&quot;: &quot;https://example.test/s&quot;}</p><h2>Reached entity details</h2>'
        '<section class="panel"><h3>{neighbor_label}</h3>'
        '<p>Identity: &quot;{identity}&quot;<br>Label basis: {basis}</p><p>Assertions: &quot;{attributes}&quot;</p>'
        '<p>Metrics: &quot;{metrics}&quot;</p><p>Unknowns: &quot;{unknowns}&quot;</p>'
        '<p>Catalog attribution: &quot;{catalogs}&quot;</p></section>'
    ),
    'detail_empty': (
        '<h1>Knowledge graph</h1><p><a href="/knowledge/graph">New entity search</a></p><h2>Bounded traversal</h2>'
        '<p>This is a current exploration over the original support sample. Graph membership is not an immutable campaign decision.</p>'
        '<form method="get" action="/knowledge/graph/{search_id}">'
        '<label>Maximum hops (1–3)<input name="max_hops" value="1"></label>'
        '<label>Maximum nodes including selection (1–100)<input name="node_limit" value="51"></label>'
        '<label>Maximum relationships (1–50)<input name="relationship_limit" value="50"></label>'
        '<label>Maximum traversal edge inspections (1–5000)<input name="work_limit" value="5000"></label>'
        '<label>Direction: both, incoming, outgoing<input name="direction" value="both"></label>'
        '<label>Neighbor kinds (comma separated)<input name="kinds" value=""></label>'
        '<label>Neighbor platforms (comma separated)<input name="platforms" value=""></label>'
        '<label>Neighbor native namespaces (comma separated)<input name="namespaces" value=""></label>'
        '<label>Relationship predicates (comma separated)<input name="predicates" value=""></label>'
        '<label>Bases: observed, derived, human (comma separated)<input name="bases" value=""></label>'
        '<label>Exact source observation IDs for all displayed facts (comma separated)<input name="observation_ids" value="">'
        '</label>'
        '<p>Entity filters apply at each step; filtered entities cannot bridge a path. Work bounds count edge inspections after the finite saved-support projection is built.</p>'
        '<button type="submit">Apply traversal filters</button></form>'
        '<p>Saved {created_at} by {actor_id} ({kind})<br>Saved search method: {method_version}<br>Traversal method: {traversal_method_version}<br>Original selection method: {selection_method_version}</p>'
        '<p><a href="/knowledge/results/{query_result_id}">Exact original support selection</a></p>'
        '<p>Original coverage: &quot;{coverage}&quot;</p>'
        '<p>Current graph coverage and bounds: {&quot;unavailable_or_superseded_members&quot;: 0}</p>'
        '<p>Traversal coverage and bounds: {&quot;truncated&quot;: false}</p>'
        '<p>Limitations: &quot;{limitations}&quot;</p><p>Original human filters: &quot;{scope}&quot;</p>'
        '<p>Adjacency does not establish identity equivalence. Literal mentions do not establish use or endorsement. Source publication, capture, source-as-of and ingestion dates remain distinct; unknown dates remain unknown.</p>'
        '<h2>Entity matches</h2><ul></ul>'
        '<p>No matching permitted entities in this bounded support selection. This does not establish market absence.</p>'
        '<p>Select an entity to inspect immediate relationships.</p>'
    ),
    'detail_unavailable': (
        '<h1>Knowledge graph</h1><p><a href="/knowledge/graph">New entity search</a></p><h2>Bounded traversal</h2>'
        '<p>This is a current exploration over the original support sample. Graph membership is not an immutable campaign decision.</p>'
        '<form method="get" action="/knowledge/graph/{search_id}">'
        '<input type="hidden" name="entity" value="{requested}">'
        '<label>Maximum hops (1–3)<input name="max_hops" value="2"></label>'
        '<label>Maximum nodes including selection (1–100)<input name="node_limit" value="51"></label>'
        '<label>Maximum relationships (1–50)<input name="relationship_limit" value="50"></label>'
        '<label>Maximum traversal edge inspections (1–5000)<input name="work_limit" value="5000"></label>'
        '<label>Direction: both, incoming, outgoing<input name="direction" value="both"></label>'
        '<label>Neighbor kinds (comma separated)<input name="kinds" value=""></label>'
        '<label>Neighbor platforms (comma separated)<input name="platforms" value=""></label>'
        '<label>Neighbor native namespaces (comma separated)<input name="namespaces" value=""></label>'
        '<label>Relationship predicates (comma separated)<input name="predicates" value=""></label>'
        '<label>Bases: observed, derived, human (comma separated)<input name="bases" value=""></label>'
        '<label>Exact source observation IDs for all displayed facts (comma separated)<input name="observation_ids" value="">'
        '</label>'
        '<p>Entity filters apply at each step; filtered entities cannot bridge a path. Work bounds count edge inspections after the finite saved-support projection is built.</p>'
        '<button type="submit">Apply traversal filters</button></form>'
        '<p>Saved {created_at} by {actor_id} ({kind})<br>Saved search method: {method_version}<br>Traversal method: {traversal_method_version}<br>Original selection method: {selection_method_version}</p>'
        '<p><a href="/knowledge/results/{query_result_id}">Exact original support selection</a></p>'
        '<p>Original coverage: &quot;{coverage}&quot;</p>'
        '<p>Current graph coverage and bounds: {&quot;unavailable_or_superseded_members&quot;: 0}</p>'
        '<p>Traversal coverage and bounds: {&quot;truncated&quot;: true}</p>'
        '<p>Limitations: &quot;{limitations}&quot;</p><p>Original human filters: &quot;{scope}&quot;</p>'
        '<p>Adjacency does not establish identity equivalence. Literal mentions do not establish use or endorsement. Source publication, capture, source-as-of and ingestion dates remain distinct; unknown dates remain unknown.</p>'
        '<p role="status">Traversal truncated at the displayed hop, node, relationship or work bound. This is a partial view.</p>'
        '<h2>Entity matches</h2><ul><li>'
        '<a href="/knowledge/graph/{search_id}?max_hops=2&amp;node_limit=51&amp;relationship_limit=50&amp;work_limit=5000&amp;direction=both&amp;kinds=&amp;platforms=&amp;namespaces=&amp;predicates=&amp;bases=&amp;observation_ids=&amp;entity=%7Bmatch_id%7D">{match_label}</a> · &quot;{identity}&quot;</li>'
        '</ul>'
        '<p>Selected entity unavailable under the current support, policy or selection. Dependent labels and relationships are withheld.</p>'
    ),
    'detail_no_relationships': (
        '<h1>Knowledge graph</h1><p><a href="/knowledge/graph">New entity search</a></p><h2>Bounded traversal</h2>'
        '<p>This is a current exploration over the original support sample. Graph membership is not an immutable campaign decision.</p>'
        '<form method="get" action="/knowledge/graph/{search_id}">'
        '<input type="hidden" name="entity" value="{selected_id}">'
        '<label>Maximum hops (1–3)<input name="max_hops" value="1"></label>'
        '<label>Maximum nodes including selection (1–100)<input name="node_limit" value="51"></label>'
        '<label>Maximum relationships (1–50)<input name="relationship_limit" value="50"></label>'
        '<label>Maximum traversal edge inspections (1–5000)<input name="work_limit" value="5000"></label>'
        '<label>Direction: both, incoming, outgoing<input name="direction" value="both"></label>'
        '<label>Neighbor kinds (comma separated)<input name="kinds" value=""></label>'
        '<label>Neighbor platforms (comma separated)<input name="platforms" value=""></label>'
        '<label>Neighbor native namespaces (comma separated)<input name="namespaces" value=""></label>'
        '<label>Relationship predicates (comma separated)<input name="predicates" value=""></label>'
        '<label>Bases: observed, derived, human (comma separated)<input name="bases" value=""></label>'
        '<label>Exact source observation IDs for all displayed facts (comma separated)<input name="observation_ids" value="">'
        '</label>'
        '<p>Entity filters apply at each step; filtered entities cannot bridge a path. Work bounds count edge inspections after the finite saved-support projection is built.</p>'
        '<button type="submit">Apply traversal filters</button></form>'
        '<p>Saved {created_at} by {actor_id} ({kind})<br>Saved search method: {method_version}<br>Traversal method: {traversal_method_version}<br>Original selection method: {selection_method_version}</p>'
        '<p><a href="/knowledge/results/{query_result_id}">Exact original support selection</a></p>'
        '<p>Original coverage: &quot;{coverage}&quot;</p>'
        '<p>Current graph coverage and bounds: {&quot;unavailable_or_superseded_members&quot;: 0}</p>'
        '<p>Traversal coverage and bounds: {&quot;truncated&quot;: false}</p>'
        '<p>Limitations: &quot;{limitations}&quot;</p><p>Original human filters: &quot;{scope}&quot;</p>'
        '<p>Adjacency does not establish identity equivalence. Literal mentions do not establish use or endorsement. Source publication, capture, source-as-of and ingestion dates remain distinct; unknown dates remain unknown.</p>'
        '<h2>Entity matches</h2><ul><li>'
        '<a href="/knowledge/graph/{search_id}?max_hops=1&amp;node_limit=51&amp;relationship_limit=50&amp;work_limit=5000&amp;direction=both&amp;kinds=&amp;platforms=&amp;namespaces=&amp;predicates=&amp;bases=&amp;observation_ids=&amp;entity=%7Bmatch_id%7D&amp;previous=%7Bselected_id%7D">{match_label}</a> · &quot;{identity}&quot;</li>'
        '</ul><section class="panel"><h3>{selected_label}</h3>'
        '<p>Identity: &quot;{identity}&quot;<br>Label basis: {basis}</p><p>Assertions: &quot;{attributes}&quot;</p>'
        '<p>Metrics: &quot;{metrics}&quot;</p><p>Unknowns: &quot;{unknowns}&quot;</p>'
        '<p>Catalog attribution: &quot;{catalogs}&quot;</p></section><h2>Immediate relationships</h2>'
        '<p>No permitted relationships match these traversal filters in this bounded selection.</p>'
        '<h2>Selected entity support</h2><p>'
        '<a href="https://example.test/s" target="_blank" rel="noopener noreferrer">Open original source ↗</a></p>'
        '<p>{&quot;source_reference&quot;: &quot;https://example.test/s&quot;}</p><h2>Reached entity details</h2>'
        '<section class="panel"><h3>{neighbor_label}</h3>'
        '<p>Identity: &quot;{identity}&quot;<br>Label basis: {basis}</p><p>Assertions: &quot;{attributes}&quot;</p>'
        '<p>Metrics: &quot;{metrics}&quot;</p><p>Unknowns: &quot;{unknowns}&quot;</p>'
        '<p>Catalog attribution: &quot;{catalogs}&quot;</p></section>'
    ),
    'error_page': (
        '<div class="notice error" role="alert"><strong>Action needs attention</strong>'
        '<p>The action could not be completed. Review the current inputs and try again.</p><small>{code}</small></div>'
        '<p><a href="/">Open campaign workspace</a></p>'
    ),
}


class _Items(HTMLParser):
    """The items of a page in document order: `('text', words)`, `('input', name, type, default, label)`, `('link', href, text)`,
    `('button', text)` and `('aria', name)`. A navigation link of the retired detail page has the href `navigation`."""

    def __init__(self):
        super().__init__()
        self.items: list[tuple] = []
        self.label = ''
        self.open: list[str] = []
        self.pending: tuple | None = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'input':
            default = 'checked' in values if values.get('type') == 'checkbox' else values.get('value', '')
            self.items.append(('input', values.get('name'), values.get('type', 'text'), default, self.label))
        elif tag in {'a', 'button'}:
            href = values.get('href') or ''
            self.pending = (tag, 'navigation' if href.startswith('/knowledge/graph/{search_id}?') else href)
        if 'aria-label' in values:
            self.items.append(('aria', values['aria-label']))

    def handle_data(self, data):
        words = data.strip()
        if not words:
            return
        if self.pending is not None:
            tag, href = self.pending
            self.items.append(('link', href, words) if tag == 'a' else ('button', words))
            self.pending = None
            return
        self.label = words
        self.items.append(('text', words))


def base_items(page: str) -> list[tuple]:
    parser = _Items()
    parser.feed(''.join(BASE_VIEWS[page]))
    return parser.items


# Each item of the base pages and its parity row. An item that two pages share has one row.
ITEMS: dict[tuple, str] = {
    ('text', 'Knowledge graph'): 'P01',
    ('text', 'Search permitted published entities, then explicitly traverse bounded relationships and inspect their evidence. Matching handles '
     'do not establish a shared Creator.'): 'P02+P39',
    ('text', '{code}. Check the bounded filters and try again.'): 'P03',
    ('input', 'csrf', 'hidden', '{csrf}', '{code}. Check the bounded filters and try again.'): 'P44',
    ('input', 'request_id', 'hidden', '{request_id}', '{code}. Check the bounded filters and try again.'): 'P45',
    ('text', 'Literal entity text or native identity'): 'P04',
    ('input', 'text', 'text', '', 'Literal entity text or native identity'): 'P04',
    ('text', 'Platforms (comma separated)'): 'P05',
    ('input', 'platforms', 'text', '', 'Platforms (comma separated)'): 'P05',
    ('text', 'Native namespaces (comma separated)'): 'P06',
    ('input', 'namespaces', 'text', '', 'Native namespaces (comma separated)'): 'P06',
    ('text', 'Kinds: account, content, brand, product (comma separated)'): 'P07',
    ('input', 'kinds', 'text', '', 'Kinds: account, content, brand, product (comma separated)'): 'P07',
    ('text', 'Captured from (inclusive timestamp with timezone)'): 'P08',
    ('input', 'captured_from', 'text', '', 'Captured from (inclusive timestamp with timezone)'): 'P08',
    ('text', 'Captured before (timestamp with timezone)'): 'P09',
    ('input', 'captured_to', 'text', '', 'Captured before (timestamp with timezone)'): 'P09',
    ('text', 'Maximum source members (1–100)'): 'P10',
    ('input', 'member_limit', 'text', '100', 'Maximum source members (1–100)'): 'P10',
    ('text', 'Maximum entity matches (1–100)'): 'P11',
    ('input', 'entity_limit', 'text', '50', 'Maximum entity matches (1–100)'): 'P11',
    ('text', 'Maximum immediate relationships (1–50)'): 'P12',
    ('input', 'neighbor_limit', 'text', '20', 'Maximum immediate relationships (1–50)'): 'P12',
    ('input', 'include_synthetic', 'checkbox', False, 'Maximum immediate relationships (1–50)'): 'P13',
    ('text', 'Include synthetic development inputs'): 'P13',
    ('text', 'The default budget is 5,000 combined metadata and candidate inspections, with up to 100 source members at the configured cap. '
     'Seed ranking is limited to the inspected window. Results show actual work, truncation and continuation coverage; this form does '
     'not automatically fetch another page. Filters select matches; immediate neighbors retain their own identities and may have other '
     'kinds or namespaces. Empty filters explore only that bounded sample.'): 'P14+P40+P41+P42+P43',
    ('button', 'Search entities'): 'P15',
    ('link', '/knowledge/graph', 'New entity search'): 'P16',
    ('text', '{code}. Check traversal bounds and filters.'): 'P17',
    ('text', 'Bounded traversal'): 'P18',
    ('text', 'This is a current exploration over the original support sample. Graph membership is not an immutable campaign decision.'): 'P18',
    ('input', 'entity', 'hidden', '{selected_id}', 'This is a current exploration over the original support sample. Graph membership is not an '
     'immutable campaign decision.'): 'P22',
    ('input', 'entity', 'hidden', '{requested}', 'This is a current exploration over the original support sample. Graph membership is not an '
     'immutable campaign decision.'): 'P22',
    ('input', 'include_synthetic', 'hidden', 'yes', 'This is a current exploration over the original support sample. Graph membership is not an '
     'immutable campaign decision.'): 'P29',
    ('input', 'previous', 'hidden', '{previous}', 'This is a current exploration over the original support sample. Graph membership is not an '
     'immutable campaign decision.'): 'P22',
    ('text', 'Maximum hops (1–3)'): 'P19',
    ('input', 'max_hops', 'text', '2', 'Maximum hops (1–3)'): 'P19',
    ('input', 'max_hops', 'text', '1', 'Maximum hops (1–3)'): 'P19',
    ('text', 'Maximum nodes including selection (1–100)'): 'P46',
    ('input', 'node_limit', 'text', '51', 'Maximum nodes including selection (1–100)'): 'P46',
    ('text', 'Maximum relationships (1–50)'): 'P47',
    ('input', 'relationship_limit', 'text', '50', 'Maximum relationships (1–50)'): 'P47',
    ('text', 'Maximum traversal edge inspections (1–5000)'): 'P48',
    ('input', 'work_limit', 'text', '5000', 'Maximum traversal edge inspections (1–5000)'): 'P48',
    ('text', 'Direction: both, incoming, outgoing'): 'P49',
    ('input', 'direction', 'text', 'both', 'Direction: both, incoming, outgoing'): 'P49',
    ('text', 'Neighbor kinds (comma separated)'): 'P50',
    ('input', 'kinds', 'text', '', 'Neighbor kinds (comma separated)'): 'P50',
    ('text', 'Neighbor platforms (comma separated)'): 'P50',
    ('input', 'platforms', 'text', '', 'Neighbor platforms (comma separated)'): 'P50',
    ('text', 'Neighbor native namespaces (comma separated)'): 'P50',
    ('input', 'namespaces', 'text', '', 'Neighbor native namespaces (comma separated)'): 'P50',
    ('text', 'Relationship predicates (comma separated)'): 'P51',
    ('input', 'predicates', 'text', '', 'Relationship predicates (comma separated)'): 'P51',
    ('text', 'Bases: observed, derived, human (comma separated)'): 'P51',
    ('input', 'bases', 'text', '', 'Bases: observed, derived, human (comma separated)'): 'P51',
    ('text', 'Exact source observation IDs for all displayed facts (comma separated)'): 'P52',
    ('input', 'observation_ids', 'text', '', 'Exact source observation IDs for all displayed facts (comma separated)'): 'P52',
    ('text', 'Entity filters apply at each step; filtered entities cannot bridge a path. Work bounds count edge inspections after the finite '
     'saved-support projection is built.'): 'P20',
    ('button', 'Apply traversal filters'): 'P21',
    ('link', 'navigation', 'Back to previous selection'): 'P22',
    ('text', 'Saved {created_at} by {actor_id} ({kind})'): 'P23',
    ('text', 'Saved search method: {method_version}'): 'P24',
    ('text', 'Traversal method: {traversal_method_version}'): 'P24',
    ('text', 'Original selection method: {selection_method_version}'): 'P24',
    ('link', '/knowledge/results/{query_result_id}?include_synthetic=yes', 'Exact original support selection'): 'P25',
    ('link', '/knowledge/results/{query_result_id}', 'Exact original support selection'): 'P25',
    ('text', 'Original coverage: "{coverage}"'): 'P53',
    ('text', 'Current graph coverage and bounds: {"unavailable_or_superseded_members": 0}'): 'P54',
    ('text', 'Traversal coverage and bounds: {"truncated": true}'): 'P26',
    ('text', 'Traversal coverage and bounds: {"truncated": false}'): 'P26',
    ('text', 'Limitations: "{limitations}"'): 'P60',
    ('text', 'Original human filters: "{scope}"'): 'P27',
    ('text', 'Adjacency does not establish identity equivalence. Literal mentions do not establish use or endorsement. Source publication, '
     'capture, source-as-of and ingestion dates remain distinct; unknown dates remain unknown.'): 'P28',
    ('text', 'Synthetic development inputs explicitly enabled.'): 'P29',
    ('text', 'Traversal truncated at the displayed hop, node, relationship or work bound. This is a partial view.'): 'P30',
    ('text', 'Entity matches'): 'P31',
    ('link', 'navigation', '{match_label}'): 'P31',
    ('text', '· "{identity}"'): 'P31',
    ('text', 'No matching permitted entities in this bounded support selection. This does not establish market absence.'): 'P32',
    ('text', 'Selected entity unavailable under the current support, policy or selection. Dependent labels and relationships are withheld.'): 'P33',
    ('text', 'Select an entity to inspect immediate relationships.'): 'P34',
    ('text', '{selected_label}'): 'P35',
    ('text', '{neighbor_label}'): 'P71',
    ('text', 'Identity: "{identity}"'): 'P61',
    ('text', 'Label basis: {basis}'): 'P62',
    ('text', 'Assertions: "{attributes}"'): 'P63',
    ('text', 'Metrics: "{metrics}"'): 'P63',
    ('text', 'Unknowns: "{unknowns}"'): 'P64',
    ('text', 'Catalog attribution: "{catalogs}"'): 'P64',
    ('text', 'Traversed relationships'): 'P36',
    ('text', 'Immediate relationships'): 'P36',
    ('text', 'No permitted relationships match these traversal filters in this bounded selection.'): 'P37',
    ('link', 'navigation', '{selected_label}'): 'P65',
    ('link', 'navigation', '{neighbor_label}'): 'P65',
    ('aria', 'directed relationship'): 'P65',
    ('text', '→ {predicate} ({edge_basis}) →'): 'P65',
    ('text', 'Relationship {relationship_id} · basis {edge_basis}'): 'P66',
    ('text', 'Provisional interpretation: "{interpretation}"'): 'P67',
    ('text', 'Human catalog configuration: "{catalog}"'): 'P68',
    ('link', 'https://example.test/e', 'Open original source ↗'): 'P69',
    ('link', 'https://example.test/s', 'Open original source ↗'): 'P38',
    ('text', 'Exact support and dates: {"source_reference": "https://example.test/e"}'): 'P70',
    ('text', 'Selected entity support'): 'P38',
    ('text', '{"source_reference": "https://example.test/s"}'): 'P38',
    ('text', 'Reached entity details'): 'P71',
    ('text', 'Action needs attention'): 'P72',
    ('text', 'The action could not be completed. Review the current inputs and try again.'): 'P72',
    ('text', '{code}'): 'P72',
    ('link', '/', 'Open campaign workspace'): 'P72',
}


def keep(state, *keys, inputs=None, links=None):
    """A kept row: each key shows in `state` (EN and KO); `inputs` are input defaults and `links` link hrefs of the state."""
    return {'kind': 'keep', 'state': state, 'keys': keys, 'inputs': inputs or {}, 'links': links or []}


def shown(state, *values):
    """A kept row whose item is a value of the page (a label): the value shows in `state`."""
    return {'kind': 'value', 'state': state, 'values': values}


def shell(key):
    """A row of the server shell: `views.graph_shell` marks `key` on its heading."""
    return {'kind': 'shell', 'key': key}


def drop(decision):
    return {'kind': 'drop', 'decision': decision}


def behaviour(path, test):
    """A row that a behaviour proves: `test` is a test name in `path`."""
    return {'kind': 'behaviour', 'path': path, 'test': test}


NODE_TEST = 'tests/client/graph.test.mjs'
ROWS = {
    'P01': shell('nav.graph'),
    'P02': keep('form', 'graph.search.intro'),
    'P03': keep('formError', 'graph.reason.invalid_graph_scope', 'graph.search.retry'),
    'P04': keep('form', 'graph.search.text', inputs={'text': ''}),
    'P05': keep('form', 'graph.search.platforms', inputs={'platforms': ''}),
    'P06': keep('form', 'graph.search.namespaces', inputs={'namespaces': ''}),
    'P07': keep('form', 'graph.search.kinds', 'graph.kind.account', 'graph.kind.content', 'graph.kind.brand', 'graph.kind.product',
                inputs={'kinds:account': False, 'kinds:content': False, 'kinds:brand': False, 'kinds:product': False}),
    'P08': keep('form', 'graph.search.capturedFrom', inputs={'captured_from': ''}),
    'P09': keep('form', 'graph.search.capturedTo', inputs={'captured_to': ''}),
    'P10': keep('form', 'graph.search.memberLimit', inputs={'member_limit': '100'}),
    'P11': keep('form', 'graph.search.entityLimit', inputs={'entity_limit': '50'}),
    'P12': keep('form', 'graph.search.neighborLimit', inputs={'neighbor_limit': '20'}),
    'P13': keep('form', 'graph.search.synthetic', inputs={'include_synthetic:on': False}),
    'P14': keep('form', 'graph.search.budgetNote'),
    'P15': keep('form', 'graph.search.submit'),
    'P16': keep('noSelection', 'graph.search.new', links=['/knowledge/graph']),
    'P17': keep('branchError', 'graph.filters.retry'),
    'P18': keep('noSelection', 'graph.filters.title', 'graph.filters.intro'),
    'P19': keep('noSelection', 'graph.filters.maxHops', inputs={'max_hops': ''}),
    'P20': keep('noSelection', 'graph.filters.note'),
    'P21': keep('noSelection', 'graph.filters.apply'),
    'P22': behaviour(NODE_TEST, 'E119 Back and Forward apply the select value with no push'),
    'P23': keep('search', 'graph.header.saved', 'graph.producer.human'),
    'P24': keep('search', 'graph.header.method', 'graph.header.traversalMethod', 'graph.header.selectionMethod'),
    'P25': keep('search', 'graph.header.originalSelection', links=['/knowledge/results/22222222-3333-4444-8555-666666666666?include_synthetic=yes']),
    'P26': keep('search', 'graph.coverage.title'),
    'P27': keep('search', 'graph.header.filters'),
    'P28': keep('search', 'graph.note.identity'),
    'P29': keep('search', 'graph.note.synthetic'),
    'P30': keep('search', 'graph.branch.more'),
    'P31': keep('noSelection', 'graph.list.seed'),
    'P32': keep('seedEmpty', 'graph.seed.empty'),
    'P33': keep('unavailable', 'graph.inspector.unavailable'),
    'P34': keep('noSelection', 'graph.inspector.none'),
    'P35': shown('search', 'aster-account'),
    'P36': keep('search', 'graph.inspector.relationships'),
    'P37': keep('branchEmpty', 'graph.branch.empty'),
    'P38': keep('search', 'graph.inspector.support', 'graph.inspector.source'),
    'P39': keep('form', 'graph.search.creatorNote'),
    'P40': keep('form', 'graph.search.rankingNote'),
    'P41': keep('form', 'graph.search.workNote'),
    'P42': keep('form', 'graph.search.filterNote'),
    'P43': keep('form', 'graph.search.emptyNote'),
    'P44': behaviour('tests/test_graph_screen.py', 'test_ac3_csrf_and_origin_refusals'),
    'P45': behaviour(NODE_TEST, 'E100 AC3 a lost GC1 response keeps the request ID'),
    'P46': keep('noSelection', 'graph.filters.nodeLimit', inputs={'node_limit': ''}),
    'P47': keep('noSelection', 'graph.filters.relationshipLimit', inputs={'relationship_limit': ''}),
    'P48': keep('noSelection', 'graph.filters.workLimit', inputs={'work_limit': ''}),
    'P49': keep('noSelection', 'graph.filters.direction', 'graph.direction.both', 'graph.direction.incoming', 'graph.direction.outgoing',
                inputs={'direction': ''}),
    'P50': keep('noSelection', 'graph.filters.kinds', 'graph.filters.platforms', 'graph.filters.namespaces'),
    'P51': keep('noSelection', 'graph.filters.predicates', 'graph.filters.bases'),
    'P52': keep('noSelection', 'graph.filters.observations'),
    'P53': drop('S18-G26: the original selection link (P25) opens the full query coverage.'),
    'P54': keep('search', 'graph.current.title', 'graph.label.permitted_members'),
    'P55': drop('S18-G26: PR has no source_filtered_members; the observation filter shows in the filter panel.'),
    'P56': drop('S18-G26: the seed list count and seed_truncation replace matching_entities.'),
    'P57': drop('S18-G26: graph.branch.more on the seed replaces entity_limit_reached.'),
    'P58': drop('S18-G26: the relationship count of the inspector replaces immediate_relationships.'),
    'P59': drop('S18-G26: the traversal_coverage limit flags replace neighbor_limit_reached.'),
    'P60': keep('search', 'graph.limitations.title', 'graph.limitation.bounded_published_support'),
    'P61': keep('search', 'graph.inspector.identity'),
    'P62': keep('search', 'graph.inspector.labelBasis', 'graph.labelBasis.observed'),
    'P63': keep('search', 'graph.inspector.attributes', 'graph.inspector.metrics'),
    'P64': keep('search', 'graph.inspector.unknowns', 'graph.inspector.catalogs'),
    'P65': keep('relationship', 'graph.predicate.author_account', 'graph.basis.derived'),
    'P66': keep('relationship', 'graph.label.relationship_id', 'graph.label.basis'),
    'P67': keep('relationship', 'graph.inspector.interpretation'),
    'P68': keep('relationship', 'graph.inspector.catalogRecord'),
    'P69': keep('relationship', 'graph.inspector.source'),
    'P70': keep('relationship', 'graph.inspector.supportDates'),
    'P71': shown('relationship', 'aster-post'),
    'P72': keep('headerError', 'graph.error.title', 'graph.branch.retry'),
}


@pytest.fixture(scope='module')
def rendered():
    process = subprocess.run([NODE, str(ROOT / 'tests/client/graph-parity.mjs')], capture_output=True, text=True, timeout=300,
                             stdin=subprocess.DEVNULL, cwd=ROOT)
    assert process.returncode == 0, process.stderr[-4000:]
    return json.loads(process.stdout)


def catalog_texts() -> dict[str, dict[str, str]]:
    """The EN and KO texts of `catalogs.mjs`, read by Node from the bundled module: `{locale: {key: text}}`."""
    script = "import('./src/smi_review/static/client/catalogs.mjs').then(m => process.stdout.write(JSON.stringify(m.catalogs)))"
    process = subprocess.run([NODE, '--input-type=module', '-e', script], capture_output=True, text=True, timeout=120,
                             stdin=subprocess.DEVNULL, cwd=ROOT)
    assert process.returncode == 0, process.stderr[-4000:]
    return json.loads(process.stdout)


@pytest.fixture(scope='module')
def catalog():
    return catalog_texts()


def _fragments(text: str) -> list[str]:
    """The fixed parts of a catalog text: the text split at its placeholders, without blank parts."""
    return [part.strip() for part in re.split(r'\{[a-zA-Z][a-zA-Z0-9_]*\}', text) if part.strip()]


def test_e121_each_item_of_each_base_page_has_a_parity_row():
    found = {item for page in BASE_VIEWS for item in base_items(page)}
    assert len(found) > 100
    assert sorted(map(repr, found - ITEMS.keys())) == []
    assert sorted(map(repr, ITEMS.keys() - found)) == []
    named = {row for value in ITEMS.values() for row in value.split('+')}
    assert set(ROWS) == {f'P{number:02d}' for number in range(1, 73)}
    # P55-P59 are keys of the `current_coverage` JSON value of the P54 item, not items of their own.
    assert set(ROWS) - named == {'P55', 'P56', 'P57', 'P58', 'P59'}


def test_e121_dropped_rows_are_exactly_p53_and_p55_to_p59_each_with_its_own_decision():
    dropped = {row: value['decision'] for row, value in ROWS.items() if value['kind'] == 'drop'}
    assert sorted(dropped) == ['P53', 'P55', 'P56', 'P57', 'P58', 'P59']
    assert len(set(dropped.values())) == len(dropped) and all(value.startswith('S18-G26: ') for value in dropped.values())


def test_e85_each_kept_key_has_en_and_ko_text_and_shows_in_its_state(rendered, catalog):
    checked = 0
    for row, value in ROWS.items():
        if value['kind'] == 'keep':
            for locale in ('en', 'ko'):
                page = rendered[value['state']][locale]
                for key in value['keys']:
                    text = catalog[locale].get(key)
                    assert isinstance(text, str) and text.strip(), (row, locale, key)
                    for fragment in _fragments(text):
                        assert fragment in page['text'], (row, locale, key, fragment)
                    checked += 1
                for name, default in value['inputs'].items():
                    assert page['inputs'].get(name, 'missing') == default, (row, locale, name)
                for href in value['links']:
                    assert href in [link[1] for link in page['links']], (row, locale, href)
        elif value['kind'] == 'value':
            for locale in ('en', 'ko'):
                for item in value['values']:
                    assert item in rendered[value['state']][locale]['text'], (row, locale, item)
        elif value['kind'] == 'shell':
            assert f'<h1 data-i18n="{value["key"]}">' in views.graph_shell(), row
            assert catalog['en'][value['key']] == 'Knowledge graph' and catalog['ko'][value['key']].strip(), row
        elif value['kind'] == 'behaviour':
            assert value['test'] in (ROOT / value['path']).read_text(encoding='utf-8'), row
    assert checked > 150


def test_e85_near_miss_a_key_of_another_state_is_not_shown(rendered, catalog):
    """Control: the check is specific to its state. The empty-seed text and the unavailable text do not show in the state with matches."""
    for locale in ('en', 'ko'):
        for key in ('graph.seed.empty', 'graph.inspector.unavailable', 'graph.branch.empty'):
            assert catalog[locale][key] not in rendered['noSelection'][locale]['text'], (locale, key)
