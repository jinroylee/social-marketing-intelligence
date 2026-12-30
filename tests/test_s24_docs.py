"""S24 AC16 and AC18: the documents state the installed semantic shift method, and the documented example loads.

Rows E101-E106, E110, the document part of E115, E118, the document part of E126, the AGENTS part of E133 and E148.
The expected names, sentences and numbers are literals of the contract, not values that the code under test computes.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

from smi_review.configuration import PilotConfig

ROOT = Path(__file__).parents[1]
BASE = 'b552ca93'
MONITORING = 'docs/monitoring.md'
SHIFT_SECTION = '## Provisional semantic shift with a baseline'
DEFINITION = {'minimum_resolved_posts': 5, 'maximum_unresolved_percent': 25, 'minimum_change_points': 20,
              'maximum_language_difference_points': 10}
W02_SENTENCE = 'The receipt-time rules of W02 do not apply to this method because it uses no metric.'
DECISION = 'implementation-roadmap/decisions/002-x-metric-measurement-time.md'
DECISION_SENTENCE = 'S24 defines no version that uses the three rules, because its method uses no metric.'
# AC16: the requirement and planning snapshots that S24 does not edit.
SNAPSHOTS = ('FR.md', 'implementation-roadmap/specs/32-monitoring-readiness.md', 'implementation-roadmap/implementation-sequence.md',
             'implementation-roadmap/specs/24-semantic-shift.md', 'implementation-roadmap/plan.json')
# The texts that S05-docs changes in two of these snapshots, each with its text at the base: the generator renders the U1 answer and the S05 and S08 states.
S05_SNAPSHOT_CHANGES = {
    'implementation-roadmap/implementation-sequence.md': (
        ('Answered: the user granted U1 on 2026-12-29 for the caps of the live probes only. On 2026-12-30 the user approved up to 15 more Bright Data keyword requests for the probes, and up to 80 more for the discovery corpus of the early marketer check only. All four probe rows passed. Each other call, also for the readiness rows, needs a new authorization.',
         'Request at plan start with the smallest useful caps. If not granted, the probes and the early marketer check stay blocked, the build continues on fixtures and premise-dependent specs stay provisional.'),
    ),
    'implementation-roadmap/plan.json': (
        ('"config": "The user granted bounded live authorization (U1) on 2026-12-29, for the caps of this spec only. On 2026-12-30 the user approved up to 15 more Bright Data keyword requests for this spec. The approval of up to 80 more requests on the same day is for the corpus of S08 only. Each other call needs a new authorization by the user."',
         '"config": "Blocked until the user grants bounded live authorization, credentials, per-capability call counts, the bounded discovery corpus and one spending ceiling (U1). If not granted, the build continues on fixtures and premise-dependent specs stay provisional. U1 is not granted, so this spec stays queued."'),
        ('      "status": "complete. All four capability rows passed on 2026-12-29 and 2026-12-30: model, Bright Data keyword, X recent and email. This file is the plan that the probe started from. The record is [the S05 probe results](../../.scratch/pilot-roadmap/reviews/S05-probe-results.md). A passed row shows that the route works for the requests of the probe. It shows no production readiness, no final charge and no permission for more calls.",\n',
         ''),
        ('"Requires passed model and Bright Data keyword rows and the bounded discovery corpus."',
         '"Requires passed model and Bright Data keyword rows and the bounded discovery corpus under U1."'),
        ('"config": "This spec waits for three items: a named marketer, a KR/JP reader and the bounded discovery corpus. The model row and the Bright Data keyword row of the live probes passed on 2026-12-29 and 2026-12-30. The U1 grant of 2026-12-29 covers the caps of the live probes only. On 2026-12-30 the user approved up to 80 more Bright Data keyword requests for this corpus. Each call above these 80 requests needs a new authorization by the user. The corpus is not complete: one task returns at most one post."',
         '"config": "Requires an actual marketer, a KR/JP reader, the model and Bright Data keyword rows of the live probes passed, and the bounded discovery corpus authorized under U1. U1 is not granted, so this spec stays queued."'),
        ('"scope": "The operator runs the bounded live keyword-discovery corpus',
         '"scope": "Under U1 caps, the operator runs the bounded live keyword-discovery corpus'),
        ('"default": "Answered: the user granted U1 on 2026-12-29 for the caps of the live probes only. On 2026-12-30 the user approved up to 15 more Bright Data keyword requests for the probes, and up to 80 more for the discovery corpus of the early marketer check only. All four probe rows passed. Each other call, also for the readiness rows, needs a new authorization."',
         '"default": "Request at plan start with the smallest useful caps. If not granted, the probes and the early marketer check stay blocked, the build continues on fixtures and premise-dependent specs stay provisional."'),
    ),
}
NEW_TABLES = {
    'monitoring_semantic_shift_assessments': ['uuid id PK', 'text workspace_id', 'uuid detection_window_id FK', 'uuid baseline_window_id FK',
                                              'text assessment_digest', 'jsonb method', 'jsonb configuration', 'uuid_array detection_input_ids',
                                              'uuid_array baseline_input_ids', 'text input_digest', 'text status', 'text outcome', 'text reason',
                                              'jsonb limitations', 'jsonb validation', 'jsonb judgments', 'boolean support_purged',
                                              'uuid operation_id FK', 'jsonb usage', 'text recorded_by', 'text actor_kind',
                                              'timestamptz recorded_at', 'timestamptz finished_at'],
    'monitoring_semantic_shift_requests': ['text workspace_id PK', 'text request_id PK', 'text request_digest', 'uuid assessment_id FK'],
    'monitoring_semantic_shift_alerts': ['uuid id PK', 'uuid assessment_id FK,UK', 'uuid notification_id UK', 'timestamptz created_at'],
}
# AC18: the five outcomes and the client test of each one.
CHECKLIST_PROOFS = (
    'E109 outcome 1, AC13: the topic view offers the shift form only when the method is ready and MR2 offers assess_semantic_shift',
    'E109 outcome 2: a pair sends MC8 with both windows and opens the detail view with both denominators and the change',
    'E109 outcome 3: a snapshot sends a null baseline, and its detail view says that no change was assessed',
    'E109 outcome 4, E62 (detail): a withdrawn unresolved post removes every code and the change from the open detail view with no page load',
    'E109 outcome 5, AC11: the alert view of a shift alert shows the evidence of MR8 and offers an investigation with existing knowledge only',
)


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def section(path, heading):
    """The text of one section, up to the next heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip('#'))
    found = re.search(rf'^{re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)', read(path), re.M | re.S)
    assert found, (path, heading)
    return found[1]


def sentences(text):
    return [part.strip() for part in re.split(r'(?<=[.!?])\s+', text) if part.strip()]


def git(*arguments):
    return subprocess.run([shutil.which('git') or 'git', *arguments], cwd=ROOT, capture_output=True, text=True, check=False).stdout


def documented_example():
    blocks = [block for block in re.findall(r'^```toml\n(.*?)^```', read(MONITORING), re.M | re.S) if '[monitoring.semantic_shift]' in block]
    assert len(blocks) == 1
    return blocks[0]


# --- E101 and E148: the statement of each AC16 row ---------------------------------------------

def test_e101_the_monitoring_section_states_each_part_of_the_method():
    text = section(MONITORING, SHIFT_SECTION)
    for fact in ('`SemanticShiftDefinition`', '`minimum_resolved_posts`', '`maximum_unresolved_percent`', '`minimum_change_points`',
                 '`maximum_language_difference_points`', 'ambiguous and unresolved', '`negative`', '`positive`', '`neutral`', '`ambiguous`',
                 '`unresolved`', '`undetermined`', '`coding_member_unknown`', '`coding_member_missing`', '`coding_post_conflict`',
                 '`coding_span_invalid`', '`coding_output_bounds_invalid`', '`coded_sample_below_minimum`',
                 '`coding_unresolved_limit_exceeded`', '`language_mix_incomparable`', '`possible_semantic_shift`', '`no_shift_signal`',
                 '`snapshot_only`', '`coded-negative-share-shift-v1`', '`coded-negative-share-shift-live-page-v1`',
                 'The fixture transport has two cases (S24-D1):', '`max_output_tokens` 4,000', '`max_response_bytes` 200,000',
                 'A passed validation says that the output is complete and that its quotations are exact.', W02_SENTENCE,
                 '[ADR 0029](adr/0029-jointly-coded-semantic-shift.md)',
                 # The validator checks, the input bound, the change and language rules, the statuses, the method limitations and the loss rule.
                 '- `bounds` (`coding_output_bounds_invalid`)', '- `membership` (`coding_member_unknown`)',
                 '- `coverage` (`coding_member_missing`, `coding_post_conflict`)', '- `spans` (`coding_span_invalid`)', 'The owner adds the check `baseline`',
                 'Each window accepts at most 20 captures.', 'at most 131,072 UTF-8 bytes', '**Change rule, language rule and outcomes.**',
                 'The change rule: let n and r be the negative and resolved counts', 'the pair does not obey the language rule',
                 '- `transport_uncertain`: `model_transport_outcome_unknown`.', '- `invalid`: `model_output_invalid_or_unsupported`.',
                 '- `stale`: `semantic_input_support_changed`.', 'the method limitations `provisional_automated_interpretation`, `semantic_entailment_not_verified`',
                 'it permanently stores an empty judgment list and `support_purged` true'):
        assert fact in text, fact


def test_e101_the_named_lines_of_the_monitoring_contract_name_the_shift_method():
    lines = read(MONITORING).splitlines()
    assert len(lines) > 460
    # AC16 names the lines 5 and 7 of the S23 text; the shift section moves the later lines, so the check reads their sentences.
    assert 'semantic shift' in lines[4] and 'semantic shift' in lines[6]
    text = read(MONITORING)
    for sentence in ('M2 keeps the volume, the controversy and the semantic shift methods',
                     'The alert readers of the volume, controversy and semantic shift methods accept `read_alert(',
                     'A semantic shift alert has no operational review packet.'):
        assert sentence in text, sentence


def test_e101_each_document_states_the_sentence_of_its_row():
    for path, phrases in {
            DECISION: [DECISION_SENTENCE],
            'docs/adr/0029-jointly-coded-semantic-shift.md': ['- **Joint blind coding.**', '- **Model-coded language.**', '- **Deterministic validator.**',
                                                               '- **Computed numbers.**', 'The tables store no text, quote, count, share or change value.'],
            'docs/adr/0020-bounded-semantic-positions-full-input-policy.md': ['[ADR 0029](0029-jointly-coded-semantic-shift.md)'],
            'docs/adr/0004-lightweight-monitoring-evidence.md': ['One provisional semantic shift method with a comparable baseline is implemented'],
            'docs/README.md': ['(adr/0029-jointly-coded-semantic-shift.md)'],
            'docs/evaluation.md': ['## Semantic shift evaluation case design', 'Korean', 'Japanese', 'English', 'Sarcasm', 'Negation',
                                   'Off-topic', 'with at least two posts for each code in each language', '- Mixed attitude:',
                                   '- Equal language mixes, and unequal mixes on each side of the configured maximum difference.',
                                   'The evaluation needs these human labels for each post', '**No named evaluation of the codes, the languages or the usefulness has run.**'],
            'docs/local-review.md': ['| `POST /api/v1/monitoring/assessments/semantic_shift` (MC8) |',
                                     '| `GET /monitoring/semantic-shift-assessments` |', '| `GET /monitoring/semantic-shift-assessments/{id}` |',
                                     '`GET /monitoring/semantic-shift-alerts/{id}`', '`M1_REASONS` (55 codes)', 'serves the 17 routes below',
                                     '`assess_semantic_shift`', '"Semantic shift X alert"', '`methods.semantic_shift`'],
            'docs/costs.md': ['`semantic-shift:` followed by the assessment ID', 'Its cost actor is the human monitoring operator',
                              '`coded-negative-share-shift-live-page-v1`', '`coded-negative-share-shift-v1`', '`max_output_tokens` 4,000',
                              '`max_response_bytes` 200,000', 'ends `meter_failure`', 'ends `incomplete`'],
            'docs/functional-requirements.md': ['One provisional semantic shift method with a comparable baseline is installed (S24).'],
            'docs/roadmap.md': ['The provisional semantic shift method (S24) is installed'],
            'docs/source-integrations.md': ['Installed (S24): one provisional metered semantic shift method'],
            'docs/architecture.md': ['S24 adds the semantic shift owner `smi_monitoring.semantic.shift`'],
            'docs/user-guide.md': ['### 17.4 Provisional semantic shift with a baseline'],
            'implementation-roadmap/traceability.md': ['S24 note (planning snapshot, not a row update): S24 installs the provisional semantic shift '
                                                       'method for FR-C03, with effects on PROP-09, PROP-17, PROP-33 and R2-STREAM.'],
    }.items():
        text = read(path)
        for phrase in phrases:
            assert phrase in text, (path, phrase)


def test_e101_the_development_guide_keeps_the_fixture_route_sentence():
    # AC16: `docs/development.md` keeps the sentence that semantic detection is not available for the fixture route. S24-D6 adds only the
    # `semantic_shift` insertion of the `monitoring` row; tests/test_s22_docs.py compares the rest with the S22 base.
    assert read('docs/development.md').count('Semantic detection is not available for this fixture route.') == 1
    assert '`invalid_semantic_shift_definition`. Without `semantic_shift`, the configuration digest does not change.' in read('docs/development.md')


def test_e148_the_trace_notes_stay_and_the_s24_note_names_the_snapshots():
    text = read('implementation-roadmap/traceability.md')
    notes = re.findall(r'^(S\d+) note \(planning snapshot, not a row update\):', text, re.M)
    assert notes == ['S24', 'S23', 'S22', 'S30', 'S26', 'S18']
    [note] = [line for line in text.splitlines() if line.startswith('S24 note')]
    for name in ('FR-C03', 'PROP-09', 'PROP-17', 'PROP-33', 'R2-STREAM', '`FR.md` line 32',
                 '`implementation-roadmap/specs/32-monitoring-readiness.md` line 59', '`implementation-roadmap/implementation-sequence.md`'):
        assert name in note, name


def test_e148_the_rendered_files_hold_the_fr_c03_source():
    source = json.loads(read('implementation-roadmap/source/plan_source.json'))['built_foundations']['FR-C03']
    assert 'S24 installs the provisional semantic shift method with a comparable baseline' in source
    rows = [row for row in json.loads(read('implementation-roadmap/traceability.json')) if row['id'] == 'FR-C03']
    assert len(rows) == 1 and rows[0]['foundation'] == source
    markdown = [line for line in read('implementation-roadmap/traceability.md').splitlines() if line.startswith('| FR-C03 |')]
    assert len(markdown) == 1 and f'| {source} |' in markdown[0]
    gap = read('implementation-roadmap/gap-analysis.md')
    assert '[SemanticShift](../src/smi_monitoring/semantic/shift/store.py)' in gap
    assert 'S24 registers the installed series `coded_negative_share`' in gap


def test_e148_the_glossary_has_the_four_terms_and_names_both_semantic_methods():
    text = read('GLOSSARY.md')
    for term in ('**Coded negative share**:', '**Resolved post**:', '**Language mix**:', '**Semantic snapshot**:'):
        assert text.count(term) == 1, term
    entry = re.search(r'^\*\*Semantic monitoring assessment\*\*:\n(.*?)(?=^\*\*)', text, re.M | re.S)[1]
    assert 'controversy' in entry and 'semantic shift' in entry
    [change] = [sentence for sentence in sentences(entry) if 'change over time' in sentence or 'no baseline' in sentence]
    assert 'controversy' in change


def test_e148_the_checklist_section_maps_each_outcome_to_its_test():
    text = section('docs/client-review-checklist.md', '## S24 semantic shift')
    assert text.lstrip().startswith('State: not run.')
    steps = re.findall(r'^\d+\. .*$', text, re.M)
    assert len(steps) == 5
    client = read('tests/client/monitoring-shift.test.mjs')
    for step, proof in zip(steps, CHECKLIST_PROOFS, strict=True):
        assert f'Proof: `{proof}`' in step, proof
        assert client.count(f"test('{proof}'") == 1, proof
    assert 'the E155 inbox test of `tests/test_s24_app.py`' in steps[4]
    assert 'def test_e88_e155_the_inbox_lists_the_shift_alert_after_the_other_three(' in read('tests/test_s24_app.py')


# --- E102 ------------------------------------------------------------------------------------

def test_e102_each_hit_states_the_installed_method_or_is_a_snapshot():
    hits = git('grep', '-n', '-i', '-e', 'semantic shift', '-e', 'sentiment shift', '--', '*.md', '*.json', '*.tmpl', ':!.scratch').splitlines()
    assert len(hits) > 40
    stale = re.compile(r'(semantic|sentiment)[ -]shift[^.|]*\b(absent|future|not installed|not implemented|planned|not available|not yet|deferred|'
                       r'will be)\b', re.I)
    for hit in hits:
        path = hit.split(':', 1)[0]
        if path in SNAPSHOTS:
            continue
        assert not stale.search(hit), hit
    assert set(S05_SNAPSHOT_CHANGES) < set(SNAPSHOTS)
    for path in SNAPSHOTS:
        if path not in S05_SNAPSHOT_CHANGES:
            assert git('diff', BASE, '--', path) == '', path
            continue
        snapshot, base = read(path), git('show', f'{BASE}:{path}')
        for changed, base_text in S05_SNAPSHOT_CHANGES[path]:
            assert snapshot.count(changed) == 1, changed
            snapshot = snapshot.replace(changed, base_text)
        assert base and snapshot == base, path


# --- E103 ------------------------------------------------------------------------------------

def test_e103_each_no_baseline_sentence_names_the_controversy_method():
    whole = (MONITORING, 'docs/architecture.md', 'docs/user-guide.md', 'docs/local-review.md', 'docs/data-model.md', 'GLOSSARY.md',
             'docs/functional-requirements.md')
    # Of the other touched documents only the lines that S24 adds are the touched sections; an older ADR sentence names its own method.
    added = ('docs/costs.md', 'docs/roadmap.md', 'docs/source-integrations.md', 'docs/evaluation.md',
             *(str(path.relative_to(ROOT)) for name in ('0004-', '0020-', '0029-') for path in sorted((ROOT / 'docs/adr').glob(name + '*.md'))))
    assert len(whole) + len(added) == 14
    texts = {path: read(path) for path in whole}
    texts.update({path: '\n'.join(line[1:] for line in git('diff', '-U0', BASE, '--', path).splitlines()
                                   if line.startswith('+') and not line.startswith('+++')) for path in added})
    assert all(texts[path] for path in added)
    for path, text in texts.items():
        found = [sentence for sentence in sentences(text)
                 if re.search(r'(has|keeps) (\*\*)?no baseline|never semantic shift', sentence, re.I)]
        for sentence in found:
            assert 'controversy' in sentence, (path, sentence)
    assert 'The controversy method has **no baseline**' in read(MONITORING)


# --- E106 ------------------------------------------------------------------------------------

# Each sentence with "every", "never" or "both" about an alert method, a notification or the model, by file and first 50 characters.
# Each one holds with the four alert methods (volume, controversy, engagement, semantic shift). A new such sentence fails this test
# until a person reads it against the four methods and adds it here.
E106_SENTENCES = [
    ('docs/monitoring.md', 'If the result meets both thresholds, the module sa'),
    ('docs/local-review.md', 'MR2 `allowed_actions` offers `assess_semantic_shif'),
    ('docs/local-review.md', 'A payload never sets a clock, an actor, a source r'),
    ('docs/local-review.md', 'The server owns the actor, purpose, policy, method'),
    ('docs/architecture.md', 'The [data model](data-model.md) contains every phy'),
    ('docs/architecture.md', 'Every actual model input governs reopening, and th'),
    ('docs/user-guide.md', 'It does not use the objective or model prose, or e'),
    ('docs/user-guide.md', 'If distinct native posts meet both configured posi'),
    ('docs/user-guide.md', '**Path/boundaries.** `SemanticShift` codes the pos'),
    ('src/smi_monitoring/semantic/AGENTS.md', 'The model input (`context`) is identical for both '),
]


def test_e106_each_every_never_or_both_sentence_holds_with_four_methods():
    files = (MONITORING, 'docs/local-review.md', 'docs/architecture.md', 'docs/user-guide.md', 'GLOSSARY.md', 'src/smi_monitoring/AGENTS.md',
             'src/smi_monitoring/semantic/AGENTS.md', 'src/smi_monitoring/context/AGENTS.md')
    found, counted = [], []
    for path in files:
        for sentence in re.split(r'(?<=[.!?])\s+', read(path)):
            if not re.search(r'\b(every|never|both)\b', sentence, re.I):
                continue
            if re.search(r'\bmodel\b|alert method|alert owner|alert kind|notification', sentence, re.I):
                found.append((path, sentence[:50]))
            # No such sentence gives the alert methods or the alert kinds a count below four.
            counted.extend(re.findall(r'\b(?:two|three) (?:alert )?(?:methods|alert owners|alert kinds)\b', sentence, re.I))
    assert found == E106_SENTENCES
    assert len(found) == 10 and counted == []


# --- E104 ------------------------------------------------------------------------------------

def test_e104_each_count_in_the_documents_names_the_s24_set():
    documents = [path for path in git('ls-files', '--', 'docs', 'src', '*.md').split()
                 if path.endswith('.md') and not path.startswith(('.scratch/', 'implementation-roadmap/specs/')) and (ROOT / path).is_file()]
    assert len(documents) > 50
    for path in documents:
        text = read(path)
        assert all(found == '55' for found in re.findall(r'`M1_REASONS` (?:\(|stays at )(\d+) codes', text)), path
        assert all(found == '17' for found in re.findall(r'serves the (\d+) routes below', text)), path
        assert all(found == '114' for found in re.findall(r'all (\d+) installed tables', text)), path
    model = read('docs/data-model.md')
    assert 'all 114 installed tables' in model
    assert '### Recent X evidence, alerts and context — 20 tables' in model


# --- E105 ------------------------------------------------------------------------------------

def test_e105_the_documented_example_loads_as_written_and_changes_no_file(tmp_path):
    before = git('status', '--porcelain', '--untracked-files=all')
    path = tmp_path / 'pilot.toml'
    path.write_text(documented_example(), encoding='utf-8')
    config = PilotConfig.load(path)
    definition = config.semantic_shift_definition
    assert definition is not None
    assert {name: getattr(definition, name) for name in DEFINITION} == DEFINITION
    assert git('status', '--porcelain', '--untracked-files=all') == before


def test_e105_variant_the_example_names_every_key_once():
    keys = re.findall(r'^(\w+) = ', documented_example(), re.M)
    assert len(keys) == 5
    assert keys[0] == 'version' and sorted(keys[1:]) == sorted(DEFINITION)


# --- E106 ------------------------------------------------------------------------------------

def test_e106_no_sentence_counts_two_or_three_alert_methods():
    stale = re.compile(r'both alert methods|both semantic alert methods|the two alert methods|the three alert methods|two methods at most', re.I)
    for path in (MONITORING, 'docs/architecture.md', 'docs/user-guide.md', 'docs/local-review.md', 'docs/functional-requirements.md',
                 'docs/roadmap.md', 'docs/source-integrations.md', 'GLOSSARY.md'):
        assert not stale.search(read(path)), path
    assert 'for the volume, controversy and semantic shift alert methods' in read('docs/functional-requirements.md')
    assert 'The alert readers of the volume, controversy and semantic shift methods' in read(MONITORING)


# --- E110 ------------------------------------------------------------------------------------

def test_e110_the_erd_has_the_three_tables_with_their_keys_and_the_changed_check():
    text = read('docs/data-model.md')
    for table, fields in NEW_TABLES.items():
        block = re.search(rf'^    {table} {{\n(.*?)^    }}', text, re.M | re.S)
        assert block, table
        assert [line.strip() for line in block[1].splitlines()] == fields, table
        assert len(re.findall(rf'^\| `{table}` \|', text, re.M)) == 1, table
    assert 'CHECK of `monitoring_alert_investigations.alert_kind` accepts `quantitative`, `semantic` and `semantic_shift`' in text


# --- E115, E118, E126, E133 --------------------------------------------------------------------

def test_e115_the_limit_names_ambiguous_and_unresolved_posts():
    assert 'the largest percent of ambiguous and unresolved posts together' in section(MONITORING, SHIFT_SECTION)


def test_e118_the_receipt_time_rules_do_not_apply_and_the_adr_paragraphs_stay():
    lines = read(DECISION).splitlines()
    assert DECISION_SENTENCE in lines[8] and DECISION_SENTENCE[:-1] in lines[38]
    assert read(MONITORING).count(W02_SENTENCE) == 1
    # The status line of decision 002 stays.
    base = git('show', f'{BASE}:{DECISION}').splitlines()
    assert [line for line in lines if line.startswith('Status:')] == [line for line in base if line.startswith('Status:')]
    for path in ('docs/adr/0019-source-free-quantitative-alert-history.md', 'docs/adr/0023-bounded-recent-x-poll-authority.md'):
        now = [part for part in read(path).split('\n\n') if part.strip()]
        before = [part for part in git('show', f'{BASE}:{path}').split('\n\n') if part.strip()]
        assert now[-1] == before[-1], path


def test_e126_the_costs_document_states_the_route_bound():
    text = read('docs/costs.md')
    assert 'The minimum route output bound for a pair of 40 captures is `max_output_tokens` 4,000 and `max_response_bytes` 200,000.' in text


def test_e133_the_shift_guidance_states_the_exact_string_rule():
    path = ROOT / 'src/smi_monitoring/semantic/shift/AGENTS.md'
    text = path.read_text(encoding='utf-8')
    for fact in ('`0000123` and `123` are two posts', '`validator.validate_coding`', 'No module of this package reads the system time.'):
        assert fact in text, fact
    link = path.with_name('CLAUDE.md')
    assert link.is_symlink() and str(link.readlink()) == 'AGENTS.md'


def test_e133_each_changed_guidance_names_s24():
    for path, phrase in {
            'src/smi_monitoring/AGENTS.md': 'The distinct `semantic/shift/` owner',
            'src/smi_monitoring/semantic/AGENTS.md': 'S24 adds the sibling owner `shift/` (`SemanticShift`)',
            'src/smi_monitoring/context/AGENTS.md': 'S24 adds the third alert kind `semantic_shift`',
            'src/smi_monitoring/history/AGENTS.md': 'S24 adds the registered series `coded_negative_share`',
            'src/smi_review/AGENTS.md': 'S24 adds the semantic shift method to M1 and M2.',
            'src/smi_review/static/client/AGENTS.md': 'S24 adds the semantic shift method to M1 and M2. Reducer interface of `monitoring-form.mjs`',
    }.items():
        assert phrase in read(path), (path, phrase)


# --- E106, S24-r1 C4 and C5 (S24-D8) ------------------------------------------------------------

ADR_0021 = 'docs/adr/0021-pinned-local-alert-context.md'
# The S24 amendment of ADR 0021 (S24-D8, entry T23 of tests/test_s22_docs.py); the same constant is there.
S24_ADR_0021_AMENDMENT = (
    '\nAmendment (S24, semantic shift): S24 adds the third retained alert method. An alert investigation now composes one of three '
    'retained alert methods: volume, controversy and semantic shift. A semantic shift alert uses the same bounded literal query, the same '
    'pinned dependencies and the same lifecycle rules. See [ADR 0029](0029-jointly-coded-semantic-shift.md).\n')
# A current text that counts two M2 methods or says that the installed shift series has no method. A dated note
# ("at S23") is a snapshot and stays.
STALE_METHOD_COUNT = re.compile(r'`coded_negative_share` has no method|M2 (?:keeps|has) two methods(?! at S23)|two retained alert methods', re.I)


def test_e106_no_current_text_counts_two_m2_methods_or_denies_the_shift_series():
    tracked = [path for path in git('ls-files', 'docs', 'src', 'GLOSSARY.md', 'README.md').splitlines()
               if path.endswith(('.md', '.py', '.mjs', '.js', '.html')) and not (ROOT / path).is_symlink()]
    assert len(tracked) > 100
    found = [(path, match[0]) for path in tracked for match in STALE_METHOD_COUNT.finditer(read(path))]
    # ADR 0021 is append-only (S24-D8): its accepted S22 sentence stays, and the S24 amendment at its end corrects the count.
    assert found == [(ADR_0021, 'two retained alert methods')]
    assert not STALE_METHOD_COUNT.search(S24_ADR_0021_AMENDMENT)
    assert 'one of three retained alert methods: volume, controversy and semantic shift' in S24_ADR_0021_AMENDMENT
    for path in ('src/smi_review/AGENTS.md', 'src/smi_review/static/client/AGENTS.md', 'src/smi_review/static/client/monitoring.mjs'):
        assert 'M2 has no engagement method' in read(path), path
    history = read('src/smi_monitoring/history/AGENTS.md')
    assert 'The installed registered series is `matched_age_likes` (S23)' in history
    assert 'S24 adds the registered series `coded_negative_share`' in history
    adr = read(ADR_0021)
    assert adr.count(S24_ADR_0021_AMENDMENT) == 1 and adr.endswith(S24_ADR_0021_AMENDMENT)
    assert adr.replace(S24_ADR_0021_AMENDMENT, '') == git('show', f'{BASE}:{ADR_0021}')
