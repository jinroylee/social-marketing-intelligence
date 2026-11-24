# Lead baseline verification

These are tracked `git show <sha>:<path>` reads, not a new hunt or reproduction.


## ticket-base: 1c48eadbc34189cbf865c9ba261a7db10a37949e


### `src/smi_runtime/runtime.py` — exit 128

```text
fatal: path 'src/smi_runtime/runtime.py' exists on disk, but not in '1c48eadbc34189cbf865c9ba261a7db10a37949e'
```


### `src/smi_monitoring/polling/store.py` — exit 0

`def _turn(` absent.

`def _polling(` absent.

`def collected_windows(` absent.


## pre-correction: 9ac635ee9d2c1e51e9c17da7227a153b3cf025ee


### `src/smi_runtime/runtime.py` — exit 0

```text
217:     def _turn(self, name, bounds, deadline, now):
218:         """Return (forced state or None, turn, forced reason, forced due)."""
219:         if name in self._blocked:
220:             return codes.BLOCKED, _Turn(), self._blocked[name], None
221:         backoff = self._component_backoff.get(name)
222:         if backoff and backoff[1] > now:
223:             return codes.FAILING, _Turn(), codes.RUNTIME_COMPONENT_FAILED, backoff[1]
224:         turn = _Turn()
225:         try:
226:             getattr(self, '_' + name)(turn, bounds, deadline, now)
227:         except EvidenceError as error:
228:             self._blocked[name] = error.code
229:             return codes.BLOCKED, turn, error.code, None
230:         except _LOCAL_FAILURES:
231:             count = (backoff[0] if backoff else 0) + 1
232:             delay = min(self.interval_seconds * 2 ** (count - 1), self.settings.max_backoff_seconds)
233:             due = now + timedelta(seconds=delay)
234:             self._component_backoff[name] = (count, due)
235:             return codes.FAILING, turn, codes.RUNTIME_COMPONENT_FAILED, due
236:         self._component_backoff.pop(name, None)
237:         return None, turn, None, None
238: 
```

```text
361:     def _polling(self, turn, bounds, deadline, now):
362:         calls = 0
363:         while calls < bounds.max_polls and self.monotonic() < deadline:
364:             result = self.polling.run_due(self.actor)
365:             calls += 1
366:             status = result['status']
367:             if status == polling_codes.NOT_DUE:
368:                 break
369:             if status in (polling_codes.COLLECTED, polling_codes.DUPLICATE):
370:                 turn.attempted += 1
371:                 if status == polling_codes.COLLECTED:
372:                     self._collected.append(str(result['window_id']))
373:             elif status == polling_codes.BUSY:
374:                 turn.busy += 1
375:                 break
376:             elif status in (polling_codes.WAITING, polling_codes.UNCERTAIN, polling_codes.DISCARDED):
377:                 turn.wait(result.get('reason'))
378:             else:
379:                 turn.fail(result.get('reason'))
380:         due = self.polling.next_due(self.actor)
381:         turn.next_due = datetime.fromisoformat(due) if due else None
382: 
```

`def collected_windows(` absent.


### `src/smi_monitoring/polling/store.py` — exit 0

`def _turn(` absent.

`def _polling(` absent.

```text
101:     def collected_windows(self, actor, *, limit=5000):
102:         """Return source-free collected identities, oldest first, for runtime handlers.
103: 
104:         Each item has ``topic_key``, ``activation_id``, ``topic_revision_id``,
105:         ``window_end`` and ``window_id``. Reading writes nothing and needs no credential.
106:         """
107:         actor.require_workspace(self.workspace_id)
108:         require(type(limit) is int and 1 <= limit <= 5000, recent_codes.INVALID_RECENT_X_CAPACITY)
109:         with self.db.connect() as connection:
110:             if connection.execute("SELECT to_regclass('monitoring_poll_occurrences') AS table_name").fetchone()['table_name'] is None:
111:                 return []
112:             rows = connection.execute("SELECT topic_key,activation_id,topic_revision_id,window_end,window_id FROM monitoring_poll_occurrences "
113:                                       "WHERE workspace_id=%s AND state='collected' AND window_id IS NOT NULL ORDER BY window_end,window_id LIMIT %s",
114:                                       (self.workspace_id, limit)).fetchall()
115:         return [{'topic_key': r['topic_key'], 'activation_id': str(r['activation_id']), 'topic_revision_id': str(r['topic_revision_id']),
116:                  'window_end': r['window_end'].isoformat(), 'window_id': str(r['window_id'])} for r in rows]
117: 
```


## review-code: 1612303086be3178ad3cd57b97ca2d878bde8446


### `src/smi_runtime/runtime.py` — exit 0

```text
219:     def _turn(self, name, bounds, deadline, now):
220:         """Return (forced state or None, turn, forced reason, forced due)."""
221:         if name in self._blocked:
222:             return codes.BLOCKED, _Turn(), self._blocked[name], None
223:         backoff = self._component_backoff.get(name)
224:         if backoff and backoff[1] > now:
225:             return codes.FAILING, _Turn(), codes.RUNTIME_COMPONENT_FAILED, backoff[1]
226:         turn = _Turn()
227:         try:
228:             getattr(self, '_' + name)(turn, bounds, deadline, now)
229:         except EvidenceError as error:
230:             self._blocked[name] = error.code
231:             return codes.BLOCKED, turn, error.code, None
232:         except _LOCAL_FAILURES:
233:             count = (backoff[0] if backoff else 0) + 1
234:             delay = min(self.interval_seconds * 2 ** (count - 1), self.settings.max_backoff_seconds)
235:             due = now + timedelta(seconds=delay)
236:             self._component_backoff[name] = (count, due)
237:             return codes.FAILING, turn, codes.RUNTIME_COMPONENT_FAILED, due
238:         self._component_backoff.pop(name, None)
239:         return None, turn, None, None
240: 
```

```text
366:     def _polling(self, turn, bounds, deadline, now):
367:         calls = 0
368:         while calls < bounds.max_polls and self.monotonic() < deadline:
369:             result = self.polling.run_due(self.actor)
370:             calls += 1
371:             status = result['status']
372:             if status == polling_codes.NOT_DUE:
373:                 break
374:             if status in (polling_codes.COLLECTED, polling_codes.DUPLICATE):
375:                 turn.attempted += 1
376:                 if status == polling_codes.COLLECTED:
377:                     self._collected.append(str(result['window_id']))
378:             elif status == polling_codes.BUSY:
379:                 turn.busy += 1
380:                 break
381:             elif status in (polling_codes.WAITING, polling_codes.UNCERTAIN, polling_codes.DISCARDED):
382:                 turn.wait(result.get('reason'))
383:             else:
384:                 turn.fail(result.get('reason'))
385:         due = self.polling.next_due(self.actor)
386:         turn.next_due = datetime.fromisoformat(due) if due else None
387: 
```

`def collected_windows(` absent.


### `src/smi_monitoring/polling/store.py` — exit 0

`def _turn(` absent.

`def _polling(` absent.

```text
101:     def collected_windows(self, actor, *, after=None, limit=1000):
102:         """Return one keyset page of collected identities, oldest first, for runtime handlers.
103: 
104:         The result is ``{'windows': [...], 'next': [window_end, window_id] | None}`` in
105:         ``(window_end, window_id)`` order, strictly after ``after``. Each item has
106:         ``topic_key``, ``activation_id``, ``topic_revision_id``, ``window_end``,
107:         ``window_id`` and the same-activation collected predecessor with the greatest
108:         earlier end (``previous_window_end``/``previous_window_id``, or ``None``).
109:         Following ``next`` until ``None`` visits every collected window, however many
110:         exist. Reading writes nothing and needs no credential.
111:         """
112:         actor.require_workspace(self.workspace_id)
113:         require(type(limit) is int and 1 <= limit <= 5000, recent_codes.INVALID_RECENT_X_CAPACITY)
114:         position = None
115:         if after is not None:
116:             try:
117:                 end, window_id = after
118:                 position = (instant(end), str(uuid.UUID(window_id)))
119:             except (TypeError, ValueError, AttributeError, EvidenceError):
120:                 require(False, recent_codes.INVALID_RECENT_X_WINDOW)
121:         with self.db.connect() as connection:
122:             if connection.execute("SELECT to_regclass('monitoring_poll_occurrences') AS table_name").fetchone()['table_name'] is None:
123:                 return {'windows': [], 'next': None}
124:             rows = connection.execute(
125:                 "SELECT o.topic_key,o.activation_id,o.topic_revision_id,o.window_end,o.window_id,p.window_end AS previous_window_end,"
126:                 "p.window_id AS previous_window_id FROM monitoring_poll_occurrences o LEFT JOIN LATERAL ("
127:                 "SELECT q.window_end,q.window_id FROM monitoring_poll_occurrences q WHERE q.workspace_id=o.workspace_id "
128:                 "AND q.activation_id=o.activation_id AND q.state='collected' AND q.window_id IS NOT NULL AND q.window_end<o.window_end "
129:                 "ORDER BY q.window_end DESC LIMIT 1) p ON true "
130:                 "WHERE o.workspace_id=%s AND o.state='collected' AND o.window_id IS NOT NULL "
131:                 "AND (%s::timestamptz IS NULL OR (o.window_end,o.window_id) > (%s::timestamptz,%s::uuid)) "
132:                 "ORDER BY o.window_end,o.window_id LIMIT %s",
133:                 (self.workspace_id, position and position[0], position and position[0], position and position[1], limit)).fetchall()
134:         items = [{'topic_key': r['topic_key'], 'activation_id': str(r['activation_id']), 'topic_revision_id': str(r['topic_revision_id']),
135:                   'window_end': r['window_end'].isoformat(), 'window_id': str(r['window_id']),
136:                   'previous_window_end': r['previous_window_end'].isoformat() if r['previous_window_end'] else None,
137:                   'previous_window_id': str(r['previous_window_id']) if r['previous_window_id'] else None} for r in rows]
138:         last = items[-1] if len(items) == limit else None
139:         return {'windows': items, 'next': [last['window_end'], last['window_id']] if last else None}
140: 
```

## C3 volume baseline: 9ac635ee9d2c1e51e9c17da7227a153b3cf025ee

```text
383:     def _volume(self, turn, bounds, deadline, now):
384:         windows = self.polling.collected_windows(self.actor)
385:         cadences = {}
386:         for topic in sorted({w['topic_key'] for w in windows}):
387:             for revision in self.recent.read_topic(topic, self.actor)['revisions']:
388:                 cadences[revision['id']] = revision['document']['cadence_minutes']
389:         by_end = {(w['activation_id'], w['window_end']): w for w in windows}
390:         method = self.alerts.method_version
391:         pairs = []
392:         for window in windows:
393:             cadence = cadences.get(window['topic_revision_id'])
394:             end = datetime.fromisoformat(window['window_end'])
395:             baseline = by_end.get((window['activation_id'], (end - timedelta(minutes=cadence)).isoformat())) if cadence else None
396:             if baseline is None:
397:                 if window['window_id'] in self._collected:
398:                     turn.wait(codes.VOLUME_BASELINE_UNAVAILABLE)
399:                 continue
400:             pairs.append((window['window_id'], baseline['window_id'], f"runtime-volume:{method}:{window['window_id']}:{baseline['window_id']}"))
401:         done = self.alerts.requested([request for _, _, request in pairs], self.actor)
402:         pending = [pair for pair in pairs if pair[2] not in done and pair[0] not in self._volume_failed]
403:         for index, (detection, baseline, request) in enumerate(pending):
404:             if self.monotonic() >= deadline:
405:                 turn.wait(None, len(pending) - index)
406:                 break
407:             try:
408:                 self.alerts.detect(detection, baseline, self.actor, request_id=request)
409:             except Exception as error:  # an item failure: this window is not called again in this instance
410:                 self._volume_failed.add(detection)
411:                 turn.fail(self._item_code(error))
412:             else:
413:                 turn.attempted += 1
414: 
```

## C3 volume baseline: 1612303086be3178ad3cd57b97ca2d878bde8446

```text
388:     def _volume(self, turn, bounds, deadline, now):
389:         """Follow every page of collected windows; detect each unassessed same-activation pair in order."""
390:         method, cadences, after = self.alerts.method_version, {}, None
391:         while True:
392:             page = self.polling.collected_windows(self.actor, after=after, limit=VOLUME_PAGE)
393:             for topic in sorted({w['topic_key'] for w in page['windows']} - {t for t, _ in cadences}):
394:                 for revision in self.recent.read_topic(topic, self.actor)['revisions']:
395:                     cadences[(topic, revision['id'])] = revision['document']['cadence_minutes']
396:             pairs = []
397:             for window in page['windows']:
398:                 cadence = cadences.get((window['topic_key'], window['topic_revision_id']))
399:                 expected = datetime.fromisoformat(window['window_end']) - timedelta(minutes=cadence) if cadence else None
400:                 previous = datetime.fromisoformat(window['previous_window_end']) if window['previous_window_end'] else None
401:                 if window['previous_window_id'] is None or expected is None or previous != expected:
402:                     if window['window_id'] in self._collected:
403:                         turn.wait(codes.VOLUME_BASELINE_UNAVAILABLE)
404:                     continue
405:                 pairs.append((window['window_id'], window['previous_window_id'],
406:                               f"runtime-volume:{method}:{window['window_id']}:{window['previous_window_id']}"))
407:             done = self.alerts.requested([request for _, _, request in pairs], self.actor)
408:             pending = [pair for pair in pairs if pair[2] not in done and pair[0] not in self._volume_failed]
409:             for index, (detection, baseline, request) in enumerate(pending):
410:                 if self.monotonic() >= deadline:
411:                     turn.wait(None, len(pending) - index)
412:                     return
413:                 try:
414:                     self.alerts.detect(detection, baseline, self.actor, request_id=request)
415:                 except Exception as error:  # an item failure: this window is not called again in this instance
416:                     self._volume_failed.add(detection)
417:                     turn.fail(self._item_code(error))
418:                 else:
419:                     turn.attempted += 1
420:             after = page['next']
421:             if after is None or self.monotonic() >= deadline:
422:                 return
423: 
```
