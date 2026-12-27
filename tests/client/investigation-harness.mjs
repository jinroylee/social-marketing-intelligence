/** The M2 views (S22) in the M1 shell: `setup` of `monitoring-harness.mjs` with the recorded M2 answers of `tests/fixtures/s22/m2.json`
 * (IMPLEM-022) in its option `server` and the M2 commands in its option `command`. */
import {readFileSync} from 'node:fs';

import {NEXT_ACTION, RETRY} from '../../src/smi_review/static/client/registry.mjs';
import {failure, setup} from './monitoring-harness.mjs';

/** The recorded envelopes IR1–IR4, IC1, IC2, MR5 and MR8 of one real M2 run. */
export const M2 = Object.freeze(JSON.parse(readFileSync(new URL('../fixtures/s22/m2.json', import.meta.url), 'utf8')));
export const copy = value => structuredClone(value);

export const IDS = Object.freeze({window: M2.IR3.data.window_id, alert: M2.IR1.data.alert.alert_id, assessment: M2.IR1.data.alert.assessment_id,
  investigation: M2.IR2.data.investigation_id, promotion: M2.IR4.data.promotion_id, members: M2.MR5.data.members.map(member => member.observation_id)});
/** The API paths of the reads, without `/api/v1`. */
export const PATHS = Object.freeze({members: `/monitoring/windows/${IDS.window}`, promotions: `/monitoring/windows/${IDS.window}/promotions`,
  investigations: `/monitoring/alerts/volume/${IDS.alert}/investigations`, record: `/monitoring/alert-investigations/${IDS.investigation}`,
  promotion: `/monitoring/promotions/${IDS.promotion}`, assessment: `/monitoring/assessments/volume/${IDS.assessment}`});
/** The page addresses of the four views. */
export const ADDRESS = Object.freeze({window: `/monitoring/windows/${IDS.window}`, alert: `/monitoring/alerts/${IDS.alert}`,
  investigation: `/monitoring/alert-investigations/${IDS.investigation}`, promotion: `/monitoring/promotions/${IDS.promotion}`});

/** An M2 error envelope with its reason, as `investigation_reads.m2_fault` gives it. */
export function refusal(code, reason, retry = RETRY.NEW_HUMAN_REQUEST) {
  return failure(code, retry, NEXT_ACTION[retry], reason);
}
/** A withheld envelope of a governed read. */
export const withheld = envelope => ({...copy(envelope), content_state: 'withheld', display_valid_until: null, frontier: null, data: {}, allowed_actions: []});
/** An envelope with `change(data)` applied to a copy of its data. */
export function changed(envelope, change, allowed = envelope.allowed_actions) {
  const value = copy(envelope);
  change(value.data);
  return {...value, allowed_actions: allowed};
}
/** One MR5 member with another observation ID and native ID. */
export function member(index, changes = {}) {
  const base = copy(M2.MR5.data.members[0]);
  const suffix = String(index).padStart(12, '0');
  return {...base, observation_id: `aaaaaaaa-0000-4000-8000-${suffix}`, native_id: String(1000 + index), capture_id: `post-${1000 + index}`, ...changes};
}

export function routes() {
  return {[PATHS.members]: copy(M2.MR5), [PATHS.promotions]: copy(M2.IR3), [PATHS.investigations]: copy(M2.IR1), [PATHS.record]: copy(M2.IR2),
    [PATHS.promotion]: copy(M2.IR4), [PATHS.assessment]: copy(M2.MR8)};
}
/** The recorded receipt of each command path. */
export function receipts(route) {
  if (route === PATHS.promotions) return copy(M2.IC2);
  if (route === PATHS.investigations) return copy(M2.IC1);
  return failure('not_found');
}

/** Mount the shell at `path` with the M2 answers; `server` replaces routes and `command` answers each POST. */
export function setupM2({path = ADDRESS.window, locale = 'en', server = {}, command = receipts} = {}) {
  const m = setup({path, locale, server: {...routes(), ...server}, command});
  const panel = name => m.one(`[data-monitoring-panel="${name}"]`);
  const keyed = name => m.one(`[data-key="${name}"]`);
  /** The data keys of the buttons and fields that a user can operate now. */
  const enabled = () => m.all('[data-key]').filter(node => ['BUTTON', 'INPUT'].includes(node.tagName) && !node.disabled && node.getAttribute('aria-disabled') !== 'true')
    .map(node => node.getAttribute('data-key'));
  const gets = path => m.calls.filter(call => call === `GET ${path}`).length;
  return {...m, panel, keyed, enabled, gets, m2: () => m.screen.investigation};
}
export async function mountedM2(options) {
  const m = setupM2(options);
  await m.settle();
  return m;
}
