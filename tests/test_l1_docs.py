"""L1 AC6: the documents of the contract table have the new text and not the old text (E35, E36)."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SOURCES, TASKS = 'docs/source-integrations.md', 'docs/tasks.md'
V2 = '`brightdata-tiktok-keyword:v2`'

# The file, the old text of the contract table and literal parts of the new text.
# S05-docs: the live probe of 2026-12-29 and 2026-12-30 made six of these new texts false. `REPLACED_BY_S05` has each replaced text.
CHANGED = [
    (SOURCES, 'an HTTPS TikTok URL and any returned username that are consistent',
     ['an HTTPS TikTok URL with the form `/@<handle>/video/<post_id>` or `/@<handle>/photo/<post_id>`',
      'a returned `account_id` that equals the handle in this URL, with the same letter case.',
      'The provider field `profile_username` is the display name of the creator, and the system does not compare it.']),
    (SOURCES, 'If Retry-After is absent, the delay is ten seconds.',
     ['If Retry-After is absent, the delay is 30 seconds before a progress request and 10 seconds before a new download request.',
      'A `ready` reply does not use Retry-After',
      'A task that has no request left while the snapshot is pending ends with no result, and its cost commitments stay.']),
    (SOURCES, 'keeps the same download phase and its retry delay', ['keeps the same download phase and has the delay of a download request.']),
    (SOURCES, 'There is no live receipt for this route.',
     ['A live probe of 2026-12-29 returned five rows. It published no post,', 'compared the display name of the creator with the handle in the URL.',
      'The charges of the probe are not known.', f'The probe published no other post with {V2}.']),
    (SOURCES, 'The existing exact history of queries and context records the actual mapper and processing revision.',
     ['records the mapper and the processing revision at the time of the decision. The derivation records the mapper that made the values.',
      'The two differ when the system decided the task before an upgrade of the mapper']),
    (SOURCES, 'Get a bounded live verification, with its own authorization, for the installed keyword route below.',
     [f'The probe of 2026-12-29 and 2026-12-30 gave a bounded live receipt of {V2}, with its own authorization and with one published post.',
      'The probe, the contract from the primary documentation and the local simulated software checks do not establish current live readiness.']),
    (SOURCES, 'Its measured live behavior and the stop rule based on expected information value stay unverified.',
     [f'In the probe of 2026-12-29 and 2026-12-30, the live behavior of {V2} was observed for one published post.',
      'The stop rule based on expected information value stays unverified.']),
    (SOURCES, 'current commercial bounds and rates, and a bounded live receipt', ['The authorization of the live probe was for its own requests only.',
      'operation authorization, and current commercial bounds and rates.']),
    (TASKS, 'The actual mapper is `brightdata-tiktok-keyword:v1`.',
     [f'The actual mapper is {V2}. Results from before L1 name the earlier version, `brightdata-tiktok-keyword:v1`.']),
    (TASKS, 'A download 202 keeps the same pending GET phase and delay.',
     ['A download 202 keeps the same pending GET phase and has the delay of a download request.']),
    (TASKS, 'a separately authorized live receipt.', [f'The live probe of 2026-12-29 and 2026-12-30 had its own authorization and published one post with {V2}.',
      'operation authorization, an enabled runtime and commercial limits.']),
    ('docs/data-model.md', '`discovery_history.retrieval_context` keeps the actual live mapper key',
     ['`discovery_history.retrieval_context` keeps the live mapper key at the time of the decision', 'The derivation has the key of the mapper that made the values.']),
    ('docs/user-guide.md', 'The actual requests, usable fields, final charges and live language quality are still not verified here.',
     ['A live probe of 2026-12-29 returned five rows and published no post.', f'The complete probe of 2026-12-29 and 2026-12-30 published one post with the '
      f'present mapper, {V2}. The final charges and the live language quality are not verified.']),
]
REPLACED_BY_S05 = [
    (SOURCES, f'There is no live receipt for {V2}.'),
    (SOURCES, f'Get a bounded live verification of {V2}, with its own authorization,'),
    (SOURCES, 'The probe of 2026-12-29 is not this verification.'),
    (SOURCES, 'The probe of 2026-12-29 measured only the requests and the returned rows.'),
    (SOURCES, f'The live behavior of {V2} and the stop rule based on expected information value stay unverified.'),
    (SOURCES, f'current commercial bounds and rates, and one bounded live receipt of {V2}.'),
    (TASKS, f'a separately authorized live receipt of {V2}.'),
    (TASKS, 'The probe of 2026-12-29 is not this receipt.'),
    ('docs/user-guide.md', f'The live behavior of the present mapper, {V2}, the final charges and the live language quality are not verified.'),
    ('docs/user-guide.md', 'No live acceptance receipt and no actual human model-quality gate is complete.'),
    ('docs/local-review.md', 'All verification uses simulated external connections. The page claims no live receipt, no account readiness and no human quality result.'),
]
# The two model sentences after the live probe: the requests that succeeded, and no claim of readiness or quality.
MODEL_AFTER_S05 = [
    ('docs/user-guide.md', 'In the bounded live probe of 2026-12-29 and 2026-12-30, seven model requests of the product succeeded. '
     'Live readiness and human model quality are not established.'),
    ('docs/local-review.md', 'In the bounded live probe of 2026-12-29 and 2026-12-30, seven model requests of the product succeeded, which does not establish '
     'live readiness or human model quality. The page itself claims no account readiness and no human quality result.'),
]
ADDED = [
    (SOURCES, [f'- {V2} is the installed mapper. It reads the handle from `account_id`.',
               '- `brightdata-tiktok-keyword:v1` is the earlier mapper. It read the handle from `profile_username`',
               'The results of v1 keep their values and their version.']),
    ('docs/costs.md', ['GET attempts for progress or download also get independent conservative commitments.',
                       'a result that needed N requests holds N declared units, also if the provider charges for one record.',
                       'Final evidence from the provider settles the difference.']),
    ('src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md', ['`account_id` of a returned row is the handle', '`profile_username` is a display name',
                                                            'A change of the meaning of a field needs a new mapper version'])]


def text(path):
    return (ROOT / path).read_text(encoding='utf-8')


@pytest.mark.parametrize(('path', 'old', 'new'), CHANGED, ids=[f'{path}-{index}' for index, (path, _, _) in enumerate(CHANGED)])
def test_e35_a_changed_sentence_has_its_new_text_only(path, old, new):
    assert old not in text(path)
    assert [part for part in new if part not in text(path)] == []


@pytest.mark.parametrize(('path', 'old'), REPLACED_BY_S05, ids=[f'{path}-{index}' for index, (path, _) in enumerate(REPLACED_BY_S05)])
def test_s05_a_sentence_that_the_live_probe_made_false_is_gone(path, old):
    assert old not in text(path)


@pytest.mark.parametrize(('path', 'new'), MODEL_AFTER_S05, ids=[path for path, _ in MODEL_AFTER_S05])
def test_s05_a_model_sentence_states_the_probe_and_no_readiness(path, new):
    assert text(path).count(new) == 1


def test_s05_the_marketer_check_names_the_authorization_of_its_corpus():
    lines = text('implementation-roadmap/specs/08-early-marketer-checkpoint.md').splitlines()
    [prerequisites] = [line for line in lines if line.startswith('Configuration or actual-evidence prerequisites: ')]
    assert 'no longer a blocker' not in prerequisites
    assert 'The U1 grant of 2026-12-29 covers the caps of the live probes only.' in prerequisites
    assert 'On 2026-12-30 the user approved up to 80 more Bright Data keyword requests for this corpus.' in prerequisites
    assert 'Each call above these 80 requests needs a new authorization by the user.' in prerequisites
    assert 'post is published' not in prerequisites
    [row] = [line for line in text('implementation-roadmap/implementation-sequence.md').splitlines() if line.startswith('| U1 |')]
    assert 'up to 80 more' in row
    assert row.endswith('| S05, S08, S31, S32, S33, S34 |')


@pytest.mark.parametrize(('path', 'new'), ADDED, ids=[path for path, _ in ADDED])
def test_e35_an_added_or_kept_text_is_present(path, new):
    assert [part for part in new if part not in text(path)] == []


def test_e36_each_document_names_v1_only_as_the_earlier_version():
    files = [*(ROOT / 'docs').rglob('*.md'), ROOT / 'GLOSSARY.md', ROOT / 'AGENTS.md', *(ROOT / 'src').rglob('AGENTS.md')]
    assert len(files) > 40
    found = []
    for path in files:
        content = path.read_text(encoding='utf-8')
        assert 'returned username' not in content and 'the delay is ten seconds' not in content, path
        found += [sentence for sentence in re.split(r'(?<=[.:])\s', content) if 'keyword:v1' in sentence]
    assert len(found) == 3 and all('earlier' in sentence for sentence in found), found
