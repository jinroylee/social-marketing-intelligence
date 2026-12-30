"""S15 AC17 docs: each doc states the installed behaviour and the S15 numbers (rows E29, E30, E31).

``tools/check_docs.py`` (links, ERD table coverage, symlinks and freshness) runs in the shared check. This test pins
the S15 facts that the freshness check cannot see: the stated numbers and the retired phrases.
"""

from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
GIT = shutil.which('git') or 'git'


def text(name: str) -> str:
    return (ROOT / name).read_text(encoding='utf-8')


def test_e29_each_ac17_doc_states_the_s15_behaviour():
    assert '### Conversations — 4 tables' in text('docs/data-model.md') and 'question_removed_at' in text('docs/data-model.md')
    assert 'remove_question_words' in text('docs/knowledge.md') and 'answer_context_bound_exceeded' in text('docs/knowledge.md')
    review = text('docs/local-review.md')
    assert '/conversation-turns/{turn_id}/answer' in review
    assert [line for line in review.splitlines() if line.startswith('| S15 conversations |')][0].startswith('| S15 conversations | Installed in S15.')
    assert 'expire-conversations' in text('docs/development.md') and '[conversations]' in text('docs/development.md')
    assert 'S15 conversations' in text('docs/client-review-checklist.md')
    for term in ('**Conversation**', '**Turn**', '**Conversation draft**', '**Turn context**'):
        assert term in text('GLOSSARY.md'), term
    agents = ROOT / 'src/smi_assistant/conversations'
    assert (agents / 'CLAUDE.md').is_symlink() and (agents / 'CLAUDE.md').readlink() == Path('AGENTS.md')


def test_e30_the_s15_numbers_are_stated_with_the_installed_values():
    model = text('docs/data-model.md')
    installed = {name.lower() for path in subprocess.run([GIT, 'ls-files', 'src/*.sql'], cwd=ROOT, capture_output=True, text=True,
                                                         check=True).stdout.split()
                 for name in re.findall(r'CREATE TABLE(?: IF NOT EXISTS)?\s+([A-Za-z_][A-Za-z0-9_]*)', (ROOT / path).read_text(), re.I)}
    assert len(installed) == 114 and f'all {len(installed)} installed tables' in model
    assert 'eight explicit CLI controls' in text('docs/architecture.md') and 'seven explicit CLI controls' not in text('docs/architecture.md')
    knowledge = text('docs/knowledge.md')
    for number in ('4,000', '120', '500', '16,384', '131,072'):
        assert number in knowledge, number
    assert '3,650' in text('docs/development.md') and '22' in text('docs/local-review.md')


def test_e31_retired_flow_phrases_are_gone_or_say_retired():
    tracked = subprocess.run([GIT, 'ls-files', 'docs', 'GLOSSARY.md', 'README.md', '*AGENTS.md'], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout.split()
    for name in tracked:
        if not name.endswith('.md'):
            continue
        body = text(name)
        assert 'Ask and preserve answer' not in body and 'Ask another question' not in body, name
        assert 'Conversation generation stays future work' not in body, name
        for line in body.splitlines():
            if 'POST /knowledge/questions' in line:
                assert 'retired' in line or '404' in line, (name, line[:200])


def test_ac10_the_limit_text_names_the_three_bounded_sets():
    """C5: `--limit N` bounds the conversations, the drafts and the answers without a turn; `answers` can be larger than N."""
    from smi_assistant.conversations import Conversations

    development = text('docs/development.md')
    assert 'bounds each of the three counts' not in development
    expiry = development[development.index('### Conversation expiry'):]
    expiry = expiry[:expiry.index('\n## ')]
    assert 'answers without a turn' in expiry and 'can be larger than N' in expiry
    docstring = ' '.join((Conversations.expire.__doc__ or '').split())
    assert 'bounds each count' not in docstring
    assert 'answers without a turn' in docstring and 'can be larger than' in docstring


def _names_the_removal(paragraph: str) -> bool:
    return 'remove_question_words' in paragraph or 'knowledge.md#question-removal' in paragraph


def test_e31_each_immutable_scope_statement_names_the_question_word_removal():
    """C6: deletion or expiry blanks `query_scope.text` and `logical_terms`; each immutable-scope statement names that exception."""
    adr = text('docs/adr/0024-governed-literal-retrieval.md')
    section = adr[adr.index('## Scope and retry'):]
    section = section[:section.index('\n## ')] if '\n## ' in section else section
    assert _names_the_removal(section)
    paragraphs = [p for p in text('docs/data-model.md').split('\n\n')
                  if 'immutable' in p and ('query_scope' in p or 'query scope' in p.lower())]
    assert paragraphs
    for paragraph in paragraphs:
        assert _names_the_removal(paragraph), paragraph[:120]


def test_adr_0024_keeps_the_benchmark_numbers_and_their_limit():
    adr = text('docs/adr/0024-governed-literal-retrieval.md')
    for value in ('0.362s', '0.347s', '0.017s', '423,348', '1,499,136', 'not a production SLA'):
        assert value in adr, value
