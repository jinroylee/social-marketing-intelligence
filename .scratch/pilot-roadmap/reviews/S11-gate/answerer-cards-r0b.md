## S11-G9 — Offline schedules and a changed policy or capability
Situation: an offline (non-live) schedule records no route authority; each tick takes the current offline route. If the operator changes the selection policy between two ticks, the next task gets the new policy with no activation.
Requirement: "new versions require new approval/activation as material."
Options: (a) offline ticks take the current configuration; each task pins what it got; only live schedules record and compare; (b) offline schedules also record the policy and capability, and a change needs a new operator activation.
Proposal: coordinator (a): offline schedules have no activation step today, and each task still pins its versions.
Earlier decision: S11-Q3.
Checked facts: schedule route authority exists only for live (src/smi_tasks/schedules/__init__.py:111-120); each tick calls the current route (src/smi_tasks/store.py:207 `self.route.snapshot()`).

## S11-G10 — Live schedule activated before S11, then a selection policy is added
Situation: an old live schedule has authority with no capability pin and no policy. After the upgrade the operator configures a selection policy.
Options: (a) the old schedule continues in source order with no policy until the operator activates it again; the new activation pins the policy; (b) its next tick is refused (route configuration changed) until re-activation; (c) its next task silently uses the new policy.
Proposal: coordinator (a): old work continues (S11-Q3) and no new selection runs without activation.
Earlier decision: S11-Q3.

## S11-G13 — Discovery history and a changed selection
Situation: history can skip a retrieval when the same query was retrieved before with fresh results. Its comparison has no selection policy and no capability pin, so a task with a new policy can be skipped although its top results would differ.
Options: (a) history compares the selection policy and the capability pin too; a change gives a new retrieval (after the upgrade, the first task of each query retrieves once); (b) history ignores them.
Proposal: coordinator (a): selection is versioned and material.
Earlier decision: S11-Q3.
Checked facts: history compares manifest hash, route version, mapper, processing revision, limits and input only (src/smi_tasks/discovery/history.py:64-66).

## S11-G14 — Capability changes in the middle of a task
Situation: the spec covers a change "before dispatch". A live task can already have a paid provider request waiting, or an offline run can be half done, when the installed capability changes.
Requirement: "Changed capability before dispatch blocks/reviews scope; it cannot silently select fallback."
Options: (a) the check runs only before the first dispatch; a task with a dispatched request or a started run finishes under its pinned capability; (b) every resume checks again, and a change fails the task (a paid request result is given up).
Proposal: coordinator (a).
Earlier decision: S11-Q3.
