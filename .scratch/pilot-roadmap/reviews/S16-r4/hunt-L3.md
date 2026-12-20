# S16-R4-L3-1 — Save-conflict recovery stays enabled during an unknown command result

- Class: composition-order (C2.9: save-conflict recovery × uncertain activation/tick).
- Severity: MAJOR.
- Locations: `src/smi_review/static/client/discovery.mjs:222` (renders the conflict actions independently of `form.uncertain`); `src/smi_review/static/client/schedule-form.mjs:383` and `:389` (both recovery events start reads while uncertain).
- Expected: contract AC11 R3 says that while a command result is unknown, the screen offers only `discovery.command.checkSaved` and the exact resend; its successful check clears `uncertain` and applies R1. S16-G4 likewise requires only “check the saved state” plus the retained resend. The earlier save conflict must remain retained, but its recovery actions must not bypass that uncertain-command recovery.
- Actual: a save conflict is intentionally retained when the operator sends `activate`, `deactivate` or `tick`. If that command loses its response, `renderStatus` renders both the unknown-command controls and the enabled `loadCurrent`/`keepMine` buttons. Both buttons start another DR1 read. `loadCurrent` replaces the edited document and clears the conflict while the original command remains uncertain. The operator can therefore discard the conflict's unsaved edits through a recovery action which AC11 R3 says must not be offered in this state; this is not the check-saved path and it does not resolve the unknown result.
- Reachability: real user/network input, not synthetic damaged state. Start an ordinary offline schedule; edit the allowance; another tab moves the head; save gets the documented 409 conflict. Then activate or tick and lose that response. For deactivation, another tab first activates and the normal DR1 revalidation shows the live mode; deactivate and lose its response. No database tamper or unsupported input is needed. The probe uses the real API client, freshness controller, D1 module, translator and the repository DOM/clock fixtures over the same real-owner-shaped bodies used by `tests/client/discovery.test.mjs`.
- New evidence relative to decided findings: none of the decided/known claims covers conflict recovery composed with an uncertain later command. S16-R2-C2 concerns exact resending after edits; S16-R3-C1 concerns when the edited-since-send fact ends. This probe exercises enabled conflict controls in the actual mounted client while `uncertain` remains set.

Reproduction (source is read-only; script is under OUT):

```sh
node /Users/makinarocks/smi-h2/outputs/review/700055619f034636a857eefb634630e0/dispatches/S16-r4-review/L3-uncertain-recovery.mjs
```

Literal output:

```text
{"kind":"activate","recovery":"loadCurrent","enabled":true,"extraRead":1,"editedCap":60,"uncertain":"activate"}
{"kind":"activate","recovery":"keepMine","enabled":true,"extraRead":1,"editedCap":55,"uncertain":"activate"}
{"kind":"deactivate","recovery":"loadCurrent","enabled":true,"extraRead":1,"editedCap":60,"uncertain":"deactivate"}
{"kind":"deactivate","recovery":"keepMine","enabled":true,"extraRead":1,"editedCap":55,"uncertain":"deactivate"}
{"kind":"tick","recovery":"loadCurrent","enabled":true,"extraRead":1,"editedCap":60,"uncertain":"tick"}
{"kind":"tick","recovery":"keepMine","enabled":true,"extraRead":1,"editedCap":55,"uncertain":"tick"}
```

Every instance found: the two save-conflict actions (`loadCurrent`, `keepMine`) after each of `activate`, `deactivate` and `tick` becomes uncertain. `loadCurrent` changes the edited cap from 55 to the read's 60; `keepMine` keeps 55 but still exposes/executes the forbidden recovery and leaves the uncertainty unresolved. Both share the same independent rendering branch and reducer guards above. A new `save` clears the previous save conflict, so it does not leave this pair of controls.

Additional verification: `node --test tests/client/discovery.test.mjs` completed with 26 tests passed, 0 failed. Its existing E91/E108 lost-activation test starts without an existing conflict and therefore does not exercise this composition. Static tracing covered the schedule owner/allowance/runtime read changes and their existing callers against `git show b1220cd785d158629ebc7ef236ce2ce43a1cfae5:<path>`, plus tracked docs/roadmap searches for S16/D1, old schedule/save/activation flow prose and the documented bounds. No additional candidate is reported. No database test or full-suite rerun was performed. `git status --short` remained empty.
