export const BASE = Date.parse('2026-11-08T00:00:00Z');
export const flush = async () => { for (let i = 0; i < 8; i++) await Promise.resolve(); };
export const deferred = () => { let resolve, reject; const promise = new Promise((yes, no) => { resolve = yes; reject = no; }); return {promise, resolve, reject}; };
export function clock() {
  let wall = BASE, mono = 0, sequence = 0;
  const queue = new Map();
  return {
    wall: () => wall, mono: () => mono,
    set: (callback, ms) => { const id = ++sequence; queue.set(id, {callback, at: mono + ms}); return id; },
    clear: id => queue.delete(id),
    get timers() { return queue.size; },
    rollback(ms) { wall -= ms; },
    async tick(ms) {
      const end = mono + ms;
      while (true) {
        const next = [...queue].filter(([, entry]) => entry.at <= end).sort((a, b) => a[1].at - b[1].at)[0];
        if (!next) break;
        wall += next[1].at - mono; mono = next[1].at; queue.delete(next[0]); next[1].callback(); await flush();
      }
      wall += end - mono; mono = end; await flush();
    },
  };
}
export const envelope = (changes = {}) => ({api_version: 1, kind: 'read', correlation_id: '12345678-1234-1234-1234-123456789abc',
  data: {}, allowed_actions: [], checked_at: new Date(BASE).toISOString(), content_state: 'source_free', frontier: null,
  display_valid_until: null, ...changes});
export const governed = (checked = BASE, until = BASE + 30_000, data = {caption: 'governed-text'}) => envelope({
  data, content_state: 'governed', frontier: {evidence: 'opaque-z'}, checked_at: new Date(checked).toISOString(),
  display_valid_until: new Date(until).toISOString()});
