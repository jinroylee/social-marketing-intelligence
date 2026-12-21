"""S18 AC16 and AC18 (rows E40-E45): the documents state the graph screen, its routes and its client bounds.

Row IDs refer to `.scratch/pilot-roadmap/contracts/S18-contract.md`.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# E40: each AC18 file, its required exact substrings and its removed exact substrings.
PHRASES = {
    'docs/local-review.md': (
        ['**Graph** opens `GET /knowledge/graph`.', 'GC1: `POST /api/v1/graph/searches`', 'GR1: `GET /api/v1/graph/searches/{search_id}`',
         '`[data-graph-screen]`', '`graph:<search_id>`', 'answers 303 to `/knowledge/graph?search=<canonical UUID>`',
         '| S18 graph | Installed in S18.'],
        ['A search redirects to `GET /knowledge/graph/SEARCH_ID`', 'Graph searches are still created only by the form',
         '| S18 graph | Own the library, camera and branch reducer.']),
    'docs/user-guide.md': (['`/knowledge/graph?search=SEARCH_ID`', '**Search entities**', '**Load more**'],
                           ['The saved `/knowledge/graph/SEARCH_ID?entity=OPAQUE_TOKEN` reopens after a restart.']),
    'docs/client-review-checklist.md': (['## S18 knowledge graph'], []),
    'docs/knowledge.md': (['`save(scope, actor, *, request_id, include_synthetic=False)`', '`header(search_id, actor)`'], []),
    'docs/architecture.md': (['GC1 (`KnowledgeGraph.save`)', 'GR1 (`KnowledgeGraph.header`)'], []),
    'docs/functional-requirements.md': (['The interactive graph screen (S18)'], []),
    'docs/adr/0025-graph-layout-and-client-state.md': (['Library: none.'], []),
    'src/smi_knowledge/graph/AGENTS.md': (['`KnowledgeGraph.search/save/header/read/page`'], []),
    'src/smi_review/AGENTS.md': (['`graph_routes` (S17, S18) serves the graph screen', 'GC1 (`POST /api/v1/graph/searches`, `KnowledgeGraph.save`)'],
                                 ['Render `/knowledge/graph` and saved graph detail through `KnowledgeGraph`.',
                                  'Graph navigation composes `KnowledgeGraph.read` with explicit transient `GraphTraversal`.']),
    'src/smi_review/api/AGENTS.md': (['S18 adds the graph search command GC1'], ['Graph searches have no `/api/v1` command route.']),
    'src/smi_review/static/client/AGENTS.md': (['S18 adds the graph screen', '`registerInspectorKind(kind, renderer)`'], []),
    'implementation-roadmap/traceability.md': (['S18 note (planning snapshot, not a row update)', 'FR-G01, FR-G02, OFR-G01 and UD-06'], []),
}

# E41: the files of the stale-phrase search whose hits stay, each with its reason.
KEPT = {
    'docs/development.md': 'a registry rule of the freshness check, not the graph',
    'docs/functional-requirements.md': 'the target-behavior disclaimer and broader operations exploration, which stay target',
    'docs/local-review.md': 'the lineage view sentence keeps "broader exploration" as target; the graph page read sentence is the E43 text',
    'implementation-roadmap/gap-analysis.md': 'a planning snapshot of the S04 client gap',
    'implementation-roadmap/implementation-sequence.md': 'S01 is the only dependency-free spec',
    'implementation-roadmap/plan.json': 'generated planning text of each spec',
    'implementation-roadmap/source/build_plan.py': 'the plan generator text',
    'implementation-roadmap/source/gap-analysis.md.tmpl': 'the template of the gap analysis snapshot',
    'implementation-roadmap/source/write_sequence.py': 'the sequence generator text',
    'implementation-roadmap/specs/10-workspace-and-evidence.md': 'the spec text of S10',
    'implementation-roadmap/specs/12-campaign-decisions.md': 'the spec text of S12',
    'implementation-roadmap/specs/13-task-events-lineage.md': 'the spec text of S13',
    'implementation-roadmap/specs/14-exact-approval-tools.md': 'the spec text of S14',
    'implementation-roadmap/specs/15-conversations.md': 'the spec text of S15',
    'implementation-roadmap/specs/16-discovery-operations-screen.md': 'the spec text of S16',
    'implementation-roadmap/specs/18-interactive-graph.md': 'the accepted spec text of S18 (planning input)',
    'implementation-roadmap/specs/20-monitoring-workspace.md': 'the spec text of S20',
    'implementation-roadmap/specs/21-monitoring-history.md': 'the spec text of S21',
    'implementation-roadmap/specs/22-alert-investigation-promotion.md': 'the spec text of S22',
    'implementation-roadmap/specs/26-spending-operations.md': 'the spec text of S26',
    'implementation-roadmap/specs/29-inbox-email.md': 'the spec text of S29',
    'implementation-roadmap/specs/30-plans-and-quality.md': 'the spec text of S30',
}
STALE = ('only by the form', 'no `/api/v1` command route', 'is the only `/api/v1` graph route', 'legacy graph')


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding='utf-8')


def section(relative: str, heading: str) -> str:
    text = read(relative)
    assert heading in text, heading
    return text.split(heading, 1)[1].split('\n## ', 1)[0]


def test_e40_each_file_has_its_required_phrases_and_none_of_its_removed_phrases():
    for relative, (required, removed) in PHRASES.items():
        text = read(relative)
        for phrase in required:
            assert phrase in text, (relative, phrase)
        for phrase in removed:
            assert phrase not in text, (relative, phrase)


def test_e41_each_stale_phrase_hit_is_kept_with_a_reason_and_no_graph_hit_is_stale():
    pattern = r'only by the form\|is the only\|English-only\|legacy graph\|target behavior\|no `/api/v1` command route'
    paths = ['docs', 'implementation-roadmap', 'src/smi_review/AGENTS.md', 'src/smi_review/api/AGENTS.md', 'src/smi_knowledge/graph/AGENTS.md']
    found = subprocess.run([shutil.which('git') or 'git', 'grep', '-n', pattern, '--', *paths], cwd=ROOT, capture_output=True, text=True,
                           timeout=60, stdin=subprocess.DEVNULL, check=False).stdout.splitlines()
    assert found
    hits = {line.split(':', 1)[0] for line in found}
    assert hits <= KEPT.keys(), sorted(hits - KEPT.keys())
    for line in found:
        if 'graph' in line.lower() and not line.startswith('implementation-roadmap/'):
            assert not any(phrase in line for phrase in STALE), line


def constants() -> dict[str, float]:
    layout = read('src/smi_review/static/client/graph-layout.mjs')
    state = read('src/smi_review/static/client/graph-state.mjs')
    screen = read('src/smi_review/static/client/graph.mjs')
    value = {name: float(re.search(rf'export const {name} = ([0-9.]+);', layout)[1])
             for name in ('MIN_SCALE', 'MAX_SCALE', 'FIT_MARGIN', 'PAN_STEP', 'LINE_PIXELS')}
    bounds = re.search(r'export const BOUNDS = Object\.freeze\(\{([^}]+)\}\)', state)[1]
    value.update({key: float(number) for key, number in re.findall(r'(\w+): (\d+)', bounds)})
    value['ANIMATION_MS'] = float(re.search(r'const ANIMATION_MS = (\d+);', screen)[1])
    return value


def test_e42_each_doc_that_states_a_client_bound_shows_the_module_value():
    c = constants()
    number = lambda value: f'{int(value):,}' if value == int(value) else str(value)  # noqa: E731
    expected = (f"Client bounds: at most {number(c['branches'])} open branches, {number(c['pages'])} pages for each target, so at most "
                f"{number(c['pages'] + c['branches'] * c['pages'])} page reads for one revalidation, {number(c['entities'])} entities and "
                f"{number(c['relationships'])} relationships on the screen and {number(c['listPage'])} list rows a page. The camera scale is "
                f"{number(c['MIN_SCALE'])}–{number(c['MAX_SCALE'])}, Fit keeps a margin of {number(c['FIT_MARGIN'])} px and animates for at most "
                f"{number(c['ANIMATION_MS'])} ms, a pan step is {number(c['PAN_STEP'])} px, an arrow key moves the focus within 45 degrees, and a "
                f"wheel line is {number(c['LINE_PIXELS'])} px.")
    for relative in ('docs/local-review.md', 'src/smi_review/static/client/AGENTS.md'):
        assert expected in read(relative), relative
    # 45 degrees: the cosine bound of `arrowTarget` is cos 45° = Math.SQRT1_2.
    assert 'if (along < Math.SQRT1_2 - 1e-12) continue;' in read('src/smi_review/static/client/graph-layout.mjs')
    assert 'at most 300 ms' in section('docs/client-review-checklist.md', '## S18 knowledge graph') and c['ANIMATION_MS'] == 300


def test_e43_the_page_read_sentence_is_replaced_and_names_gc1_and_gr1():
    text = read('docs/local-review.md')
    assert '`GET /api/v1/graph/searches/{search_id}/pages` is the only graph page read.' in text
    assert ('GC1 (`POST /api/v1/graph/searches`) saves a graph search and GR1 (`GET /api/v1/graph/searches/{search_id}`) reads its header.'
            in text)
    assert 'is the only `/api/v1` graph route' not in text
    assert 'Graph searches are still created only by the form `POST /knowledge/graph`; no `/api/v1` graph command route exists.' not in text


def test_e44_each_s25_graph_step_names_its_expected_outcome_and_an_existing_node_test():
    steps = re.findall(r'^(\d+)\. (.+)$', section('docs/client-review-checklist.md', '## S18 knowledge graph'), re.M)
    assert [int(number) for number, _ in steps] == list(range(1, 11))
    names = re.findall(r"^test\('([^']+)'", read('tests/client/graph.test.mjs'), re.M)
    for number, step in steps:
        assert 'Expected:' in step, number
        proof = step.split('Proof: ', 1)[1]
        cited = re.findall(r'`([^`]+)`', proof)
        assert cited, number
        for prefix in cited:
            assert sum(name.startswith(prefix) for name in names) == 1, (number, prefix)
    covered = ' '.join(step for _, step in steps)
    for topic in ('Drag a node', 'Pin', 'mouse wheel', '**Fit**', 'reduced motion', 'Keyboard only', 'List only', '**Load more**', '**Retry**',
                  'collapse', 'inspector'):
        assert topic in covered, topic


def test_e45_review_instructions_replace_the_legacy_graph_rules_and_keep_each_symlink():
    text = read('src/smi_review/AGENTS.md')
    assert 'Forms accept only bounded entity/source filters, request identity and explicit synthetic visibility.' not in text
    assert 'previous-selection context' not in text
    for directory in ('src/smi_review', 'src/smi_review/api', 'src/smi_review/static/client', 'src/smi_knowledge/graph'):
        link = ROOT / directory / 'CLAUDE.md'
        assert link.is_symlink() and str(link.readlink()) == 'AGENTS.md', directory
