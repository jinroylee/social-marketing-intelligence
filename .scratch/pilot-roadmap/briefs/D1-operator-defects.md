# D1 — Four defects that an operator meets in the local setup

Status: plan. Source: the demo run of 2026-12-29 (offline data, a fresh local database). The owner saw this list in the architecture page. The build comes after S28, M2 and L1; the final S25 browser check comes after D1.

## Facts (observed)
1. After the documented setup (`smi-ingest migrate`), `/learning` and the campaign planning screen answer HTTP 503, because the quality-review tables do not exist. A separate migration call creates them. The setup guide does not name that step.
2. `smi-ingest --config <file> submit-campaign-task --offline-manifest <manifest>` fails with `incompatible_route_mode` when the configuration has a simulated keyword route. The same command without `--config` works.
3. The bundled keyword corpus has dates of October 2026. A schedule with a 7-day lookback finds no post, so the documented walkthrough shows an empty discovery.
4. `/schedules`: a label says "Day start (UTC)" and its value is marked `Asia/Seoul`. One runtime line repeats for each stopped instance.

## Requirements
- R1: after the one documented setup procedure, each screen that the guide names answers without 503.
- R2: the command of fact 2 works, or it refuses with a reason that names the correct command. No route mode check becomes weaker for a live route.
- R3: the documented walkthrough shows a result on each date, with no false publication date.
- R4: the label states the time zone of its value. Stopped instances do not repeat equal lines, and no instance state is hidden.

## Out of scope
The other items of the demo list (layout, separators, long lists): a separate interface ticket. No new feature.
