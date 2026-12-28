import {instant} from './api.mjs';

/** The withhold reason (and inspector view state) when no governed value may be shown; the one client spelling outside registry.mjs. */
export const UNAVAILABLE = 'unavailable';

const systemClock = {wall: () => Date.now(), mono: () => performance.now()};
const systemTimers = {set: (callback, ms) => setTimeout(callback, ms), clear: id => clearTimeout(id)};

export function createFreshness({clock = systemClock, timers = systemTimers,
  maxAgeMs = 30_000, intervalMs = 15_000, events = globalThis.window} = {}) {
  if (!Number.isInteger(maxAgeMs) || !Number.isInteger(intervalMs)
      || intervalMs < 1000 || intervalMs > maxAgeMs || maxAgeMs > 300_000) throw new Error('invalid_freshness_configuration');
  const views = new Map();
  let disposed = false, suspended = false;
  const refreshAll = reason => { for (const view of views.values()) view.refresh(reason); };
  const focus = () => refreshAll('focus');
  const navigation = () => refreshAll('navigation');
  const restored = () => { suspended = false; for (const view of views.values()) { view.invalidate(); view.refresh('navigation'); } };
  events?.addEventListener('focus', focus);
  events?.addEventListener('smi:navigation', navigation);
  events?.addEventListener('pageshow', restored);

  /** Open one view. `leaseSourceFree` gives each source-free answer a lease of the maximum age from the start of its read; without it a
   * source-free answer stays until a later answer (S29 AC19). */
  function open({key: initialKey, read, show, withhold, leaseSourceFree = false}) {
    const validKey = key => typeof key === 'string' && key.length > 0 && key.length <= 500;
    if (disposed || !validKey(initialKey) || ![read, show, withhold].every(value => typeof value === 'function')) throw new Error('invalid_view');
    views.get(initialKey)?.close();
    let key = initialKey, generation = 0, closed = false, sourceFree = false, lease = null, deadlineTimer = null, pollTimer = null, queued = false;
    // The earliest deadline that `shorten` gave while the read of generation `token` was pending: `{token, wall, mono}` or null.
    let cap = null;
    const pending = new Set();
    const clearDeadline = () => { if (deadlineTimer !== null) timers.clear(deadlineTimer); deadlineTimer = null; };
    const validClock = () => Number.isFinite(clock.wall()) && Number.isFinite(clock.mono());
    // `extra` carries only source-free outcome metadata: the error code or the withheld envelope data.
    function clear(reason, extra = {}) {
      generation++;
      lease = null;
      cap = null;
      sourceFree = false;
      clearDeadline();
      for (const entry of pending) entry.controller.abort();
      withhold({key, reason, ...extra});
    }
    /** The wall deadline of governed metadata (the earlier of `display_valid_until` and `checked_at` plus the maximum age), or null
     * when the metadata is missing or inconsistent at the wall time `now`. */
    function metadataDeadline(response, now) {
      const checked = instant(response?.checked_at) ? Date.parse(response.checked_at) : NaN;
      const until = instant(response?.display_valid_until) ? Date.parse(response.display_valid_until) : NaN;
      const frontier = response?.frontier;
      if (response?.content_state !== 'governed' || !Number.isFinite(checked) || checked > now
          || !Number.isFinite(until) || until <= checked || !frontier || typeof frontier !== 'object'
          || Array.isArray(frontier) || !Object.keys(frontier).length) return null;
      return {checked, deadline: Math.min(until, checked + maxAgeMs)};
    }
    function remaining() {
      if (!lease || !validClock()) return 0;
      return Math.min(lease.wallDeadline - clock.wall(), lease.monoDeadline - clock.mono());
    }
    /** Start the lease of an applied answer and its timer. */
    function hold(now, monoNow, budget, wallDeadline) {
      clearDeadline();
      sourceFree = false;
      lease = {wallDeadline, monoDeadline: monoNow + budget, wallAt: now, monoAt: monoNow};
      deadlineTimer = timers.set(expire, budget);
    }
    function expire() {
      if (closed || !lease) return;
      const ms = remaining();
      if (ms <= 0 || clock.wall() < lease.wallAt || clock.mono() < lease.monoAt) clear('expired');
      else deadlineTimer = timers.set(expire, ms);
    }
    function poll() {
      pollTimer = null;
      if (closed || suspended) return;
      pollTimer = timers.set(poll, intervalMs);
      refresh('timer');
    }
    function refresh(reason = 'explicit') {
      if (closed || suspended) return Promise.resolve();
      if (pollTimer === null) pollTimer = timers.set(poll, intervalMs);
      if (lease) {
        clearDeadline();
        expire();
      }
      const active = [...pending].find(entry => entry.token === generation);
      if (active) return active.promise;
      if (pending.size >= 2) { queued = true; return Promise.resolve(); }
      const token = ++generation, requestKey = key, wallStart = clock.wall(), monoStart = clock.mono();
      const controller = new AbortController();
      const job = {controller, token, promise: null};
      pending.add(job);
      job.promise = Promise.resolve().then(() => {
        if (closed || token !== generation) return null;
        return read({key: requestKey, reason, signal: controller.signal});
      }).then(response => {
        if (closed || token !== generation || requestKey !== key) return;
        const now = clock.wall(), monoNow = clock.mono(), elapsed = monoNow - monoStart;
        if (response?.kind === 'error') {
          if (!sourceFree && (!lease || remaining() <= 0)) clear(UNAVAILABLE, {error: response.error?.code ?? null});
          return;
        }
        if (response?.content_state === 'source_free') {
          if (leaseSourceFree) {
            if (!validClock() || now < wallStart || elapsed < 0) { clear('invalid_metadata'); return; }
            if (elapsed >= maxAgeMs) { clear('expired'); return; }
            hold(now, monoNow, maxAgeMs - elapsed, now + maxAgeMs - elapsed);
          } else {
            clearDeadline();
            lease = null;
            sourceFree = true;
          }
          show(response.data);
          return;
        }
        if (response?.content_state === 'withheld') { clear('withheld', {metadata: response.data}); return; }
        if (!validClock() || now < wallStart || elapsed < 0) { clear('invalid_metadata'); return; }
        const metadata = metadataDeadline(response, now);
        if (!metadata) { clear('invalid_metadata'); return; }
        const {checked, deadline} = metadata;
        let budget = Math.min(deadline - now, deadline - checked - elapsed, maxAgeMs - elapsed);
        // A deadline that `shorten` gave while this read was pending still holds: this read did not cover that page (S18-R2-C1).
        if (cap?.token === token) budget = Math.min(budget, cap.wall - now, cap.mono - monoNow);
        cap = null;
        if (budget <= 0) { clear('expired'); return; }
        hold(now, monoNow, budget, Math.min(deadline, now + budget));
        show(response.data);
      }).catch(() => {
        if (!closed && token === generation && !sourceFree && (!lease || remaining() <= 0)) clear(UNAVAILABLE, {error: null});
      }).finally(() => {
        pending.delete(job);
        if (queued && !closed && !suspended && pending.size < 2) { queued = false; refresh('explicit'); }
      });
      return job.promise;
    }
    /** Bound the lease with the envelope of a page that the caller applied outside `read` (S18-R2-C1). Governed metadata can only make
     * the lease shorter, never longer; a pending read then sets a lease that ends no later than this deadline. A `withheld` envelope
     * clears with `withheld`, missing or inconsistent metadata with `invalid_metadata`, and a deadline that has passed with `expired`.
     * With no lease and no pending read, governed metadata changes nothing. */
    function shorten(response) {
      if (closed) return;
      if (response?.content_state === 'withheld') { clear('withheld', {metadata: response.data}); return; }
      if (!lease && !pending.size) return;
      const now = clock.wall(), monoNow = clock.mono();
      const metadata = validClock() ? metadataDeadline(response, now) : null;
      if (!metadata) { clear('invalid_metadata'); return; }
      const budget = metadata.deadline - now;
      if (budget <= 0) { clear('expired'); return; }
      const wall = metadata.deadline, mono = monoNow + budget;
      if (pending.size) cap = cap?.token === generation ? {token: generation, wall: Math.min(cap.wall, wall), mono: Math.min(cap.mono, mono)}
        : {token: generation, wall, mono};
      if (!lease || (wall >= lease.wallDeadline && mono >= lease.monoDeadline)) return;
      lease = {...lease, wallDeadline: Math.min(lease.wallDeadline, wall), monoDeadline: Math.min(lease.monoDeadline, mono)};
      clearDeadline();
      deadlineTimer = timers.set(expire, remaining());
    }
    const view = Object.freeze({
      refresh,
      shorten,
      invalidate() { if (!closed) {
        queued = false; clear('invalidated');
        if (suspended && pollTimer !== null) { timers.clear(pollTimer); pollTimer = null; }
      } },
      setKey(next) {
        if (!validKey(next)) throw new Error('invalid_view');
        if (closed || next === key) return;
        clear('navigation');
        views.delete(key);
        views.get(next)?.close();
        key = next;
        views.set(key, view);
        return refresh('navigation');
      },
      close() {
        if (closed) return;
        clear('closed');
        closed = true;
        queued = false;
        if (pollTimer !== null) timers.clear(pollTimer);
        views.delete(key);
      },
      get state() { return {key, generation, pending: pending.size, available: sourceFree || lease !== null && remaining() > 0, closed}; },
    });
    views.set(key, view);
    pollTimer = timers.set(poll, intervalMs);
    withhold({key, reason: UNAVAILABLE});
    return view;
  }
  return Object.freeze({open, suspend() {
    suspended = true;
    for (const view of views.values()) view.invalidate();
  }, close() {
    disposed = true;
    for (const view of [...views.values()]) view.close();
    events?.removeEventListener('focus', focus);
    events?.removeEventListener('smi:navigation', navigation);
    events?.removeEventListener('pageshow', restored);
  }});
}
