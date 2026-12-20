# C2 — REAL, MINOR
own_repro: true

Requirement: contract S16-G5 / E103 keep a stored non-member zone (`Factory`, "saved through the owner `configure`") and accept a DC1 equal to it; P13 maps the retired settings item "IANA accounting timezone" to `discovery.form.timezone` (a select of `accounting_timezones`); AC11 "A field keeps its stored value until the user edits that field". Baseline schedule_views.py used a text input that showed the stored zone.
Producer: real. `configure` keeps the `ZoneInfo` rule (`python3 -c "import zoneinfo;print(zoneinfo.ZoneInfo('Factory'))"` -> `Factory`), and E103/E109 use this exact state. `Factory` is not in DR1 `accounting_timezones` (check: `False`).
Code: discovery.mjs:276-283 builds options only from `accounting_timezones`, then sets `input.value = 'Factory'`.
My probe (own HTML page, headless Chrome, real `mountDiscovery`, DR1 body from the owner read; control = same body with Asia/Seoul):
  chrome --headless --dump-dom file://.../voter-C2-claude-2/probe.html?case=factory|seoul
  RESULT {"case":"factory","stored":"Factory","value":"","selectedIndex":-1,"disabled":true,"options":597,"storedNameInPageText":true}
  RESULT {"case":"seoul","stored":"Asia/Seoul","value":"Asia/Seoul","selectedIndex":311,"disabled":true,"options":597,"storedNameInPageText":true}
So the settings form shows a blank, disabled timezone field for the stored legacy zone, and shows a member correctly.
Why MINOR: the problem is display only. The reducer keeps `Factory` (the hunter reports an unchanged save), and the page still names the zone in the allowance panel:
  <span data-discovery-value="allowance.accounting_timezone">Factory</span>
The input is rare legacy state.
Side note, not part of this vote: in this Chrome build the times showed "(Factory)" and not UTC. That is an E109 question that is separate from C2.
{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
