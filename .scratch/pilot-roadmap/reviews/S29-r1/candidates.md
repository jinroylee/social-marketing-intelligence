# S29 review round 1 candidates

Head: eb0ccc426f1789825433c91b6fb30974e28b76d6. Ticket base: c9907d36323108068d39dfd58f07e2c929d9ffd3.

Merged L1/L3 inspector findings into C1 and L3/L4 documentation findings into C3. L2 receipt validation is C2. No decided finding was retained without new evidence. No votes are included. Exact baseline commands/output are in baseline-checks.md.

# C1 — An older receipt read restores withdrawn evidence in the inspector

- Lens(es): L1, L3.
- Tag: spec-intent; behaviour-change; test-gap.
- Proposed severity: BLOCKER.
- PRE-EXISTING: no. Ticket-base git show reports inbox.mjs absent; S29 introduces the inspector path.
- Decided-list check: not previously decided; inspector application bypass differs from D9(5) reducer/page rules.

- Class: `spec-intent`, `behaviour-change` (catalog C6.12/C6.13), `test-gap`.
- Location: `src/smi_review/static/client/inbox.mjs:535` (`rereadInspector`); the unconditional application is executed by `reread` at line 519.
- Input: **real**. Opening an item beside the list, marking it read, a slow command-triggered read, source withdrawal and focus revalidation are supported user/runtime paths. The probe uses the recorded real-owner envelopes in the tree and the actual API client, freshness controller, workspace, renderer and reducer. Only response scheduling is controlled; it creates no hypothetical payload shape.
- Expected: S29-A07 and AC19 require the next successful revalidation after support withdrawal to remove the publication/offer links and alert facts in the inspector. Catalog C6.12 and C6.13(d) require an older response arriving after a newer applied response to change no shown values. AC19/E150 explicitly includes the inspector.
- Actual: a successful focus revalidation removes the publication link, but an earlier command-triggered inspector read subsequently replaces `shown.data` unconditionally and restores the withdrawn link. `rereadInspector` allocates `seq` and sets `entry.floor`, but its callback compares neither that sequence with the newest applied inspector read nor the reverse ordering. The normal inspector `show` path checks the receipt floor only; it does not record a newest-applied sequence shared with receipt reads.
- All instances of this class found: the `rereadInspector` callback can replace every NR2 leaf shown in the inspector, including publication links, campaign offer links, alert facts, attention and email state. The common call at lines 506–507 reaches it after `accepted`, `duplicate` and `conflict` effects. The list/detail receipt paths call the reducer with a read number; the inspector bypass is the distinct unguarded instance found.
- Test gap: `tests/client/inbox-screen.test.mjs:460` proves withdrawal removal in each view with sequential responses; it does not release an older receipt read after that revalidation. The existing screen file still passes all 32 tests with this failure present.
- This is not on the decided list. S29-D9(5) concerns the reducer's page-index read numbers and retained floor; this finding concerns inspector data outside that reducer.

Reproduction, from the pinned source cwd (no database, no external connection):

```sh
node --input-type=module <<'JS'
import {setupInbox} from './tests/client/inbox-render.mjs';
import {RECORDED} from './tests/client/inbox-values.mjs';
const task=RECORDED.event_task_completion.data.item;
const eventPath=`/inbox/${task.event_id}`;
let release, calls=0, waiting=0;
const gate=new Promise(resolve=>{release=resolve});
const page=setupInbox({held:()=>waiting,routes:{
  '/inbox':RECORDED.inbox,
  '/notifications/channel':RECORDED.channelActive,
  [`POST ${eventPath}/attention`]:RECORDED.markedRead,
  [eventPath]:async()=>{
    calls++;
    if(calls===2){
      waiting++;
      await gate;
      waiting--;
      return RECORDED.event_task_completion;
    }
    return calls===1 ? RECORDED.event_task_completion : RECORDED.eventWithdrawn;
  }
}});
await page.settle();
await page.click('showBeside',task.event_id);
const publications=()=>page.links(page.aside)
  .filter(([href])=>href.startsWith('/knowledge/publications/')).length;
console.log('initial publication links:',publications());
await page.click('markRead',task.event_id);
console.log('pending receipt reads:',waiting);
page.events.dispatchEvent(new Event('focus'));
await page.settle();
console.log('after successful withdrawal revalidation:',publications());
release();
await page.settle();
console.log('after older receipt read returns:',publications());
console.log('event reads:',calls);
page.screen.close();
JS
```

Literal output:

```text
initial publication links: 1
pending receipt reads: 1
after successful withdrawal revalidation: 0
after older receipt read returns: 1
event reads: 3
```


# C2 — Damaged saved receipts pass the readability predicates

- Lens(es): L2.
- Tag: hostile-input.
- Proposed severity: MINOR.
- PRE-EXISTING: no. Ticket-base git show reports src/smi_notifications/store.py absent; S29 introduces these validators.
- Decided-list check: G-Q6 defines the fallback; string/numeric leaf reproduction is new evidence of its failure, not a challenge to that decision.

- Class: `hostile-input` (C3.7; related C5.5).
- Input realism: **synthetic**: the initial command/request rows come from the real producers, but SQL changes saved receipt fields to values that no documented command emits. Stored-value tampering is explicitly in scope; the synthetic-only severity cap applies.
- Locations: `src/smi_notifications/store.py:356`, `src/smi_notifications/store.py:692`, `src/smi_notifications/store.py:698`, `src/smi_notifications/store.py:703`, `src/smi_notifications/store.py:708`.
- Expected: AC14 and S29-G-Q6 require an exact replay whose saved receipt cannot be read to return `duplicate` rebuilt from the current rows, with unreadable markers only where those rows cannot supply a value. AC14 requires canonical IDs and bounded versions/reissue numbers in those receipts. AC14 also says no receipt holds an address. C3.7 requires stored damage to survive the actual public path. The existing E208 cases cover whole receipts `7`, lists and oversized integers; this probe adds semantically invalid and oversized **string leaves**, plus negative numeric leaves inside otherwise correctly shaped receipts.
- Actual: `_duplicate` trusts `readable(stored)`. `_time_or_marker` treats every string as a time, including `not-time` and a 1,100,000-character string. `_attention_receipt` only type-checks its event ID. `_channel_receipt` accepts negative versions. `_reissue_receipt` accepts negative numbers and arbitrary identity/Message-ID strings. The three public commands return those damaged values as successful duplicate receipts instead of rebuilding them. The oversized NC1 timestamp makes an exact replay return HTTP **503**, despite a valid saved claim and intact current attention row.

All instances of this receipt-validation class found:

| Validator | Invalid accepted leaves | Public result |
| --- | --- | --- |
| `_attention_receipt` and `_time_or_marker` | `event_id="secret@example.invalid"`, `attention.changed_at="not-time"` | 200 duplicate with both values unchanged |
| `_channel_receipt` and `_time_or_marker` | `version=-1`, `frontier_at="not-time"` | 200 duplicate with both values unchanged |
| `_reissue_receipt` | `delivery_id="secret@example.invalid"`, `original_id="not-uuid"`, `number=-1`, `message_id="secret@example.invalid"` | 200 duplicate with every value unchanged |
| `_attention_receipt` and `_time_or_marker` | `attention.changed_at="x" * 1_100_000` | 503 `unavailable`, retry `unknown-external-response` |

### Reproduction

Probe: `OUT/l2-tmp/test_l2_probe.py::test_public_replays`. It creates a real completed task, activates and syncs through `Notifications`, delivers an uncertain result through `ScriptedTransport`, and creates each NC1/NC2/NC3 request through its actual HTTP route. Each tamper is:

```python
sql(db, 'UPDATE notification_requests SET receipt=%s::jsonb WHERE request_id=%s', json.dumps(damage), req)
```

It then repeats the exact original HTTP request ID, payload and target through the actual command route. Run from the pinned source cwd:

```sh
PYTHONDONTWRITEBYTECODE=1 PATH="$PATH:/opt/miniconda3/bin" /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests python -m pytest -s -q -p no:cacheprovider --basetemp=/Users/makinarocks/smi-h2/outputs/review/2a1726addc074fe3b4df55dc34c3462f/dispatches/S29-r1-review/l2-tmp/pytest2 /Users/makinarocks/smi-h2/outputs/review/2a1726addc074fe3b4df55dc34c3462f/dispatches/S29-r1-review/l2-tmp/test_l2_probe.py -k public_replays
```

Literal relevant output (managed run `review-20261228170052-73224`):

```text
PUBLIC_REPLAY /inbox/0ec32fea-36dd-4874-8e88-d05ad1bae36a/attention 200 200 {"attention": {"changed_at": "not-time", "state": "read"}, "event_id": "secret@example.invalid", "status": "duplicate"}
PUBLIC_REPLAY /notifications/channel 200 200 {"frontier_at": "not-time", "state": "active", "status": "duplicate", "version": -1}
PUBLIC_REPLAY /notifications/deliveries/a3c9151d-e6fe-4805-bec3-4a082d3fd54e/reissue 200 200 {"delivery_id": "secret@example.invalid", "message_id": "secret@example.invalid", "number": -1, "original_id": "not-uuid", "status": "duplicate"}
OVERSIZED_PUBLIC_REPLAY 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
1 passed, 3 deselected, 2 warnings in 4.40s
```

No decided finding is re-reported: S29-G-Q6 is the required fallback, and this is additional evidence that its implementation misses string and numeric leaf damage.



# C3 — Monitoring documentation still promises the retired grouped inbox order

- Lens(es): L3, L4.
- Tag: doc-drift.
- Proposed severity: MINOR.
- PRE-EXISTING: no. The prose was present at the ticket base, but base ReviewApp concatenated volume/controversy then engagement then shift as documented. S29 introduces the contradictory global merge. Baseline evidence is recorded separately.

- Class: `doc-drift` (C4.1, C4.4).
- Locations, all instances found: `docs/monitoring.md:439` says engagement notifications appear "after the volume and the semantic notifications"; `docs/monitoring.md:564` says semantic-shift notifications appear "after the engagement notifications".
- Expected: S29 AC13 replaces these groups with one list ordered by newest event time, then event ID, then owner-kind order. AC21 requires the monitoring document to describe the installed behavior. C4.4 expressly covers sentences that still describe only the old behavior when pages are retired. The same change correctly updates these former claims in `docs/local-review.md:932` and `docs/local-review.md:960`.
- Actual: both old ordering promises remain in the active monitoring guide. `src/smi_review/inbox_reads.py:224-228` flattens all owner pages and sorts their positions globally; there is no engagement-after-volume or shift-after-engagement grouping. A reader following the monitoring guide gets a wrong description of where alerts appear.
- Input realism: **real**. The checked-in `RECORDED.inbox` NR1 response comes from the real producers and already places engagement before controversy and volume. The additional chronological probe uses valid event-reference positions that the documented event ports can produce; it runs the actual `Merge` class and its actual `position_order` helper, extracted with Python AST to avoid importing unavailable database dependencies. No database or transport is contacted.
- Decided-list status: this claim is not in the decided list.

Reproduction 1, from the pinned source cwd:

```sh
node --input-type=module -e "import {RECORDED} from './tests/client/inbox-values.mjs'; console.log('Recorded real NR1 order:', RECORDED.inbox.data.items.map(x=>x.owner_kind).join(', '));"
```

Literal output:

```text
Recorded real NR1 order: task_completion, engagement, controversy, volume, semantic_shift
```

Reproduction 2 (the actual sort, with progressively later events in each owner):

```sh
PYTHONDONTWRITEBYTECODE=1 python - <<'PY'
import ast, dataclasses
from pathlib import Path
from typing import Any

event=ast.parse(Path('src/smi_ingestion/event_pages.py').read_text())
read=ast.parse(Path('src/smi_review/inbox_reads.py').read_text())
helpers=[node for node in event.body if isinstance(node, ast.FunctionDef) and node.name=='position_order']
merge=[node for node in read.body if isinstance(node, ast.ClassDef) and node.name=='Merge']
ns={'dataclass':dataclasses.dataclass,'field':dataclasses.field,'Any':Any,'_INFINITE':{'infinity':1,'-infinity':-1},'PAGE_ITEMS':25}
ns['codes']=type('Kinds',(),{'OWNER_KINDS':('task_completion','volume','controversy','engagement','semantic_shift')})
exec(compile(ast.Module(body=helpers+merge,type_ignores=[]),'<actual Merge class and position_order>','exec'),ns)
m=ns['Merge'](['start']*5)
for n,kind in enumerate(ns['codes'].OWNER_KINDS):
    identity=f'00000000-0000-0000-0000-{n+1:012d}'
    m.pages[kind]={'refs':[{'event_id':identity,'position':f'{n+1}|{identity}'}],'next_before':None}
m.close()
print('Chronological event order:', [kind for kind, ref in m.entries])
for n,line in enumerate(Path('docs/monitoring.md').read_text().splitlines(),1):
    if 'The inbox lists these notifications after' in line:
        print(f'docs/monitoring.md:{n}: '+line[line.index('The inbox lists'):])
PY
```

Literal output:

```text
Chronological event order: ['semantic_shift', 'engagement', 'controversy', 'volume', 'task_completion']
docs/monitoring.md:439: The inbox lists these notifications after the volume and the semantic notifications, with the label "X engagement alert".
docs/monitoring.md:564: The inbox lists these notifications after the engagement notifications, with the label "Semantic shift X alert".
```

The new docs test also misses these instances: `tests/test_s29_docs.py:test_e233_each_inbox_line_describes_n1_or_an_owner_method` searches its six named files, omitting `docs/monitoring.md`. The ordinary documentation checker passes:

```sh
PYTHONDONTWRITEBYTECODE=1 python tools/check_docs.py
```

```text
Documentation links, physical ERD coverage and instruction symlinks passed.
Documentation freshness passed.
```

