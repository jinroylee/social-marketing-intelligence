"""Immutable literal retrieval controls and deterministic human-input compilation."""

import hashlib
import json
import re
import uuid
from dataclasses import asdict, dataclass, replace
from datetime import datetime

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.retrieval import AUTOMATIC_MATCHING_PROFILE
from smi_ingestion.retrieval.terms import INDEX_VERSION, NORMALIZATION_VERSION, cjk, normalize, runs

COMPILER_VERSION = 'human-literal-scope-v3'
LIMIT_DIAGNOSTICS = frozenset({'derived_logical_terms_limited', 'derived_overlong_runs_omitted', 'derived_targets_limited', 'ambiguous_alias_targets_omitted'})
RANKING_VERSION = 'target-logical-capture-stable-v1'
FUNCTION_WORD_VERSION = 'en-ko-ja-function-words-v2'
FUNCTION_WORDS = frozenset('a an the and or is are was were be been in on at by to for of our my me we us it this that what which who how please show find list tell about accounts account creators creator posts post knowledge known do does have has any with from can you mentions mention mentioned talking talk 있는 알려 주세요 보여 어떤 누구 계정 게시물 찾아 추천 は が を に の と で です か どの だれ 教えて アカウント 投稿'.split())
FUNCTION_WORDS |= frozenset({'but', 'not', 'exclude', 'excluded', 'excluding'})


def timestamp(value):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError('timezone_required')
    return result


@dataclass(frozen=True)
class QueryScope:
    """Explicit hard controls and versioned OR interests, pinned in one query record."""

    text: str = ''
    platforms: tuple[str, ...] = ()
    subject_ids: tuple[str, ...] = ()
    captured_from: str | None = None
    captured_to: str | None = None
    publication_from: str | None = None
    publication_to: str | None = None
    max_age_seconds: int | None = None
    limit: int = 100
    scan_bound: int = 5000
    logical_terms: tuple[str, ...] = ()
    derived_targets: tuple[tuple[str, str, str], ...] = ()
    catalog_contexts: tuple[tuple[str, str], ...] = ()
    compiler_version: str | None = None
    matching_profile: str | None = None
    normalization_version: str = NORMALIZATION_VERSION
    index_version: str = INDEX_VERSION
    ranking_version: str = RANKING_VERSION
    function_word_version: str | None = None
    diagnostics: tuple[str, ...] = ()
    selection_mode: str = 'auto'
    continuation: str | None = None

    def __post_init__(self):
        try:
            if (not isinstance(self.text, str) or len(self.text) > 500 or '\x00' in self.text
                or not isinstance(self.platforms, tuple) or len(self.platforms) > 10
                or any(not isinstance(p, str) or not p or len(p) > 100 for p in self.platforms)
                or type(self.limit) is not int or not 1 <= self.limit <= 100
                or type(self.scan_bound) is not int or not 1 <= self.scan_bound <= 10000
                or self.selection_mode not in {'auto', 'literal', 'browse', 'insufficient', 'accounts'}):
                raise ValueError
            if self.matching_profile not in {None, AUTOMATIC_MATCHING_PROFILE}:
                raise ValueError
            if not isinstance(self.subject_ids, tuple) or len(self.subject_ids) > 20:
                raise ValueError
            for identity in self.subject_ids:
                if str(uuid.UUID(identity)) != identity:
                    raise ValueError
            if any(v is not None and (not isinstance(v, str) or not v) for v in (self.captured_from, self.captured_to)):
                raise ValueError
            start = timestamp(self.captured_from) if self.captured_from else None
            end = timestamp(self.captured_to) if self.captured_to else None
            if start and end and start >= end:
                raise ValueError
            if any(v is not None and (not isinstance(v, str) or not v) for v in (self.publication_from, self.publication_to)):
                raise ValueError
            publication_start = timestamp(self.publication_from) if self.publication_from else None
            publication_end = timestamp(self.publication_to) if self.publication_to else None
            if publication_start and publication_end and publication_start > publication_end:
                raise ValueError
            if self.max_age_seconds is not None and (type(self.max_age_seconds) is not int or not 0 <= self.max_age_seconds <= 2**53 - 1):
                raise ValueError
            if not isinstance(self.logical_terms, tuple) or len(self.logical_terms) > 64 or any(not t or len(t) > 256 or runs(t) != (t,) for t in self.logical_terms):
                raise ValueError
            if not isinstance(self.derived_targets, tuple) or len(self.derived_targets) > 100 or any(not isinstance(t, tuple) or len(t) != 3 or t[1] not in {'brand', 'product', 'topic'} or any(not isinstance(v, str) or not v for v in t) for t in self.derived_targets):
                raise ValueError
            if self.continuation is not None and str(uuid.UUID(self.continuation)) != self.continuation:
                raise ValueError
            if self.selection_mode == 'auto':
                object.__setattr__(self, 'selection_mode', 'literal' if self.text.strip() or self.logical_terms or self.derived_targets else 'browse')
        except (ValueError, TypeError, AttributeError) as error:
            raise EvidenceError('invalid_knowledge_query_scope') from error

    def document(self):
        """Return a JSON-compatible immutable scope, including method/context pins."""
        document = json.loads(json.dumps(asdict(self)))
        if self.publication_from is None and self.publication_to is None:
            del document['publication_from'], document['publication_to']
        if self.matching_profile is None:
            del document['matching_profile']
        return document

    def legacy_document(self):
        """Return the v1 shape only when every added control is still default."""
        names = {'text', 'platforms', 'subject_ids', 'captured_from', 'captured_to', 'max_age_seconds', 'limit'}
        defaults = QueryScope(**{key: getattr(self, key) for key in names}).document()
        current = self.document()
        if any(current[k] != defaults.get(k) for k in current if k not in names):
            return None
        return {k: v for k, v in current.items() if k in names}

    def context_digest(self):
        """Bind all selection controls except the opaque page position."""
        return hashlib.sha256(json.dumps(replace(self, continuation=None).document(), sort_keys=True).encode()).hexdigest()


def _spans(prose, value, *, literal=False):
    if not value:
        return []
    pattern = (r'(?<![\w])' if value[0].isascii() and value[0].isalnum() else '') + re.escape(value) + (r'(?![\w])' if value[-1].isascii() and value[-1].isalnum() else '')
    if literal:
        pattern = re.escape(value)
    result = []
    for match in re.finditer(pattern, prose):
        start, end = match.span()
        if literal and ((start and prose[start - 1].isalnum() and value[0].isalnum() and cjk(prose[start - 1]) == cjk(value[0]))
                        or (end < len(prose) and prose[end].isalnum() and value[-1].isalnum() and cjk(prose[end]) == cjk(value[-1]))):
            continue
        if len(value) == 1 and cjk(value) and value not in runs(prose[max(0, start - 1):end + 1]):
            continue
        result.append((start, end))
    return result


def _mask(prose, spans):
    pieces, position = [], 0
    for start, end in sorted(set(spans), key=lambda span: (span[0], -span[1])):
        if end > position:
            pieces.extend((prose[position:max(position, start)], ' '))
            position = end
    return ''.join(pieces) + prose[position:]


def derive_scope(*, question=None, human_brief=None, catalog_contexts=(), controls=None):
    """Compile exactly one original human input without I/O or generated terms.

    Catalog aliases establish typed interests only. They do not establish a source
    association; only selected supported published claims can satisfy those targets.
    """
    if (question is None) == (human_brief is None):
        raise EvidenceError('exactly_one_scope_input_required')
    scope = controls or QueryScope()
    if scope.text.strip() or scope.logical_terms or scope.derived_targets or scope.continuation:
        return scope
    scope = replace(scope, text='')
    targets, diagnostics, texts, exclusions = set(), [], [], []
    if question is not None:
        if not isinstance(question, str):
            raise EvidenceError('invalid_scope_question')
        texts.append(question)
    else:
        # Geography/audience, exclusions and model executable profiles deliberately
        # stay outside positive retrieval interests. Campaign assessment owns them.
        texts.extend(str(human_brief.get(k) or '') for k in ('objective', 'original_input'))
        texts.extend(str(v) for k, v in human_brief.get('context', {}).items() if v and k in {'creative', 'content', 'description'})
        for criterion in human_brief.get('criteria', []):
            if criterion.get('operator') == 'exclude' and isinstance(criterion.get('value'), str):
                exclusions.append((criterion.get('kind'), normalize(criterion['value'])))
            if criterion.get('operator') not in {'exclude', 'not_contains', 'not_in', 'neq'} and criterion.get('kind') not in {'exclusion', 'exclude'}:
                if criterion.get('kind') in {'brand', 'product', 'topic', 'caption', 'brand_mention', 'product_mention', 'topic_mention', 'text'} and isinstance(criterion.get('value'), str):
                    texts.append(criterion['value'])
        catalog_id = human_brief.get('catalog_id')
        if human_brief.get('brand_id'):
            targets.add((catalog_id, 'brand', human_brief['brand_id']))
        targets.update((catalog_id, 'product', value) for value in human_brief.get('product_ids', []))
    prose = normalize(' '.join(texts))
    entries = [(context['catalog_id'], kind, entry) for context in sorted(catalog_contexts, key=lambda c: c['catalog_id'])
               for group, kind in (('brands', 'brand'), ('products', 'product'), ('topics', 'topic')) for entry in context['document'][group]]
    excluded_targets, excluded_spans = set(), []
    for kind, value in exclusions:
        excluded_spans.extend(_spans(prose, value, literal=True))
        for catalog_id, target_kind, entry in entries:
            aliases = [normalize(alias) for alias in entry['aliases'] + [entry['name'], entry['id']]]
            if catalog_id == human_brief.get('catalog_id') and kind in {target_kind, target_kind + '_mention'} and value in aliases:
                excluded_targets.add((catalog_id, target_kind, entry['id']))
                for alias in aliases:
                    excluded_spans.extend(_spans(prose, alias))
    # Remove complete exclusion spans before collecting any overlapping positive
    # alias, so an excluded product cannot re-enter as a shorter topic alias.
    prose = _mask(prose, excluded_spans)
    targets -= excluded_targets
    contexts = []
    alias_targets, alias_spans = {}, {}
    direct_targets = sorted(targets)
    targets = set(direct_targets[:100])
    if len(direct_targets) > 100:
        diagnostics.append('derived_targets_limited')
    for context in sorted(catalog_contexts, key=lambda c: c['catalog_id']):
        contexts.append((context['catalog_id'], context['digest']))
        for group, kind in (('brands', 'brand'), ('products', 'product'), ('topics', 'topic')):
            for entry in context['document'][group]:
                if (context['catalog_id'], kind, entry['id']) in excluded_targets:
                    continue
                for alias in entry['aliases'] + [entry['name'], entry['id']]:
                    alias = normalize(alias)
                    spans = _spans(prose, alias)
                    if spans:
                        alias_targets.setdefault(alias, set()).add((context['catalog_id'], kind, entry['id']))
                        alias_spans[alias] = spans
    removed = []
    for alias in sorted(alias_targets, key=lambda value: (-len(value), value)):
        group = alias_targets[alias]
        if len(targets | group) <= 100:
            targets.update(group)
        else:
            diagnostics.extend(['derived_targets_limited', 'ambiguous_alias_targets_omitted'])
        removed.extend(alias_spans[alias])
    # Mask only original matched spans; a detected alias cannot erase a fragment
    # of another word or turn an omitted ambiguous target into a literal fallback.
    prose = _mask(prose, removed)
    terms = sorted({run for run in runs(prose) if run not in FUNCTION_WORDS})
    insufficient = any(cjk(t[0]) and len(t) == 1 for t in terms)
    terms = [t for t in terms if not (cjk(t[0]) and len(t) == 1)]
    if insufficient:
        diagnostics.append('insufficient_single_character_cjk')
    if any(len(term) > 256 for term in terms):
        diagnostics.append('derived_overlong_runs_omitted')
    terms = [term for term in terms if len(term) <= 256]
    if len(terms) > 64:
        diagnostics.append('derived_logical_terms_limited')
        terms = terms[:64]
    limited = bool(LIMIT_DIAGNOSTICS.intersection(diagnostics))
    mode = 'literal' if terms or targets else 'insufficient' if insufficient or limited else 'browse'
    if mode == 'browse':
        diagnostics.append('generic_question_without_literal_interests')
    if not contexts:
        diagnostics.append('catalog_context_empty')
    if human_brief is not None and mode != 'insufficient':
        mode = 'accounts'
    return replace(scope, logical_terms=tuple(terms), derived_targets=tuple(sorted(targets)), catalog_contexts=tuple(contexts),
        compiler_version=COMPILER_VERSION, matching_profile=AUTOMATIC_MATCHING_PROFILE, function_word_version=FUNCTION_WORD_VERSION,
        diagnostics=tuple(sorted(set(diagnostics))), selection_mode=mode)
