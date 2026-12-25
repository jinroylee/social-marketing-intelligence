/** S30 bodies for the learning form tests and the checker, made from the one recording `learning-values.mjs` (AC22).
 *
 * Each body is a copy of a recorded real body with the named values changed, so the keys, the list shapes and the value types are
 * those of the real LR1 read, the LC1-LC3 receipts and the P1 error envelope. Only the IDs are fixed here, so the tests can name them.
 */
import {RECORDED} from './learning-values.mjs';

export const CAMPAIGN = '11111111-1111-4111-8111-111111111111';
export const BRIEF_1 = '22222222-2222-4222-8222-222222222221';
export const BRIEF_2 = '22222222-2222-4222-8222-222222222222';
export const S1 = '33333333-3333-4333-8333-333333333331';
export const S2 = '33333333-3333-4333-8333-333333333332';
export const S3 = '33333333-3333-4333-8333-333333333333';
export const MARKER = Object.freeze({state: 'unreadable', code: 'learning_value_unreadable'});
const copy = value => structuredClone(value);

/** One LR1 shortlist row: the recorded row with the given values. */
export function shortlistRow({shortlist_id, brief_id = BRIEF_1, version = 1, packet_count = 0, export_offered = true}) {
  return {...copy(RECORDED.campaign.data.shortlists[0]), shortlist_id, brief_id, version, packet_count, export_offered,
    status: export_offered ? 'generated' : 'draft'};
}

/** The `data` of one LR1 read: the recorded LR1 data with the given values. */
export function lr1Data({brief_id = BRIEF_1, shortlists = [shortlistRow({shortlist_id: S2, version: 2}), shortlistRow({shortlist_id: S1, packet_count: 1})],
  plan_head = 0, note_head = 0, allowed_actions = ['save_plan', 'add_note', 'export_packet']} = {}) {
  const data = copy(RECORDED.campaign.data);
  return {...data, campaign_id: CAMPAIGN, brief: {...data.brief, brief_id}, shortlists, shortlist_count: shortlists.length,
    shortlists_truncated: false, plan_head, note_head, allowed_actions};
}

/** A command envelope: the recorded LC1 receipt envelope with this receipt and request ID. */
export function receiptEnvelope(receipt, requestId = '55555555-5555-4555-8555-555555555555') {
  return {...copy(RECORDED.planProposed), request_id: requestId, data: receipt, receipt};
}

const receipt = (name, values) => Object.freeze({...copy(RECORDED[name].data), ...values});
export const RECEIPTS = Object.freeze({
  proposed: receipt('planProposed', {plan_id: '66666666-6666-4666-8666-666666666661', version: 1}),
  planDuplicate: receipt('planDuplicate', {plan_id: '66666666-6666-4666-8666-666666666661', version: 1}),
  recorded: receipt('noteRecorded', {note_id: '77777777-7777-4777-8777-777777777771', version: 1}),
  noteDuplicate: receipt('noteDuplicate', {note_id: '77777777-7777-4777-8777-777777777771', version: 1}),
  exported: receipt('packetExported', {packet_id: '88888888-8888-4888-8888-888888888881'}),
  exportDuplicate: receipt('packetDuplicate', {packet_id: '88888888-8888-4888-8888-888888888881'}),
});

/** An error envelope: the recorded LC1 conflict envelope with this error. `retry_kind` and `next_action` follow the P1 reasons table. */
export function errorEnvelope({code, reason = null, retry_kind = 'new-human-request', next_action = 'new-request', phase = 'command'}) {
  return {...copy(RECORDED.planVersionConflict), error: {code, phase, retry_kind, next_action, reason}};
}

/** The envelope that `api.mjs` makes itself for a lost response, a network error and a timeout (no server body exists for it). */
export const NETWORK_ERROR = Object.freeze({api_version: 1, kind: 'error', content_state: 'source_free', data: {}, allowed_actions: [],
  error: {code: 'unavailable', phase: 'command', retry_kind: 'unknown-external-response', next_action: 'inspect'}, frontier: null,
  display_valid_until: null});
