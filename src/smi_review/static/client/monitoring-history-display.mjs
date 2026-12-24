/** The display schema of the interval history MR10 (S21 AC11): one kind for each leaf, the code maps and the number, time and age texts.
 *
 * `historyDisplay(kind, value)` is total: null gives `monitoring.value.none`, the unreadable value and a wrong JSON type give
 * `monitoring.value.unreadable`, and a code outside its map gives the unknown-code text. The result is `{text, codes}`.
 *
 * Each code map is one catalog namespace; `tests/test_s21_client_display.py` compares it with its owner set. A number, a time and an
 * age have one form in each language and each browser zone (S21-G22, S21-G23).
 */
import {DISPLAY_KINDS, catalogMap, createDisplay} from './catalogs.mjs';
import {MONITORING_MAPS} from './monitoring-display.mjs';

const {DATA, COUNT, FLAG, TIME, code, record, list} = DISPLAY_KINDS;
/** The code maps of the panel by name. The sample kinds, outcomes and stored method versions are those of M1. */
export const HISTORY_MAPS = Object.freeze({
  status: catalogMap('monitoring.historyStatus.'), reason: catalogMap('monitoring.historyReason.'), pointReason: catalogMap('monitoring.historyPointReason.'),
  comparison: catalogMap('monitoring.historyComparison.'), metric: catalogMap('monitoring.historyMetric.'), metricState: catalogMap('monitoring.historyMetricState.'),
  metricReason: catalogMap('monitoring.historyMetricReason.'), unit: catalogMap('monitoring.historyUnit.'), version: catalogMap('monitoring.historyVersion.'),
  bound: catalogMap('monitoring.historyBound.'), sampleKind: MONITORING_MAPS.sampleKind, outcome: MONITORING_MAPS.outcome, methodVersion: MONITORING_MAPS.methodVersion,
});
/** The definition text of each metric that the catalog names, and the texts of the markers, of the ten result items and of the field labels. */
export const HISTORY_DEFINITION = catalogMap('monitoring.historyDefinition.');
export const HISTORY_MARKER = catalogMap('monitoring.historyMarker.');
export const HISTORY_ITEM = catalogMap('monitoring.historyItem.');

const optional = (...maps) => code(...maps.map(name => HISTORY_MAPS[name]));
const required = (...maps) => Object.freeze({...optional(...maps), required: true});
const kind = name => Object.freeze({kind: name});
const NUMBER = kind('number'), AGE = kind('age');
/** A time that the owner always writes: null is a stored value that cannot be read (S21-G5). */
const KNOWN_TIME = Object.freeze({...TIME, required: true});
/** A code that can be new to the client: the unknown text holds the code. */
const open = value => Object.freeze({...value, named: true});
const NOT_RECORDED = tr => tr.t('monitoring.value.notRecorded');
const METRIC = record({metric_key: open(required('metric')), version: open(optional('version')), unit: required('unit'), state: required('metricState'), reason: optional('metricReason')});
const POINT = record({value: NUMBER, unit: required('unit'), bound: optional('bound'), numerator: COUNT, denominator: COUNT, support_ids: list(DATA),
  measurement_age_seconds: AGE, reason: optional('pointReason'), assessment_id: DATA, method_version: open(optional('version', 'methodVersion')),
  comparison: record({state: required('comparison'), outcome: optional('outcome'), assessment_id: DATA, baseline_window_id: DATA})});
const ROW = record({interval_key: DATA, interval_start: KNOWN_TIME, interval_end: KNOWN_TIME, interval_count: COUNT, status: required('status'), reason: optional('reason'),
  window_id: DATA, topic_version: COUNT, activation_id: DATA, sample_kind: optional('sampleKind'), collection_saturated: Object.freeze({...FLAG, none: NOT_RECORDED}),
  metrics_retrieved_at: Object.freeze({...TIME, none: NOT_RECORDED}), joins_previous: FLAG, point: POINT});
/** The schema of the MR10 data. */
export const HISTORY_DISPLAY = record({topic_key: DATA, metric: METRIC, metrics: list(METRIC), limit: COUNT, from_time: TIME, to_time: TIME, latest_window_id: DATA,
  latest_window_end: TIME, loaded_from: KNOWN_TIME, loaded_to: KNOWN_TIME, intervals: list(ROW), next_cursor: DATA});

const VIEW = createDisplay({fields: {}, none: tr => tr.t('monitoring.value.none'), unreadable: tr => tr.t('monitoring.value.unreadable'),
  unknown: tr => tr.t('monitoring.value.unknown'), yes: tr => tr.t('monitoring.value.yes'), no: tr => tr.t('monitoring.value.no'), unknownEntry: false, name: 'monitoring-history'});

const trimmed = text => (text.includes('.') ? text.replace(/\.?0+$/, '') : text);
/** The one number form: comma groups and at most three decimals; a number below 0.001 or from 10^15 has a mantissa and an exponent. */
export function numberText(value) {
  if (value !== 0 && (Math.abs(value) < 0.001 || Math.abs(value) >= 1e15)) {
    const [mantissa, exponent] = value.toExponential(3).split('e');
    return `${trimmed(mantissa)}E${Number(exponent)}`;
  }
  const [whole, decimals] = trimmed(value.toFixed(3)).split('.');
  return whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (decimals === undefined ? '' : `.${decimals}`);
}

/** The milliseconds of one MR10 time, or null for another value. */
export function instantOf(value) {
  const at = typeof value === 'string' && /^\d{4}-\d{2}-\d{2}T/.test(value) ? Date.parse(value) : NaN;
  return Number.isFinite(at) ? at : null;
}
/** `YYYY-MM-DD` and `HH:mm:ss` of a time in UTC. */
export function utcParts(ms) {
  const text = new Date(ms).toISOString(), at = text.indexOf('T');
  return {date: text.slice(0, at), time: text.slice(at + 1, at + 9)};
}
export function timeText(tr, ms) {
  const {date, time} = utcParts(ms);
  return tr.t('monitoring.value.time', {time: `${date} ${time}`, zone: 'UTC'});
}

const AGE_UNITS = Object.freeze([
  [86400, (tr, count) => tr.t('monitoring.historyAge.day', {count}), (tr, count) => tr.t('monitoring.historyAge.days', {count})],
  [3600, (tr, count) => tr.t('monitoring.historyAge.hour', {count}), (tr, count) => tr.t('monitoring.historyAge.hours', {count})],
  [60, (tr, count) => tr.t('monitoring.historyAge.minute', {count}), (tr, count) => tr.t('monitoring.historyAge.minutes', {count})],
  [1, (tr, count) => tr.t('monitoring.historyAge.second', {count}), (tr, count) => tr.t('monitoring.historyAge.seconds', {count})]]);
/** The largest unit that `seconds` contains, with the number rounded up; the caller shows it as an upper bound. */
export function ageText(tr, seconds) {
  const [length, one, many] = AGE_UNITS.find(([size]) => seconds >= size) ?? AGE_UNITS.at(-1), count = Math.ceil(seconds / length);
  return (count === 1 ? one : many)(tr, numberText(count));
}

const amount = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const OWN = Object.freeze({
  number: value => (amount(value) ? () => numberText(value) : null),
  count: value => (Number.isSafeInteger(value) ? () => numberText(value) : null),
  age: value => (amount(value) ? tr => tr.t('monitoring.historyValue.atMost', {age: ageText(tr, value)}) : null),
  time: value => { const at = instantOf(value); return at === null ? null : tr => timeText(tr, at); },
});

/** Show one MR10 value of the schema kind `kind`. Total: every value gives `{text, codes}`. */
export function historyDisplay(kind, value) {
  if (value === null || value === undefined) return VIEW.display(kind, value);
  if (Object.hasOwn(OWN, kind.kind)) {
    const text = OWN[kind.kind](value);
    return text === null ? VIEW.display(FLAG, {}) : {text, codes: []};
  }
  if (kind.named && typeof value === 'string' && !kind.maps.some(map => Object.hasOwn(map, value))) {
    return {text: tr => tr.t('monitoring.historyValue.unknownCode', {code: value}), codes: [value]};
  }
  return VIEW.display(kind, value);
}

const UNIT_VALUE = Object.freeze({
  posts: (tr, value) => tr.t('monitoring.historyValue.posts', {value}),
  likes: (tr, value) => tr.t('monitoring.historyValue.likes', {value}),
  percent: (tr, value) => tr.t('monitoring.historyValue.percent', {value}),
});
/** A number with its unit. */
export function unitText(tr, value, unit) {
  const text = Object.hasOwn(UNIT_VALUE, String(unit)) ? UNIT_VALUE[unit] : (item, shown) => item.t('monitoring.historyValue.other', {value: shown});
  return text(tr, numberText(value));
}
