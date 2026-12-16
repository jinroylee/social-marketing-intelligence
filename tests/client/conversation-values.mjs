/** Stub S15 read and receipt bodies for the Node tests, in the wire shape of the S15 build plan (CR1, CR2, CR3, CR4 and the K1
 * receipt). Every coded field is non-null, and `STATES` gives one stub for each code of each code set.
 *
 * Note: the Python test `tests/test_conversation_display.py` (Implementor) compares the keys of these stubs with real owner output
 * (`smi_review.conversation_reads`). Keep the keys equal to the wire; change this file and that test together.
 */
export const C = 'c0000000-0000-4000-8000-000000000001';
export const C2 = 'c0000000-0000-4000-8000-000000000002';
export const T1 = 'a0000000-0000-4000-8000-000000000001';
export const T2 = 'a0000000-0000-4000-8000-000000000002';
export const T3 = 'a0000000-0000-4000-8000-000000000003';
export const A = 'b0000000-0000-4000-8000-000000000001';
export const A2 = 'b0000000-0000-4000-8000-000000000002';
export const SU = 'd0000000-0000-4000-8000-000000000001';
export const O = 'e0000000-0000-4000-8000-000000000001';
export const PB = 'f0000000-0000-4000-8000-000000000001';
export const J = '30000000-0000-4000-8000-000000000001';
export const P = '40000000-0000-4000-8000-000000000001';
export const TK = '50000000-0000-4000-8000-000000000001';
export const TIME = '2026-12-01T00:00:00+00:00';
export const LATER = '2027-01-01T00:00:00+00:00';

/** CR1 item. */
export const item = (changes = {}) => ({conversation_id: C, title: 'Aster launch questions', first_input: 'Which creators posted about Aster?',
  include_synthetic: false, head: 2, created_at: TIME, last_activity_at: TIME, expires_at: LATER, draft_state: 'saved', ...changes});
/** CR1 body. */
export const list = (items = [item()], next = null) => ({conversations: items, next_cursor: next});

/** CR2 draft. */
export const draft = (changes = {}) => ({state: 'saved', version: 3, text: 'A stored draft', saved_at: TIME, expires_at: LATER, ...changes});
/** CR2 turn. */
export const turn = (changes = {}) => ({turn_id: T1, ordinal: 1, input: 'Which creators posted about Aster?', parent_turn_id: null,
  accepted_at: TIME, preparation_started_at: TIME, state: 'complete', answer_id: A, context_included: 0, context_omitted: 0,
  context_cancelled: 0, older_omitted_count: 0, ...changes});
/** CR2 body. */
export const log = (changes = {}) => ({conversation_id: C, state: 'active', title: 'Aster launch questions', include_synthetic: false, head: 1,
  created_at: TIME, last_activity_at: TIME, expires_at: LATER, draft: draft(), turns: [turn()], turn_count: 1, next_cursor: null, ...changes});

/** A finding of the answer projection (`FINDING_KEYS` of `smi_review.conversation_reads` and the `label`). */
export const finding = (changes = {}) => ({support_id: SU, label: 'display_name', kind: 'assertion', value: 'Aster Velvet 12', observation_id: O, publication_id: PB,
  captured_at: TIME, source_as_of: TIME,
  freshness: {state: 'fresh', reason: 'capture_time_unknown', basis: 'source_capture', age_seconds: 10, max_age_seconds: 100}, ...changes});
/** The answer projection (contract definition "Answer projection"). */
export const answer = (changes = {}) => ({answer_id: A, status: 'succeeded', reason: 'no_permitted_published_facts', usable: true,
  limitation: 'bounded_support', limits: ['not_complete_market_coverage'], findings: [finding()], finding_count: 1, findings_truncated: false,
  withheld_reason: 'answer_source_withdrawn', missing_information: ['caption:not_returned', 'source_as_of_unknown'], query_result_id: 'qr-1',
  scope_digest: 'sha256-scope', scope_compiler: 'scope-v1', input_support_ids: [SU], input_support_count: 1, input_support_truncated: false,
  selected_support_ids: [SU], method_version: 'answer-v1', schema_version: 'schema-v1', model: 'synthetic-model', model_version: 'v1',
  context_digest: 'sha256-context', operation_id: 'op-1', recorded_at: TIME, finished_at: TIME,
  answer_basis: 'model_selected_exact_published_findings', requested_by: {actor_id: 'local-marketer', kind: 'human'}, ...changes});
/** CR3 context member. */
export const member = (changes = {}) => ({position: 1, turn_id: T2, ordinal: 1, disposition: 'omitted', reason: 'context_byte_limit',
  item_bytes: 120, answer_id: A2, input: 'An earlier question', ...changes});
/** CR3 body. */
export const sources = (changes = {}) => ({turn_id: T1, conversation_id: C, ordinal: 2, input: 'Which creators posted about Aster?',
  state: 'complete', accepted_at: TIME, preparation_started_at: TIME, cancelled_at: TIME,
  context: {members: [member()], older_omitted_count: 0, digest: 'sha256-members', max_turns: 8, max_bytes: 16000}, answer: answer(), ...changes});
/** CR4 body. */
export const page = (changes = {}) => ({...answer(), question: 'Which creators posted about Aster?', question_state: 'kept', include_synthetic: false,
  turn: {conversation_id: C, turn_id: T1}, ...changes});
/** K1 receipt. */
export const receipt = (changes = {}) => ({status: 'accepted', conversation_id: C, turn_id: T1, answer_id: A, head: 1, draft_version: 4,
  state: 'accepted', ...changes});
/** AR3 body (S14). */
export const enrichments = (changes = {}) => ({answer_id: A, gap: 'missing_published_information',
  journeys: [{journey_id: J, proposal_id: P, scope_digest: 'sha256-scope', created_at: TIME, approved: true, task_id: TK}],
  journey_count: 1, journeys_truncated: false, ...changes});

/** One stub for each state of each S15 code set. */
export const STATES = Object.freeze({
  turn: ['accepted', 'preparing', 'cancelled', 'interrupted', 'complete', 'partial', 'invalid', 'unavailable'].map(state => turn({state})),
  draft: ['saved', 'empty', 'expired'].map(state => draft({state})),
  conversation: ['active', 'deleted', 'expired'].map(state => log({state})),
  member: ['included', 'omitted', 'cancelled'].map(disposition => member({disposition})),
  question: ['kept', 'removed'].map(question_state => page({question_state})),
  receipt: ['created', 'accepted', 'prepared', 'cancelled', 'saved', 'deleted', 'duplicate'].map(status => receipt({status})),
});
