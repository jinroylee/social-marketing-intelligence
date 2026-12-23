import {ERROR, RETRY, NEXT, RETRY_KINDS, NEXT_ACTIONS} from './registry.mjs';

export {RETRY_KINDS};
export const MAX_BYTES = 1_048_576;
const fields = new Set(['api_version', 'kind', 'correlation_id', 'request_id', 'data', 'receipt',
  'allowed_actions', 'checked_at', 'frontier', 'display_valid_until', 'content_state', 'error']);
const plain = value => value !== null && typeof value === 'object' && !Array.isArray(value);
const uuid = value => typeof value === 'string' && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/.test(value);
export function instant(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|\+00:00)$/.test(value)) return false;
  const parsed = Date.parse(value);
  if (!Number.isFinite(parsed)) return false;
  return new Date(parsed).toISOString().slice(0, 19) === value.slice(0, 19);
}
const fail = () => { throw new Error('invalid_response'); };

export function parseEnvelope(value, {requestId = null} = {}) {
  if (!plain(value) || Object.keys(value).some(key => !fields.has(key)) || value.api_version !== 1
      || !['read', 'command', 'error'].includes(value.kind) || !uuid(value.correlation_id)
      || !plain(value.data) || !Array.isArray(value.allowed_actions)
      || !value.allowed_actions.every(action => typeof action === 'string' && /^[a-z][a-z0-9_-]{0,79}$/.test(action))
      || !instant(value.checked_at)) fail();
  if (requestId !== null) {
    if (value.kind === 'read') fail();
    if ('request_id' in value || value.kind === 'command') {
      if (!uuid(value.request_id) || value.request_id !== requestId) fail();
    } else if (value.kind !== 'error' || value.error?.phase !== 'request') fail();
  } else if ('request_id' in value || value.kind === 'command' || 'receipt' in value) fail();
  if ('receipt' in value && !plain(value.receipt)) fail();
  if (value.content_state === 'source_free') {
    if (value.frontier !== null || value.display_valid_until !== null) fail();
  } else if (value.content_state === 'governed') {
    if (!plain(value.frontier) || !Object.keys(value.frontier).length || !instant(value.display_valid_until)
        || Date.parse(value.display_valid_until) <= Date.parse(value.checked_at)) fail();
  } else if (value.content_state === 'withheld') {
    if (value.frontier !== null && !plain(value.frontier)) fail();
    if (value.display_valid_until !== null && !instant(value.display_valid_until)) fail();
  } else fail();
  if (value.kind === 'error') {
    const error = value.error;
    if (!plain(error) || Object.keys(error).some(key => !['code', 'record_id', 'phase', 'retry_kind', 'expected_head', 'current_head', 'next_action', 'reason'].includes(key))
        || typeof error.code !== 'string' || !/^[a-z][a-z0-9_]{0,99}$/.test(error.code)
        || !RETRY_KINDS.includes(error.retry_kind) || !['request', 'read', 'command', 'configuration'].includes(error.phase)
        || !NEXT_ACTIONS.includes(error.next_action)) fail();
    if ('record_id' in error && !uuid(error.record_id)) fail();
    // A campaign reason is a code (S12 AC3), or null when the fault has none.
    if ('reason' in error && error.reason !== null && (typeof error.reason !== 'string' || !/^[a-z][a-z0-9_.]{0,99}$/.test(error.reason))) fail();
    for (const key of ['expected_head', 'current_head']) if (key in error && !Number.isSafeInteger(error[key])) fail();
  } else if ('error' in value) fail();
  return value;
}

function freeze(value) {
  if (value && typeof value === 'object') { Object.values(value).forEach(freeze); Object.freeze(value); }
  return value;
}
function boundedJson(text) {
  // JSON.parse validates syntax; this pass preserves duplicate-key and depth information.
  const stack = [];
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"') {
      let end = i + 1;
      for (; end < text.length; end++) {
        if (text[end] === '\\') { end++; continue; }
        if (text[end] === '"') break;
      }
      let next = end + 1;
      while (/\s/.test(text[next] ?? '') && next < text.length) next++;
      if (text[next] === ':' && stack.at(-1) instanceof Set) {
        const key = JSON.parse(text.slice(i, end + 1));
        if (stack.at(-1).has(key)) fail();
        stack.at(-1).add(key);
      }
      i = end;
    } else if (ch === '{' || ch === '[') {
      stack.push(ch === '{' ? new Set() : null);
      if (stack.length > 32) fail();
    } else if (ch === '}' || ch === ']') stack.pop();
  }
  const value = JSON.parse(text);
  const values = [value];
  while (values.length) {
    const item = values.pop();
    if (typeof item === 'number' && !Number.isFinite(item)) fail();
    if (item && typeof item === 'object') values.push(...Object.values(item));
  }
  return value;
}

async function consume(response) {
  if (response.redirected || response.headers.get('content-type')?.split(';')[0].trim() !== 'application/json') fail();
  const declared = response.headers.get('content-length');
  if (declared !== null && (!/^\d+$/.test(declared) || Number(declared) > MAX_BYTES)) fail();
  if (!response.body) fail();
  const reader = response.body.getReader();
  const parts = [];
  let size = 0;
  try {
    while (true) {
      const {value, done} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_BYTES) fail();
      parts.push(value);
    }
  } finally { await reader.cancel().catch(() => {}); }
  const bytes = new Uint8Array(size);
  let offset = 0;
  for (const part of parts) { bytes.set(part, offset); offset += part.byteLength; }
  return boundedJson(new TextDecoder('utf-8', {fatal: true}).decode(bytes));
}

export function createApi({origin = globalThis.location?.origin, fetch: send = globalThis.fetch,
                           csrf = () => null, uuid: newId = () => globalThis.crypto.randomUUID(), timeoutMs = 10_000} = {}) {
  const base = new URL('/api/v1/', origin);
  if (!['http:', 'https:'].includes(base.protocol) || !Number.isInteger(timeoutMs) || timeoutMs < 1 || timeoutMs > 10_000) throw new Error('invalid_client_configuration');
  const handles = new WeakSet();
  const destination = path => {
    if (typeof path !== 'string') fail();
    const url = new URL(path.startsWith('/api/v1/') ? path : path.replace(/^\//, ''), base);
    if (url.origin !== base.origin || url.username || url.password || url.hash || !url.pathname.startsWith('/api/v1/')) fail();
    return url;
  };
  /** Prepare one immutable command. `requestId` is the UUID of a caller that proves the effect of its command in a later read (S20). */
  function command(path, values) {
    const url = destination(path);
    if (url.search || !plain(values) || Object.keys(values).some(key => !['target', 'expectedHead', 'payload', 'requestId'].includes(key))) fail();
    const body = {request_id: values.requestId ?? newId(), target: values.target, expected_head: values.expectedHead, payload: values.payload};
    if (!uuid(body.request_id)) fail();
    const text = JSON.stringify(body);
    if (new TextEncoder().encode(text).byteLength > MAX_BYTES) fail();
    const handle = freeze({kind: 'command', path: url.href, body: boundedJson(text), serialized: text});
    handles.add(handle);
    return handle;
  }
  /** Send a read or a prepared command. `keepalive: true` lets a command outlive the page (a leave-save); no other value adds it. */
  async function request(operation, {signal, keepalive} = {}) {
    const isCommand = operation?.kind === 'command';
    const controller = new AbortController();
    const abort = () => controller.abort();
    if (signal?.aborted) abort();
    else signal?.addEventListener('abort', abort, {once: true});
    const timer = setTimeout(abort, timeoutMs);
    let response;
    try {
      if (!['read', 'command'].includes(operation?.kind) || isCommand && !handles.has(operation)) fail();
      const url = destination(operation.path);
      const headers = {Accept: 'application/json'};
      if (isCommand) {
        headers['Content-Type'] = 'application/json';
        headers['X-CSRF-Token'] = csrf();
      }
      response = await send(url.href, {method: isCommand ? 'POST' : 'GET', headers,
        ...(isCommand ? {body: operation.serialized} : {}), ...(keepalive === true ? {keepalive: true} : {}), signal: controller.signal,
        mode: 'same-origin', credentials: 'same-origin', redirect: 'error', cache: 'no-store'});
      if (response.url && new URL(response.url).origin !== base.origin) fail();
      const result = parseEnvelope(await consume(response), {requestId: isCommand ? operation.body.request_id : null});
      if (!response.ok && result.kind !== 'error') fail();
      return result;
    } catch {
      controller.abort();
      await response?.body?.cancel().catch(() => {});
      return freeze({api_version: 1, kind: 'error', content_state: 'source_free', data: {}, allowed_actions: [],
        error: {code: ERROR.UNAVAILABLE, phase: isCommand ? 'command' : 'read',
          retry_kind: isCommand ? RETRY.UNKNOWN_EXTERNAL_RESPONSE : RETRY.SAME_READ, next_action: isCommand ? NEXT.INSPECT : NEXT.RETRY_READ},
        frontier: null, display_valid_until: null});
    } finally {
      clearTimeout(timer);
      signal?.removeEventListener('abort', abort);
    }
  }
  return Object.freeze({command, request, read: (path, options) => request({kind: 'read', path}, options)});
}
