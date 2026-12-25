"""One ledger computation for the strict and the tolerant cost reads (S26 AC6).

Every read of cost figures goes through the readers and the figure functions of this module:

- A stored value comes in as a JSON value ``(kind, text)``: ``kind`` is a ``jsonb_typeof`` name (``string``, ``number``,
  ``boolean``, ``null``, ``object``, ``array``) or ``None`` for a missing key; ``text`` is the ``#>>`` text of a scalar.
  The tolerant reads of ``store.py`` select these two values for each known field in SQL, so Python never decodes a
  stored JSON document. The strict reads convert the decoded row with ``from_python``.
- A reader returns the value, or ``UNREADABLE`` for a value that its producer does not write. The strict decoder
  (``strict=True``) raises ``DamagedValue`` in place of ``UNREADABLE``, so the admission path fails closed.
- ``allowance_figures`` and ``operation_figures`` compute the totals, the statuses and the blocked reason. A figure that
  reads an ``UNREADABLE`` value is ``UNREADABLE``: no total omits a damaged amount and no status reads one as healthy.

``smi_costs`` holds no S1 code: the S1 adapter turns ``UNREADABLE`` into its marker.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime
from decimal import Context, Decimal, InvalidOperation, localcontext
from typing import Any

from smi_ingestion.evidence import EvidenceError

from .contracts import amount, decimal, timestamp
from smi_costs import codes as cost_codes


class _Unreadable:
    """The one sentinel of a stored value that its producer does not write."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return 'UNREADABLE'


UNREADABLE: Any = _Unreadable()
MISSING = (None, None)
JSON_KINDS = frozenset({'string', 'number', 'boolean', 'null', 'object', 'array'})
MAX_IDS = 201
FETCHED_IDS = 202
MAX_TEXT = 200
MAX_COUNT_DIGITS = 4300

CLASSIFICATIONS = frozenset({'metered', 'forecast_only'})
MEASUREMENT_BASES = frozenset({'synthetic', 'provider_reported'})
ENTRY_KINDS = frozenset({'usage', 'forecast', 'commitment', 'unknown', 'meter_failure'})
ADMISSION_STATES = frozenset({'dispatched', 'settled', 'refused'})
OUTCOMES = frozenset({'succeeded', 'failed'})
REPORT_BASES = frozenset({'operator_final_attestation'})
ACTOR_KINDS = frozenset({'human', 'automation'})
TOKEN_KEYS = ('input_tokens', 'output_tokens', 'total_tokens', 'cached_tokens', 'cache_write_tokens', 'reasoning_tokens')
DECLARED_SOURCE = frozenset({('tiktok-keyword', 'brightdata'), ('recent-search', 'x')})

_SPELLING = re.compile(r'(0|[1-9][0-9]*(\.[0-9]*[1-9])?|0\.[0-9]*[1-9])')
_NUMERIC = re.compile(r'[0-9]+(\.[0-9]+)?')
_COUNT = re.compile(r'0|[1-9][0-9]*')
_CURRENCY = re.compile(r'[A-Z]{3}')


class DamagedValue(ValueError):
    """A strict read met a stored value that its producer does not write."""


def is_unreadable(value: Any) -> bool:
    return value is UNREADABLE


def _any_unreadable(*values: Any) -> bool:
    return any(value is UNREADABLE for value in values)


def from_python(value: Any, present: bool = True) -> tuple[str | None, Any]:
    """The JSON value ``(kind, text)`` of one decoded value; ``present=False`` is a missing key."""
    if not present:
        return MISSING
    if value is None:
        return ('null', None)
    if isinstance(value, bool):
        return ('boolean', 'true' if value else 'false')
    if isinstance(value, (int, float, Decimal)):
        return ('number', str(value))
    if isinstance(value, str):
        return ('string', value)
    if isinstance(value, dict):
        return ('object', None)
    if isinstance(value, (list, tuple)):
        return ('array', None)
    return ('object', None)


# Readers. Each takes one JSON value and returns the value or UNREADABLE.

def _in_contract(number: Decimal) -> Any:
    """The number when ``contracts.decimal`` accepts the spelling that ``contracts.amount`` writes for it."""
    try:
        decimal(amount(number))
    except EvidenceError:
        return UNREADABLE
    return number


def stored_decimal(value: tuple, contract: bool = False) -> Any:
    """A JSON string in the exact spelling of ``contracts.amount``, at most 37 integer and 24 fractional digits."""
    kind, text = value
    if kind != 'string' or not isinstance(text, str) or not _SPELLING.fullmatch(text):
        return UNREADABLE
    whole, _, fraction = text.partition('.')
    if len(whole) > 37 or len(fraction) > 24:
        return UNREADABLE
    number = Decimal(text)
    return _in_contract(number) if contract else number


def numeric(value: tuple, contract: bool = False) -> Any:
    """The text of a ``numeric`` column: finite, not negative, at most 37 integer and 24 fractional digits.

    ``contract`` also applies ``contracts.decimal`` to the value (its trailing zeros do not count).
    """
    kind, text = value
    if kind != 'string' or not isinstance(text, str) or not _NUMERIC.fullmatch(text):
        return UNREADABLE
    whole, _, fraction = text.partition('.')
    if len(whole.lstrip('0')) > 37 or len(fraction.rstrip('0')) > 24:
        return UNREADABLE
    number = Decimal(text)
    return _in_contract(number) if contract else number


def time(value: tuple) -> Any:
    """An ISO 8601 string with an offset that ``contracts.timestamp`` reads; the stored text."""
    kind, text = value
    if kind != 'string' or not isinstance(text, str):
        return UNREADABLE
    try:
        timestamp(text)
    except (EvidenceError, OverflowError, ValueError):
        return UNREADABLE
    return text


def count(value: tuple) -> Any:
    """A JSON integer of at most 4,300 digits, at least 0, as its digit string."""
    kind, text = value
    if kind != 'number' or not isinstance(text, str) or len(text) > MAX_COUNT_DIGITS or not _COUNT.fullmatch(text):
        return UNREADABLE
    return text


def text(value: tuple) -> Any:
    """The rule of ``contracts.text``: a string, not blank, at most 200 code points."""
    kind, found = value
    if kind != 'string' or not isinstance(found, str) or not found.strip() or len(found) > MAX_TEXT:
        return UNREADABLE
    return found


def currency(value: tuple) -> Any:
    kind, found = value
    return found if kind == 'string' and isinstance(found, str) and _CURRENCY.fullmatch(found) else UNREADABLE


def boolean(value: tuple) -> Any:
    kind, found = value
    return (found == 'true') if kind == 'boolean' and found in ('true', 'false') else UNREADABLE


def closed(values: frozenset[str]) -> Callable[[tuple], Any]:
    def read(value: tuple) -> Any:
        kind, found = value
        return found if kind == 'string' and found in values else UNREADABLE
    return read


def nullable(read: Callable[[tuple], Any]) -> Callable[[tuple], Any]:
    def nullable_read(value: tuple) -> Any:
        return None if value[0] == 'null' else read(value)
    return nullable_read


def actor(value: tuple, actor_id: tuple, kind: tuple, keys: int | None) -> Any:
    """An object with exactly ``actor_id`` (text) and ``kind`` (``human`` or ``automation``)."""
    if value[0] != 'object' or keys != 2:
        return UNREADABLE
    found_id, found_kind = text(actor_id), closed(ACTOR_KINDS)(kind)
    return UNREADABLE if _any_unreadable(found_id, found_kind) else {'actor_id': found_id, 'kind': found_kind}


def id_list(kind: str | None, length: int | None, elements: list[tuple] | None) -> Any:
    """A JSON list of at most 201 distinct strings, each 1-200 code points."""
    if kind != 'array' or length is None or length > MAX_IDS or elements is None or len(elements) != length:
        return UNREADABLE
    values = []
    for element_kind, element in elements:
        if element_kind != 'string' or not isinstance(element, str) or not 1 <= len(element) <= MAX_TEXT:
            return UNREADABLE
        values.append(element)
    return values if len(set(values)) == len(values) else UNREADABLE


def python_ids(value: Any, present: bool = True) -> tuple:
    """The ``id_list`` arguments of one decoded value (the strict path)."""
    if not present or not isinstance(value, list):
        return (from_python(value, present)[0], None, None)
    return ('array', len(value), [from_python(item) for item in value[:FETCHED_IDS]])


def python_actor(value: Any, present: bool = True) -> tuple:
    """The ``actor`` arguments of one decoded value (the strict path)."""
    holder = value if isinstance(value, dict) else {}
    return (from_python(value, present), from_python(holder.get('actor_id'), 'actor_id' in holder),
            from_python(holder.get('kind'), 'kind' in holder), len(holder) if isinstance(value, dict) else None)


# Field sets. A path is a tuple of keys from the top of the document.

SCOPE_SCALARS = ('scope_id', 'provider', 'service', 'classification', 'currency', 'period_start', 'period_end', 'unit',
                 'rate_version', 'unit_rate', 'measurement_basis', 'synthetic')
ENTRY_SCALARS = ('units', 'unit', 'unit_rate', 'rate_version', 'amount', 'currency', 'measured_at', 'provenance', 'synthetic',
                 'measurement_basis', 'report_basis', 'assumptions', 'reason', 'token_usage',
                 *(('token_usage', key) for key in TOKEN_KEYS))
ENTRY_ACTORS = ('recorder',)
RECONCILIATION_SCALARS = ('settle_admission', 'evidence_id', 'outcome', 'reconciled_at', 'provenance', 'measurement_basis',
                          'commercial_invoice_verified')
RECONCILIATION_LISTS = ('commitment_ids', 'uncertainty_ids')
RECOVERY_SCALARS = ('recovered_at', 'provenance', 'evidence_id', 'measurement_basis')
RECOVERY_LISTS = ('failure_ids',)
OPERATOR_ACTORS = ('operator',)

ENTRY_READERS: dict[str, Callable[[tuple], Any]] = {
    'units': lambda v: stored_decimal(v, True), 'unit': text, 'unit_rate': lambda v: stored_decimal(v, True), 'rate_version': text,
    'amount': stored_decimal, 'currency': currency, 'measured_at': time, 'provenance': text, 'synthetic': boolean,
    'measurement_basis': closed(MEASUREMENT_BASES), 'report_basis': closed(REPORT_BASES), 'assumptions': text, 'reason': text}
# The keys that each producer writes in each entry kind (required) and may write (optional).
ENTRY_REQUIRED = {
    'usage': ('units', 'unit', 'unit_rate', 'rate_version', 'amount', 'measured_at', 'provenance', 'synthetic', 'recorder'),
    'forecast': ('measured_at', 'provenance', 'amount', 'currency', 'assumptions', 'recorder'),
    'commitment': ('measured_at', 'provenance', 'amount', 'currency', 'recorder'),
    'unknown': ('measured_at', 'provenance', 'reason', 'recorder'),
    'meter_failure': ('measured_at', 'provenance', 'reason', 'recorder'),
}
ENTRY_OPTIONAL = {'usage': ('measurement_basis', 'report_basis', 'token_usage')}
RECONCILIATION_READERS: dict[str, Callable[[tuple], Any]] = {
    'settle_admission': boolean, 'evidence_id': text, 'outcome': closed(OUTCOMES), 'reconciled_at': time, 'provenance': text,
    'measurement_basis': closed(MEASUREMENT_BASES), 'commercial_invoice_verified': boolean}
RECONCILIATION_REQUIRED = ('settle_admission', 'commitment_ids', 'uncertainty_ids', 'evidence_id', 'outcome', 'reconciled_at',
                           'provenance', 'operator')
RECONCILIATION_OPTIONAL = ('measurement_basis', 'commercial_invoice_verified')
RECOVERY_READERS: dict[str, Callable[[tuple], Any]] = {
    'recovered_at': time, 'provenance': text, 'evidence_id': text, 'measurement_basis': closed(MEASUREMENT_BASES)}
RECOVERY_REQUIRED = ('failure_ids', 'recovered_at', 'provenance', 'evidence_id', 'operator')
RECOVERY_OPTIONAL = ('measurement_basis',)


def currency_matches(value: tuple, scope_currency: Any) -> bool:
    found = currency(value)
    return found is not UNREADABLE and scope_currency is not UNREADABLE and found == scope_currency


class Decoder:
    """One decoder: ``strict`` raises ``DamagedValue`` where the tolerant decoder keeps ``UNREADABLE``."""

    def __init__(self, strict: bool):
        self.strict = strict

    def check(self, value: Any) -> Any:
        if self.strict and value is UNREADABLE:
            raise DamagedValue('cost value unreadable')
        return value

    def read(self, reader: Callable[[tuple], Any], value: tuple) -> Any:
        return self.check(reader(value))

    def scope(self, document_kind: str | None, fields: Mapping[str, tuple]) -> dict[str, Any]:
        """The decoded scope document: each known field, by its reader and the null rule of its classification."""
        if document_kind != 'object':
            return {name: self.check(UNREADABLE) for name in SCOPE_SCALARS}
        classification = self.read(closed(CLASSIFICATIONS), fields['classification'])
        result = {'scope_id': self.read(text, fields['scope_id']), 'provider': self.read(text, fields['provider']),
                  'service': self.read(text, fields['service']), 'classification': classification,
                  'currency': self.read(currency, fields['currency']), 'period_start': self.read(time, fields['period_start']),
                  'period_end': self.read(time, fields['period_end'])}
        for name, reader in (('unit', text), ('rate_version', text), ('unit_rate', lambda v: stored_decimal(v, True))):
            value = fields[name]
            if classification == 'forecast_only':
                found = None if value[0] == 'null' else UNREADABLE
            elif classification is UNREADABLE:
                found = UNREADABLE
            else:
                found = reader(value)
            result[name] = self.check(found)
        basis = fields['measurement_basis']
        result['measurement_basis'] = 'synthetic' if basis == MISSING else self.read(closed(MEASUREMENT_BASES), basis)
        if fields['synthetic'] != MISSING:
            result['synthetic'] = self.read(boolean, fields['synthetic'])
        return result

    def terms(self, fields: Mapping[str, tuple]) -> dict[str, Any]:
        """The scope fields that the figures read: classification, currency, measurement basis, service and provider."""
        basis = fields['measurement_basis']
        return {'classification': self.read(closed(CLASSIFICATIONS), fields['classification']),
                'currency': self.read(currency, fields['currency']), 'service': self.read(text, fields['service']),
                'provider': self.read(text, fields['provider']),
                'measurement_basis': 'synthetic' if basis == MISSING else self.read(closed(MEASUREMENT_BASES), basis)}

    def figure_entry(self, kind: str, measurement_id: Any, document_kind: str | None, fields: Mapping[Any, Any],
                     scope_currency: Any) -> dict[str, Any]:
        """The figure inputs of one entry: amount, units and reason. An entry currency other than its scope currency is UNREADABLE.

        The tolerant reads give the ``measurement_id`` that ``text`` read, which can be UNREADABLE; the strict reads give the stored ID.
        """
        found: dict[str, Any] = {'measurement_id': measurement_id, 'kind': kind, 'amount': None, 'units': None, 'reason': None}
        if document_kind != 'object':
            if kind in ('usage', 'forecast', 'commitment'):
                found['amount'] = self.check(UNREADABLE)
            if kind in ('unknown', 'meter_failure'):
                found['reason'] = self.check(UNREADABLE)
            if kind == 'usage':
                found['units'] = self.check(UNREADABLE)
            return found
        if kind in ('usage', 'forecast', 'commitment'):
            found['amount'] = self.read(stored_decimal, fields['amount'])
        if kind == 'usage':
            found['units'] = self.read(lambda v: stored_decimal(v, True), fields['units'])
        if kind in ('forecast', 'commitment') and not currency_matches(fields['currency'], scope_currency):
            found['amount'] = self.check(UNREADABLE)
        if fields['reason'] != MISSING:
            found['reason'] = self.read(text, fields['reason'])
        elif kind in ('unknown', 'meter_failure'):
            found['reason'] = self.check(UNREADABLE)
        return found

    def body(self, document_kind: str | None, fields: Mapping[Any, Any], required: Iterable[str], optional: Iterable[str],
             readers: Mapping[str, Callable[[tuple], Any]]) -> dict[str, Any]:
        """The known keys of one stored body that the producer writes: a required key is always shown, an optional key when present."""
        result: dict[str, Any] = {}
        for name in (*required, *optional):
            if document_kind != 'object':
                if name in required:
                    result[name] = self.check(UNREADABLE)
                continue
            if name == 'token_usage':
                if fields['token_usage'] == MISSING:
                    continue
                if fields['token_usage'][0] != 'object':
                    result[name] = self.check(UNREADABLE)
                    continue
                tokens = {key: self.read(count, fields[('token_usage', key)]) for key in TOKEN_KEYS}
                result[name] = tokens
                continue
            value = fields[name]
            if value == MISSING and name not in required:
                continue
            if name in ('commitment_ids', 'uncertainty_ids', 'failure_ids'):
                result[name] = self.check(id_list(*value))
            elif name in ('recorder', 'operator'):
                result[name] = self.check(actor(*value))
            else:
                result[name] = self.read(readers[name], value)
        return result


STRICT, TOLERANT = Decoder(True), Decoder(False)


# Figures.

def _sum(values: Iterable[Any]) -> Any:
    """The exact sum (precision 80), or UNREADABLE when a value is UNREADABLE."""
    values = list(values)
    if _any_unreadable(*values):
        return UNREADABLE
    with localcontext(Context(prec=80)):
        return sum(values, Decimal(0))


def resolved_ids(lists: Iterable[Any]) -> Any:
    """The IDs that the reconciliations name, or UNREADABLE when a list is UNREADABLE."""
    found: set[str] = set()
    for values in lists:
        if values is UNREADABLE:
            return UNREADABLE
        found.update(values)
    return frozenset(found)


def unresolved(entries: list[Mapping[str, Any]], kinds: frozenset[str], done: Any) -> Any:
    """The sorted IDs of the entries of ``kinds`` that ``done`` does not name, or UNREADABLE when ``done`` or one of the IDs is."""
    mine = [e['measurement_id'] for e in entries if e['kind'] in kinds]
    if not mine:
        return []
    if _any_unreadable(done, *mine):
        return UNREADABLE
    return sorted(mid for mid in mine if mid not in done)


def allowance_figures(classification: Any, control: Mapping[str, Any] | None, entries: list[Mapping[str, Any]], resolved: Any,
                      recovered: Any, pending: Iterable[Any]) -> dict[str, Any]:
    """The full-scope allowance over all operations of one scope.

    ``entries`` hold ``measurement_id``, ``kind`` and ``amount``; ``control`` holds ``amount`` and ``paused`` or is None;
    ``pending`` holds the reserved amount of each dispatched admission (None for none). ``resolved`` and ``recovered`` are
    the IDs that the reconciliations and the meter recoveries name.
    """
    actual = _sum(e['amount'] for e in entries if e['kind'] == 'usage')
    commitments = [e for e in entries if e['kind'] == 'commitment']
    open_commitments = unresolved(commitments, frozenset({'commitment'}), resolved)
    declared = (UNREADABLE if open_commitments is UNREADABLE
                else _sum(e['amount'] for e in commitments if e['measurement_id'] in open_commitments))
    outstanding = _sum([declared, *(p for p in pending if p is not None)])
    ceiling = control['amount'] if control else None
    with localcontext(Context(prec=80)):
        available = (None if control is None else UNREADABLE if _any_unreadable(ceiling, actual, outstanding)
                     else max(Decimal(0), ceiling - actual - outstanding))
        over = None if control is None else UNREADABLE if _any_unreadable(ceiling, actual) else max(Decimal(0), actual - ceiling)
    metered: Any = UNREADABLE if classification is UNREADABLE else classification == 'metered'
    paused: Any = control['paused'] if control else False
    open_uncertainty = unresolved(entries, frozenset({'unknown', 'meter_failure'}), resolved)
    open_failures = unresolved(entries, frozenset({'meter_failure'}), recovered)
    uncovered: Any = (UNREADABLE if _any_unreadable(open_uncertainty, open_failures)
                      else bool(open_uncertainty) or bool(open_failures))
    if metered is UNREADABLE or _any_unreadable(open_commitments, resolved):
        # A damaged reconciliation list leaves open liabilities unknown, so no block state is shown (E33).
        reason = UNREADABLE
    elif metered and not control:
        reason = cost_codes.COST_CONTROL_MISSING
    elif paused is UNREADABLE:
        reason = UNREADABLE
    elif control and paused:
        reason = cost_codes.COST_SCOPE_PAUSED
    elif metered and ceiling is UNREADABLE:
        # A damaged ceiling leaves admission unknown, so no block state is shown as open (E117).
        reason = UNREADABLE
    elif metered and uncovered is UNREADABLE:
        reason = UNREADABLE
    else:
        reason = cost_codes.COST_COVERAGE_UNAVAILABLE if metered and uncovered else None
    return {'actual': actual, 'declared': declared, 'outstanding': outstanding, 'available': available, 'over': over,
            'blocked_reason': reason, 'enforced': UNREADABLE if metered is UNREADABLE else bool(metered and control is not None),
            'open_commitments': open_commitments, 'open_uncertainty': open_uncertainty, 'open_failures': open_failures}


def shown(value: Any) -> Any:
    """``contracts.amount`` of a Decimal; None and UNREADABLE stay."""
    return amount(value) if isinstance(value, Decimal) else value


def enforcement_basis(scope: Mapping[str, Any], enforced: Any) -> Any:
    """The enforcement basis of a scope: the declared, bounded provider or synthetic contract, or no enforced ceiling."""
    if enforced is UNREADABLE:
        return UNREADABLE
    if not enforced:
        return 'no_enforced_monetary_ceiling'
    basis, service, provider = scope['measurement_basis'], scope['service'], scope['provider']
    if _any_unreadable(basis, service, provider):
        return UNREADABLE
    if basis == 'provider_reported':
        return 'declared_source_commitment_only' if (service, provider) in DECLARED_SOURCE else 'declared_bounded_provider_contract'
    return 'bounded_synthetic_service_contract_only'


def _either(*values: Any) -> Any:
    """Three-valued OR: True when one value is True, else UNREADABLE when one is UNREADABLE, else False."""
    if any(value is True for value in values):
        return True
    return UNREADABLE if _any_unreadable(*values) else False


def operation_figures(operation_id: str, scope: Mapping[str, Any], admission: Mapping[str, Any] | None, entries: list[Mapping[str, Any]],
                      reconciliations: list[Mapping[str, Any]], recoveries: list[Mapping[str, Any]], enforced: Any, *,
                      meter_reasons: frozenset[str]) -> dict[str, Any]:
    """The status figures of one operation: unresolved IDs, totals, coverage, bound, billing state, meter health.

    ``meter_reasons`` are the stored reasons that mark a meter failure. The store gives the registry subset
    ``cost_codes.METER_FAILURE_REASONS`` (one classification site, H3 R68).

    ``entries`` hold ``measurement_id``, ``kind``, ``amount``, ``units`` and ``reason``; ``reconciliations`` hold
    ``measurement_id``, ``settle_admission``, ``commitment_ids``, ``uncertainty_ids`` and, from the tolerant reads,
    ``outcome`` (an unreadable settlement or outcome makes ``billing_state`` unreadable, E34); ``recoveries`` hold
    ``failure_ids``; ``admission`` holds ``max_units``, ``reserved_amount`` and ``state`` or is None.
    """
    resolved = resolved_ids(ids for r in reconciliations for ids in (r['commitment_ids'], r['uncertainty_ids']))
    recovered = resolved_ids(r['failure_ids'] for r in recoveries)
    open_ids = {'commitment_ids': unresolved(entries, frozenset({'commitment'}), resolved),
                'uncertainty_ids': unresolved(entries, frozenset({'unknown', 'meter_failure'}), resolved),
                'meter_failure_ids': unresolved(entries, frozenset({'meter_failure'}), recovered)}
    kinds = {e['kind'] for e in entries}
    state = admission['state'] if admission else None

    def nonempty(values: Any) -> Any:
        return UNREADABLE if values is UNREADABLE else bool(values)
    pending_cost = _either(nonempty(open_ids['commitment_ids']), nonempty(open_ids['uncertainty_ids']),
                           UNREADABLE if state is UNREADABLE else state == 'dispatched')
    settles = [r for r in reconciliations if r['settle_admission'] is not False]
    final_id: Any = (UNREADABLE if settles and settles[0]['settle_admission'] is UNREADABLE
                     else settles[0]['measurement_id'] if settles else f'admission:{operation_id}')
    reasons = [e['reason'] for e in entries if e['reason'] is not None]
    meter_reason = _either(*(UNREADABLE if r is UNREADABLE else r in meter_reasons for r in reasons))
    if not admission:
        bound_status: Any = 'not_recorded'
    elif final_id is UNREADABLE:
        bound_status = UNREADABLE
    else:
        bounded = next((e for e in entries if e['measurement_id'] == final_id and e['kind'] == 'usage'), None)
        if bounded is not None:
            units, bound = bounded['units'], admission['max_units']
            bound_status = UNREADABLE if _any_unreadable(units, bound) else 'violated' if units > bound else 'within_bound'
        elif any(e['kind'] == 'usage' and e['measurement_id'] is UNREADABLE for e in entries):
            # The entry with the damaged ID can be the final one.
            bound_status = UNREADABLE
        else:
            bound_status = UNREADABLE if meter_reason is UNREADABLE else 'unverified' if meter_reason else 'declared'
    classification = scope['classification']
    usage = [e['amount'] for e in entries if e['kind'] == 'usage']
    provider_reported: Any = UNREADABLE if scope['measurement_basis'] is UNREADABLE else scope['measurement_basis'] == 'provider_reported'
    failures, uncertainty = nonempty(open_ids['meter_failure_ids']), nonempty(open_ids['uncertainty_ids'])
    if failures is UNREADABLE:
        status: Any = UNREADABLE
    elif failures:
        status = 'meter_failure'
    elif uncertainty is UNREADABLE or classification is UNREADABLE:
        status = UNREADABLE
    elif uncertainty or classification == 'metered' and pending_cost is True:
        status = 'unknown'
    elif classification == 'metered' and pending_cost is UNREADABLE:
        status = UNREADABLE
    elif classification == 'forecast_only':
        status = 'forecast_only'
    elif usage:
        status = UNREADABLE if provider_reported is UNREADABLE else 'provider_reported' if provider_reported else 'synthetic_measured'
    else:
        status = 'unmeasured'
    total = _sum(usage) if usage else None
    estimates: dict[str, Any] = {}
    for kind in ('forecast', 'commitment'):
        if kind not in kinds:
            estimates[kind + 's'] = None
            continue
        mine = [e for e in entries if e['kind'] == kind]
        if _any_unreadable(resolved, *(e['measurement_id'] for e in mine)):
            estimates[kind + 's'] = UNREADABLE
        else:
            estimates[kind + 's'] = _sum(e['amount'] for e in mine if e['measurement_id'] not in resolved)
    if classification is UNREADABLE:
        billing: Any = UNREADABLE
    elif classification == 'forecast_only':
        billing = 'forecast_only'
    elif pending_cost is UNREADABLE:
        billing = UNREADABLE
    elif pending_cost:
        billing = cost_codes.AWAITING_FINAL_MEASUREMENT
    elif any(UNREADABLE in (r['settle_admission'], r.get('outcome')) for r in reconciliations):
        billing = UNREADABLE
    elif reconciliations or state == 'settled':
        billing = 'final_measurement_recorded'
    else:
        billing = 'no_final_report_recorded'
    health: Any = UNREADABLE if failures is UNREADABLE else 'failed' if failures else 'recovered' if recoveries else 'no_failure_recorded'
    covered = status in ('synthetic_measured', 'provider_reported')
    return {'unresolved': open_ids, 'total': total, 'forecasts': estimates['forecasts'], 'commitments': estimates['commitments'],
            'bound_status': bound_status, 'billing_state': billing, 'meter_health': health,
            'enforcement_basis': enforcement_basis(scope, enforced), 'status': status,
            'unknown_cost': UNREADABLE if status is UNREADABLE else not covered, 'provider_reported': provider_reported}


def period_open(scope: Mapping[str, Any], at: datetime) -> Any:
    """Whether ``period_start <= at < period_end``, or UNREADABLE."""
    start, end = scope['period_start'], scope['period_end']
    if _any_unreadable(start, end):
        return UNREADABLE
    try:
        return timestamp(start) <= at < timestamp(end)
    except (EvidenceError, OverflowError, ValueError):
        return UNREADABLE


def decision(view: Mapping[str, Any], scope: Mapping[str, Any], at: datetime) -> Any:
    """The result decision of an allowance view (S26 AC12): the first line that matches."""
    classification, blocked = scope['classification'], view['blocked_reason']
    if classification is UNREADABLE:
        return UNREADABLE
    if classification == 'forecast_only':
        return 'not_enforced'
    if blocked is UNREADABLE:
        return UNREADABLE
    if blocked == cost_codes.COST_SCOPE_PAUSED:
        return blocked
    is_open = period_open(scope, at)
    if is_open is UNREADABLE:
        return UNREADABLE
    if not is_open:
        return 'period_inactive'
    if blocked is not None:
        return blocked
    available, rate = view['available_amount'], scope['unit_rate']
    if _any_unreadable(available, rate):
        return UNREADABLE
    try:
        if (available is not None and Decimal(available) > 0) or (rate is not None and Decimal(rate) == 0):
            return 'admission_open'
    except InvalidOperation:
        return UNREADABLE
    return 'allowance_exhausted'


def scope_statement(view: Mapping[str, Any], decided: Any, versions: Mapping[str, Any]) -> dict[str, Any]:
    """The ten result items of one allowance view; each value is the view field that its key names.

    ``versions`` holds ``rate_version``, ``measurement_basis`` and ``enforcement_basis`` of the scope configuration, which
    are not keys of the view (S26-GF7).
    """
    return {'decision': decided,
            'observed_population': {'scope_operation_count': view['operation_count']},
            'market_coverage': 'not_applicable', 'source_coverage': 'not_applicable',
            'time_window': {'period_start': view['period_start'], 'period_end': view['period_end']},
            'versions': dict(versions),
            'evidence': {'scope_entry_count': view['entry_count'], 'scope_reconciliation_count': view['reconciliation_count'],
                         'scope_meter_recovery_count': view['meter_recovery_count']},
            'uncertainty': {'unknown_cost': view['unknown_cost'],
                            'scope_unresolved_commitment_count': view['unresolved_commitment_count'],
                            'scope_unresolved_uncertainty_count': view['unresolved_uncertainty_count'],
                            'scope_unrecovered_meter_failure_count': view['unrecovered_meter_failure_count']},
            'freshness': {'checked_at': view['checked_at']},
            'limits': {'zero_overshoot_guaranteed': False, 'billing_lag_bound': None, 'commercial_charge_verified': False}}


def operation_statement(view: Mapping[str, Any]) -> dict[str, Any]:
    """The ten result items of one operation view: the items of its allowance view plus the operation counts."""
    statement = {key: dict(value) if isinstance(value, dict) else value for key, value in view['allowance']['result_statement'].items()}

    def count_of(values: Any) -> Any:
        return UNREADABLE if values is UNREADABLE else len(values)
    entries = len(view['entries'])
    statement['observed_population']['operation_entry_count'] = entries
    statement['evidence'].update(operation_entry_count=entries, operation_reconciliation_count=len(view['reconciliations']),
                                 operation_meter_recovery_count=len(view['meter_recoveries']))
    statement['versions'] = {'rate_version': view['scope']['rate_version'],
                             'measurement_basis': statement['versions']['measurement_basis'],
                             'enforcement_basis': view['limits']['enforcement_basis']}
    statement['uncertainty'].update(operation_unknown_cost=view['coverage']['unknown_cost'],
                                    operation_unresolved_commitment_count=count_of(view['unresolved']['commitment_ids']),
                                    operation_unresolved_uncertainty_count=count_of(view['unresolved']['uncertainty_ids']),
                                    operation_unresolved_meter_failure_count=count_of(view['unresolved']['meter_failure_ids']))
    return statement
