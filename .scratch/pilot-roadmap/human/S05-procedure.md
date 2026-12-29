# S05 operator procedure: bounded live probes

Assembled on 2026-12-29 at commit `8cc7898d` (branch `coord/pilot-roadmap`). The writer read the tracked documents, the code and the `--help` output. The writer ran no step of this procedure and made no live call. Each command and each key has its source (`file:line`, or "from --help"). Where a source gives no step, the text says **NOT DOCUMENTED**.

Spec: `implementation-roadmap/specs/05-live-feasibility-probes.md`. Configuration example: `.scratch/pilot-roadmap/human/pilot-live.example.toml`.

Words in this procedure:

- A **probe** is a small, bounded live call that shows if a capability works.
- A **route** is one configured connection to an external service (the model, X, Bright Data, email).
- A **gate** is a true/false key that permits a route to make a live call.
- A **cost scope** is the accounting record for one service, one currency and one period. A **ceiling** is the maximum amount that a scope can commit. An **allowance** is the part of the ceiling that is still available.
- A **commitment** (a liability) is an amount that the system holds for a call whose final charge is not known.
- The **configuration digest** is the hash of the effective settings without the secrets. Readiness prints it.
- **Bright Data** is a commercial data-collection provider. Its keyword route finds one TikTok post for one search keyword.
- **X recent search** is the X API endpoint that returns posts of the last seven days for a query.
- A **window** is one collection interval of an X topic. A window is **saturated** when X reports a next page (`next_token`) that the route did not collect.
- A **cushion** (cushion compact) is a foundation makeup product. The keywords and the topic are names of Korean cosmetics brands and of this product type.

## 0. Coordinator decisions and the operator tool (2026-12-29)

The operator tool `~/smi-pilot/s05` (outside the repository) wraps the commands of sections 4 to 9. `~/smi-pilot/s05 help` lists them. Each live call is one command that asks for `yes`. The coordinator rehearsed each offline command with dummy secrets on the database `smi_pilot_rehearsal`; a rehearsal refuses each live command. No live call was made. The sections below stay the reference for what to record and when to stop.

| Question | Decision |
| --- | --- |
| Q1 email | Yes (owner, 2026-12-29): the product channel can send at most 3 messages about synthetic tasks to the owner's own mailbox |
| Q2 ceiling | Model USD 5, Bright Data USD 1, X USD 2: USD 8 of the granted USD 25 |
| Q3 model | Criteria interpretation on a brief of the operator's own prose |
| Q4 Bright Data attempts | `offline.limits.max_requests = 10` for one task; at most 40 HTTP requests for the row (the tool counts them) |
| Q5 proposals | Subject `product:cushion-foundation`; window 2026-01-01 to 2026-12-29; route version `s05-brightdata-keyword-v1`; process, retain and display `true` (owner, 2026-12-29: only in the local database; the same holds for the X posts). Follower counts: "not observed in S05" |
| Q6 X | Cadence 60 minutes, window 120 minutes, 50 records, 24 hours retention; the first window ended about 10 hours before the start, thus about 11 windows are due at once and the last one or two follow in real time. The writer's counting rule applies. Report the ages of the past and the real-time windows separately |
| Q7 port | 8782 |
| Q8 records | `~/smi-pilot/records/` |
| Q9 database | `database.url_env = "SMI_PILOT_DATABASE_URL"`. The tool sets it to the local database `smi_pilot`. `SMI_DATABASE_URL` in `.env` is not used. In step X2 the Python script reads the same name |
| Q10 counts endpoint | "Unknown, not probed" is acceptable |
| Q11 stale lines | A writer corrects them with the S05 documents |

Rates in the real file, from public price pages on 2026-12-29; the operator compares them with the account pages: model USD 0.75, 0.075 and 4.50 for one million input, cached and output tokens (weights 1, 0.1, 6; unit rate 0.00000075); Bright Data USD 1.50 for 1,000 records; X USD 0.005 for one post read.

## 1. Purpose

This procedure gives the operator the exact steps for the four capability rows of S05: email, model, Bright Data keyword and X recent. Each row ends with one record. A row that is `refused` or `blocked` is a valid recorded outcome (spec line 51). A successful HTTP response is not permission, final billing, usefulness or delivery (spec line 47).

## 2. Authorization

| Item | Value | Source |
| --- | --- | --- |
| Who grants | The product owner (decision U1) | `implementation-roadmap/implementation-sequence.md:117` |
| Grant | Granted on 2026-12-29, choice "Grant these caps (Recommended)" | `.scratch/pilot-roadmap/reviews/U1-grant-2026-12-29.md` |
| Operator | The product owner. The operator starts each live command by hand | grant record, conditions |
| Env file | `.env` in the repository root. Commands get it through `uv run --env-file .env` | grant record; `docs/user-guide.md:54` |
| Real configuration file | `~/smi-pilot/pilot.toml`, outside the repository | coordinator, 2026-12-29 |

Granted caps, as parameters. Use these names in the records.

| Parameter | Value | Meaning |
| --- | --- | --- |
| `CAP_EMAIL_MESSAGES` | 3 | Test messages to the operator's own mailbox. No product notification |
| `CAP_MODEL_REQUESTS` | 10 | Requests to OpenAI Responses, model `gpt-5.4-mini-2026-03-17` |
| `CAP_BD_KEYWORDS` | 10 | Keywords, one task each. The route returns at most one post for each task |
| `CAP_X_TOPICS` | 1 | Topics |
| `CAP_X_WINDOWS` | 12 | Polling windows. Then a recorded deactivation |
| `CEILING_TOTAL_USD` | 25 | One spending ceiling for the metered calls. Fixed subscriptions are separate |

The product has a ceiling for each cost scope and no ceiling across scopes (`docs/costs.md:11`). Thus the operator divides the total: `CEILING_MODEL_USD + CEILING_BD_USD + CEILING_X_USD <= 25` (open question Q2).

### What a model or an agent must not do

- Do not start a live command. Only the operator starts it, by hand.
- Do not open, print or search `.env`, `.env.*` or another secret file. Do not print the value of an environment variable.
- Do not write the mail address, a secret or a database URL into a file of the repository.
- Do not change a gate, a ceiling, a scope or a binding.
- Do not send a request again after an unknown or lost reply.
- Do not add `polling` or `tasks` to `runtime.components` of the probe file.
- Do not report a row as `passed` without the operator's record.

## 3. Values the operator must supply

Given values:

| Value | Given |
| --- | --- |
| Bright Data keywords, in this order | 1 `エイプリルスキン`; 2 `ヒーロークッション`; 3 `ティルティル`; 4 `ティルティル クッション`; 5 `クリオ キルカバー`; 6 `ヘラ ブラッククッション`; 7 `韓国コスメ クッションファンデ`; 8 `クッションファンデ 崩れない`; 9 `쿠션 파운데이션`; 10 `에이프릴스킨` |
| X topic query | `ティルティル クッション` |
| SMTP | host `smtp.gmail.com`, port `587`, security `starttls`. The sender, the user name and the recipient are one mailbox |
| Variable names | `SMI_DATABASE_URL`, `LLM_API_KEY`, `BRIGHTDATA_API_TOKEN`, `X_BEARER_TOKEN`, `SMTP_PASSWORD` |
| Model | `gpt-5.4-mini-2026-03-17`. The code does not read `LLM_MODEL` or `LLM_ENDPOINT` at this commit |

Values that are still necessary. Write them only into `~/smi-pilot/pilot.toml` or into the commands.

| Placeholder | Rule | Where the operator finds it | Source of the rule |
| --- | --- | --- | --- |
| `<SENDER_ADDRESS>`, `<SMTP_USERNAME>`, `<RECIPIENT_ADDRESS>` | The operator's mailbox. Never in the repository | `~/smi-pilot/NOTES.md` | grant record |
| `<REVIEW_PORT>` | Integer 0–65535. Not 8765 (reserved) | A free local port that the coordinator names (Q7) | `docs/development.md:334` |
| `<EVIDENCE_DIR>` | Absolute path. Paths resolve relative to the configuration file | Operator choice, for example below `~/smi-pilot/` | `docs/development.md:271` |
| `<PERIOD_START>`, `<PERIOD_END>` | Timezone-aware times. The period must contain each probe time | Operator choice | `docs/development.md:333`; `src/smi_review/configuration/readiness.py:120-122` |
| `<MODEL_SCOPE_ID>`, `<BD_SCOPE_ID>`, `<X_SCOPE_ID>` | A new identifier for each scope. A changed rate needs a new identifier | Operator choice | `docs/user-guide.md:1317` |
| `<MODEL_RATE_VERSION>`, `<BD_RATE_VERSION>`, `<X_RATE_VERSION>` | A label for the price list that the operator read, for example with its date | Operator choice | `docs/development.md:333` |
| `<MODEL_INPUT_WEIGHT>`, `<MODEL_CACHED_WEIGHT>`, `<MODEL_OUTPUT_WEIGHT>` | Exact decimal text, more than 0 and at most 1000. The cache-write weight is equal to the input weight | The price list of the model provider for this model, standard tier: the ratio of the prices for uncached input, cached input and output | `docs/costs.md:261`; `docs/user-guide.md:1592-1593`; `src/smi_campaigns/responses/__init__.py:62-73` |
| `<MODEL_UNIT_RATE>` | USD for one weighted token. Exact text, no float | The same price list: the price of the token type that has the weight 1 | `docs/development.md:333` |
| `<MODEL_MAX_OUTPUT_TOKENS>` | Integer 1–10000 | Operator choice. A smaller value makes the reservation smaller | `docs/user-guide.md:1592` |
| `<MODEL_MAX_REQUEST_BYTES>`, `<MODEL_MAX_RESPONSE_BYTES>` | Integers, at most 1000000 | Operator choice | `src/smi_campaigns/responses/__init__.py:62-63` |
| `<MODEL_TIMEOUT_SECONDS>` | Integer, at most 30 | Operator choice | `src/smi_campaigns/responses/__init__.py:63` |
| `<BD_UNIT_RATE>` | USD for one declared record. One unit for each HTTP attempt | The Bright Data account: the price of one record of the TikTok posts dataset `gd_lu702nij2f790tmv9h` | `docs/source-integrations.md:103-172`; `docs/user-guide.md:1428` |
| `<X_UNIT_RATE>` | USD for one declared post. Ten units for each attempt | The X developer account, or the X pricing page (price of one post read) | `docs/source-integrations.md:219`; `docs/user-guide.md:1308-1315` |
| `CEILING_MODEL_USD`, `CEILING_BD_USD`, `CEILING_X_USD` | The sum is at most 25 | Step C1 | this procedure |
| `<BD_POLICY_CONTEXT_ID>` and the three policy booleans | The source permission of the live manifest | Owner decision (Q5) | `src/smi_tasks/contracts.py:96-110` |
| `<LIVE_ROUTE_VERSION>` | Non-blank label, at most 100 characters | Operator choice (Q5). No document gives the value for the live route | `src/smi_tasks/contracts.py:55-76` |
| `<SUBJECT_ID>`, `<PUBLISHED_FROM>`, `<PUBLISHED_BEFORE>` for each keyword | 1–30 subjects. Timezone-aware bounds, at most 366 days | Owner decision (Q5) | `docs/user-guide.md:747` |
| `<X_TOPIC_KEY>` | 1–80 lowercase letters, digits, `_` or `-` | Operator choice | `docs/monitoring.md:71` |
| `<X_CADENCE_MINUTES>`, `<X_WINDOW_MINUTES>`, `<X_MAX_RECORDS>`, `<X_RETENTION_HOURS>` | 1–1440; 1–10080; 1–100; 1–720 | Owner decision (Q6). The form defaults are 60, 120, 50, 24 | `docs/user-guide.md:944-949`; `docs/development.md:348` |
| `<X_POLICY_CONTEXT_ID>` and the policy values | The X source permission | Owner decision (Q6) | `docs/user-guide.md:919-927` |

## 4. Preflight (no external call)

The command prefix has three documented parts: `uv run --env-file .env` (`docs/user-guide.md:54`, `:1609`), `--locked` (`docs/user-guide.md:117`) and `--config PATH` before the subcommand (`docs/user-guide.md:117`). No document shows the three parts in one line. Step P8 proves the combination without an external call.

**P1.** Open a terminal in the repository root. Run `git rev-parse --short HEAD`. Write the commit into the record header.

**P2.** Make the separate database `smi_pilot`. Make sure that the value of `SMI_DATABASE_URL` in `.env` names `smi_pilot` and not a build database. **NOT DOCUMENTED: the command that makes a second database.** The Compose file makes only the database `smi` (`docs/user-guide.md:58`). **NOT DOCUMENTED: a check of the database name that does not show the URL.**

**P3.** Copy `.scratch/pilot-roadmap/human/pilot-live.example.toml` to `~/smi-pilot/pilot.toml`. Replace each placeholder. Keep each gate `false`.

**P4.** Read the readiness. This command needs no database while each route is disabled (`docs/development.md:265`).

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml readiness
```

Source: `docs/user-guide.md:1299`; `src/smi_ingestion/cli.py:209-211`. Check these items:

- The reply has `configuration_digest`, `routes` and `runtime` (`src/smi_review/configuration/readiness.py:139`).
- No route has `missing_secret:NAME` or `invalid_secret:NAME` in `missing_prerequisites`. This is the check that each declared variable is present. It shows the name and never the value (`docs/development.md:433`; `src/smi_review/configuration/credentials.py:8-20`). The five names are `SMI_DATABASE_URL`, `SMTP_PASSWORD`, `LLM_API_KEY`, `BRIGHTDATA_API_TOKEN` and `X_BEARER_TOKEN`.
- Each route has `"state": "disabled"` and, for provider mode, `"live_acceptance": "unverified"`.
- A load error names a key and a fixed reason. Correct the file and do this step again.

A ready route, later in a row, has `"enabled": true`, `"state": "local_prerequisites_satisfied"` and `"missing_prerequisites": []` (`src/smi_review/configuration/readiness.py:131-136`; `docs/source-integrations.md:51`). `live_acceptance` stays `unverified`. There is no global ready flag (`docs/development.md:267`).

**P5.** Migrate the probe database.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml migrate
```

Source: `docs/user-guide.md:117`, `:1298`.

**P6.** Start one record for each row from section 10. Write the operator, the authorization, the caps and the digest of step P4.

**P7.** Register the catalog that `local.catalog_id` names. (A catalog is the local list of brands and products.)

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml register-catalog examples/catalogs/beauty-v1.json --actor local-marketer
```

Source: `docs/user-guide.md:405`; `src/smi_ingestion/cli.py:64-66`.

**P8.** Rehearse the task journey with the synthetic example. It makes no external call and no charge (`docs/user-guide.md:1368`). It proves that the commands work with `--env-file` and `--config`.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml save-proposal examples/synthetic/keyword-discovery-proposal.json --offline-manifest examples/synthetic/keyword-discovery-manifest.json --offline-route-version offline-keyword-v1 --request-id s05-rehearsal-proposal-1 --actor local-assistant
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml inspect-proposal PROPOSAL_ID --actor local-marketer
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml approve-proposal PROPOSAL_ID --scope-digest SCOPE_DIGEST --request-id s05-rehearsal-approval-1 --approve-exact-scope --actor local-marketer
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml submit-approved-task PROPOSAL_ID --approval-id APPROVAL_ID --scope-digest SCOPE_DIGEST --request-id s05-rehearsal-task-1 --actor local-assistant
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml run-offline-task TASK_ID --worker-id local-offline-task-worker
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml inspect-task TASK_ID --actor local-marketer
```

Source: `docs/user-guide.md:735-738`, `:754-756`. `run-offline-task` never has a live gate (`docs/development.md:449`). The request IDs are operator text. The result is a task with an outcome (`docs/user-guide.md:780`). **Not verified:** the documents show these commands without `--config`. The code replaces a default actor with `local.actor_id` when `--config` is present and `--actor` is absent (`src/smi_review/configuration/entrypoints.py:63-74`, `:107-108`). Thus each command above gives `--actor` explicitly. If a command of this step fails, stop and tell the coordinator. Do not start row 3 before this step passes.

**P9.** If a preflight step fails, stop. Do not start a row.

## 5. Cost setup (before a live route)

Email starts no cost operation (`docs/costs.md:318`). The three other rows need this setup. Each command needs `--config` and uses the human of `local.actor_id` (`docs/user-guide.md:1317`). A failure exits 1. A parse error exits 2 (`docs/user-guide.md:1323`).

**C1.** Divide the total. Write `CEILING_MODEL_USD`, `CEILING_BD_USD` and `CEILING_X_USD` into the records. Their sum is at most 25. Use these bounds of the commitments:

- Model: one request reserves `max_input_tokens × max(input, cached, cache-write weight) + max_output_tokens × output_weight` weighted tokens (`docs/costs.md:275`). The amount is that number × `<MODEL_UNIT_RATE>`. `CEILING_MODEL_USD` must cover one full reservation, else readiness gives `cost_allowance_exhausted` (`src/smi_review/configuration/readiness.py:116-119`).
- Bright Data: one unit × `<BD_UNIT_RATE>` for each HTTP attempt. One task makes one attempt or more (`docs/user-guide.md:1626`).
- X: ten units × `<X_UNIT_RATE>` for each attempt, at most 12 attempts (`docs/costs.md:322-330`).

A ceiling limits the commitments that the system records at the operator's rates. It is not the provider invoice (`docs/costs.md:259`).

**C2.** Apply the three scopes, in this order.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml configure-cost-scope --section MODEL
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml configure-cost-scope --section BRIGHTDATA
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml configure-cost-scope --section X
```

Source: `docs/user-guide.md:1300`, `:1315`; `src/smi_review/configuration/operator.py:86-114`. A scope is immutable. A repeat with a changed definition gives `cost_scope_conflict` (`implementation-roadmap/specs/03-operator-commands.md:32`).

**C3.** Bind the two source routes. The model needs no binding (`docs/user-guide.md:1306`).

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml bind-cost-route --adapter brightdata-tiktok-keyword --scope-id <BD_SCOPE_ID> --max-units 1
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml bind-cost-route --adapter x-recent-search --scope-id <X_SCOPE_ID> --max-units 10
```

Source: `docs/user-guide.md:1315`, `:1428`; `src/smi_costs/store.py:59-64`. The reply is `{"status": "bound", "max_units": ...}`. Another unit number, or a scope with another provider, service, unit or basis, gives `unsupported_cost_route_contract`. A binding is immutable.

**C4.** Set each ceiling in the paused state. A row removes the pause at its start and sets it again at its cleanup.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml set-cost-ceiling --scope-id <MODEL_SCOPE_ID> --amount CEILING_MODEL_USD --currency USD --period-start <PERIOD_START> --period-end <PERIOD_END> --paused
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml set-cost-ceiling --scope-id <BD_SCOPE_ID> --amount CEILING_BD_USD --currency USD --period-start <PERIOD_START> --period-end <PERIOD_END> --paused
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml set-cost-ceiling --scope-id <X_SCOPE_ID> --amount CEILING_X_USD --currency USD --period-start <PERIOD_START> --period-end <PERIOD_END> --paused
```

Source: `docs/user-guide.md:1301`, `:1319`. The command needs each amount, currency and period field and exactly one of `--paused` and `--no-paused`.

**C5.** Read each allowance. Write the reply into the record.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml read-allowance --scope-id <MODEL_SCOPE_ID>
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml read-allowance --scope-id <BD_SCOPE_ID>
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml read-allowance --scope-id <X_SCOPE_ID>
```

Source: `docs/user-guide.md:1302`. The reply has `"status": "allowance"` and `blocked_reason` (`src/smi_review/configuration/operator.py:57-61`, `:127-171`). At this step `blocked_reason` is `cost_scope_paused`.

What the system refuses when a part is missing:

| Missing part | Result | Source |
| --- | --- | --- |
| Scope not applied (step C2) | Readiness: `cost_scope_missing` | `docs/user-guide.md:1306` |
| Binding (step C3) | Readiness: `cost_route_binding_missing`. `run-x-due`: `waiting` with `live_x_cost_configuration_required`. Live keyword worker: it waits before HTTP with `live_discovery_cost_configuration_required` | `readiness.py:90-94`; `src/smi_monitoring/polling/store.py:416-418`; `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:88` |
| Ceiling (step C4) | `cost_control_missing` | `docs/costs.md:144-150` |
| Ceiling paused | `cost_scope_paused` | `docs/costs.md:144-150` |
| Allowance smaller than one attempt | `cost_allowance_exhausted` | `docs/costs.md:144-150`; `readiness.py:116-119` |
| Time outside the period | `cost_accounting_period_inactive`; readiness: `cost_period_inactive` | `docs/costs.md:144-150`; `readiness.py:120-122` |
| Scope with a wrong provider, service, unit or basis | Readiness: `cost_scope_contract_mismatch` or `cost_scope_basis_mismatch` | `readiness.py:102-112` |

## 6. Row 1: email (no charge)

**Preconditions.** Steps P1 to P8 passed. Step P4 shows no `missing_secret:SMTP_PASSWORD`. The owner answered question Q1.

**Transport (S05-A05).** SMTP submission through the operator's mailbox (`implementation-roadmap/implementation-sequence.md:123`). The adapter uses the Python socket and TLS libraries, checks the certificate and the host name, and sends no credential over an unprotected connection (`docs/adr/0030-source-free-external-notifications.md`, Decision; `src/smi_notifications/transport.py:15-21`). It uses `AUTH PLAIN` or `AUTH LOGIN` only (`src/smi_notifications/transport.py:196-198`).

**NOT DOCUMENTED: a command that sends a test message.** The only shipped send path is the product email channel. It sends the product template `source-free-outcome-v1` for one inbox event (`src/smi_notifications/AGENTS.md:11`; `docs/user-guide.md:325-331`). The grant says "3 test messages ... no product notification", and the spec says "no product send". Thus:

- If the owner does not accept the product channel as the probe (Q1), do step E1 only. Record the row as `blocked` with the reason "no shipped test-send path". This is a valid outcome.
- If the owner accepts it, do steps E1 to E12. Each message goes only to the operator's own mailbox. It holds a fixed text, a time and one link. It holds no source text (`docs/adr/0030-source-free-external-notifications.md`, Decision).

**E1.** Write the owner's answer to Q1 into the record. If the answer is "no", write the outcome `blocked` and go to row 2.

**E2.** Read `[notifications.email]` in `~/smi-pilot/pilot.toml`. Make sure of these values: host `smtp.gmail.com`, port `587`, security `starttls`, `max_attempts = 1`, `max_reissues = 0`, `batch_size = 1`, and one mailbox for the sender, the user name and the recipient. Make sure that `routes.email` has no `scope_id` (`docs/development.md:341`).

**E3.** In `~/smi-pilot/pilot.toml`, set `routes.email.enabled = true` and `routes.email.operation_authorized = true` (`docs/development.md:341`).

**E4.** Run the readiness command of step P4. Make sure that `routes.email` has `"state": "local_prerequisites_satisfied"`. Write the new `configuration_digest` into the record.

**E5.** Start the review server. Keep it in its own terminal.

```bash
uv run --env-file .env --locked smi-review --config ~/smi-pilot/pilot.toml
```

Source: `docs/user-guide.md:1303`; options from `--help`. The server opens no connection to a mail server (`src/smi_review/AGENTS.md`, `inbox_reads`).

**E6.** Open `http://127.0.0.1:<REVIEW_PORT>/inbox`. Select **Activate the email channel** (`docs/user-guide.md:206`). The channel state becomes `active`. An event at or before the activation time gets no email. If the state is `blocked`, write the reason (`docs/user-guide.md:217-222`) and stop the row.

**E7.** Make one inbox event after the activation. The documented source of an event is a task that finishes (`docs/user-guide.md:327`). Do the six commands of step P8 again with new request IDs (for example `s05-email-1-proposal`, `s05-email-1-approval`, `s05-email-1-task`). This makes no external call.

**E8.** Read the inbox. Write the `EVENT_ID` into the record.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml list-inbox --actor local-marketer
```

Source: `docs/user-guide.md:795`.

**E9.** Send. This is the live step. With `batch_size = 1`, one tick makes at most one attempt (`docs/development.md:400`).

```bash
uv run --env-file .env --locked smi-runtime tick --config ~/smi-pilot/pilot.toml
```

Source: `docs/user-guide.md:121`, `:327`; usage `smi-runtime {run,tick,health} --config PATH` from `--help`.

**E10.** Read the delivery. Use the event view of `/inbox`, or this read:

```bash
curl -s http://127.0.0.1:<REVIEW_PORT>/api/v1/inbox/EVENT_ID
```

Source: `docs/local-review.md:392` (NR2). The form of the local `curl` call is from `docs/local-review.md:690-693`. Copy these fields of the delivery: `delivery_id`, `state`, `reason`, `message_id`, `attempt_count`, and for each attempt `number`, `state`, `code`, `reply_code`, `prepared_at`, `dispatched_at`, `finished_at` (`src/smi_notifications/store.py:568-576`).

**E11.** Open the mailbox. Make sure that the message arrived. Compare its `Message-ID` header with the `message_id` of step E10. Write "equal", "changed by the mail server" or "message not found".

**E12.** Cleanup. Select **Disable the email channel** in `/inbox` (`docs/user-guide.md:269`). Stop the server. Set `routes.email.enabled = false` and `routes.email.operation_authorized = false`. Run the readiness command and make sure that the state is `disabled`.

**Stop condition.** One attempt with a dispatch counts as one message. Stop at `CAP_EMAIL_MESSAGES` (3). One `accepted` message is sufficient for the row. Do steps E7 to E11 again only to record a second or third case. Stop immediately when a state is `uncertain`.

**Acceptance-reply semantics to record (S05-A05).**

- `accepted` means that the server gave a 2xx reply after the message content (`src/smi_notifications/transport.py:177`). It is not proof of receipt (`docs/adr/0030-source-free-external-notifications.md`, Consequences).
- A failure before the content is certain. The delivery is `failed` with a reason such as `connection_failed`, `tls_failed`, `authentication_refused`, `sender_refused` or `recipient_refused` (`docs/user-guide.md:245-261`). The record names the point and the reply code.
- **Unknown or lost reply.** When the connection ends after the content and before the reply, the state is `uncertain` with `acceptance_unknown` (`docs/user-guide.md:265`). The system does not send again. Do not send again. Do not select **Send again**. Record the delivery ID and the Message-ID as an unresolved portion, and look in the mailbox one time.

**Message-ID handling to record (S05-A05).** The system derives the Message-ID from the delivery key: `<sha256 of the key>@<domain of the sender>` (`src/smi_notifications/contracts.py:61-70`). Each attempt of one delivery sends equal bytes. A person's **Send again** makes a new delivery with a new Message-ID and a `References` header that names the first one (`src/smi_notifications/template.py:74-75`; `docs/user-guide.md:267`). With `max_reissues = 0`, this control does not show.

**What to copy into the record.** Channel version and activation time; `EVENT_ID`; `delivery_id`; `message_id`; each attempt with `reply_code` and the three times; the digest of step E4; billing basis "no cost operation (`docs/costs.md:318`); mailbox-provider limits not measured"; the result of step E11.

## 7. Row 2: model

**Preconditions.** Steps P1 to P8 and C1 to C5 passed. The catalog of step P7 is registered. The weights, the rate and the bounds of the model are in `~/smi-pilot/pilot.toml`. The owner answered question Q3.

One model request is one criteria interpretation: the model reads the operator's prose in a campaign brief and proposes criteria. (A campaign brief is the input record that a marketer writes to start campaign planning.) This journey sends only the operator's own prose. The transport sends one `POST /v1/responses` to `api.openai.com`, with a strict schema, `store=false` and no retry (`docs/user-guide.md:1597`; `src/smi_campaigns/responses/http.py:39`, `:53`).

**M1.** Run the readiness command of step P4. Write the digest into the record.

**M2.** Remove the pause of the model ceiling.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml set-cost-ceiling --scope-id <MODEL_SCOPE_ID> --amount CEILING_MODEL_USD --currency USD --period-start <PERIOD_START> --period-end <PERIOD_END> --no-paused
```

Source: `docs/user-guide.md:1301`.

**M3.** Read the model allowance with the command of step C5. Make sure that `blocked_reason` is empty and that the available amount covers one reservation (step C1).

**M4.** In `~/smi-pilot/pilot.toml`, set `routes.model.enabled = true`.

**M5.** Run the readiness command. Make sure that `routes.model` has `"state": "local_prerequisites_satisfied"`. Possible blockers: `catalog_not_registered`, `model_contract_required`, `cost_scope_missing`, `cost_scope_contract_mismatch`, `cost_scope_basis_mismatch`, `cost_allowance_exhausted`, `cost_period_inactive` (`src/smi_review/configuration/readiness.py:67-122`). Write the new digest into the record.

**M6.** Start the review server with the command of step E5.

**M7.** Open `http://127.0.0.1:<REVIEW_PORT>/?view=new-brief`. Make a brief. Write a short original prose text (the brief needs a nonempty `original_input`). Select **Save the brief** (`docs/user-guide.md:576-578`, `:1550`). Write `campaign_id`, `brief_id` and the brief version into the record. This step makes no model call.

**M8.** Open the interpretation screen of the brief (`view=interpretation`, `docs/user-guide.md:588`). Write the time from a clock. Select **Interpret the natural-language criteria**. This sends `POST /api/v1/campaigns/{campaign_id}/interpretations` (R3) and one provider request (`docs/user-guide.md:1565`). Write the time when the result shows. **NOT DOCUMENTED: a product record of the latency.** The two clock times are the only latency measure.

**M9.** Copy the result: `interpretation_id`, the outcome, the model, the method (`campaign-criteria-responses-v1`), the schema (`campaign-generated-criteria-v1`), the usage and the `operation_id` (`docs/user-guide.md:1565`; `docs/campaigns.md:381-437`). For schema adherence, write the outcome class: success, invalid, refused, incomplete or blocked.

**M10.** Read the cost operations of the model scope. Count them. The count is the number of requests.

```bash
curl -s "http://127.0.0.1:<REVIEW_PORT>/api/v1/spending/operations?scope=<MODEL_SCOPE_ID>"
```

Source: `docs/local-review.md:366` (SR2). The screen is `/costs` (`src/smi_review/AGENTS.md`, S1). Copy for each operation its ID, its state, the reserved amount and the reported token counts (input, output, total, cache-read, cache-write, reasoning; `docs/costs.md:252-257`).

**M11.** Do steps M8 to M10 again for the next request. **NOT DOCUMENTED: whether a second request on the same brief version sends a new provider request.** After each request, make sure with step M10 that the count increased by exactly one. If the count did not increase, write that, and do not try a third time on that brief.

**M12.** Cleanup. Stop the server. Set `routes.model.enabled = false`. Set the ceiling to the paused state with the command of step C4. Read the allowance with the command of step C5 and copy the reply.

**Stop condition.** Stop when the count of step M10 is `CAP_MODEL_REQUESTS` (10). Stop earlier when an operation is uncertain, when a meter failure shows, or when `cost_allowance_exhausted` shows.

**Unknown or lost reply.** An HTTP error, a redirect, a timeout or a lost response keeps the uncertain consumption. There is no automatic zero and no retry (`docs/costs.md:277`). A retry with the same request keeps the blocked, invalid or uncertain outcome without another dispatch (`docs/user-guide.md:1567`). Record the `operation_id` and the reserved amount as a liability. Do not start another request for the same purpose. Pause the ceiling (step M12).

**What to copy into the record.** The digest of step M5; for each request the `interpretation_id`, the `operation_id`, the outcome class and the two clock times; the usage counts; the allowance before and after; billing basis "provider-reported token counts at operator rates; `commercial_charge` unknown; not an invoice (`docs/costs.md:259`)"; each unsettled operation as an unresolved portion. **Reconciliation** of an open commitment is a Python operation (`reconcile_usage`, `docs/user-guide.md:1410-1417`). There is no CLI for it. If the operator does not do it, write "billing basis unknown for operation X" (S05-A04).

## 8. Row 3: Bright Data keyword

**Preconditions.** Steps P1 to P8 and C1 to C5 passed. Step P8 passed with `--config`. The owner answered questions Q4 and Q5. Step P4 shows no `missing_secret:BRIGHTDATA_API_TOKEN`.

Facts of the route. One task sends one keyword and gets at most one post (`docs/source-integrations.md:103-172`). One command invocation makes at most one HTTP request. A reply 202 means that Bright Data prepares a snapshot (a stored result that the worker gets later). Then the task is `provider_pending`, and a later invocation makes a progress request or a download request. Each of these requests has its own one-unit commitment (`docs/user-guide.md:1626`, `:790`). A post is published locally only when its caption contains each term of the keyword and its creation time is in the approved window (`docs/source-integrations.md:138`). Thus a keyword of two words needs the two words in the caption.

**The gate.** The three gates of `routes.brightdata_keyword` stay `false` in the file. The flags `--enable-live-discovery`, `--authorize-live-operation` and `--authorize-source-use` turn them on for one command (`docs/development.md:449`; flags from `--help`). With `--config`, the credential is the variable that `routes.brightdata_keyword.credential_env` names, that is `BRIGHTDATA_API_TOKEN` (`src/smi_review/configuration/composition.py:174-175`). The sentence in `docs/user-guide.md:1617` about `BRIGHT_DATA_API_TOKEN` is true only without `--config` (`src/smi_review/configuration/entrypoints.py:87-90`).

**B1.** Run the readiness command of step P4. Write the digest into the record. The route shows `disabled`, because its gates are flags. Write the three flags into the record as part of the configuration.

**B2.** Write the live manifest (the file that selects the route) at `~/smi-pilot/brightdata-keyword-manifest.json`. **NOT DOCUMENTED: a tracked example of this file.** The code accepts exactly these five keys (`src/smi_tasks/contracts.py:96-110`; `docs/tasks.md:518-526`):

```json
{
  "adapter": "brightdata-tiktok-keyword",
  "provider_id": "brightdata",
  "format_version": "tiktok-posts-2026-10-23",
  "synthetic": false,
  "policy": {
    "context_id": "<BD_POLICY_CONTEXT_ID>",
    "can_process": true,
    "can_retain": "<true or false: owner decision>",
    "can_display": "<true or false: owner decision>"
  }
}
```

The policy also accepts the optional keys `expires_at` and `revoked`. Replace the two quoted placeholders with JSON booleans.

**B3.** Write one proposal file for each keyword, `~/smi-pilot/proposals/keyword-01.json` to `keyword-10.json`. Use the fields of `examples/synthetic/keyword-discovery-proposal.json`: `purpose`, `intent`, `subject_ids`, `search_queries`, `published_from`, `published_before`. Put exactly one keyword of section 3 into `search_queries`. Use 1–30 subjects and timezone-aware bounds of at most 366 days (`docs/user-guide.md:747`).

**B4.** Remove the pause of the Bright Data ceiling (the command of step M2 with `<BD_SCOPE_ID>` and `CEILING_BD_USD`). Read the allowance (step C5).

**B5.** Write the keyword number and the proposal file name into the record. Do steps B6 to B12 for one keyword at a time, in the given order.

**B6.** Save the proposal.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml save-proposal ~/smi-pilot/proposals/keyword-01.json --offline-manifest ~/smi-pilot/brightdata-keyword-manifest.json --offline-route-version <LIVE_ROUTE_VERSION> --enable-live-discovery --request-id s05-bd-01-proposal --actor local-assistant
```

Source: `docs/user-guide.md:735`, `:1615`; `docs/tasks.md:539`; options from `--help`. This makes no request to the provider. Without the flag the result is `live_discovery_disabled` (`src/smi_tasks/store.py:306-345`). Write the `proposal_id`.

**B7.** Inspect the proposal. Make sure of the keyword, the route, the bounds and the window. Write the scope digest.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml inspect-proposal PROPOSAL_ID --actor local-marketer
```

Source: `docs/user-guide.md:736`.

**B8.** Approve the exact scope.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml approve-proposal PROPOSAL_ID --scope-digest SCOPE_DIGEST --request-id s05-bd-01-approval --approve-exact-scope --actor local-marketer
```

Source: `docs/user-guide.md:737`. Write the `approval_id`.

**B9.** Submit the task. This admits the task. It makes no request to the provider (`docs/user-guide.md:1615`).

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml submit-approved-task PROPOSAL_ID --approval-id APPROVAL_ID --scope-digest SCOPE_DIGEST --request-id s05-bd-01-task --enable-live-discovery --actor local-assistant
```

Source: `docs/user-guide.md:738`; `docs/tasks.md:539`. Write the `task_id`.

**B10.** Run the worker one time. This is the live step. It makes at most one HTTP request.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml run-live-discovery-task TASK_ID --enable-live-discovery --authorize-live-operation --authorize-source-use
```

Source: `docs/user-guide.md:1617`; `src/smi_ingestion/cli.py:163-168`; options from `--help`. Exit 1 means the outcome `failure`. Exit 2 means a partial status (`src/smi_ingestion/cli.py:377`). When a prerequisite is missing, the worker waits before HTTP with a reason such as `live_discovery_disabled`, `live_operation_authorization_required`, `live_source_use_authorization_required`, `live_discovery_credentials_required` or `live_discovery_cost_configuration_required` (`src/smi_ingestion/adapters/tiktok_keyword/__init__.py:46-52`, `:88`). A wait makes no request and does not count.

**B11.** Inspect the task.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml inspect-task TASK_ID --actor local-marketer
```

Source: `docs/user-guide.md:754`. Read the status, the outcome and the coverage.

- Outcome `usable_update`, `partial_update`, `no_usable_update` or `failure`: the task is complete (`docs/user-guide.md:780`). Go to step B12.
- `provider_pending`: the snapshot is not ready. Wait the time that the task shows (Retry-After, or ten seconds; `docs/source-integrations.md:127`). Then do step B10 again for the same task. Each invocation is one more HTTP attempt with one more commitment. Obey the cap of Q4.
- `provider_operation_ambiguous`: stop this keyword. See "Unknown or lost reply".

**B12.** Copy into the record for this keyword: `proposal_id`, `approval_id`, `task_id`; the number of HTTP attempts; the outcome; the coverage counts (returned, selection-eligible, eligible, admitted, published, unchanged, failed) and the missing source fields (`docs/tasks.md:550`); the publication IDs when a post is published. Read the cost operations of the scope with the read of step M10 (`?scope=<BD_SCOPE_ID>`) and copy each operation ID and its state.

**B13.** Go to the next keyword: do steps B6 to B12 with the next proposal file and new request IDs (`s05-bd-02-...`).

**B14.** Cleanup. Set the Bright Data ceiling to the paused state (step C4). Read the allowance (step C5) and copy the reply. There is no command that cancels a task (`docs/user-guide.md:792`). A task that is still `provider_pending` stays an unresolved portion.

**Stop condition.** Stop after `CAP_BD_KEYWORDS` (10) tasks. Stop earlier when a task is ambiguous, when `cost_allowance_exhausted` shows, or when the number of HTTP attempts reaches the cap of Q4.

**Unknown or lost reply.** An unknown status, a malformed or oversized reply, an HTTP error or a lost response keeps the uncertainty. The system sends no second POST (`docs/source-integrations.md:129`). `provider_operation_ambiguous` is never sent again (`docs/user-guide.md:790`). Do not make a new proposal for the same keyword. Record the `task_id`, the cost operation ID and the commitment as a liability. The scope state can be `awaiting_final_measurement` with `declared_source_commitment_only` (`docs/costs.md:286-300`).

**Candidate detail fields for S28 and their observed coverage (S05-A03).** S28 takes its default fields from this row: follower count, post metrics and a post history window (`implementation-roadmap/specs/28-supplementary-detail-route.md:27`). Fill this table from the 10 tasks. "Present" means that the task did not list the field as missing.

| Candidate field (keyword route) | Source field | Present in N of 10 tasks |
| --- | --- | --- |
| Post identity | `post_id` | |
| Account identity | `profile_id` | |
| Handle | `profile_username` | |
| Caption | `description` | |
| Publication time | `create_time` | |
| Plays | `play_count` | |
| Likes | `digg_count` | |
| Comments | `comment_count` | |
| Saves | `collect_count` | |

Source of the field list: `src/smi_ingestion/adapters/capabilities.py:117-124`; `docs/source-integrations.md:133-142`. The keyword route gives no follower count and no profile metric (`docs/user-guide.md:1640`). Those fields are on the separate profile route, which is not in the granted caps. Record them as "not observed in S05" (Q5). The capture time and the metric measurement time of a post are unknown on this route (`docs/source-integrations.md:144`). Record that fact. Also record, for each keyword, the language of the keyword (Japanese or Korean), the count of returned posts (0 or 1) and the count of published posts. This is the yield for the Japan and Korea markets and the corpus size for S08.

**What to copy into the record.** The digest of step B1 and the three flags; for each keyword the IDs of step B12; billing basis "declared record bound at the operator's rate for each HTTP attempt; final provider charge unknown"; each pending or ambiguous task as an unresolved portion.

## 9. Row 4: X recent

**Preconditions.** Steps P1 to P8 and C1 to C5 passed. `review.monitoring_operator = true` (`docs/user-guide.md:1148`). The owner answered question Q6. Step P4 shows no `missing_secret:X_BEARER_TOKEN`. The operator has the permission of X for this use (`docs/source-integrations.md:221-223`).

Facts of the route. One attempt is one request to `GET https://api.x.com/2/tweets/search/recent` with at most ten posts and no second page (`docs/user-guide.md:1189-1198`). The route sends the query as one quoted literal, `"ティルティル クッション"` (`src/smi_monitoring/polling/route.py:100-103`). The query passes the local rule of letters, digits, spaces, `_` and `-` (`src/smi_monitoring/polling/route.py:84`; the writer checked the rule on the text, without a call). One attempt commits ten units (`docs/costs.md:322-330`). An interval can be collected when it ended 30 seconds or more ago (`docs/user-guide.md:1187`).

**X1.** Run the readiness command of step P4. Write the digest into the record.

**X2.** Save the X source policy. This is a Python operation. It is not a CLI flag (`docs/user-guide.md:919`). Start Python:

```bash
uv run --env-file .env --locked python
```

Source: `docs/user-guide.md:517`. Then:

```python
import os
from smi_ingestion.db import Database
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.recent import RecentMonitoring

db = Database(os.environ["SMI_DATABASE_URL"], os.environ.get("SMI_DATABASE_SCHEMA"))
human = ActorContext("local", "local-marketer", "human")
recent = RecentMonitoring(db, operators=frozenset({human.actor_id}))
recent.set_policy({
    "context_id": "<X_POLICY_CONTEXT_ID>", "can_process": True, "can_display": <True or False>,
    "can_retain": <True or False>, "revoked": False, "expires_at": None,
}, human, expected_version=0)
```

Source: `docs/user-guide.md:521-528`, `:921-927`; `docs/monitoring.md:69`. The documented example gives an offline route to `RecentMonitoring`. The route argument is optional (`src/smi_monitoring/recent/store.py:53-54`). Do not print `os.environ`.

**X3.** Save the topic in the same Python session.

```python
topic = recent.configure("<X_TOPIC_KEY>", {
    "query": "ティルティル クッション", "cadence_minutes": <X_CADENCE_MINUTES>,
    "window_minutes": <X_WINDOW_MINUTES>, "max_records": <X_MAX_RECORDS>,
    "retention_hours": <X_RETENTION_HOURS>, "source_policy_id": "<X_POLICY_CONTEXT_ID>",
}, human, expected_version=0, request_id="s05-x-topic-1")
print(topic)
```

Source: `docs/user-guide.md:928-932`; `docs/monitoring.md:71-82`. The alternative is **Save topic revision** at `/monitoring/topics` (`docs/user-guide.md:942`). Write the topic key and the topic version into the record. Close Python.

**X4.** Remove the pause of the X ceiling (the command of step M2 with `<X_SCOPE_ID>` and `CEILING_X_USD`). Read the allowance (step C5). The available amount must cover 12 attempts of ten units.

**X5.** Choose the first window end. It is timezone-aware, on a cadence boundary (the cadence counts from the UTC epoch) and inside the last seven days (`docs/user-guide.md:1158`; `docs/monitoring.md:76`). The M1 topic read gives a suggested value, `suggested_first_window_end` (`src/smi_monitoring/polling/store.py:206-236`, `topic_view`). Use the next boundary after the current time (Q6).

**X6.** Write the plan into the record: topic key, topic version, first window end, cadence, and the 12 window ends.

**X7.** In `~/smi-pilot/pilot.toml`, set `routes.x_recent.enabled = true`, `operation_authorized = true` and `source_use_authorized = true` (`docs/user-guide.md:1150`).

**X8.** Run the readiness command. Make sure that `routes.x_recent` has `"state": "local_prerequisites_satisfied"`. Write the new digest into the record.

**X9.** Activate the topic.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml activate-x-topic --topic-key <X_TOPIC_KEY> --expected-topic-version 1 --first-window-end <FIRST_WINDOW_END> --request-id s05-x-activation-1
```

Source: `docs/user-guide.md:1153`. Use the topic version of step X3. The reply has `status` (`activated`) and `activation_id` (`src/smi_review/configuration/operator.py:127-171`). An activation makes no request and gives no spending permission. Refusals: `monitoring_topic_version_conflict`, `monitoring_poll_already_active`, `live_x_literal_query_required` (`implementation-roadmap/specs/03-operator-commands.md:32`; `src/smi_monitoring/polling/store.py:106-123`). Write the `activation_id`.

**X10.** After a window end plus 30 seconds, run one due pass. This is the live step.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml run-x-due --once
```

Source: `docs/user-guide.md:1154`. The command does not loop. It handles at most one interval.

**X11.** Read the reply. Copy `status`, `reason`, `window_id`, `operation_id` and `occurrence_id` (`src/smi_review/configuration/operator.py:127-171`).

| Status | Meaning | Count as a window? | Exit |
| --- | --- | --- | --- |
| `collected` | One request was sent and the window is saved | Yes | 0 |
| `uncertain` | One request was sent and its result is not known | Yes. Stop the row | 2 |
| `discarded` | One request was sent and the reply was discarded | Yes | 1 |
| `not_due`, `busy`, `waiting` | No request was sent | No | 0 |
| `duplicate` | The window exists. No request was sent | No | 0 |

Source: `docs/monitoring.md:716`; `docs/user-guide.md:1323`; `src/smi_review/configuration/operator.py:174-197`; `src/smi_monitoring/polling/store.py:405-431`. The counting rule is the writer's reading (Q6). A `waiting` reply names the missing gate or cost part, for example `live_x_disabled` or `live_x_cost_configuration_required`.

**X12.** Do steps X10 and X11 again for the next window, until the count is `CAP_X_WINDOWS` (12). The system waits two seconds between requests and obeys a 429 delay (`docs/user-guide.md:1202`).

**X13.** Deactivate the topic. Do this step also when the row stops early.

```bash
uv run --env-file .env --locked smi-ingest --config ~/smi-pilot/pilot.toml deactivate-x-topic --topic-key <X_TOPIC_KEY>
```

Source: `docs/user-guide.md:1155`. The activation keeps the time of the stop, `disabled_at`. The system does not record who stopped it (`docs/user-guide.md:1162`). Thus write the operator and the clock time into the record. Deactivation cannot cancel a sent request and releases no liability.

**X14.** In `~/smi-pilot/pilot.toml`, set the three `routes.x_recent` gates to `false`. Set the X ceiling to the paused state (step C4). Run the readiness command and make sure that the state is `disabled`.

**X15.** Start the review server (step E5). Read the topic, its windows and each window.

```bash
curl -s http://127.0.0.1:<REVIEW_PORT>/api/v1/monitoring/topics/<X_TOPIC_KEY>
curl -s http://127.0.0.1:<REVIEW_PORT>/api/v1/monitoring/topics/<X_TOPIC_KEY>/windows
curl -s http://127.0.0.1:<REVIEW_PORT>/api/v1/monitoring/windows/WINDOW_ID
```

Source: `docs/local-review.md:668-671` (MR2, MR3, MR5); the form of the call from `docs/local-review.md:690-693`. The screen is `/monitoring/topics/<X_TOPIC_KEY>`, part **Periodic X polling** (`docs/user-guide.md:1185`). Make sure that the topic state is `paused` and that the activation has `enabled: false` (`src/smi_monitoring/polling/store.py:189-236`, `_state` and `topic_view`). These reads make no source request (`docs/local-review.md:677`).

- **Saturation rate.** For each collected window, read the sample kind and the saturation (`collection_saturated`; sample classes `complete_sample`, `saturated_sample`, `incomplete`; `docs/monitoring.md:151-166`). The rate is: windows with a next page ÷ collected windows. Write the two numbers and the rate, for example "3 of 12 = 25 %".
- **Receipt-minus-publication ages.** For each post of a window, subtract its publication time (the X field `created_at`) from the receipt time of the window (`metrics_retrieved_at`). Write the smallest, the middle and the largest age for each window. **NOT DOCUMENTED: the name of the publication-time field in the MR5 member.** Read it from the reply.
- **Receipt duration.** Copy `retrieval_bound_seconds` for each window.

**X16.** Record the metric fields and the counts endpoint.

- The route asks for `post.fields=created_at,public_metrics` (`docs/source-integrations.md:206`). It keeps only `like_count`, `repost_count` and `reply_count`. It does not keep the raw `public_metrics` object (`docs/source-integrations.md:215`; `src/smi_monitoring/polling/route.py:158`). Write, for each of the three fields, in how many posts it has a value.
- **NOT DOCUMENTED: a shipped way to list the other fields that X returns in `public_metrics`** (for example `impression_count`). Record "raw field set: not observable through the product".
- **NOT DOCUMENTED: a shipped command that calls the X counts endpoint or reads the account tier.** Record "counts endpoint availability: unknown, not probed". If the operator sees the tier and its endpoints in the X developer portal, write that as a portal observation with its date. It is not a receipt.

**X17.** Write the U3 depth recommendation and the W02 evidence.

- **U3** (`implementation-roadmap/implementation-sequence.md:119`). The options are: (a) the counts endpoint as a volume series; (b) a bounded number of pages; (c) a shorter cadence inside the configured cost; (d) accept a saturated window as a lower bound. The default is (c) with (d). Options (a) and (b) need a successor of ADR 0023 and one new spec. Write: the saturation rate of step X15; the cadence and the window of the topic; the recommended option or options; one sentence of reason from the numbers. If the rate is zero, write that one page was sufficient for this topic at this cadence, and that this says nothing about other topics. Option (a) cannot be recommended on evidence while the counts endpoint is "unknown".
- **W02** (`implementation-roadmap/decisions/002-x-metric-measurement-time.md:45-47`). Give evidence for each of the three rules: (1) the ages of step X15, with the statement that the receipt time is only an upper bound on the capture time and the metric measurement time, and that the reply gives no measurement time; (2) the count of unsaturated windows, each a complete sample of the provider's results for the literal query, with market coverage unknown; (3) the count of saturated windows, which support only a lower-bound claim.

**Stop condition.** Stop when 12 windows are counted. Stop immediately on `uncertain` (exit 2), on `cost_allowance_exhausted`, or on a policy or revision change. Then do steps X13 and X14. The product has no option that limits an activation to a number of windows. The operator's count is the cap. Nothing else collects, because the probe file has no `polling` runtime component and the review server runs no worker (`src/smi_review/AGENTS.md`, MC2).

**Unknown or lost reply.** An `uncertain` attempt keeps its liability. The system never dispatches that interval again, also after a restart or a reconciliation (`implementation-roadmap/specs/03-operator-commands.md:50`; `docs/user-guide.md:1160`). Do not activate a second topic for the same query. Record the `occurrence_id`, the `operation_id` and ten units as a liability.

**What to copy into the record.** The digests of steps X1 and X8; `activation_id`; for each window the `occurrence_id`, the `window_id`, the `operation_id`, the status and the reason; the deactivation time; the numbers of steps X15 and X16; billing basis "ten declared posts for each attempt at the operator's rate; final provider charge unknown (`docs/source-integrations.md:219`)"; each uncertain attempt as an unresolved portion.

## 10. Record format

Make one record for each row. S31 uses the same format later (spec line 33). Keep the records outside the repository, in `~/smi-pilot/records/`, until the coordinator names the approved place (Q8). A record holds IDs, counts, times and codes. It holds no secret, no mail address and no source text.

Record header (one time): date, commit of step P1, the path `~/smi-pilot/pilot.toml`.

Table for each row (`Row: email`, `Row: model`, `Row: Bright Data keyword`, `Row: X recent`):

| Field | Value |
| --- | --- |
| Operator | |
| Authorization | U1, granted 2026-12-29 (`.scratch/pilot-roadmap/reviews/U1-grant-2026-12-29.md`) |
| Caps | The parameters of section 2 for this row, and the number used |
| Configuration digest | Each digest of the row with its step number; for row 3 also the three flags |
| Request IDs | The `--request-id` values and the IDs that the commands return (proposal, approval, task, activation, interpretation, event) |
| Response IDs | Operation IDs, occurrence IDs, delivery IDs, Message-IDs, reply codes |
| Evidence IDs | Window IDs, publication IDs, interpretation IDs, and the file names of saved command replies |
| Billing basis | The basis text of the row, the commitments read, and "reconciled" or "unknown" for each (S05-A04) |
| Unresolved portions | Each uncertain, pending or unsettled item, or "none" |
| Outcome | `passed`, `refused` or `blocked`, with the reason |

Below each table, add the findings of the row: email, the acceptance-reply semantics and the Message-ID result; model, the outcome classes and the latency times; Bright Data, the field table and the yield; X, the saturation rate, the ages, the metric fields, the counts endpoint state, the U3 recommendation and the W02 evidence.

## 11. NOT DOCUMENTED

1. A command or a documented step that sends a test email. Only the product channel sends (row 1).
2. The mailbox-provider setup for an SMTP password, and whether the mailbox provider keeps the supplied Message-ID.
3. The command that makes the second database `smi_pilot`, and a check of the database name that does not show the URL (step P2).
4. One command line that has `--env-file`, `--locked` and `--config` together. Each part is documented separately (section 4).
5. The behavior of `--actor` together with `--config`. The documents show the task commands without `--config` (step P8).
6. A tracked example of a live keyword manifest, and the `--offline-route-version` value for the live route (steps B2 and B6).
7. A product record of the model latency (step M8).
8. Whether a second interpretation request on the same brief version sends a new provider request (step M11).
9. A CLI for the X source policy (Python only, step X2) and a CLI for reconciliation (`reconcile_usage`, Python only).
10. The name of the publication-time field in the MR5 window member (step X15).
11. A shipped way to see the raw `public_metrics` field set, the X counts endpoint or the account tier (step X16).
12. An option that limits an activation to a number of windows, and a per-task cap on HTTP attempts in the granted caps.
13. A ceiling across cost scopes (section 2).
14. Rates, weights and prices. The application installs none (`docs/user-guide.md:1595`; `docs/source-integrations.md:219`).
15. Help text of the `smi-runtime` subcommands. `smi-runtime tick --help` prints `invalid_arguments`; only the top usage line is known.
16. Where the operator reads the effective digest of one command that has gate flags (row 3). Readiness shows the digest of the file.
17. `.env.example` was not opened, because the rule on `.env.*` files applies to it.

## 12. Open questions for the coordinator

- **Q1 (email).** Does the owner accept the product email channel, with at most 3 notifications of local synthetic tasks to the operator's own mailbox, as the "test messages"? Else row 1 is `blocked`.
- **Q2 (ceiling).** How is USD 25 divided between the three scopes? The model part must cover one full reservation.
- **Q3 (model).** Is criteria interpretation on a brief of the operator's own prose the journey for the 10 requests? The other journey (knowledge answers) sends source text to the provider.
- **Q4 (Bright Data).** What is the cap on HTTP attempts for one task and for the row? A 202 reply needs more invocations, each with one unit. The key `offline.limits.max_requests` can bound one task; the example file has it as a comment.
- **Q5 (Bright Data).** Which subjects, which publication window, which policy values and which route version label does each proposal use? Does S05-A03 need the profile route for follower counts? That route is not in the granted caps.
- **Q6 (X).** Which cadence, window, max records and retention? Do the 12 windows run in real time (12 × cadence) or as a catch-up from a first end in the past? The ages differ. Which statuses count as a window (the writer's rule: `collected`, `uncertain`, `discarded`)? Which X policy values?
- **Q7 (port).** Which review port? Port 8765 is reserved. The S25 sheet used 8780.
- **Q8 (records).** Where do the probe records go ("owner-approved evidence locations with governed retention", spec line 39)?
- **Q9 (database).** Does `.env` name the probe database under `SMI_DATABASE_URL`, or does the probe need another variable name in `database.url_env`?
- **Q10 (counts endpoint).** Is "unknown, not probed" acceptable for the counts endpoint, or does the owner give a separate authorization for a check outside the product?
- **Q11 (stale status lines).** The spec S05 line 11 and `implementation-sequence.md:117` still say that U1 is not granted. The grant record says that a writer corrects them with the S05 documents.
