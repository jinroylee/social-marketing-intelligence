# C2 — REAL, MINOR
own_repro: true

Requirement: contract "Accounting time zones" keeps a stored zone that is not in ACCOUNTING_TIMEZONES ("A DC1 whose timezone equals the stored accounting timezone is accepted also when the stored name is not a member"); E103/E109 second case: stored zone `Factory` saved through owner `configure`. AC11 field round trip: "A field keeps its stored value until the user edits that field." P13: `discovery.form.timezone` (a select of `accounting_timezones`).
Code: discovery.mjs:276-283 builds options only from `accounting_timezones` (597, `Factory` absent), then sets `input.value = 'Factory'`; select also disabled at version >= 1.

My probe: headless Chrome loads voter-C2-claude-1/probe.html, which mounts the real discovery.mjs with the DR1 body of a real owner-configured `Factory` schedule (copied from the hunter's producer output; producer path is the contract's own E103/E109 setup).
Command: Google Chrome --headless --allow-file-access-from-files --virtual-time-budget=2000 --dump-dom file://.../voter-C2-claude-1/probe.html
Output:
{"stored":"Factory","selectValue":"","selectedIndex":-1,"options":597,"disabled":true,"edited":"Factory","dirty":false,"factoryCountInPageText":5}

Conclusion: reducer state keeps `Factory` (edited = Factory, not dirty, so a DC1 save would still send `Factory` and E103 holds). Only the display is wrong: the settings field shows blank and disabled for a valid, contract-retained stored value. The name still shows elsewhere (allowance panel `allowance.accounting_timezone` = Factory), which limits impact. Severity MINOR: rare legacy state, display-only, no data loss and no wrong command. The literal P13 text ("a select of accounting_timezones") does not require a blank field for a retained value; the field round-trip intent points to showing the stored value (for example one extra option for the stored name).
{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
