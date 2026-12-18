/** D1 client stubs (row E67): copies of real DR1, DR2, DR3, capability and receipt bodies of the owner.
 *
 * `tests/test_discovery_display.py` builds the real bodies through `ReviewApp` on PostgreSQL and requires the keys of each stub
 * here to equal the keys of the real body. Each coded field holds a real code (not null), so a screen test renders it. The
 * manifest path is neutral, and `route_basis.selection_policy` holds a valid policy of the installed closed sets.
 */

const DOCUMENT = Object.freeze({daily_at: '09:00', keywords: [{key: 'sunscreen', query: 'sunscreen review', subject_ids: ['product:sunscreen']}],
  timezone: 'Asia/Seoul', lookback_days: 7, daily_allowance: 50});
const LIMITS = Object.freeze({max_bytes: 1048576, max_pages: 10, max_records: 10, max_requests: 10});
export const SELECTION_POLICY = Object.freeze({version: 'v1', method: 'bounded-recency-engagement-v1', recency_rule: 'published_at_desc',
  recency_bucket_days: 7, engagement_rule: 'route_primary_metric_desc', trend_baseline: 'none', unknown_disposition: 'after_known'});
const ROUTE_AUTHORITY = Object.freeze({route: 'brightdata-tiktok-keyword', limits: LIMITS,
  capability: {route: 'brightdata-tiktok-keyword', entry_digest: 'b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982',
    registry_version: 'source-capabilities-v1'},
  manifest_hash: 'cea75f4adc9790b2089c495a908ada47c3f40c1e0412d6d79ba501c8babdedb2', manifest_path: '/srv/pilot/live-keyword/manifest.json',
  route_version: 'brightdata-keyword-v1',
  discovery_context: {provider_id: 'brightdata', format_version: 'tiktok-posts-2026-10-23', response_sha256: null}});
export const OCCURRENCE_TASK_ID = 'dd09daec-b1fe-402b-b5b6-9de10ec66d87';
export const OCCURRENCE_ID = 'd2b0a343-233d-40ca-91a7-c3caefe30f5d';
export const ZONES = Object.freeze(['Africa/Abidjan', 'America/New_York', 'Asia/Seoul', 'Factory', 'UTC']);

const copy = value => JSON.parse(JSON.stringify(value));

/** A DR1 body. `live` gives version 3 with the live route authority; otherwise version 1 (offline). `version: 0` gives the
 * unconfigured read (no current version, no allowance, no occurrence). `changes` replace top-level keys. */
export function schedule({live = false, version = live ? 3 : 1, ...changes} = {}) {
  const configured = version > 0;
  const current = configured ? {version, document: copy(DOCUMENT), digest: 'bd18aea1efb3d139b6d8eec8e89808af81c3a2c6918da2542250fc04282ae63c',
    operator_id: 'task-marketer', recorded_at: '2026-10-04T02:00:00+00:00', route_authority: live ? copy(ROUTE_AUTHORITY) : null} : null;
  return {
    version, accounting_timezone: configured ? 'Asia/Seoul' : null, cadence: 'daily-local-v1', catch_up: 'current_day_only',
    last_tick_at: configured ? '2026-10-04T01:00:00+00:00' : null, mode: configured ? (live ? 'live' : 'offline') : null,
    live_authority: {state: live ? 'current' : 'not_live', reason: null}, current,
    defaults: {timezone: 'UTC', daily_at: '09:00', lookback_days: 7, daily_allowance: 50, keywords: []}, keyword_limit: 10,
    accounting_timezones: [...ZONES],
    allowance: configured ? {accounting_day: '2026-10-04', accounting_timezone: 'Asia/Seoul', day_start: '2026-10-03T15:00:00+00:00',
      day_end: '2026-10-04T15:00:00+00:00', limit: 50, allowance_version: version, used: 1, remaining: 49, enforcement: 'atomic_unique_new_posts',
      counts: {new_posts: 1, known_refreshes: 0, deduplicated_posts: 0, limit_excluded_posts: 2, ineligible_posts: 0}} : null,
    occurrences: configured ? [{occurrence_id: OCCURRENCE_ID, configuration_version: 1, keyword_key: 'sunscreen', accounting_day: '2026-10-04',
      status: 'submitted', reason: null, recorded_at: '2026-10-04T01:00:00+00:00', task: {task_id: OCCURRENCE_TASK_ID, status: 'queued', outcome: null}}] : [],
    occurrence_count: configured ? 1 : 0, occurrences_truncated: false,
    configurations: configured ? [{version, digest: 'bd18aea1efb3d139b6d8eec8e89808af81c3a2c6918da2542250fc04282ae63c', operator_id: 'task-marketer',
      recorded_at: '2026-10-04T02:00:00+00:00', mode: live ? 'live' : 'offline'}] : [],
    configuration_count: configured ? 1 : 0, configurations_truncated: false,
    route_basis: {route: 'brightdata-tiktok-keyword', route_version: 'brightdata-keyword-v1', limits: copy(LIMITS),
      selection_policy: copy(SELECTION_POLICY), trend: 'unknown_no_supported_baseline'},
    schedule_operator: true, live_discovery_enabled: live,
    ...changes,
  };
}

/** A DR2 body (version 3, live). */
export function configuration(changes = {}) {
  return {version: 3, document: copy(DOCUMENT), digest: 'bd18aea1efb3d139b6d8eec8e89808af81c3a2c6918da2542250fc04282ae63c',
    operator_id: 'task-marketer', recorded_at: '2026-10-04T02:00:00+00:00', route_authority: copy(ROUTE_AUTHORITY), mode: 'live', ...changes};
}

const component = (enabled, state, at) => ({enabled, state, last_attempt_at: at, last_success_at: at, reason: null, next_due: at ? '2026-10-28T11:00:00+00:00' : null});

/** A DR3 body with one instance in `state` (default `running`). */
export function health({state = 'running', checked_at = '2026-10-28T10:00:05+00:00', ...changes} = {}) {
  const at = '2026-10-28T10:00:00+00:00';
  return {
    instances: [{instance_id: '4d77e99b-27d1-48bb-8d22-0178870f5c02', automation_id: 'local-runtime', configuration_digest: 'digest-1', state,
      started_at: at, heartbeat_at: at, last_tick_at: at, last_successful_tick_at: at, stopped_at: state === 'stopped' ? at : null,
      next_due: '2026-10-28T11:00:00+00:00',
      components: {schedule: component(true, 'healthy', at), tasks: component(false, 'disabled', null), polling: component(false, 'disabled', null),
        volume: component(false, 'disabled', null), maintenance: component(true, 'healthy', at)}}],
    maintenance: {run_id: '2f44be8f-5f39-4c5e-b28e-6028ffe344ea', instance_id: '4d77e99b-27d1-48bb-8d22-0178870f5c02', started_at: at,
      finished_at: at, succeeded: true, expired: 0, removed_orphan_files: 0, purged_interpretations: 0, datasets_reconciled: 0, remaining: false},
    next_due: state === 'running' ? '2026-10-28T11:00:00+00:00' : null, checked_at, instance_count: 1, instances_truncated: false, ...changes,
  };
}

/** The capability read with the live keyword route (`activation` as given) and one offline route. */
export function capabilities({activation = 'activated', keyword = true} = {}) {
  const route = (id, label, operations, integration, readiness) => ({route_id: id, registry_version: 'source-capabilities-v1', label, operations,
    platform: 'tiktok', native_namespace: 'brightdata:tiktok-posts', fields: ['caption'], unavailable_fields: [], metrics: [],
    time_semantics: {published_at: 'returned', captured_at: 'unknown', measured_at: 'unknown'}, limits: {records_per_request: 1},
    policy_basis: 'manifest', task_integration: integration, acquires_task_records: true, supplement: null,
    entry_digest: 'b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982', readiness});
  const routes = [route('offline-keyword-json', 'Offline keyword JSON fixture', ['keyword_discovery'], 'task_discovery',
    {installed: true, configuration: 'configured', missing_prerequisites: [], manifest_check: 'at_task_admission', permission: 'not_applicable',
      access: 'not_applicable', activation: 'not_applicable'})];
  if (keyword) {
    routes.push(route('brightdata-tiktok-keyword', 'Bright Data TikTok keyword discovery', ['keyword_discovery'], 'task_discovery',
      {installed: true, configuration: 'blocked', missing_prerequisites: ['cost_route_binding_missing', 'missing_secret:PILOT_BD_TOKEN'],
        manifest_check: 'not_applicable', permission: 'recorded', access: 'unknown', activation}));
  }
  return {registry_version: 'source-capabilities-v1', configuration_digest: '88c5bd21dd6cf8925211beed6d2c90ba939306f31aacff4cb4a416ca395defa1', routes};
}

/** A D1 receipt (`saved`, version 1, offline unless changed). */
export function receipt(changes = {}) {
  return {status: 'saved', version: 1, mode: 'offline', created_occurrence_ids: null, missed_days_not_replayed: null, no_occurrence_reason: null,
    ...changes};
}
