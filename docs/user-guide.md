# User and operator guide

This is the end-to-end manual for the **installed local application**. It tells you what to run, what to save and what appears in the browser. It also shows how each action gets to storage. The [architecture](architecture.md), the [physical data model](data-model.md) and the linked owner contracts describe the implementation in more detail. The [roadmap](roadmap.md) keeps the remaining validation separate from future product capabilities.

The readers of this guide are developers who install, operate and debug the system. The end user of the browser application is a marketer, that is, a person who plans how a brand promotes its products. Where a step is a marketer action in the browser, this guide tells you what the marketer does and what the system does in response. To test such a step, do the same action as the marketer.

This guide uses some marketing terms. A campaign is an internal planning context for one marketing effort. A campaign brief is the input record that the marketer writes to start the planning of a campaign. A creator is a person, group or organization that makes social media content. A recommendation is an ordered list of candidate creator accounts that the system assesses against the criteria of a campaign. A shortlist is a saved collection of recommended or curated accounts for one campaign. The [glossary](../GLOSSARY.md) gives the full definitions.

## 1. Find a workflow

Start with [installation and process operation](#2-install-configure-start-and-stop). Then do the [offline smoke walkthrough](#4-offline-smoke-walkthrough). Run all commands from the repository root. `uv run --locked` uses the committed dependency lock. Uppercase names below, for example `CAMPAIGN_ID`, mean **replace with the exact returned value**. They are not literal example UUIDs.

You choose the request IDs, for example `guide-campaign-1`. Keep them for retries.

| Feature | Entry point | Installed / configuration / limits |
| --- | --- | --- |
| Frozen sample and direct ingestion | [4](#4-offline-smoke-walkthrough), [5](#5-direct-ingestion-replay-resume-and-source-policy) | Offline import and bounded adapters. Live manifests can do external I/O |
| Catalog, caption interpretations and publication | [6](#6-catalog-interpretations-and-explicit-publication) | Deterministic local rules. Interpretations stay provisional |
| Current-KB search | [7](#7-search-and-reopen-current-knowledge) | Literal, bounded search of committed publications |
| Campaign briefs and visible executable criteria | [8](#8-create-and-revise-a-campaign-brief) | Structured needs from a human. Optional additions from a configured model |
| Frozen and current-KB comparisons | [9](#9-compare-frozen-or-current-knowledge) | Deterministic comparisons without rank, with explicit gaps |
| Automatically saved recommendations, model order, human curation | [10](#10-save-recommendations-and-optionally-curate-them) | Automatic generated revisions. The browser saves only a confirmed human curation |
| Coverage discovery and explicit regeneration | [11](#11-coverage-triggered-discovery-and-explicit-regeneration) | Saves first, acknowledges a bounded task and never runs it implicitly |
| Supplied proposals, queued work, worker recovery and inbox | [12](#12-proposals-task-acknowledgment-worker-and-recovery) | Explicit execution of one task. Durable completion events in the inbox N1, with an optional email ([2.5](#25-inbox-and-email-notifications)) |
| Free-form KB questions, saved conversations and approved gap enrichment | [13](#13-ask-knowledge-and-follow-a-gap-to-a-new-answer) | Extractive model selection. Exact human approval of acquisition |
| Registered keyword configuration, due ticks and day allowance | [14](#14-configure-keywords-and-acknowledge-due-work) | At most ten registrations. Shared admission of unique new posts |
| Independent frozen investigations | [15](#15-investigate-a-frozen-snapshot-without-a-campaign) | Literal snapshot summaries. No trend baseline |
| Recent X topics, windows and timelines | [16](#16-configure-and-poll-recent-x-offline) | Separate bounded synthetic route, policy and retention |
| Quantitative and provisional semantic alerts | [17](#17-assess-volume-and-provisional-quality-positions) | Explicit thresholds. Model configuration only for semantic positions. Matched-age engagement needs `[monitoring.engagement]`. Semantic shift needs `[monitoring.semantic_shift]` and a model |
| Alert KB context and selected promotion | [18](#18-investigate-alerts-and-promote-selected-captures) | Existing KB only. Explicit promotion of 1–20 captures |
| Periodic live X polling | [19](#19-configure-separate-periodic-live-x-authority) | Explicit CLI, Python worker or the continuous runtime. No verified live readiness |
| Continuous local runtime | [2.4](#24-continuous-local-runtime) | One configured process: due schedules, admitted tasks, polling, volume, engagement and maintenance |
| Graph search/traversal and task lineage | [20](#20-explore-the-graph-and-task-lineage) | Bounded, governed read projections |
| Proposed measurement and decision notes | [21](#21-record-measurement-intent-and-human-learning) | Human intent and feedback in the P1 screen. No ingestion of commercial outcomes |
| Usage, forecasts, ceilings, reconciliation and meter recovery | [22](#22-configure-and-inspect-costs) | Explicit scope and rates. Synthetic or provider-reported basis |
| Quality packet export, annotation and reopening | [23](#23-export-record-and-reopen-quality-review) | The software is installed. The P1 screen exports and previews packets; records need the CLI. Actual human validation is still pending |
| Model composition, source gates, verification and troubleshooting | [24](#24-configure-model-and-live-source-operations), [25](#25-check-build-and-troubleshoot) | Trusted operator configuration. No fictional CLI model flags |

## 2. Install, configure, start and stop

### 2.1 Prerequisites and settings

Use Python **3.12 or newer** and `uv`. Also use an operational Docker and Compose installation, or a PostgreSQL development instance that you already have. The project depends on Psycopg. The development tools are pytest, Ruff and the static tools of the check: mypy, import-linter, diff-cover, pytest-xdist, pytest-cov and pip-audit. The deterministic offline path does not need an LLM key. There is no Node or frontend build step.

| Setting / option | Default and effect |
| --- | --- |
| `SMI_DATABASE_URL` / `--dsn` | `postgresql://smi:local_only_change_me@127.0.0.1:6543/smi`. This is the application connection |
| `SMI_DATABASE_SCHEMA` / `--schema` | If it is not set, PostgreSQL uses its normal search path. If it is set, it selects an **existing** schema. The CLI does not create the schema |
| `SMI_EVIDENCE_DIR` / `smi-ingest --evidence-dir` | `.evidence`, relative to the working directory. It holds the permitted retained payloads |
| `SMI_TEST_DATABASE_URL` | A separate DSN for tests and preflight. Its default is the same local development URL. This default does not depend on `SMI_DATABASE_URL` |
| `smi-review --actor` | `local-marketer`. This is the trusted attribution of the local human |
| `smi-review --port` | `8765`. The server binds to `127.0.0.1` only |

The Python entry points read the **process environment**. They do not load `.env` themselves. To use an optional env file that the operator manages, use `uv run --env-file .env ...` explicitly. Alternatively, export selected variables in the shell. `.env.example` is a template. It is not an active configuration or a source of credentials.

Do not print or commit real credentials. Put the CLI global options for connection, schema and evidence **before** the subcommand. Put the action-specific `--actor` option after the subcommand. The Python examples below construct `Database` explicitly because its constructor has no environment defaults.

Compose creates PostgreSQL 16 with the local database `smi`, the local user `smi` and the development password above. Host processes use `127.0.0.1:6543`. Inside its container, PostgreSQL uses port `5432`. An application container on the Compose network uses `postgres:5432`, but this is a future case: **no such web or worker service exists in this Compose file**. The repository contains no complete Docker deployment for the application.

### 2.2 First startup

```bash
docker compose up -d --wait postgres
uv sync --locked
uv run --locked smi-ingest migrate
uv run --locked smi-review --actor local-marketer
```

Open <http://127.0.0.1:8765>. Run the migration explicitly at first setup and after you pull schema changes. The migration is idempotent. It installs the prerequisites for ingestion, knowledge, query, graph, campaigns, planning, monitoring, tasks, the assistant, the inbox and costs. It also installs the review packets, the conversations, the preferences, the runtime state and the notifications. No other migration command is necessary. It keeps historical records. It does not populate the sample.

When `smi-review` starts, it does not migrate, import or contact a source. To populate the database, do [section 4](#4-offline-smoke-walkthrough).

The server prints its URL and the configured reviewer. It uses a threaded HTTP server from the standard library and bundled CSS and JavaScript. If the database or schema setup is missing, the server shows an unavailable or setup page that tells you what to do. A default server has no model transport, no offline task manifest and no mutation role for schedules or monitoring. If you remove the optional execution configuration, the read histories stay available.

### 2.3 Processes, restart and persistence

| Process / operation | How to start | How it stops / what survives |
| --- | --- | --- |
| PostgreSQL | `docker compose up -d --wait postgres` | `docker compose stop postgres`. The named volume keeps the database |
| Browser server | `uv run --locked smi-review --actor local-marketer` | Ctrl-C. Run the same command again and reopen the saved URLs |
| One offline task | `uv run --locked smi-ingest run-offline-task TASK_ID` | Exits after the bounded execution, wait or outcome of that task |
| Keyword due check | `ScheduledDiscovery.tick(actor)` or **Acknowledge due tasks** on the D1 screen (`POST /api/v1/schedules/tick`) | Returns task acknowledgments. It does not collect |
| Periodic recent-X work | `RecentPolling.run_due(automation)` | Handles at most one due interval for each invocation |
| Continuous local runtime | `uv run --locked smi-runtime run --config pilot.toml` | SIGTERM or Ctrl-C. It finishes the tasks that execute, records a clean stop and exits 0. See [2.4](#24-continuous-local-runtime) |

The web server does not execute queued tasks, tick keyword schedules or poll X. Without `smi-runtime`, an operator invokes the worker or the tick explicitly. With `smi-runtime run`, one configured process does this work continuously. PostgreSQL revisions and task receipts stay after process restarts. If replay is necessary, raw evidence also needs the same retained evidence directory.

A server restart rotates the CSRF tokens. Reload the forms before you save. Do not use `docker compose down -v` as a routine stop. This command removes the database volume.

### 2.4 Continuous local runtime

`smi-runtime` advances due keyword schedules, executes admitted tasks, polls activated topics, registers volume detection, assesses engagement and does bounded lifecycle maintenance. It uses the same public operations as the commands above, under one configured automation. It needs the `[runtime]` table of the [pilot configuration](development.md#toml-version-1). Without that table, `tick` and `run` exit 1 with `{"status": "blocked", "code": "runtime_unconfigured"}` and do not connect to the database.

```toml
[defaults]
runtime_interval_seconds = 60

[runtime]
automation_id = "local-runtime"
components = ["schedule", "tasks", "polling", "volume", "maintenance"]
restart_policy = "on-failure"
max_backoff_seconds = 600

[runtime.tick]
max_tasks = 3
max_polls = 2
max_concurrency = 2
max_seconds = 30

[runtime.maintenance]
cadence_seconds = 3600
max_items = 10
```

This example enables `schedule`, `tasks`, `polling`, `volume`, `maintenance`. Add `engagement` to `components` only together with a [`[monitoring.engagement]` table](monitoring.md#matched-age-native-engagement); without the table, the load stops with `engagement_definition_unconfigured`. Add `notifications` to register inbox events and to send emails ([2.5](#25-inbox-and-email-notifications)).

Run `uv run --locked smi-ingest --config pilot.toml migrate` first. Then use one of these commands:

| Command | What it does |
| --- | --- |
| `uv run --locked smi-runtime tick --config pilot.toml` | One finite tick. It waits for the tasks that it started, records a clean stop and prints the tick result |
| `uv run --locked smi-runtime run --config pilot.toml` | A tick every `defaults.runtime_interval_seconds` until SIGTERM or SIGINT |
| `uv run --locked smi-runtime health --config pilot.toml` | The source-free health of the runtime instances. It writes nothing |

All three accept `--dsn` and `--schema`. Spell flags and subcommands completely: an abbreviation exits 2 with `{"status": "failed", "code": "invalid_arguments"}`.

Each tick runs the enabled components in the order `schedule`, `tasks`, `polling`, `volume`, `engagement`, `notifications`, `maintenance`. The `tasks` component starts at most `max_tasks` task executions, with at most `max_concurrency` at the same time, and does not wait for them. Nothing new starts after `max_seconds`. A slow source therefore holds one task slot only. The tick result has the counts `attempted`, `busy`, `waiting` and `failed`, `next_due`, and one entry for each component with its state and reason. A component state is one of `healthy`, `waiting`, `busy`, `failing`, `blocked`, `disabled` or `never_run`. A local database or file error in a component call gives `failing` and a capped exponential retry. An owner refusal in a component call gives `blocked` with the owner code until the next process start. An exception from one item call, which is one task execution (`run_one`), one volume detection (`detect`), one engagement assessment (`assess`), or the registration or the clean-up of the inbox events, fails only that item: the component counts it as `failed` and stays in its state, and the tick continues with the other items. The reason is the owner code of an `EvidenceError`, otherwise `runtime_item_failed`. A reason is always a registered code, so the tick result and `health` show the same value: an owner code outside the runtime registry is shown as `runtime_item_failed` (an item), `runtime_component_failed` (a component call) or `runtime_wait_unrecognized` (a wait). A volume detection or an engagement assessment that raised is not called again by that process. A maintenance stage error stays a component error.

The runtime authority is the configured automation, not the browser human. The runtime can tick schedules, list and resume eligible tasks, call `run_due`, call volume detection and call engagement assessment. It cannot configure schedules, activate or deactivate topics, approve scope or change policies. To pause a topic, deactivate it. To pause a schedule, save it with zero keywords. Both stop future admission only. Work that is already admitted keeps its original day, activation and scope. A change to the configuration file takes effect when the process starts again. Each instance records its configuration digest.

The maintenance component has four stages on its cadence: expire, orphan-file reconcile, reconcile-knowledge for datasets, and reconcile-knowledge for task-built runs. Each stage changes at most `max_items` items in one run, so one run changes at most 4 × `max_items` items. `health` shows the counts of the latest run and `remaining`, which is true when a stage used its full bound.

Health lists each running instance with its own components, then the newest stopped and stale instances, up to 20. An instance is `running` while it holds its session lock and its heartbeat is newer than 3 × the interval. It is `stopped` after a clean stop and `stale` after a process death or a long pause. The top-level `next_due` is the earliest next due time of the running instances.

A service manager restarts the process. `restart_policy` selects the restart setting:

| `restart_policy` | launchd KeepAlive value | systemd Restart value |
| --- | --- | --- |
| `on-failure` | a dictionary with SuccessfulExit set to false | on-failure |
| `always` | true | always |
| `never` | false | no |

A launchd agent for macOS (`~/Library/LaunchAgents/local.smi-runtime.plist`):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>local.smi-runtime</string>
  <key>WorkingDirectory</key>
  <string>/path/to/social-marketing-intelligence</string>
  <key>ProgramArguments</key>
  <array>
    <string>uv</string>
    <string>run</string>
    <string>--locked</string>
    <string>smi-runtime</string>
    <string>run</string>
    <string>--config</string>
    <string>pilot.toml</string>
  </array>
  <key>KeepAlive</key>
  <dict><key>SuccessfulExit</key><false/></dict>
</dict>
</plist>
```

A systemd user unit for Linux (`~/.config/systemd/user/smi-runtime.service`):

```ini
[Unit]
Description=Social marketing intelligence local runtime

[Service]
WorkingDirectory=/path/to/social-marketing-intelligence
ExecStart=uv run --locked smi-runtime run --config pilot.toml
Restart=on-failure
KillSignal=SIGTERM

[Install]
WantedBy=default.target
```

Set the environment references of the configuration in the service environment. Never put a secret value in these files. A restart of `smi-review` does not stop the runtime.

### 2.5 Inbox and email notifications

The inbox screen N1 at `/inbox` lists each task completion and each monitoring alert, newest first. The email channel can also send a short email for each new event. The email holds the outcome, the time and a link to the inbox event. It holds no post text, account, topic, query, campaign name or count. An accepted email is not proof of receipt. Actual delivery validation belongs to S31.

**Configure.** Add the table `[notifications.email]` and enable `routes.email`. Add `notifications` to `runtime.components`. The [key table](development.md#email-channel-keys) gives the rule of each key. Seven keys are an operator value: they have no default, and you must choose them for your mail server.

| Key | What you choose |
| --- | --- |
| `timeout_seconds` | operator value: the longest time of one submission |
| `max_attempts` | operator value: the largest number of attempts of one delivery |
| `retry_base_seconds` | operator value: the wait after the first failed attempt; the wait doubles after each attempt |
| `retry_max_seconds` | operator value: the longest wait between two attempts |
| `batch_size` | operator value: the largest number of attempts in one runtime turn |
| `max_reissues` | operator value: how many times a person can send the email of one event again |
| `retention_days` | operator value: how long the details of old attempts stay |

Run `uv run --locked smi-ingest --config pilot.toml migrate` one time after the installation. To let the named human change the channel, set `[review].notification_operator = true` or start the server with `--notification-operator`. Without the component `notifications` in the runtime configuration, no email leaves.

**Activate.** Open **Inbox** and select **Activate the email channel** (KO: **이메일 채널 활성화**). The screen shows the sender, the recipient, the mode and the link base before you activate. The activation records a frontier. The frontier is the database time of the activation, and an event at or before it gets no email. The event time comes from the clock of its owner and the frontier is database time, so a clock difference can move an event across the frontier. When you change `[notifications.email]` later, the channel stops with `configuration_changed` until you activate the new configuration.

| Channel state | Meaning |
| --- | --- |
| `not_configured` | The file has no `[notifications.email]` |
| `not_activated` | The configuration is present, and no person activated it |
| `disabled` | A person disabled the channel |
| `configuration_changed` | The file differs from the activated version. No email leaves |
| `blocked` | A block reason applies. No email leaves |
| `active` | The runtime sends due emails |

| Block reason | What to do |
| --- | --- |
| `channel_route_disabled` | Set `routes.email.enabled = true` |
| `channel_operation_unauthorized` | Set `routes.email.operation_authorized = true` for the mode `provider` |
| `channel_credential_missing` | Set `routes.email.credential_env` and its environment variable |
| `channel_cost_accounting_uninstalled` | Remove `routes.email.scope_id`. Cost accounting for email is not installed |

**Email decision.** The system decides one time whether an event gets an email. A later activation does not change this decision.

| Email decision | Meaning |
| --- | --- |
| `planned` | The event has an email delivery |
| `before_frontier` | The event is from before the activation |
| `channel_inactive` | The channel had no active version at the registration |
| `event_time_unreadable` | The stored event time cannot be read |
| `not_registered` | The runtime did not register the event yet |

**Delivery states.** One delivery is one planned email. The runtime makes a limited number of attempts for it.

| Delivery state | Meaning |
| --- | --- |
| `waiting` | The next attempt starts at or after its time |
| `sending` | An attempt is open |
| `accepted` | The mail server accepted the message |
| `failed` | The attempts ended without an acceptance |
| `uncertain` | The message content can have left, and the result is not known |
| `cancelled` | The channel was disabled, or the recipient changed, before a send |

| Delivery reason | Meaning |
| --- | --- |
| `connection_failed` | The mail server could not be reached |
| `tls_failed` | A protected connection was not possible |
| `authentication_refused` | The mail server refused the login |
| `protocol_unsupported` | The mail server has no STARTTLS or no usable login method |
| `server_deferred` | The mail server asked for a later attempt |
| `sender_refused` | The mail server refused the sender |
| `recipient_refused` | The mail server refused the recipient |
| `message_refused` | The mail server refused the message, or the stored message is not valid |
| `interrupted_before_dispatch` | The process stopped before the content left |
| `acceptance_unknown` | The content left, and no readable answer came back |
| `interrupted_after_dispatch` | The process stopped after the content started to leave |
| `accepted` | The mail server accepted the message |
| `attempt_limit_reached` | The delivery used `max_attempts` attempts |
| `recipient_disabled` | A person disabled the channel before the send |
| `recipient_replaced` | A person activated another recipient before the send |

A refused login is tried one time for each turn for each due delivery up to `max_attempts`, and the operator can disable the channel to stop these attempts.

**Uncertain result.** An `uncertain` delivery stays uncertain. No timer, restart or activation sends it again, because the first message can be in the mailbox. Look in the mailbox first. Then select **Send again** (KO: **다시 보내기**) only when a second message is acceptable.

**Send again.** The control shows for the newest delivery of an event when that delivery is `failed`, `uncertain`, or `cancelled` before a send, the channel is `active` and `max_reissues` permits it. The command plans a new delivery with its own message identity, and the runtime sends it in a later turn. The new message says that an earlier message about this event can exist. Two messages can then arrive.

**Disable.** Select **Disable the email channel** (KO: **이메일 채널 비활성화**). Each waiting delivery becomes `cancelled`. An open attempt ends with its own result. The inbox and the task and alert records do not change.

**Read state.** **Mark as read** and **Mark as unread** change the read state of one event for this workspace. They have no effect on an email, a task or an alert.

The runtime component `notifications` registers new events, sends due emails and deletes old attempt details, in this order. Its tick entry can show a channel state, a block reason or `delivery_busy` (another process holds the send lock). When one event source has a problem, the component counts one failed item for it, and the other sources continue.

| Item reason | Meaning |
| --- | --- |
| `owner_unavailable` | The task owner or an alert owner could not be read |
| `notification_event_conflict` | Two event owners use one event ID |
| `notification_reference_invalid` | An event has an identity, a time or an outcome that is not valid |

#### Try the channel in the simulated mode

The mode `simulated` opens no connection and needs no credential. The screen says that the delivery was simulated. Add these tables to a configuration file for a local test:

```toml
version = 1

[review]
notification_operator = true

[routes.email]
mode = "simulated"
enabled = true

[notifications.email]
sender = "alerts@sender.example.invalid"
recipient = "reader@example.invalid"
link_base = "http://127.0.0.1:8765"
language = "en"
host = "mail.example.invalid"
port = 587
security = "starttls"
username = "alerts"
timeout_seconds = 10
max_attempts = 3
retry_base_seconds = 60
retry_max_seconds = 3600
max_reissues = 1
batch_size = 10
retention_days = 30

[runtime]
automation_id = "local-runtime"
components = ["notifications"]
restart_policy = "on-failure"
max_backoff_seconds = 600

[runtime.tick]
max_tasks = 1
max_polls = 1
max_concurrency = 1
max_seconds = 60
```

1. Run the migration, start the review server and open `/inbox`. Result: `not_activated` is the channel state.
2. Select **Activate the email channel**. Result: `active` is the channel state.
3. Let a task finish. Then run `uv run --locked smi-runtime tick --config pilot.toml`. Result: `accepted` is the delivery state, with the simulated note.
4. Let another task finish and do not start the runtime. Select **Mark as read** on its event. Result: `waiting` is the delivery state, because this command also registers the event.
5. Select **Disable the email channel**. Result: `cancelled` is the delivery state.
6. Activate the channel again. Open the event and select **Send again**. Result: `recorded` is the status of the command.
7. Run the tick again. Result: `accepted` is the state of the new delivery.

## 3. Understand actors, IDs and time

The local default workspace is `local`. Python public interfaces take `ActorContext(workspace_id, actor_id, kind)` with `kind="human"` or `"automation"`. The trusted CLI or server constructs these identities. A typed human name, an `approved` field or a model instruction does not give a role. Hosted accounts, authentication and tenant administration are future work. Configure campaign automation, proposal approvers, schedule operators and monitoring operators separately.

| Identity | Where it comes from / where it is used |
| --- | --- |
| `dataset_id` | A human manifest ID: `jp-kbeauty-tiktok-public-video-sample-2026-10-05`. It identifies frozen membership, not a mutable KB |
| Catalog / Brand / Product IDs | Human configuration: `beauty-caption-lexicon-v1`, `aprilskin`, `aprilskin-hero-cushion`. A brand is the commercial name under which products are marketed. A product is a marketed item or product family of a brand |
| Ingestion `run_id` | A UUID that `ingest` or `import-snapshot` returns. The run collects and maps raw evidence. Task attempts also name one |
| `observation_id`, `derivation_id`, assertion/metric IDs | The exact local source capture, the mapper application and the supported values. The inspect-set, query and publication output shows them |
| Knowledge preparation `run_id` | A UUID that `prepare-knowledge` returns. It owns provisional interpretations. It is **not** the UUID of the import or ingestion run |
| `publication_id`, query `result_id` | UUIDs that explicit publication and search return. They pin exact committed membership |
| `campaign_id`, `brief_id`, `comparison_id`, `shortlist_id` | UUIDs that the corresponding saves return. The brief and the shortlist also have independent version heads |
| `interpretation_id` | The UUID of a campaign criteria interpretation. It is different from the caption-interpretation IDs in a knowledge run |
| `proposal_id`, `scope_digest`, `approval_id`, `task_id` | The saved executable proposal, the exact scope hash, the actual approval and the durable queued work |
| Task `attempt_id`, `execution_id`, `event_id` | The durable attempt, the temporary worker ownership and the terminal completion event. Recovery keeps the attempt and the run |
| Topic key / revision, `window_id`, monitoring `observation_id` | Separate identities for recent monitoring. A monitoring capture is not an ingestion observation until explicit promotion |
| Assessment / alert / notification / investigation / promotion IDs | Separate durable monitoring results. A snapshot investigation and an alert investigation have different owners |
| `operation_id`, measurement/reconciliation/recovery IDs | A cost-operation UUID and stable ledger identities that the caller chooses. It is not an acquisition approval |
| `packet_id`, review-record IDs | The exact operational review selection and the attributed annotation history |

The identity of an external account or content item is `(platform, namespace, resource kind, native string ID, synthetic flag)`. For example, `tiktok / web:public / content / 7632620458235530504` is a supplied sample post. Handles (the @ user names of accounts) and URLs are mutable references. They are not identity keys. An account is not yet a corroborated cross-platform Creator or person. Graph adjacency cannot establish that association.

Keep these times separate:

- source **publication** time
- **capture** time
- **source-as-of** time
- metric **measurement** time
- local **ingestion/import** time
- knowledge **publication** time
- decision **assessment** time

If you import an October capture in November, the import does not refresh it. Digests identify bytes or configuration that did not change. They do not identify relevance. New request IDs mean new logical work. If you change a payload under an old ID, a conflict occurs. Expected versions reject stale edits.

Historical support stays pinned. The **current** permissions to process, display and retain, and the current derivation health, decide what the system can compute or show now. See [glossary](../GLOSSARY.md) and [current-policy ADR](adr/0002-pinned-support-current-policy.md).

```mermaid
flowchart LR
    Local[Local export / bounded collector] --> Ingest[Ingestion run and source observations]
    Ingest --> Canonical[Exact assertions / metrics / derivation]
    Canonical --> Frozen[Frozen dataset membership]
    Frozen --> Rules[Provisional caption interpretations]
    Canonical --> Publish[Explicit knowledge publication]
    Rules --> Publish
    Publish --> Query[Saved current-KB query]
    Query --> Decision[Comparison / shortlist / answer / graph]
    Frozen --> Snapshot[Independent snapshot investigation]
    Recent[Separate recent X window] --> Alert[Volume / provisional semantic alert]
    Query --> Context[Existing-KB alert context]
    Alert --> Context
    Recent -->|selected promotion| Ingest
```

## 4. Offline smoke walkthrough

This path uses local files, PostgreSQL and deterministic rules. It makes no provider or model calls. Do it after `uv sync --locked` and the PostgreSQL startup. Save each JSON response. The shell variables below contain values that you copy from those responses.

### 4.1 Migrate and import the exact curated sample

```bash
uv run --locked smi-ingest migrate
uv run --locked smi-ingest import-snapshot examples/curated/jp-kbeauty-tiktok-2026-10-05/snapshot-manifest.json --actor local-marketer
uv run --locked smi-ingest inspect-set jp-kbeauty-tiktok-public-video-sample-2026-10-05 --actor local-marketer
```

The first import returns `status="imported"`, the exact dataset ID, the digest, the **ingestion** `run_id`, `posts=19` and `accounts=17`. A repeat import returns `status="duplicate"` and the original run and digest. The pinned SHA-256 of the export is `86d5ef8d706266cf256b45683ddb0565a09687f118dbda396f45374ba1f935e8`. The export is a fixed sample of real-world public pages, captured on **2026-10-05 UTC**. It is not synthetic, and it is not a representative survey of the Japanese market.

The `kbeauty` part of the dataset ID refers to K-beauty, that is, cosmetics and skincare brands from Korea. The source posts are from 2023–2026. Full histories, audience geography and sales are absent. (Audience geography is the location of the people who see the content of an account.) The original export IDs stay as lineage. Use the returned **local** IDs in later commands.

```bash
SAMPLE_INGESTION_RUN_ID='REPLACE_WITH_IMPORT_run_id'
uv run --locked smi-ingest register-catalog examples/catalogs/beauty-v1.json --actor local-marketer
uv run --locked smi-ingest prepare-knowledge jp-kbeauty-tiktok-public-video-sample-2026-10-05 beauty-caption-lexicon-v1 --actor local-marketer --request-id guide-knowledge-1
```

Record the `run_id` of the preparation separately as `KNOWLEDGE_RUN_ID`. Then inspect its actual interpretation IDs and coverage:

```bash
KNOWLEDGE_RUN_ID='REPLACE_WITH_PREPARATION_run_id'
uv run --locked smi-ingest inspect-knowledge "$KNOWLEDGE_RUN_ID" --actor local-marketer
```

### 4.2 Publish source support for current-KB workflows

```bash
uv run --locked smi-ingest publish-knowledge "$SAMPLE_INGESTION_RUN_ID" --request-id guide-publication-1 --actor local-marketer
uv run --locked smi-ingest search-knowledge --text APRILSKIN --platform tiktok --max-age-seconds 2592000 --request-id guide-search-1 --actor local-marketer
```

Copy the publication `publication_id` and the search `result_id`. A publication of source support only makes observed facts available. It does **not** automatically include prepared caption interpretations. To assess literal Brand, Product or script criteria in **current-KB** recommendations, explicitly select the permitted caption interpretation IDs that `inspect-knowledge` returns:

```bash
uv run --locked smi-ingest publish-knowledge "$SAMPLE_INGESTION_RUN_ID" --request-id guide-publication-with-claims-1 --interpretation-id CAPTION_INTERPRETATION_ID --actor local-marketer
uv run --locked smi-ingest inspect-publication PUBLICATION_ID --actor local-marketer
uv run --locked smi-ingest inspect-query RESULT_ID --actor local-marketer
```

Repeat `--interpretation-id` for each claim that you intend to publish, up to the selection bounds of the owner. Do not reuse `guide-publication-1` with changed membership. Alternatively, the public Python selection in [6](#6-catalog-interpretations-and-explicit-publication) publishes all supported claims from this bounded run. The saved `guide-search-1` stays pinned. For a query that includes the later claims, use a new request ID.

### 4.3 Make a campaign and inspect a pinned comparison

```bash
uv run --locked smi-ingest start-campaign examples/campaigns/hero-cushion-brief.json --actor local-marketer --request-id guide-campaign-1
uv run --locked smi-ingest prepare-comparison CAMPAIGN_ID BRIEF_ID "$KNOWLEDGE_RUN_ID" --actor local-marketer --request-id guide-comparison-1
uv run --locked smi-ingest inspect-comparison COMPARISON_ID --actor local-marketer
uv run --locked smi-review --actor local-marketer --offline-manifest examples/synthetic/keyword-discovery-manifest.json --offline-route-version offline-keyword-v1
```

Record `campaign_id`, `brief_id` and `brief_version` from the start output. Record `comparison_id` from the comparison output. Open the campaign from `/`: select it in the index, and inspect the frozen comparison from its detail. Below the detail, open the current brief from the brief history. On the interpretation screen, try **Compare current knowledge**. Then choose a method and select **Recommend and save**. This action saves a generated shortlist immediately.

The freshness of its source captures stays explicit. Any refusal or task for coverage-triggered discovery also stays explicit. The synthetic discovery corpus does not guarantee a match for the sample product. Default model actions show unavailable configuration. Do not interpret that as a failure of a live or model smoke test.

### 4.4 Acknowledge and execute one independent offline task

Use the campaign and brief IDs that the previous step returned. This supplied-reference fixture shows the complete path from the queue to publication:

```bash
uv run --locked smi-ingest submit-campaign-task CAMPAIGN_ID --brief-id BRIEF_ID --purpose 'Exercise local fixture acquisition' --request-id guide-task-1 --offline-manifest examples/synthetic/json-manifest.json --actor local-marketer
uv run --locked smi-ingest inspect-task TASK_ID --actor local-marketer
uv run --locked smi-ingest run-offline-task TASK_ID --worker-id local-offline-task-worker
uv run --locked smi-ingest list-inbox --actor local-marketer
uv run --locked smi-ingest inspect-completion EVENT_ID --actor local-marketer
```

The submission returns `task_id` and `status="accepted"` before collection. Inspect the task before you run it. Queued work has no attempt. The worker returns the same task with its attempt and run, actual coverage, outcome and publication metadata. The inbox supplies `event_id`. In the browser, open **Tasks**, the **Lineage** page of the exact task and **Inbox**.

The first command also works with a configuration file: `smi-ingest --config pilot.toml submit-campaign-task …`. Then the manifest of the flag replaces the manifest of the file. If the file has an enabled simulated keyword route, the simulated keyword route is off for this command. The file does not change. A command with another configuration needs a new request ID. An equal request ID with another route version gives `task_request_conflict`.

Synthetic source values are visible only with explicit development visibility (`include_synthetic=yes` where the page offers it). Metadata stays visible by default. Usable captures that exist and are identical can produce `no_usable_update`. Thus a repeat demonstration does not guarantee a new publication. To verify persistence, restart the server and reopen the saved IDs. [Section 25](#25-check-build-and-troubleshoot) describes automated verification separately.

## 5. Direct ingestion, replay, resume and source policy

**Prerequisites and actions.** Migrate PostgreSQL and choose a bounded manifest. These direct fixture operations bypass task admission. They do not publish to the KB:

```bash
uv run --locked smi-ingest ingest examples/synthetic/json-manifest.json
uv run --locked smi-ingest ingest examples/synthetic/html-manifest.json
uv run --locked smi-ingest inspect tiktok fixture:public content fixture-post-1 --include-synthetic
uv run --locked smi-ingest replay OBSERVATION_ID
uv run --locked smi-ingest resume INGESTION_RUN_ID
```

Both fixtures describe one canonical content identity with separate observations and dated `synthetic.views.v1` measurements. (Views are the number of times that people played or opened a post.) Copy `run_id` from the ingest output. Copy an exact local `observation_id` from the inspection. `inspect` is an administrative projection of current values. It does not save a decision or authorize an application actor. Without `--include-synthetic`, the command hides fixture evidence.

**Result and technical path.** CLI → `IngestionRunner` → registered collector → `EvidenceStore` observation/checkpoint/usage/final-input commit → deterministic mapper → `CanonicalWriter` assertions/metrics/derivation commit. The reports show these items separately:

- the coverage of the requested input
- the collected, applied and quarantined counts
- unresolved identities and missing fields
- request and byte limits
- sanitized issues

`complete_for_requested_input` means that the system processed the manifest. It never means platform completeness. `status="partial"` exits 2. Failed actions and task failure exit 1. By default, direct ingest has these bounds: 10 HTTP or collector requests, 100 records and 1 MiB of total bytes. Adapters can apply stricter bounds. `--max-requests`, `--max-records` and `--max-bytes` are direct-ingest options.

**Recovery.** Resume validates the digest of the original request file. It uses saved pending evidence before it collects again. A durably saved final capture can finish at its request or record limit without another call. Replay checks the hash of the retained bytes. With the same mapper and policy, replay reports a duplicate. A later mapper can supersede an earlier derivation.

A new capture or run can append a new dated metric. This is not the same as replay. Replay cannot reconstruct a payload that was not retained. Keep the original files and evidence root for operations that still need them. [Evidence sets](evidence-sets.md) explains frozen imports. [Source integrations](source-integrations.md) describes the bounds of each adapter.

Frozen snapshot import is atomic. To retry it, use `import-snapshot` again. Its import run does **not** use the `resume` of the acquisition runner. You can still replay retained individual imported observations. This does not change the frozen membership.

**Withdrawal and cleanup.** These are explicit operator mutations. They are not ordinary read-only inspection:

```bash
uv run --locked smi-ingest revoke OBSERVATION_ID
uv run --locked smi-ingest expire
uv run --locked smi-ingest reconcile
uv run --locked smi-ingest reconcile-knowledge jp-kbeauty-tiktok-public-video-sample-2026-10-05 --actor local-marketer
uv run --locked smi-ingest reconcile-knowledge --task-runs --actor local-marketer
```

Revoke makes that observation unavailable. `expire` removes retained payloads that are due. `reconcile` removes old unreferenced evidence files after interrupted writes. Knowledge reconciliation clears derived copies that the system can no longer retain. With a dataset ID it clears the copies of that dataset. With `--task-runs` it clears the copies that acquisition tasks built. `--limit` bounds the number of copies of one `--task-runs` call. Public readers apply the current permission and supersession. Downstream owners hide or purge dependent wording synchronously under their contracts.

If a permission comes back, the system does not recreate purged text. There is no universal background deletion service. Exports and input files that an operator saves need their own handling. A pinned manifest gives no permanent right to display.

To add a source, implement the public `Collector.collect` and a deterministic `Mapper.normalize`. Register them with `AdapterRegistry.register`. Keep the native namespaces, coverage, source times, metrics, policy and cost bounds. Collectors and mappers do not write canonical tables. This is a developer extension. It is not a browser feature or a general source editor.

## 6. Catalog, interpretations and explicit publication

**Prerequisites/action.** Import the frozen set and register the catalog as in section 4. Catalog registration is a configuration operation by a named human. Changes under the same catalog ID cause a conflict. For a different document, use a new catalog ID. Brand and Product references are human configuration. They are not observed platform facts.

Preparation uses the dataset, catalog and request identity. The default request is `initial`. A new named request explicitly prepares again.

**Observe/capture.** Save the knowledge `run_id`, the method, catalog and dataset digest, the actual processed and unavailable counts and the caption interpretation `id` values. `inspect-knowledge` and `review-packet KNOWLEDGE_RUN_ID` reopen them. Rules produce exact Unicode `[start,end)` caption spans for literal Brand, Product and topic mentions, kana and PR/Qoo10 markers. (Kana are the Japanese syllabic scripts. A PR marker is text that tells viewers that a post is a paid promotion. Qoo10 is an online shopping marketplace.)

The rules establish no stance, efficacy, Japanese audience, paid contract or sales. Translations and human semantic review start as pending. The browser preparation of a frozen comparison can create its own deterministic knowledge run.

For a bounded sample, the public Python operations below explicitly publish all interpretations that its prepared run currently supports. This is an alternative to repeated CLI `--interpretation-id` arguments. Replace the two run IDs with the values from section 4. Run Python with `uv run --locked python`. Then use this setup for the later examples:

```python
import os
from pathlib import Path
from smi_ingestion.db import Database
from smi_ingestion.evidence_sets import ActorContext

db = Database(
    os.environ.get("SMI_DATABASE_URL", "postgresql://smi:local_only_change_me@127.0.0.1:6543/smi"),
    os.environ.get("SMI_DATABASE_SCHEMA"),
)
human = ActorContext("local", "local-marketer", "human")
automation = ActorContext("local", "local-rule-preparation", "automation")
evidence_root = Path(os.environ.get("SMI_EVIDENCE_DIR", ".evidence"))

from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgeStore, KnowledgePublications

source_run_id = "REPLACE_WITH_IMPORT_run_id"
knowledge_run_id = "REPLACE_WITH_PREPARATION_run_id"
knowledge = KnowledgeStore(db)
prepared = knowledge.read(knowledge_run_id, human)
claim_ids = tuple(i["id"] for i in prepared["interpretations"] if i["state"] == "supported")
support = IngestedEvidence(db).select_run(source_run_id, human)
published = KnowledgePublications(db).publish(
    support, human, request_id="guide-publish-all-claims-1", interpretation_ids=claim_ids,
)
print(published)
```

**Technical path/boundary.** `KnowledgeStore.prepare` reads public frozen evidence that is permitted for processing. It applies pure caption rules and commits provisional interpretations that link to support. `IngestedEvidence.select_run` supplies the exact membership of applied observations, derivations, assertions and metrics. `KnowledgePublications.publish` validates this membership and the selected existing interpretations. Then it commits all membership atomically under source locks. Import, preparation and publication are different stages with different UUIDs.

A publication of source support only needs no extra copied interpretation body. Selected interpretations need their own permitted and current dependencies. If a member is invalid, the system rejects the publication. The request identity binds the ordered selection and the actual producer. A retry with changes causes a conflict. A reopen never silently substitutes newer derivations or restores purged claims.

There is no general catalog editor or translation UI. See [knowledge contract](knowledge.md).

## 7. Search and reopen current knowledge

**Action.** The marketer opens **Knowledge search** at `/knowledge/search`. The marketer supplies literal filters for text, platform, subject and capture. The marketer can also supply freshness seconds and a member limit of 1–100. Then the marketer selects **Search and preserve result**. The exact result page is `/knowledge/results/RESULT_ID`. The CLI equivalent is:

```bash
uv run --locked smi-ingest search-knowledge --text APRILSKIN --platform tiktok --limit 20 --max-age-seconds 2592000 --request-id guide-search-2 --actor local-marketer
uv run --locked smi-ingest inspect-query RESULT_ID --actor local-marketer
```

Where necessary, use the repeatable `--platform` and `--subject-id` options. Where necessary, also use the timezone-aware bounds `--captured-from` (inclusive) and `--captured-to` (exclusive). Python callers use `KnowledgeQueries(db).search(QueryScope(...), human, request_id=..., purpose="display")`. `read(result_id, human)` reopens the result. Source-backed account identities can match even when profile or caption fields are missing.

**Observe/path.** Record `result_id`, the exact manifest, the original and current coverage, and the freshness and health of each source. By default, `KnowledgeQueries` charges at most 5,000 metadata or candidate inspections within a committed publication frontier. It selects at most 100 distinct support bundles in window-local literal relevance order. It saves only source IDs, methods, versions and times. It does no semantic or vector retrieval, and it makes no model or source request. No task approval is necessary.

Literal filters combine at the scope of observation members. The results are not a creator ranking. They are also not a complete inventory of the KB or of the market.

**Permissions/retry.** A new query needs permission to process and permission for the output purpose. A grant for display only cannot authorize computation. Stale but permitted captures stay visible as stale. Missing or future captures stay unknown. Exact retries return the same result before the system considers newer publications. A reopen never runs the search again. To see new publications, use a new request.

The current read policy returns unavailable or superseded metadata without source text. Synthetic mode must be explicitly enabled both at creation and at reopen. The publication page at `/knowledge/publications/PUBLICATION_ID` shows the distinct historical support of the publication and its current health. [Contract](knowledge.md#bounded-current-knowledge-queries).

## 8. Create and revise a campaign brief

**Prerequisites/action.** Register a catalog. Then the marketer opens **Create a brief** at `/?view=new-brief`. The marketer chooses the Brand or Product scope, the objective, the intended market, the platforms and at least one visible criterion. (The objective is the business goal of the campaign, for example more sales. The intended market is the target market, that is, the geographic market that the campaign addresses.) A brand-level scope can omit products.

**Save the brief** sends `POST /api/v1/campaigns` (R1). To revise, the marketer opens `/?view=edit-brief&campaign=CAMPAIGN_ID`, which sends R2. The API checks the brief bounds before it saves: for example at most 50 criteria and at most 2,000 code points for the objective. It refuses a longer value and never cuts it. Where applicable, the marketer supplies the exact native identities of known accounts. The original prose, the dates, the budget and currency, and the audience needs are human inputs. (The audience is the group of people that the campaign intends to reach.) Commercial values that are missing stay unknown. The CLI equivalent is:

```bash
uv run --locked smi-ingest start-campaign examples/campaigns/hero-cushion-brief.json --request-id guide-campaign-2 --actor local-marketer
uv run --locked smi-ingest inspect-campaign CAMPAIGN_ID --actor local-marketer
uv run --locked smi-ingest revise-brief CAMPAIGN_ID YOUR_SUCCESSOR_BRIEF.json --expected-version BRIEF_VERSION --request-id guide-brief-2 --actor local-marketer
```

`YOUR_SUCCESSOR_BRIEF.json` is a JSON document that the operator supplies. It has the same [Brief fields](../examples/campaigns/hero-cushion-brief.json), edited for the new question. Keep the criterion IDs for needs that do not change. `CampaignStore.start` / `revise_brief` are the public Python equivalents. Record `campaign_id`, `brief_id` and `brief_version`. For new work, use the current values from the campaign history.

**Observable result/path.** `/?campaign=CAMPAIGN_ID` shows the brief history and the shortlist history in pages. The interpretation screen (`view=interpretation`, R9) shows the exact original input in full, the immutable executable profile and the actual author and time. `CampaignStore` validates the catalog scope. It appends the human brief and profile in one PostgreSQL transaction. Criteria keep the label, the typed value, include or exclude, required or preference, and `unknown_handling`.

`acknowledge` leaves an explicit exploratory gap. `defer` on a required unknown blocks confirmation and automatic eligibility. Model-generated additions need [section 24](#24-configure-model-and-live-source-operations) and an explicit later selection. They never replace human constraints.

**Boundaries.** When the marketer creates a campaign, the system does not discover a source. It does not contact or hire a creator, and it does not activate an external campaign. Human-only writes and expected heads prevent role forgery and stale overwrites. Retries with an identical request, body and actor reopen the original. For a brief that you really revise, use a new ID.

Historical records from before profiles honestly show no recorded profile. Without support, these items stay unknown: audience geography, fees, availability, contracts, sales and complete history. [Contract](campaigns.md#implemented-briefs-and-actors).

## 9. Compare frozen or current knowledge

| Choice | Action / prerequisite | Captured result and behavior |
| --- | --- | --- |
| Frozen snapshot | Open **Compare a frozen dataset** on the campaign history screen (the legacy page `GET /campaigns/CAMPAIGN_ID/dataset-comparison`), choose a dataset and then **Prepare rule-based comparison**. Alternatively, run `prepare-comparison CAMPAIGN_ID BRIEF_ID KNOWLEDGE_RUN_ID --request-id ...` | The exact dataset, digest and knowledge run, and the enumerated observations. Origins are known, retrieved or both |
| Current KB | On the interpretation screen, choose **Compare current knowledge** (R4) | Independent of frozen datasets. The exact bounded query, stable supported accounts and discovery seeds |

Both choices open the comparison screen `/?campaign=CAMPAIGN_ID&view=comparison&comparison=COMPARISON_ID`. It reads R13 in pages of at most 20 candidates. A page holds fewer candidates when the next candidate would make the response larger than 1 MiB. `inspect-comparison` reopens the same ID. To use a successful interpretation, select **Use this interpretation** on the interpretation screen before the comparison. It must belong to that exact brief. Nothing selects an interpretation by default. The normal CLI frozen comparison has no interpretation flag. For selection, use the browser or the public API:

```python
from smi_campaigns import CampaignStore
campaigns = CampaignStore(db)
comparison = campaigns.prepare_current_comparison(
    "CAMPAIGN_ID", "BRIEF_ID", automation, request_id="guide-current-comparison-1",
    interpretation_id=None, max_age_seconds=2592000,
)
print(comparison)
```

**Inspect.** Open the evidence panels. They show the exact observation, assertion and interpretation IDs, the original caption and spans, and the source links. They also show the source publication, capture, as-of and ingestion times, and the unknowns. Judgments are `satisfied`, `not_satisfied_on_evidence` or `unknown`. A missing mention is not a negative fact.

A current-KB candidate needs one stable supported platform account and at least one permitted published observation. Full profiles, histories and captions are not necessary. Known references with only a handle, or without support, stay discovery seeds. Platform bounds and human publication bounds apply. Unknown publication dates cannot satisfy a configured publication window.

The current-KB bounds are by default 5,000 combined metadata or candidate inspections, 100 support bundles or accounts and three bundles for each account. The system reports each bound independently, with continuation.

**Technical path.** Browser/CLI → `CampaignStore` → frozen `KnowledgeStore`/`EvidenceSetReader` or current `KnowledgeQueries.search`/`account_support` → deterministic caption judgments → pinned comparison. Preparation calls no model or source and saves no shortlist. Required observed exclusions become excluded. Required unknowns with `defer` become deferred. Other candidates are eligible, with explicit gaps. Both methods are deterministic comparisons without rank. They are not performance scores or creator scores.

**Retry/policy.** The same request returns the exact original membership, order and profile, also after new knowledge arrives. A new request against an old brief fails. Revise the brief, then prepare a new comparison. Source locks protect the commit. Races with policy or correction changes can reject it as changed support.

A reopen applies the current policy. It hides dependent wording conservatively and purges explanations and reasons that the system can no longer retain. For newly permitted inputs, use a new successor. The system does not reconstruct old wording. An empty comparison records that no supported candidates are in scope. It does not record an empty market. [Contract](campaigns.md#current-kb-comparison).

## 10. Save recommendations and optionally curate them

### 10.1 Automatic generated revisions

On the interpretation screen, the marketer chooses the method and selects **Recommend and save** (R5). The form has no preselected method. The deterministic method saves a generated shortlist in deterministic current-KB order. The ranked method uses the separately configured bounded Responses route after deterministic eligibility. Neither method has a checkbox for human review or confirmation. The shortlist screen (`view=shortlist`, R14) shows the result. Record these values:

- `shortlist_id` and the version
- the exact comparison and profile
- the producer and method
- the selected, excluded and deferred counts
- the coverage
- any ranking assessment or cost-operation ID

The Python direct owner operations are `CampaignStore.recommend` and `recommend_ranked`. Both take the campaign, the brief and the automation actor. They also take `expected_brief_version`, `expected_shortlist_version`, `request_id`, an optional `interpretation_id`, the synthetic mode and the freshness. Use the head values that `read_campaign` returns. Before any save, the shortlist head is 0. For save-first coverage discovery, use [the composition in section 11](#11-coverage-triggered-discovery-and-explicit-regeneration), as the browser does.

Deterministic selection keeps the encounter order of eligible candidates in the comparison. Model ranking accepts exactly one permutation of eligible candidates. Each candidate has one constrained criterion reason. The reason is one of these:

- supported fit, with its own citations
- an optional preference that observed evidence contradicts, with citations
- limited evidence for unknowns, without citations

The server renders the reasons from codes. Arbitrary factual prose or invented IDs make the result invalid. The model ranking cannot admit excluded or deferred candidates, remove gaps or create human acknowledgments. This is a generated relative fit over provisional support. It is not independent semantic verification.

For deterministic work, the campaign owner saves the comparison, support, order and revision atomically. For model work, it commits a one-use ranking claim before model I/O. It finalizes only a validated current result. A successful empty batch saves an empty revision without a model call.

These model outcomes stay visible with no deterministic fallback to success: failed, blocked, invalid, stale, in-flight or uncertain. Exact retries reopen the same result or claim. They never dispatch a lost response again. The current policy governs **all** actual model inputs and dependent judgments, not only the chosen citations. [Automatic persistence](campaigns.md#automatic-deterministic-shortlist-persistence), [ranking](campaigns.md#bounded-supported-llm-ranking).

### 10.2 Optional human curation and confirmation

On the shortlist screen, the marketer selects **Curate this shortlist**. The curation dialog opens on the comparison screen with the exact source revision. The marketer selects accounts and puts them in order, writes human reasons, cites permitted relevance support and acknowledges recorded unknowns. Then the marketer confirms the review and selects **Save the confirmed shortlist**.

The save sends R6 (`POST /api/v1/shortlists/{shortlist_id}/curations`). It needs `confirmed` true and the current checks of support, required criteria and unknowns. It keeps the original generated revision and its model or deterministic basis. The browser has no draft save. A confirmed empty selection records a deliberate deferral.

The basic frozen-comparison CLI supports a selections file that the user creates:

```bash
uv run --locked smi-ingest save-shortlist COMPARISON_ID selections.json --expected-version SHORTLIST_VERSION --request-id guide-human-draft-1 --actor local-marketer
uv run --locked smi-ingest save-shortlist COMPARISON_ID selections.json --confirm --expected-version NEXT_SHORTLIST_VERSION --request-id guide-human-confirm-1 --actor local-marketer
```

`selections.json` is a list of `candidate_id`, human `reason`, `support_ids` and `acknowledged_unknowns` from that comparison. `[]` records a deliberate deferral. For ordered curation from a source revision, use the browser or the public `save_shortlist(..., source_shortlist_id=..., selections=..., ...)`. The order of the submitted `Selection` tuple sets the saved zero-based positions. `Selection` has no position field. R6 keeps the order of its `selections` list.

The basic CLI has no source-successor flag. Use the returned or current shortlist version, not the brief version. A revised brief needs a new comparison. Stale or changed requests cause a conflict. They do not replace history. After a 409, the browser keeps the permitted edits, the selection and the original request ID, and shows the current heads.

Unavailable support withholds saved and submitted reasons. A save or a confirmation does no outreach, makes no contract and activates no campaign. (Outreach is contact with a creator to propose a collaboration.) [Curation contract](campaigns.md#human-shortlist-persistence).

## 11. Coverage-triggered discovery and explicit regeneration

**Prerequisites/action.** Browser recommendations (R5) use `CampaignRecommendations.recommend_with_disposition`. It combines a `CampaignStore` with configured `AcquisitionTasks` and a specific authorized campaign automation. To configure the same offline journey in the Python session, reuse `campaigns` from section 9:

```python
from smi_tasks import AcquisitionTasks, OfflineRoute, TaskAuthority
from smi_tasks.campaigns import CampaignRecommendations

tasks = AcquisitionTasks(db, route=OfflineRoute(
    Path("examples/synthetic/keyword-discovery-manifest.json"), "offline-keyword-v1",
), authority=TaskAuthority(
    campaign_automations=frozenset({automation.actor_id}),
    proposal_approvers=frozenset({human.actor_id}),
))
recommendations = CampaignRecommendations(campaigns, tasks)
saved = recommendations.recommend(
    "CAMPAIGN_ID", "BRIEF_ID", automation, ranked=False,
    expected_brief_version=1, expected_shortlist_version=0,
    request_id="guide-recommend-1", max_age_seconds=2592000,
)
print(saved)
print(recommendations.read(saved["shortlist_id"], human))
```

The numeric heads above apply only to a campaign that you just created. For a campaign that exists, use the actual current heads. `ranked=True` needs a model-configured `campaigns` from section 24.

**Observe/path.** First, the campaign owner commits its supported generated shortlist, even if it is empty. The saved coverage policy `supported-campaign-coverage-v1` needs all of these:

- three eligible accounts
- three accounts with a satisfied supported include criterion
- three accounts whose entire support has known, nonfuture captures within 30 days

These are local operational thresholds. They are not validated marketing targets. Then the task-side composition records exactly one disposition for each shortlist: `not_needed`, `refused` with a reason, or `submitted` with a `task_id`. The saved recommendation stays readable during a refusal, a wait or a failure. Task admission and the disposition commit together, separately from the first save. If the admission fails after the save, R5 still returns the saved shortlist with the disposition `not_recorded`.

Discovery scope is deliberately narrow. It uses the exact catalog name and `product:ID` of the first human product. If there is no product, it uses the exact brand name and `brand:ID`. The window is the 30 days before the saved assessment instant, intersected with the human publication bounds. It uses the configured TikTok keyword capability. It does not use the objective or model prose, or every alias or platform.

These conditions can cause a refusal:

- a brief that is not for TikTok
- an empty window
- a missing capability or route
- a stale brief
- unavailable support
- a denied policy

A mixed-platform scope labels the platforms that the discovery did not search. The offline corpus can return nothing. An import of old captures cannot satisfy freshness.

**Execute and regenerate.** Copy the `task_id` that the disposition returns. If the disposition is `not_recorded`, select **Try the discovery admission again** on the shortlist screen (R7). R7 admits one time only. Then run `run-offline-task TASK_ID` separately. A usable or partial durable completion with current usable publication links offers regeneration. The completion value `regeneration_href` is non-null while an offer is open. It is not a link to open. The offer screen is `/?view=offer&offer=EVENT_ID`. The inbox link opens it (R15). Follow the brief link to examine the current human brief and its criteria on the interpretation screen. Explicitly select any successful interpretation of the current brief. Then select **Regenerate and save a successor** (R8).

The action saves one successor generated shortlist with the original actual deterministic or ranked method. An event has at most one successor. The successor can stay unchanged or empty. The action never changes the old shortlist. It does not upgrade a deterministic method only because a model is now configured.

`regeneration_offer(event_id, human)` reads the context. `regenerate(event_id, human, producer=automation, brief_id=..., expected_brief_version=..., expected_shortlist_version=..., request_id=..., interpretation_id=None)` is the public action. Record its request, outcome, successor and cost IDs. If the ranked configuration is missing, there is no fallback. Exact retries recover the nested request and claim identities without a second model request. Stale new heads fail visibly.

A no-update result, a failure or a loss of publication permission removes the regeneration offer. The historical completion stays. If the cost allowance is exhausted, the task stays waiting and can resume. When you correct the control, the same task can resume. But the system does not silently admit again a historical refusal for source or configuration reasons. [Coverage](campaigns.md#automatic-coverage-and-discovery), [regeneration](campaigns.md#explicit-regeneration-after-discovery).

## 12. Proposals, task acknowledgment, worker and recovery

### 12.1 Save scope, approve it, then acknowledge a task

Work that a campaign configures and schedule authority are different from work that the assistant starts. Assistant proposals always need exact approval by a named human. For a supplied offline query proposal, use the supplied scope and keyword manifest:

```bash
uv run --locked smi-ingest save-proposal examples/synthetic/keyword-discovery-proposal.json --offline-manifest examples/synthetic/keyword-discovery-manifest.json --offline-route-version offline-keyword-v1 --request-id guide-proposal-1 --actor local-assistant
uv run --locked smi-ingest inspect-proposal PROPOSAL_ID --actor local-marketer
uv run --locked smi-ingest approve-proposal PROPOSAL_ID --scope-digest SCOPE_DIGEST --request-id guide-approval-1 --approve-exact-scope --actor local-marketer
uv run --locked smi-ingest submit-approved-task PROPOSAL_ID --approval-id APPROVAL_ID --scope-digest SCOPE_DIGEST --request-id guide-approved-task-1 --actor local-assistant
```

Record the actual `proposal_id`. Inspect its entire saved scope, digest and limits. Record the approval `approval_id`. Then record the submission `task_id`. The CLI records the proposal and the submission as automation. It records the approval as its configured human.

In the browser, the sequence is **Proposals**, then the supplied scope, then the saved exact review, then explicit human approval. This sequence does the separated approval and task acknowledgment. It does not execute the task. A changed scope needs another saved immutable proposal and a new approval. It never uses an edit of the approved revision.

The example query is `sunscreen review`, with the subject `product:sunscreen` and the publication interval `[2026-10-01, 2026-10-10)` UTC. Those subject strings are exact discovery labels in the local corpus. They are not knowledge canonical-subject UUIDs, and they do not make a free-form research agent.

Keyword discovery needs exactly one query, 1–30 subjects and timezone-aware bounds (inclusive from, exclusive before) of up to 366 days. Every query term must literally occur in the caption. Any subject must match, and the publication time must fit. The results follow the order of the source response without a selection policy. With a pinned selection policy, they follow the bounded recency and engagement order. There is one simulated record for each page and request. Invalid selection fields cause quarantine. Valid subsets can publish partially.

The fixture corpus bounds are 1 MiB and 100 records. A `fixture-json` route only reads supplied references. Purpose or search metadata does not change it into keyword discovery.

### 12.2 Execute one returned task

```bash
uv run --locked smi-ingest inspect-task TASK_ID --actor local-marketer
uv run --locked smi-ingest run-offline-task TASK_ID --worker-id local-offline-task-worker
uv run --locked smi-ingest inspect-task TASK_ID --actor local-marketer
```

The Python equivalent is `OfflineTaskWorker(db, evidence_root).run_one(task_id, ActorContext("local", "local-offline-task-worker", "automation"))`. A task must exist first. The default hard limits of a task are ten requests, ten pages, ten records and 1 MiB of bytes. Before admission, a trusted `OfflineRoute(..., limits=RunLimits(...))` can configure positive request, page and record bounds up to 100, and bytes up to 10 MiB. Recovery cannot broaden the saved scope, digests or limits. There is one durable attempt and run, also across recovery.

```mermaid
sequenceDiagram
    participant H as Human / configured service
    participant T as AcquisitionTasks
    participant W as Explicit run_one worker
    participant I as Ingestion owners
    participant K as KnowledgePublications
    participant N as CompletionInbox
    H->>T: admit exact authorized scope
    T-->>H: task_id, queued (no collection)
    W->>T: own task session; save attempt and run
    W->>I: bounded collection, evidence and canonical commits
    W->>T: persist exact prepared support
    W->>K: validate and publish permitted selection
    K->>T: atomic task-owned publication receipt
    W->>T: terminal outcome + completion event
    H->>N: reopen event, historical coverage, current links
```

**Observe.** Task detail shows the state (queued, running, waiting or terminal) and the immutable authority. It shows the initiator and approver, the actual attempt producer and recovery actors, and the ingestion run. It also shows the phase and counts, the prepared support and the publication receipt. The outcome is one of `usable_update`, `partial_update`, `no_usable_update` or `failure`.

A partial collection or normalization can publish a valid subset. Pending or unpublished records are not KB knowledge. Empty or unchanged captures that are currently usable make no new publication. They do not establish that the content is absent from the market.

**Expected outcome.** With the supplied proposal and keyword manifest of [section 12.1](#121-save-scope-approve-it-then-acknowledge-a-task), the first publication of this post in the workspace gives `usable_update` with one published post. The post has the publication time 2026-10-03, and the proposal has an explicit interval that includes it. Thus the date of the run does not change this result. An equal later run with new request IDs gives `no_usable_update` and makes no new publication.

### 12.3 Recovery, inbox and stopping boundaries

After a process interruption, inspect and invoke **the same `task_id`** again. A PostgreSQL session advisory lock and an execution ID fence workers that compete, and all dependent local effects. A disconnected worker loses authority. Recovery keeps the committed attempt, run, prepared support and publication producer. It does not start again from the beginning. A paused worker that is still connected still owns the task.

No transaction spans source or model I/O. The publication and the task receipt commit atomically. The terminal outcome and one completion event are a later atomic commit. Thus a publication can be committed while the completion is pending. A public request string alone cannot make a task-owned receipt.

`provider_pending` can resume its existing bounded operation if the adapter explicitly supports it. `provider_operation_ambiguous` cannot resume. It never sends again an operation that possibly caused a charge. These reversible gates before dispatch can keep a task waiting: an exhausted cost allowance, an operator pause or another gate. Another request ID cannot make a lost dispatched response or cost identity safe.

No general command to cancel, requeue or reset a task is installed. To stop, do not invoke undispatched work. Alternatively, interrupt a process and inspect the committed state. An interruption cannot cancel an external request that was already sent.

```bash
uv run --locked smi-ingest list-inbox --actor local-marketer
uv run --locked smi-ingest inspect-completion EVENT_ID --actor local-marketer
uv run --locked smi-ingest reconcile-completions --actor local-marketer
```

`CompletionInbox.read_task(task_id, human)` finds an exact event outside the bounds of the recent list. The inbox screen N1 at `/inbox` and `/inbox/EVENT_ID` shows the durable events without source content. It shows the original actual counts separately from the current usability of the publication. Reconciliation repairs missing local completion events. It does not execute acquisition.

A source withdrawal can remove current links without a change to the historical outcome. The optional [email channel](#25-inbox-and-email-notifications) sends source-free emails. There is no Slack transport. [Full task contract](tasks.md).

## 13. Ask knowledge and follow a gap to a new answer

**Prerequisites.** Committed permitted publications support a question. Asking in the browser needs conversation storage: the `[conversations]` section of the pilot configuration with `enabled = true` ([development](development.md#conversation-settings)). Without it, `/knowledge/questions` shows that asking needs conversation storage, and every conversation read and command except the answer read answers 503 `conversation_persistence_disabled`. The single saved answer page `/knowledge/answers/ANSWER_ID` stays open in both cases. Answers that use a model and are not empty need an explicit model route, transport, credential and cost configuration ([24](#24-configure-model-and-live-source-operations)). At default startup, the system reports that this configuration is unavailable. If the published support is empty, the system can produce an explicit missing-information result without a call. A failure of the model, the configuration or the cost control alone is not a research gap.

**Answer action and result.** Do these steps in the browser:

1. Open the **Knowledge assistant** destination, `/knowledge/questions`. The rail shows your saved conversations, newest first.
2. Start a conversation (**Start the conversation**). The title is optional (at most 120 code points). Select synthetic evidence only for a development check. You cannot change the title or the synthetic choice later.
3. Type a free-form question in the composer (at most 4,000 UTF-8 bytes) and press Enter. Shift+Enter adds a new line. The screen accepts the turn and then prepares its answer without another action.
4. While the turn is `accepted` or `preparing`, the screen reads the log again every 3,000 ms. A turn that prepares for more than 120 seconds shows `interrupted`. The screen does not send the model call again.
5. Open the sources of the turn. Record `answer_id`, the exact query and input IDs, the status and limitations, the method, model and bounds, the context of the turn, the usage and `operation_id`.
6. Send a follow-up question in the same conversation. The newest prior questions of the thread go to the model as context references (at most 10 turns and 16,384 bytes, as the configuration sets). They are human statements, not evidence. The scope of each turn comes from its own question only.

`/knowledge/conversations/CONVERSATION_ID` reopens the thread, and `/knowledge/answers/ANSWER_ID` reopens one answer, after a restart and without a transport. The unsent text of each thread stays as a saved draft. The old literal narrowing field is gone from the browser; `smi-ingest ask-knowledge` still accepts `--text`.

To remove a conversation, select the confirmation and then **Delete the conversation**. The deletion removes the title, the questions and the draft, and the question words of each answer. The answers, the costs, the journeys and the tasks stay. Conversations and drafts also expire after the configured retention; run `smi-ingest expire-conversations` to remove expired rows ([development](development.md#conversation-expiry)). The public operation for one answer without a conversation is:

```python
from smi_assistant import KnowledgeAssistant
assistant = KnowledgeAssistant(db, model_route=route, model_transport=transport, model_credential=credential)
answer = assistant.ask("Which Hero Cushion mentions are supported?", human, request_id="guide-answer-1")
print(answer)
```

Here, section 24 explicitly constructs `route`, `transport` and `credential`. They are not ambient configuration. `ask` derives versioned literal interests from the original question and the pinned catalogs. It uses up to 20 members within the default budget of 5,000 inspections and a default capture-age threshold of 30 days. A blank optional `scope=QueryScope(...)` also derives interests. Explicit interests stay deliberate and cannot have more than 20 members.

The system diagnoses a generic browse without terms. Informative nonmatches stay empty. The operation projects at most 100 original assertion, metric or interpretation facts. One model without tools selects up to 20 exact IDs and a fixed uncertainty code. The application renders **extractive findings** from the owners. It does not render arbitrary generated factual prose.

All actual model inputs, including facts that the model did not select, govern a reopen. Newer publications never change the saved answer.

**Exact gap-to-update sequence.** The original human requester is the marketer who asked the question. For this requester, a supported gap of type missing, ambiguous, stale or unavailable offers **Propose bounded enrichment**. The requester does the steps below in the browser:

1. Inspect the gap of the original answer and its input coverage in the sources of the turn. Follow **Propose bounded enrichment for this answer**, which opens `/knowledge/answers/ANSWER_ID/enrichment/new`.
2. Supply the human intent (`refresh`, `fill` or `expansion`), one exact query, exact subjects and a bounded publication window. The configured keyword capability, route and limits stay under the control of the server.
3. Save the proposal. Record `journey_id`, `proposal_id` and `scope_digest`. `/proposals/PROPOSAL_ID` shows the exact immutable scope and the actual automation proposer. `/assistant-enrichments/JOURNEY_ID` shows the follow-up: the answer, the gap, the link to the proposal, the task and the completion. The save gives no approval and creates no task.
4. If the scope needs a change, save a **new** proposal revision with a new request. Review its new digest. The earlier approval cannot cover it. Do not change or reuse the identity of the earlier proposal.
5. On `/proposals/PROPOSAL_ID`, separately select the displayed acknowledgment of the exact-scope review. Approve as the actual configured human (**Approve this scope**). Record `approval_id`. The approval creates no task and does no collection.
6. Submit the saved approval on the same page (**Send the task for this approval**). Record the `task_id` that the system queues. One approval admits at most one task. This POST does no collection.
7. Invoke the independent one-shot worker for that exact task. Reopen the journey and the task while the task is queued, running or waiting.
8. Reopen **Actual completion** and its exact event and publication links. A fetch success or prepared support alone is not sufficient. Only a committed publication is usable knowledge.
9. Use **Ask a later question** to open the conversation screen, and send a **new explicit question** as a new turn. It can read newly published support. The original answer and its empty or old membership stay unchanged.

`AssistantEnrichment(assistant, tasks)` supplies `context`, `propose`, `read`, `approve`, `submit` and `find_journey`. `propose(answer_id, human, request_id=..., intent=..., subject_ids=(...), search_query=..., published_from=..., published_before=...)` saves the linkage with a new nested proposal request. `approve(journey_id, human, scope_digest=..., request_id=...)` records only the approval of a configured human through the approval owner and creates no task. `submit(journey_id, human, approval_id=..., scope_digest=..., request_id=...)` submits one task from that saved approval through the submission owner. `find_journey(proposal_id, actor)` gives the journey that saved a proposal, or None for a supplied proposal. Work that is materially broader needs a new scope and approval, also outside registered keywords.

Retries with the same request, actor and body recover the exact claims, the proposal and approval identities and the task acknowledgment. They do not make another task or model call. One approval authorizes at most one logical task. A loss of source policy can withhold findings and current links, but it does not erase the completion. No autonomous research or tool loop is installed. [Answer contract](knowledge.md#bounded-free-form-knowledge-answers), [journey contract](tasks.md#assistant-knowledge-gap-enrichment).

## 14. Configure keywords and acknowledge due work

**Prerequisites/action.** Use a route that can do keyword discovery. Migrate. Then start the server with explicit operator authority:

```bash
uv run --locked smi-review --actor local-marketer --schedule-operator --offline-manifest examples/synthetic/keyword-discovery-manifest.json --offline-route-version offline-keyword-v1
```

Open `/schedules` (the D1 screen). Enter the time zone, the daily `HH:MM`, 1–30 lookback days and the shared daily allowance. Add one row for each keyword: the key, the query and the subject IDs (one for each line). Select **Save successor configuration**. Keep the stable keys when you edit. To record live authority, select the confirmation and then **Activate live**. A settings save never changes the mode, and it is blocked while the schedule is live. The initial form suggestions are UTC, 09:00, a seven-day lookback and **50 total** new posts across at most ten registrations. They become authority only when you save them.

To pause future registered occurrences, save an empty keyword list. This does not cancel acknowledged tasks. The trusted Python equivalent is:

```python
from smi_tasks import AcquisitionTasks, OfflineRoute, TaskAuthority
from smi_tasks.schedules import ScheduledDiscovery
schedule_tasks = AcquisitionTasks(db, route=OfflineRoute(
    Path("examples/synthetic/keyword-discovery-manifest.json"), "offline-keyword-v1",
), authority=TaskAuthority(schedule_operators=frozenset({human.actor_id})))
schedules = ScheduledDiscovery(schedule_tasks)
configured = schedules.configure({
    "timezone": "Asia/Seoul", "daily_at": "09:00", "lookback_days": 7,
    "daily_allowance": 50,
    "keywords": [{"key": "sunscreen", "query": "sunscreen review", "subject_ids": ["product:sunscreen"]}],
}, human, expected_version=0)
print(configured)
print(schedules.tick(human))
```

Use expected version 0 only for the first save. Later, use `schedules.read(human)["version"]`. Most writes are bound to a request, but schedule configuration is protected by `expected_version` and **has no `request_id` parameter**. A repeat of a successful save with its old version causes a conflict. Reopen first.

**Observe/execute.** Save the configuration version and digest, the stable keyword keys, `accounting_day`, `occurrence_id`, the disposition and reason, and every returned `task_id`. **Acknowledge due tasks** (`POST /api/v1/schedules/tick`) or `tick(human)` handles at most ten due occurrences of the current day. It does not collect. Execute each returned task with `run-offline-task`. The fixed example corpus has historical publication dates in October. Thus a current seven-day scope at a later time can correctly return no matches. A schedule does not rewrite the corpus or the window to make a yield. A schedule over the bundled corpus gives `no_usable_update` when its lookback does not include 2026-10-03. For a result that does not depend on the date, use the proposal of [section 12](#12-proposals-task-acknowledgment-worker-and-recovery), which has an explicit interval.

**Technical path/boundaries.** `ScheduledDiscovery` pins original configuration/initiator/local day → `AcquisitionTasks.submit_scheduled` acknowledgment → explicit worker → normalized identity/current-policy check → atomic shared `ScheduledPostAllowance` admission with canonical writes → publication/completion. The first configured accounting timezone is fixed. Day boundaries are at local midnight. Edits, removal, re-registration and restart do not reset an occurrence or its consumption. The system does not catch up missed earlier days.

Known duplicate post identities and refresh captures consume no more new-post debit. Concurrent duplicate discoveries run in series. Unknown, quarantined, out-of-scope or cap-excluded records do not become admitted posts. The daily allowance, the HTTP, request, byte and record bounds, and money are independent. The value 50 is not a yield for each keyword, and it is not a throughput promise.

Offline optional avoidance uses `OfflineRoute(..., discovery_policy=DiscoveryPolicy(max_capture_age_seconds=86400, processing_revision="canonical-v1"))` from `smi_tasks.discovery`. It compares the exact query, subjects, window, input, mapper and processing context. It also checks the current usable support of every original capture. Fresh complete reuse creates **zero** source dispatch, cost dispatch, daily debit or new publication. Inspect the persisted discovery decision of the task and the links to the earlier task and publication.

Unknown or stale captures, partial work and quota exclusions stay eligible. Without configured freshness, the avoidance records an unconfigured policy. Local import and publication clocks never prove a fresh capture. A changed policy or configuration needs a new admission. A recorded live schedule activation uses explicit `live=True`, trusted enablement and pinned route authority. It still has independent gates at execution ([24](#24-configure-model-and-live-source-operations)). [Schedule contract](tasks.md#registered-offline-keyword-schedule), [avoidance contract](tasks.md#capture-based-discovery-avoidance).

## 15. Investigate a frozen snapshot without a campaign

**Prerequisites/action.** Import a dataset and register its catalog. Then the marketer opens **Investigations**, `/investigations/new`. The marketer chooses a product, brand or topic, the intended market and platform scope, a question, and optional publication or language constraints. The marketer saves the investigation, chooses a frozen dataset and then prepares the insight. (An insight is a versioned finding that answers the investigation question, with its evidence and limits.) The system creates no campaign. The public Python equivalent is:

```python
import json
from smi_monitoring import InvestigationScope, MonitoringStore
monitoring = MonitoringStore(db)
scope = InvestigationScope.from_document(json.loads(Path("examples/monitoring/hero-cushion-scope.json").read_text()))
investigation = monitoring.start(scope, human, request_id="guide-investigation-1")
insight = monitoring.prepare_insight(
    investigation["investigation_id"], investigation["scope_id"], knowledge_run_id,
    automation, expected_version=0, request_id="guide-insight-1",
)
print(investigation, insight)
```

**Observe/path.** Record `investigation_id`, `scope_id`, the scope version and `insight_id` with the insight version. `/investigations/ID` and `/insights/ID` keep the histories. `MonitoringStore` reads the exact knowledge run and frozen evidence through public owners. It applies the literal scope and removes duplicate content and account identities. It saves pinned findings, counts and spans.

Expand the source evidence to see the originals, dates and limitations. The script method cannot establish the caption language. Thus an explicit language constraint gives `not_assessable`. For a literal scope without a language claim, leave the constraint empty.

**Boundaries/retry.** Snapshot results have `baseline=null` and `trend_status="not_assessable"`. They cannot show growth or continuous market change. New scope and answer versions use separate expected heads and request IDs. New knowledge does not refresh old insights. Policy or correction changes at commit time can reject the preparation.

If a dependency is withdrawn, the system withholds the whole dependent finding or aggregate, including the matching count membership. It does not recompute history. A loss of retention permanently purges finding bodies. Preparation makes no source or model request. Translations and human adjudication stay pending. [Contract](monitoring.md#scope-and-preparation).

## 16. Configure and poll recent X offline

### 16.1 Policy and topic setup

Recent X (the social media platform X) has its own storage for topics, captures, windows and retention. It needs no catalog, campaign, canonical post ingestion or KB publication for each post. A mutation needs a named monitoring operator and a source policy that exists. Policy writes and withdrawal are public **Python** operations. They are not browser or CLI flags:

```python
from smi_monitoring.recent import RecentMonitoring, OfflineXRoute
recent = RecentMonitoring(db, route=OfflineXRoute(Path("examples/monitoring/recent-x.json")),
    operators=frozenset({human.actor_id}))
recent.set_policy({
    "context_id": "offline-x", "can_process": True, "can_display": True,
    "can_retain": True, "revoked": False, "expires_at": None,
}, human, expected_version=0)
topic = recent.configure("cushion", {
    "query": "cushion", "cadence_minutes": 60, "window_minutes": 120,
    "max_records": 10, "retention_hours": 24, "source_policy_id": "offline-x",
}, human, expected_version=0, request_id="guide-topic-1")
print(topic)
```

For successors, use the exact current versions of the policy and topic. The word `offline-x` alone gives no permission. The example topic `cushion` refers to a cushion compact, which is a foundation makeup product. Then make the topic form and the offline collection of the M1 screen available:

```bash
uv run --locked smi-review --actor local-marketer --monitoring-operator --recent-x-fixture examples/monitoring/recent-x.json
```

Open **Market monitoring**, `/monitoring/topics` or `/monitoring/topics/cushion` (the [M1 screen](local-review.md#monitoring-workspace-and-the-m1-screen)). Enter the settings and select **Save topic revision**. Each save appends an immutable revision and changes no activation. The topic settings need these values:

- a literal query of 1–200 characters
- a cadence of 1–1,440 minutes
- a window of 1–10,080 minutes
- max records of 1–100
- a retention of 1–720 hours
- an existing policy ID

The screen cannot set the clock, the actor or the source route, and it cannot write a policy. With the default startup, the screen shows the saved history and no enabled form (read-only).

### 16.2 Window and deliberate historical demonstration

A manual poll accepts an explicit timezone-aware `window_end` aligned to the saved UTC-epoch cadence. A **new** window must end within the preceding seven days and not later than the trusted clock. `recent.poll("cushion", WINDOW_END, human)` or **Collect bounded offline window** in the topic view creates or reopens one logical `(topic, normalized end)`. Record `window_id`, the topic revision and the monitoring observation UUIDs. The original configuration and membership stay after edits and retries. `read_window`, `read_observation`, `timeline(key, human, limit=50, offset=0)` and the topic view reopen them without the fixture route.

The bundled fixture has one **synthetic** post, published `2026-10-28T10:30:00Z` and captured and measured `2026-10-28T11:00:00Z`, with declared **partial** coverage. It is historical input. With a real later clock, a current window can exclude it. If you select its old window, the window can be too old to admit. Its 24-hour capture-based body deadline is already expired. Import time cannot change these facts.

For a deliberate bounded demonstration, use a separate demo database or schema that the operator creates. Migrate it explicitly. Then compose **only that demo's** store and server with a fixed clock. Keep this same clock on readers. If a reader uses the actual clock later, it can permanently purge expired bodies:

```python
from datetime import datetime, timezone
demo_clock = lambda: datetime(2026, 10, 28, 12, tzinfo=timezone.utc)
recent = RecentMonitoring(db, route=OfflineXRoute(Path("examples/monitoring/recent-x.json")),
    operators=frozenset({human.actor_id}), clock=demo_clock)
# Run the policy/topic setup above in this isolated demo using this recent object.
collected = recent.poll("cushion", "2026-10-28T12:00:00Z", human)
print(collected)
print(recent.read_window(collected["window_id"], human))
```

To serve the same bounded historical view, use `ReviewApp(db, actor_id=human.actor_id, recent_x_route=recent.route, monitoring_operator=True, monitoring_clock=demo_clock)` with `make_server` as in section 24. Do not freeze a production clock. Do not describe the historical fixture as evidence of today. The bundled one-post partial fixture cannot establish an assessable volume baseline or a semantic alert with mixed positions. For those paths, use local synthetic evidence that you construct deliberately, or the relevant tests. Keep honest sample timestamps and coverage.

The fixed clock applies only to the recent owner and to the alert and read views that you compose explicitly. **Promotion crosses into ingestion, whose source-policy checks use actual UTC wall time.** Thus a historical recent body can show under the frozen clock while promotion fails with `processing_not_permitted`. The cause is that its inherited 24-hour deadline is actually expired. A frozen recent clock cannot authorize expired KB support. To exercise promotion, use the separate current-time synthetic recipe below.

### 16.3 Current-time synthetic demonstration for promotion

This optional recipe creates a new **operator-owned local demo file**. It does not change the bundled fixture. Its text, native ID and metrics are deliberately synthetic. Its generated dates describe a simulated capture now. They do not describe a refreshed real-world observation. Its declared coverage stays **partial**.

Run the recipe only when you intentionally populate a local demo workspace. No source or model request occurs. Use the common `db`, `human`, `Path` and imported recent classes from the Python examples above:

```python
import json
from datetime import datetime, timedelta, timezone

demo_now = datetime.now(timezone.utc)
demo_end = demo_now.replace(minute=0, second=0, microsecond=0)
demo_capture = demo_end - timedelta(minutes=10)
demo_path = Path.home() / "smi-local-demo" / "recent-x-current.json"
demo_path.parent.mkdir(parents=True, exist_ok=True)
demo_path.write_text(json.dumps({
    "coverage": "partial",
    "records": [{
        "capture_id": "synthetic-current-demo-" + demo_end.isoformat(),
        "native_id": "11",
        "text": "Synthetic cushion current-clock promotion demo; no live X observation.",
        "published_at": (demo_end - timedelta(minutes=30)).isoformat(),
        "captured_at": demo_capture.isoformat(),
        "metric_measured_at": demo_capture.isoformat(),
        "metrics": {"like_count": 4},
    }],
}))
current_recent = RecentMonitoring(db, route=OfflineXRoute(demo_path),
    operators=frozenset({human.actor_id}))  # Actual clock, no frozen clock.
current_recent.set_policy({
    "context_id": "offline-x-current-demo", "can_process": True, "can_display": True,
    "can_retain": True, "revoked": False, "expires_at": None,
}, human, expected_version=0)
current_recent.configure("cushion-current-demo", {
    "query": "cushion", "cadence_minutes": 60, "window_minutes": 120,
    "max_records": 10, "retention_hours": 24, "source_policy_id": "offline-x-current-demo",
}, human, expected_version=0, request_id="guide-current-demo-topic-1")
current_collection = current_recent.poll("cushion-current-demo", demo_end.isoformat(), human)
current_window = current_recent.read_window(current_collection["window_id"], human)
print(current_window)
```

Record the returned `window_id` and its local observation UUID. Do the promotion promptly within the actual retention deadline, as section 18 shows. Before you run the configuration again, reopen the policy and topic versions that exist. Do not save version 0 repeatedly. Do not reuse a topic request with different settings. For an exact retry, reuse the same logical window.

Keep the generated dates and the file as provenance for this demonstration. Another deliberate simulated capture needs a new window and time identity. A change to the file bytes cannot replace a saved capture. Remove the file that the operator manages when you finish. Product tombstones and retention stay under the control of their owners.

### 16.4 What is saved and what expires

**Technical path.** `RecentMonitoring` operator/policy/window validation → one bounded local `OfflineXRoute` file read → literal query/publication-window selection → deduplicated capture ordering/cap → original window/capture/acquisition/coverage commit. The hard file limits are 262,144 bytes and 200 records. Capture identity uses the native post and the original capture time. If the capture time is unknown, it uses the conservative original publication or measurement context. A new name for a fixture capture label cannot create freshness.

Missing or invalid eligibility, an unknown capture, a withdrawal or a truncation makes a nominally complete sample partial. An empty complete local selection does not establish that the content is absent from the market. Market coverage is always unknown.

The M1 screen and the M2 window view label the publication, capture, measurement, import and deadline times separately. They keep the original meanings of the source metrics. Counts that the fixture does not have are unknown, not zero. The window list and the capture list of a topic each show one page of 25 by default (`limit` 1–100). **Next** and **First page** replace the page. Each saved window and capture stays reachable through `next_cursor`.

**See the stream over time.** The panel **Stream over time** of the topic view shows the intervals of the topic as a chart and a table. Select a metric and the number of intervals on one page. **Older intervals** and **Newest intervals** change the page. Select a point to open its evidence. A missing interval shows its reason and is not a zero. An empty interval between two activations shows that no collection was scheduled. The chart shows only samples that are retained and permitted, so an old interval can lose its value. It does not measure the market. [Interval history](monitoring.md#interval-history).

The audit caps include 50 topics, 100 revisions for each topic, 1,000 windows for each topic and 20,000 observations for each workspace. If an operation goes above a cap, it fails. It does not silently erase history.

**Lifecycle.** Public operations check the current purpose permission and retention again. If the capture time is known, the body deadline is `min(original_capture, first_import) + retention_duration`. If the capture time is unknown, the deadline is `first_import + retention_duration`. Capture reuse can make the deadline shorter but never longer. `recent.withdraw("NATIVE_X_ID", human)` permanently removes every copied body for that post. It also blocks future captures.

Policy denial, revocation, expiry or local expiry permanently clears the text and metrics. The safe times, IDs and coverage stay as tombstones. A retry, a permission recovery or a later import cannot restore a purged body. The operator manages the original local fixture file. The offline route enables no daemon and no live X request. [Contract](monitoring.md#bounded-offline-recent-x-evidence).

## 17. Assess volume and provisional quality positions

### 17.1 Quantitative distinct-post volume

**Prerequisites/action.** Save two complete, permitted, comparable windows. They must have equal, positive, nonoverlapping durations. They must have the same topic, query, cadence and source-policy context. They must also have the same acquisition, schema, sampling and actual bounds. The baseline must end by the start of the detection. Configure the thresholds explicitly. There are no production defaults:

```bash
uv run --locked smi-review --actor local-marketer --monitoring-operator --monitoring-volume-threshold '{"minimum_baseline_posts":1,"minimum_increase_posts":3,"minimum_ratio":3}'
```

These values are sample signal choices. They are not statistical recommendations. You can assess windows that exist without a collection route. Open the topic view, `/monitoring/topics/cushion`. Select the detection window. The screen selects its baseline when one is available; you can select another window or **No baseline**. Then select **Assess volume**. The Python equivalent is:

```python
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
alerts = QuantitativeAlerts(recent, threshold=VolumeThreshold(1, 3, 3))
assessment = alerts.detect("DETECTION_WINDOW_ID", "BASELINE_WINDOW_ID", human, request_id="guide-volume-1")
print(assessment)
```

To record that there is no baseline, pass `None` as the baseline. Record `assessment_id` and the outcome and limitations. Only for a supported crossing, also record `alert_id` and `notification_id`. `/monitoring/assessments/ID`, `/monitoring/alerts/ID` and **Inbox** reopen them.

**Path/boundaries.** `QuantitativeAlerts` reads both exact windows under current checks of process, display and retention permission. It counts distinct native posts. It applies the minimum baseline, the absolute increase and the ratio. Both the increase threshold and the multiplicative threshold must pass. Adequate samples below the threshold save `no_change`. A missing, incomparable, partial or empty inadequate baseline saves `not_assessable` with no ratio and no alert.

A supported crossing atomically saves the assessment, the alert and a local notification without source content. It is a volume signal for the sample. It is not independently significant market growth. The volume method does not use engagement; section 17.3 describes the separate engagement method. (Engagement is the reaction of people to a post, for example likes, comments and shares.)

The same pair, method and configuration cannot create duplicate alerts under new request IDs. A loss of current support withholds the whole numerical comparison, but the historical identity and outcome stay. The method starts no task, campaign or collection. [Contract](monitoring.md#configured-quantitative-volume-assessments).

### 17.2 Provisional quality-controversy positions

**Prerequisites/action.** You need these items:

- a currently permitted recent window with bounded usable text (at most 20 captures)
- an explicit `ControversyThreshold(minimum_concern_posts, minimum_counterposition_posts)`
- the model setup from section 24

Each threshold is 1–20, and their sum is at most 20. The file configuration accepts `monitoring.controversy` and a provider model contract. There is no standalone flag for the semantic model or the threshold. Trusted Python construction is also available:

```python
from smi_monitoring.semantic import SemanticAlerts, ControversyThreshold
semantic = SemanticAlerts(recent, threshold=ControversyThreshold(1, 1),
    model_route=route, model_transport=transport, model_credential=credential,
    clock=recent.clock)
assessment = semantic.detect("WINDOW_ID", human, request_id="guide-semantic-1")
print(assessment)
```

Alternatively, configure `ReviewApp(..., monitoring_operator=True, monitoring_controversy_threshold=ControversyThreshold(1, 1), model_route=route, model_transport=transport, model_credential=credential)` and select **Assess possible quality controversy** in the topic view. `/monitoring/semantic-assessments` shows the saved history. Record the assessment, alert, notification and cost IDs, all prepared input IDs and the digest, the model, method and bounds, and the limitations.

**Path/boundaries.** `SemanticAlerts` saves a claim. After cost contention, it checks **all** actual input again. It sends one bounded Responses request. It validates one exact span and position for each input: quality concern, counterposition or unresolved. If distinct native posts meet both configured position thresholds, the method can create `possible_controversy` and a local notification.

These states stay visible with no reissue and no fallback: invalid, incomplete, oversized, unavailable, configuration, meter or uncertain. The same configured window has one result across retries and new requests. Position labels and quotations are provisional automated judgments. They establish no entailment, no independently verified sentiment (the positive or negative attitude in text) and no shared disputed claim.

The controversy method has **no baseline**, `change_status=not_assessed`, and no semantic claim of change over time. Section 17.4 describes the separate semantic shift method with a baseline. A loss of any original input, including unresolved text, permanently clears the dependent judgments. The safe history and cost stay. Neither detection method translates, does external research or creates a campaign. [Contract](monitoring.md#bounded-provisional-quality-controversy-assessments).

### 17.3 Matched-age native engagement

**Prerequisites/action.** Add a `[monitoring.engagement]` table to the pilot configuration. The [engagement contract](monitoring.md#matched-age-native-engagement) gives an example that loads as written, and each key is necessary. Start the review application with `--monitoring-operator`. Open the topic view, `/monitoring/topics/cushion`. When MR2 offers `assess_engagement`, select the detection window and its baseline, and select **Assess engagement**. `/monitoring/engagement-assessments` shows the saved history, and `/monitoring/engagement-assessments/ID` shows one assessment. Record `assessment_id`, the outcome, the label and the limitations. Only for a crossing, also record `alert_id` and `notification_id`.

**Path/boundaries.** `EngagementAlerts` compares the median likes of distinct X posts at one post age in two windows. The configured age band, minimum sample, minimum increase and minimum ratio decide the result. A live window gives a young-age result: the age is an upper bound from the receipt time `metrics_retrieved_at`. A crossing is a sample signal. It is not population growth and not a statistical significance test. A loss of current support withholds the comparison, and the historical outcome stays. The inbox shows "X engagement alert" with a link to the assessment. The interval history shows the series `matched_age_likes`. The method starts no task, campaign or collection.

### 17.4 Provisional semantic shift with a baseline

**Prerequisites/action.** Add a `[monitoring.semantic_shift]` table to the pilot configuration. The [semantic shift contract](monitoring.md#provisional-semantic-shift-with-a-baseline) gives an example that loads as written, and each of its four keys is necessary. The method also needs the model configuration of the semantic methods. Start the review application with `--monitoring-operator`. Open the topic view, `/monitoring/topics/cushion`. When MR2 offers `assess_semantic_shift`, select the detection window and its baseline, or no baseline for a snapshot, and select the shift action. A submit starts one paid model call in your name. With no definition, the panel shows only the configuration text. `/monitoring/semantic-shift-assessments` shows the saved history, and `/monitoring/semantic-shift-assessments/ID` shows one assessment. Record `assessment_id`, the status, the outcome, both shares with their denominators, the change and the limitations. Only for a crossing, also record `alert_id`.

**Path/boundaries.** `SemanticShift` codes the posts of both windows in one call, and the model does not know which window a post belongs to. The independent validator checks every output before a judgment is stored. Each read computes the coded negative shares (the negative posts among the resolved posts) and the change in percentage points from the stored judgments. A crossing of the configured minimum change in either direction gives a provisional alert. With no baseline, the result is a snapshot, and no change is assessed. The codes and languages are provisional model output. They are not public opinion, and a human did not verify them. A readable loss of one input permanently clears every code and the change, and the history and cost stay. The inbox shows "Semantic shift X alert" with a link to the M2 alert view. The interval history shows the series `coded_negative_share`. The runtime never starts this method.

## 18. Investigate alerts and promote selected captures

### 18.1 Existing-KB alert context

**Action/prerequisites.** Open the [M2](local-review.md#alert-investigation-and-promotion-m2) alert view of an exact retained volume, controversy or semantic shift alert that has current usable recent support: `/monitoring/alerts/ALERT_ID`, `/monitoring/semantic-alerts/ALERT_ID`, `/monitoring/semantic-shift-alerts/ALERT_ID` or the link **Investigate with existing knowledge** of the alert in the inspector. Then select **Save existing knowledge investigation**. Explicit synthetic KB visibility is a development choice: select **Include synthetic development knowledge inputs** first. No acquisition approval, operator role or model is necessary. The public operations are:

```python
from smi_monitoring.context import AlertInvestigations
contexts = AlertInvestigations(recent)
context = contexts.investigate("quantitative", "ALERT_ID", human,
    request_id="guide-alert-context-1", include_synthetic=False)
print(context)
```

For the semantic method, use `"semantic"`, and for the semantic shift method, use `"semantic_shift"`. Record `investigation_id`, the original alert, window and capture IDs, and the exact knowledge-query `result_id`. The receipt of the screen opens the investigation view. To reopen, open `/monitoring/alert-investigations/ID` (with `?include_synthetic=yes` for an investigation with synthetic inputs) or call `contexts.read(id, human)`.

**Observe/path/boundary.** `AlertInvestigations` uses the original topic query of the detection as one literal existing-KB query. It uses at most 20 bundles from the bounded query window of the committed frontier. It pins that manifest and the recent membership. The investigation view shows **Original alert**, **Recent monitoring evidence**, **Existing knowledge** and the bounded deterministic **Derived explanation** as separate sections. It does no semantic retrieval, topic expansion, model call, external search, task or campaign action.

An empty KB context is an explicit unresolved gap. Later publications affect only new investigations. Similarity or co-occurrence does not establish causation or identity. When a read finds lost support of an original dependency (an alert window, a pinned KB member or a pinned interpretation), the explanation stays withheld, also after the permission returns. A damaged stored value shows the unreadable state, and the explanation shows again after a repair. The permitted IDs and attribution stay. [Contract](monitoring.md#existing-kb-alert-investigations).

### 18.2 Deliberately publish selected recent evidence

**Action/prerequisites.** A configured monitoring operator opens the [M2](local-review.md#alert-investigation-and-promotion-m2) window view, `/monitoring/windows/WINDOW_ID`, or the link **Select captures for promotion** of the window in the inspector. The operator selects **1–20 exact capture IDs** and then **Promote selected**. By default, nothing is selected. The source deadline of the selection must still be valid under the actual UTC checks of ingestion. For an end-to-end offline exercise, use [the current-time synthetic demonstration](#163-current-time-synthetic-demonstration-for-promotion). The frozen October window does not bypass an expired inherited source deadline.

With the `current_recent` and `current_window` that the recipe returns, this code explicitly chooses its one synthetic capture:

```python
from smi_ingestion.evidence import EvidenceStore
from smi_monitoring.promotion import MonitoringPromotion
promotion = MonitoringPromotion(current_recent, EvidenceStore(db, evidence_root))
selected_capture_id = current_window["observations"][0]["observation_id"]
saved_promotion = promotion.promote(current_window["window_id"], (selected_capture_id,), human,
    request_id="guide-promotion-1")
print(saved_promotion)
```

Record `promotion_id` and the exact links of each item to the monitoring and source run, the observation and the publication. The receipt of the screen opens the promotion view, `/monitoring/promotions/ID`. It is a receipt without source content. For current support, open the normal publication and query pages. For the fixture, use explicit synthetic visibility.

**Technical path/boundary.** In one local transaction: recent permission/membership check → ingestion evidence save with zero new requests and no retained raw transfer payload → `monitoring-x:recent-x-content-v1` mapper/`CanonicalWriter` → `KnowledgePublications` → dependency/promotion receipt. The system maps the X native content, caption and publication, and the supported source metric values. The author account, Creator and Brand or Product associations stay unknown. The promotion makes no source or model call and creates no task or campaign.

Valid selected items can publish next to items that are unavailable or not in the window. Retries keep the exact receipt. Another request can reuse a logical publication that exists. The parent policy, deadline and native withdrawal directly govern the promoted canonical and KB copies, even if nobody reopens the promotion view. A second promotion cannot extend retention or reconstruct purged bodies. Unselected captures stay recent-only. [Contract](monitoring.md#selected-recent-evidence-promotion).

## 19. Configure separate periodic live X authority

The shipped bounded controls are `activate-x-topic`, `run-x-due --once` and `deactivate-x-topic`. The topic view of M1 has the same activation and pause as **Activate periodic collection** and **Pause periodic collection**; it has no control for the worker or the gates. First, migrate. Prepare a topic and a current source policy through the [topic operations](monitoring.md#topic-and-policy-operations) that exist. Apply its real X scope, binding and ceiling from [section 22](#221-explicit-scope-rates-binding-and-allowance). Set `review.monitoring_operator = true` for the configured human.

If live operation has independently been authorized, configure the three independent `routes.x_recent` gates, the provider mode and the exact credential reference. These commands alone give none of that authority.

```bash
uv run --locked smi-ingest --config pilot.toml activate-x-topic --topic-key cushion --expected-topic-version 1 --first-window-end 2026-11-07T12:00:00+00:00 --request-id cushion-activation-1
uv run --locked smi-ingest --config pilot.toml run-x-due --once
uv run --locked smi-ingest --config pilot.toml deactivate-x-topic --topic-key cushion
```

Choose a timezone-aware first end that aligns to the topic cadence and is inside the supported rolling range of seven days. Each due invocation permits one bounded selection pass under the composed automation identity `local-rule-preparation`. The command itself does not loop. The [continuous runtime](#24-continuous-local-runtime) can make the same call under its own configured automation. Activation and deactivation use the configured human. A repeat of an activation request reopens the same activation with `duplicate`. A changed payload under that request causes a conflict.

Each new due invocation can select another eligible interval. It obeys the indexing delay, the cooldown and the remaining commitments. Unknown or dispatched intervals never dispatch again, also after a restart or a final accounting reconciliation. A repeated deactivation leaves the activation disabled. To confirm, inspect `/monitoring/topics/TOPIC_KEY` or `RecentPolling.read`.

The activation keeps the time of its deactivation (`disabled_at`). The system does not record the deactivator. Deactivation stops future dispatch. It cannot cancel an in-flight request, and it releases no liability.

**Status.** The software is installed and disabled by default. Live readiness and the current acceptance of the account, the use rights and the commercial terms are not verified. This is separate from the offline manual poll, the registered keyword schedules and the acquisition task authority. There is no `smi-review --live-x` flag. Live X polling runs continuously only through the optional `smi-runtime run` process of [section 2.4](#24-continuous-local-runtime), and its default gates stay closed.

**Prerequisites/setup.** A trusted operator needs these items:

- a configured topic and policy
- an exact revision
- source obligations for use, display, storage and deletion, cleared separately
- an authorized operation
- a transient credential
- a persisted `x-recent-search` provider-reported cost scope, binding and ceiling (section 22)

The construction below keeps every runtime gate disabled and reads no credential:

```python
from smi_monitoring.polling import RecentPolling, LiveXConfig
poller = RecentPolling(recent, config=LiveXConfig(),
    workers=frozenset({"local-x-poll-worker"}))
```

When the operation is independently authorized and configured, the public operations are `activate(topic_key, human, expected_topic_version=..., first_window_end=..., request_id=...)`, `run_due(ActorContext("local", "local-x-poll-worker", "automation"))`, `deactivate(topic_key, human)` and `read(topic_key, human)`. The enabled runtime construction is `LiveXConfig(enabled=True, operation_authorized=True, source_use_authorized=True, bearer_token=credential_from_trusted_operator)`. When you supply those booleans, you state real authority. They are not instructions to bypass missing prerequisites.

Activation validates the exact source and topic bounds. It records the original operator, revision and route. A due dispatch checks the runtime gates and the accounting separately. Record the activation, attempt, window and cost IDs, and the state and reason, from the returned or read history. The topic view of M1 shows them under **Periodic X polling**, at most the newest 100 activations and the newest 100 attempts.

**Execution/observable result.** An explicit invocation handles at most one interval that ended at least 30 seconds ago. It considers at most 50 due topics, in a fair order. A success saves an ordinary governed recent window and advances the pinned cadence. Topic edits need a successor activation. Deactivation stops future admissions, but it cannot cancel or settle a request that was sent. The invocation cannot get posts outside the last-seven-days range of the provider.

One attempt has these limits:

- one official recent-search request
- at most ten returned posts
- 2,048 encoded URL bytes
- less than 65,536 response bytes
- finite socket, deadline and save limits
- no pagination, redirect, retry or fallback

The system does not collect more `next_token` pages. Source capture and measurement times stay unknown. Local retrieval is not source freshness. Every live sample has partial or unknown market coverage.

**Technical/recovery boundary.** Per-topic session ownership → current policy/revision guard → schema-wide route cooldown → scope-locked ten-unit commitment → one HTTPS request outside transaction → guarded recent save. A lost ownership, a changed policy, activation or revision, or an overdue response discards the source response. The original charge uncertainty stays. A dispatched, failed or ambiguous identity never dispatches again, even after a final cost reconciliation. A refusal before dispatch can retry after its gate is restored.

A two-second schema-wide cooldown and bounded rate metadata and 429 delays coordinate only this installation. Other apps or installations can consume the same provider quota. No billing API, compliance feed or new alert method is installed. [Full polling contract](monitoring.md#gated-periodic-live-recent-x).

## 20. Explore the graph and task lineage

### 20.1 Governed entity graph

**Action/prerequisites.** Publish permitted source and interpretation support. Open **Graph**, `/knowledge/graph`. Fill in the search form: the literal entity text, the source filters, the bounds and the explicit synthetic mode. Then select **Search entities**. The screen URL becomes `/knowledge/graph?search=SEARCH_ID`. Selecting an item adds `&select=e:ENTITY_ID` (or `r:` for a relationship), and the browser back action goes to the previous selection. Record `search_id`. The URL reopens the same search after a restart. An old bookmark `/knowledge/graph/SEARCH_ID?...` opens the screen with the same search and no selection.

The seed matches show on the canvas and in the list view. In the list, the row of each seed match has the word "Entity match"; an entity that a branch reached does not. Select an entity to see its evidence in the inspector. Select **Expand** to open a branch from it, and **Load more** for the next page of a seed or a branch. Drag a node to move it, pin it to keep it in place, and use the camera buttons (zoom, Fit, pan, reset) or the keyboard (arrow keys, Enter, `e`, `c`, `p` on the canvas or a list row). Use the filter panel for these options:

- 1–3 hops
- incoming, outgoing or both
- predicates and bases
- neighbor kinds, platforms and namespaces
- exact narrowing by source observation

The public equivalents are `KnowledgeGraph(db).search(GraphScope(...), human, request_id=...)` and `read(search_id, human, entity_id=token, traversal=GraphTraversal(...))`. For one-hop behavior, omit `traversal`. The search bounds are 1–100 support members, entity matches (default 50, maximum 100) and immediate relationships (default 20, maximum 50). The explicit traversal bounds are 1–3 hops, 1–100 nodes including the root, 1–50 relationships and 1–5,000 inspected edges. Every truncation and every empty subset is visible.

Observation filters narrow labels and facts as well as edges. Neighbor filters cannot bridge through excluded nodes. The screen URL holds only the search and the selection. The camera, the positions and the pins stay in the open page only, and the screen saves no copied label.

**Path/boundary.** `KnowledgeGraph` pins a public manifest of the query and filters. Then at each read, it projects the current permitted support and catalog context. It stores no source values, labels or edges. These items keep different bases: native accounts and content, provisional published Brand and Product mentions, and catalog-brand relations that a human configures. They also keep exact spans, methods, dates and native namespaces.

Breadth-first traversal removes duplicate cycles. The edge work budget applies after the projection, which is already bounded. It does not apply to all DB work. Current checks of process, display, retention and derivation remove denied labels and incident relationships. An unavailable token reconstructs nothing. New publications need a new search.

No graph operation calls a source or model, changes shortlist membership or infers cross-platform Creator identity. [Contract](knowledge.md#governed-entity-graph).

### 20.2 Task lineage and progress timeline

Open the task at `/tasks/TASK_ID` (the task screen T1) and select **Open lineage**. The shared inspector opens with `?lineage=TASK_ID` and reads `GET /api/v1/tasks/TASK_ID/lineage` (TR4). Add `&synthetic=true` to include synthetic support. The legacy HTML lineage page is retired. Alternatively, call `TaskLineage(db, "local").read(task_id, human, include_synthetic=False)` from `smi_tasks.lineage`. It needs the task ID, not its manifest, payload file or credential. Record the links to the actual attempt, run, observation, derivation, prepared support, task-owned publication, completion and cost operations. The view separates queue acceptance, collection, canonical ingestion, publication and terminal completion. The T1 timeline shows the progress events of the task (TR3). See [the task screen T1](local-review.md#task-reads-and-the-task-screen-t1). It includes partial or quarantined inputs, a sanitized failure and the actual recovery actors and counts.

`TaskLineage` composes public readers of tasks, sources, publications and accounting. It has no persistence of its own. It reads at most 100 run observations, the 20 newest derivations for each observation and 100 attributable cost operations. It shows explicit truncation and full persisted status counts. It reads the committed frontiers of the owners independently, not as an atomic audit snapshot.

Historical published counts stay after a policy loss. Current navigation needs permitted current support. Synthetic history shows metadata only, unless you enable it explicitly. A missing cost means unknown, never zero. The system does not total scopes, currencies or periods. GET executes no work. [Contract](tasks.md#read-only-task-pipeline-lineage).

## 21. Record measurement intent and human learning

**Action/prerequisites.** Use the P1 screen. From a campaign with a saved shortlist, the marketer opens the campaign history (`/?campaign=CAMPAIGN_ID`) and selects **Measurement plans and decision notes**. The link opens the P1 campaign view, `/campaigns/CAMPAIGN_ID/planning`. `/learning` lists the campaigns and the review packets of the workspace. The marketer can refer directly to a generated revision. Human confirmation is not necessary first. The marketer saves these items:

- the proposed objective and outcome definition
- the intended source and owner
- the product, listing and currency
- the period and baseline
- the matching and attribution assumptions
- explicit gaps

(An outcome is a business result, for example sales. A listing is the page of a product in an online store. Marketing attribution assigns an outcome, for example a sale, to the marketing activity that caused it.) Separately, the marketer saves human feedback and learning against a relevant historical shortlist.

1. Open `/campaigns/CAMPAIGN_ID/planning`. The campaign view shows the current brief, the 50 newest shortlists, the plan history, the note history and the packets of the campaign. The notice says that the measurement is proposed only.
2. In the plan form, select a shortlist of the current brief. Write the objective and the outcome definition. Write the optional fields that you know, and keep an unknown field empty. Separate the products with commas. Write one gap on each line.
3. Select **Save proposed plan revision**. The status shows the receipt, and the plan history shows the new revision as proposed.
4. In the note form, select a shortlist and write the feedback or learning. Select **Record decision note**. The note history shows the note as human supplied.
5. To export a review packet of a generated current-KB shortlist, select its export control. If the shortlist has packets, the control lists them; confirm before you export another one. The status says that no review is recorded. Open the packet to see its preview at `/learning/packets/PACKET_ID`.
6. If the status says that the result is not known, select **Send the same request again** or **Discard**. Do not make a new save for the same intent before you know the result.
7. If the status shows a conflict, for example because another tab saved a plan first, your draft stays, but the form still uses the old history. Copy the text that you want to keep, then select **Discard**. Let the screen read the campaign again: go to another window and return, or wait for the next refresh. Write the text again, then save. You can also load the page again in place of the discard, but a page load removes the drafts of both forms.

For a new plan, the gap field shows two default gap sentences in the language of the screen. If you do not edit them, they change with the language. The saved gap text is the text that the field shows at the save. Saved text is original human input, and the system does not translate it later.

The P1 form accepts an objective and an outcome definition of 1 to 2,000 code points, optional plan texts of 1 to 2,000 code points, at most 50 products of at most 200 code points, 1 to 20 gaps of at most 500 code points and a note of 1 to 4,000 code points. A text that holds only white space counts as empty. The screen sends nothing until the draft is in these bounds. The note form has no citation picker.

**API.** The screen uses LR1 to LR5 and LC1 to LC3 under `/api/v1` ([P1 reads and commands](local-review.md#measurement-and-learning-and-the-p1-screen)). LC1 (`POST /api/v1/learning/campaigns/CAMPAIGN_ID/plans`) and LC2 (`POST /api/v1/learning/campaigns/CAMPAIGN_ID/notes`) save through the owner operations below as the server human actor. LC3 (`POST /api/v1/learning/packets`) exports a packet. P1 makes no review record. The old form routes `POST /campaigns/CAMPAIGN_ID/plans` and `POST /campaigns/CAMPAIGN_ID/notes` answer 404 and write no row.

The public operations are `CampaignPlanning(db).save_plan(campaign_id, brief_id, shortlist_id, MeasurementPlan.from_document(...), human, expected_version=..., request_id=...)`, `add_note(campaign_id, shortlist_id, DecisionNote(text=..., support_ids=()), human, expected_version=..., request_id=...)` and `read(campaign_id, human)`, imported from `smi_campaigns.planning`. Use the [sample plan](../examples/campaigns/sales-measurement-plan.json). Record `plan_id` and `note_id`, the independent version heads of plans and notes, the exact brief and shortlist, and the actual human and time.

**Observe/path/boundary.** `CampaignPlanning` validates the campaign, shortlist and catalog through public support. It locks the expected heads and saves separate histories of proposed plans and human notes. Plans stay `proposed`, outcome access stays `not_verified` and `outcomes=null`. A caller cannot submit a sales, revenue, conversion or lift result. (A conversion is a desired action of a person, for example a purchase. Lift is the increase of an outcome that the campaign causes.) The system invents no default attribution window and no verified data access.

Humans supply the notes. The notes are not independent facts. All selected candidate dependencies govern the note text, even without explicit citations. A current denial hides the note, and a loss of retention purges it. The attribution and revision stay. Empty selections allow a note that is only human.

In P1, a note whose support lost permission shows with no text and keeps its author, time and support IDs. The note history is withheld only when the owner metadata is broken or the display lease expired. Then the screen shows the withheld text and no author or time.

Retries with the same request reopen the original. Changed or stale saves cause a conflict. The actual ingestion of commercial outcomes, attribution and causal lift (lift that a causal measurement method proves) are still future work. [Contract](planning.md).

## 22. Configure and inspect costs

### 22.1 Explicit scope, rates, binding and allowance

[22.2](#222-select-a-trusted-scope-in-the-s1-screen) gives the browser alternative to `configure-cost-scope`.

The CLI setup uses the same validated pilot file as the server. Add a named definition to that file. The rate below is fictional synthetic usage. Replace the example period with your explicit current accounting interval.

```toml
[cost_scopes.MODEL]
scope_id = "pilot-model"
provider = "fixture-local"
service = "responses-fixture"
classification = "metered"
currency = "USD"
period_start = "2026-11-07T00:00:00+00:00"
period_end = "2026-11-08T00:00:00+00:00"
unit = "weighted_token"
rate_version = "fixture-rates-v1"
unit_rate = "0.001"
```

Configure the simulated model contract from [file configuration](development.md#toml-version-1) with this exact scope and rate version and the synthetic basis. Register its catalog. Then run:

```bash
uv run --locked smi-ingest --config pilot.toml migrate
uv run --locked smi-ingest --config pilot.toml readiness
uv run --locked smi-ingest --config pilot.toml configure-cost-scope --section MODEL
uv run --locked smi-ingest --config pilot.toml set-cost-ceiling --scope-id pilot-model --amount 100 --currency USD --period-start 2026-11-07T00:00:00+00:00 --period-end 2026-11-08T00:00:00+00:00 --no-paused
uv run --locked smi-ingest --config pilot.toml read-allowance --scope-id pilot-model
uv run --locked smi-review --config pilot.toml
```

Before setup, readiness reports `cost_scope_missing`. The model admits directly against `ResponsesRoute.scope_id`. It needs no source-adapter binding. Its explicit ceiling must cover the declared weighted-token bound. Source routes need their real immutable binding separately.

For X, define `[cost_scopes.X]` with these values:

- your explicit provider-reported rate and period
- `provider = "x"`, `service = "recent-search"` and `unit = "declared-post-bound"`
- `classification = "metered"` and `measurement_basis = "provider_reported"`
- a new `scope_id`, a currency and a `rate_version`

Then apply `configure-cost-scope --section X`. Apply `bind-cost-route --adapter x-recent-search --scope-id YOUR_X_SCOPE --max-units 10`. Apply `set-cost-ceiling` for that scope with an explicit amount, currency, period and pause state. The application supplies no X rate. The binding of a source route does not enable model admission or give live authority.

Every new control needs `--config`. The human identity comes only from its effective `local.actor_id` and `local.workspace_id`. The controls reject actor, workspace and worker flags. Retries of a scope or binding keep the original immutable configuration and attribution. A changed reuse causes a conflict without partial writes. For changed rates, use a new scope ID.

`set-cost-ceiling` always needs exactly one of `--paused` / `--no-paused`, and every monetary and period field. A repeat of it can refresh mutable metadata. `read-allowance` always reads the current state. A higher or unpaused ceiling does not settle commitments, clear meter-health failures or restore missing responses.

The commands return JSON statuses without source content, and selected accounting metadata. They omit echoed section, topic, source and provider data, and raw diagnostics. Inspect the original attribution and configuration through the public owners or the S1 screen. Fixed errors include `configuration_required`, `configuration_error`, `database_error`, immutable conflict codes and `invalid_arguments`. Unknown owner text becomes `operator_command_failed`.

A failure exits 1. Parse errors and uncertain dispatch exit 2. `not_due`, `busy` and `waiting` stay distinct outcomes without dispatch. Do not conclude from exit 0 alone that a request was successful. A file load, a server start or a readiness read never applies a definition or activation.

### 22.2 Select a trusted scope in the S1 screen

The S1 screen (`/costs`) can apply one named definition of the trusted file, as `configure-cost-scope --section NAME` does. Only the spending operator can do this. Set `spending_operator = true` in `[review]` of the file, or start the server with `--spending-operator`:

```bash
uv run --locked smi-review --config pilot.toml --spending-operator
```

1. Open `/costs`. The overview shows each definition of `[cost_scopes]` with its state: not configured, configured, or different from the stored scope. A different definition shows the trusted-file fields and the stored scope under separate headings.
2. Select a definition. The screen shows the definition document as read-only text.
3. Select the submit control. The status shows the receipt: configured, unchanged or already applied.
4. If the status says that the result is not known, send the same request again or discard it. Do not make a new selection for the same intent before you know the result.
5. If the status says that the definition changed, use the current definition, examine it and submit again.

The selection records one claim row with the request ID, the definition name and digest, the operator and the time. It never sets a rate, a ceiling, a route binding or a measurement. Use `set-cost-ceiling` and `bind-cost-route` for those. Without the role, the form shows that only the spending operator can select a definition; the reads stay available.

### 22.3 Python equivalents

The Python equivalents below are still available.

**Status/entry point.** Accounting configuration has explicit CLI controls from the file configuration and trusted Python interfaces. Reconciliation and recovery still use trusted Python. **Spending**, `/costs`, `/costs/OPERATION_ID` and `/tasks/TASK_ID/costs`, is the S1 screen. Its one form is the scope selection of [22.2](#222-select-a-trusted-scope-in-the-s1-screen); the browser has no form for rates, ceilings, bindings, measurements, reconciliation or recovery. Migrate first. These simulation figures are deliberately fictional, **not current commercial prices**. This setup writes local accounting configuration, but it dispatches nothing:

```python
from datetime import datetime, timedelta, timezone
from smi_costs import CostScope, UsageAccounting
from smi_tasks import AcquisitionTasks
cost_task_owner = AcquisitionTasks(db)
costs = UsageAccounting(db, task_attribution=cost_task_owner.resolve_cost_attribution)
now = datetime.now(timezone.utc)
period_start = (now - timedelta(days=1)).isoformat()
period_end = (now + timedelta(days=1)).isoformat()
costs.configure_scope(CostScope(
    "guide-fixture-simulation", "synthetic-local", "fixture-simulation", "metered", "USD",
    period_start, period_end, unit="request", rate_version="guide-fictional-v1", unit_rate="0.125",
), human)
costs.configure_ceiling("guide-fixture-simulation", human, amount="1", currency="USD",
    period_start=period_start, period_end=period_end)
costs.configure_route("fixture-json", "guide-fixture-simulation", human, max_units="1")
print(costs.allowance("guide-fixture-simulation", human))
```

For a different period, rate, currency or classification, use an intentional new scope ID. If you compute the dynamic dates again and run the same ID again, a conflict occurs. Keep the exact configured dates for retries. Route bindings are immutable. A binding for a workspace and adapter that exists cannot silently move to a new scope.

The rotation of installed periods and bindings needs operator planning. There is no general rebinding UI. Offline unbound fixture reads stay local with no commercial charge. A persisted binding enables the shared guarded simulation for all workers in that workspace. For keyword work, bind `offline-keyword-json` separately.

**Path/allowance.** `UsageAccounting` validates the immutable scope, rate and basis. The worker wraps dispatch in its public bounded adapter on the actual ownership connection. One scope lock covers all operations and declared liabilities, also those outside the display list of the latest 100:

```text
available = max(0, ceiling - measured usage - unresolved declared commitments - dispatched reservations)
```

Admission commits a one-use reservation before I/O. A valid final measurement replaces its reservation with the actual units × rate. Forecast-only scopes have resource bounds and one-use identities. They have no enforced monetary ceiling and no derived actual cost. These conditions can block before the callback: missing controls, an inactive period, a pause, an exhausted allowance, unknown coverage or a failed meter.

In that case, the task status stays waiting with the exact reason, operation and allowance. An increase of the ceiling does not clear a failed meter or an uncertain dispatch. Approval and source permission are independent of money.

### 22.4 Usage, forecasts, declared commitments and unknowns

For a local simulation that an operator records, create an operation first. Then record its actual, estimate and unknown portions separately:

```python
operation = costs.begin_operation("guide-fixture-simulation", human,
    request_id="guide-ledger-operation-1", method="manual-simulation-v1")
operation_id = operation["operation_id"]
measured_at = now.isoformat()
costs.record_usage(operation_id, human, measurement_id="guide-usage-1", units="1",
    rate_version="guide-fictional-v1", measured_at=measured_at, provenance="operator-simulation-v1")
costs.record_forecast(operation_id, human, measurement_id="guide-forecast-1", amount="0.25",
    currency="USD", measured_at=measured_at, provenance="operator-estimate-v1",
    assumptions="One separately estimated simulated portion")
print(costs.read(operation_id, human))
```

The record operations above dispatch no call. Use decimal strings, integers or `Decimal`. Never use binary floats. Measurement IDs are stable identities that are global in the workspace. `record_commitment(..., measurement_id=..., amount=..., currency=..., measured_at=..., provenance=...)` records a declared outstanding portion without admission of work. `record_uncertainty(..., state="unknown"|"meter_failure", ..., reason=...)` records no invented amount.

A task-linked `begin_operation` must supply both the real `task_id`/`attempt_id` and the injected public attribution resolver. The actual human or automation, the method, rates, period and provenance, and the dispatcher stay distinct.

Record the operation, entry and measurement IDs, the separate actuals, forecasts and commitments, the unresolved liabilities, and the admission, meter and billing states. Missing amounts are `null`/Unknown, not zero. Synthetic measured values are not commercial charges. Provider-reported usage at operator rates is not an independently verified invoice.

Cost metadata contains no source content: no prompt, caption, response or credential. A source withdrawal does not erase historical resource usage. Do not total different scopes, currencies or periods. Do not treat a forecast as an actual.

### 22.5 Final evidence and separate meter-health recovery

If an operation is uncertain, inspect `costs.read(operation_id, human)["unresolved"]`. Get actual identified **final** measurement evidence. A failed call can still cost money. Only an explicit final measured zero can establish zero. A later `record_usage` does not settle earlier liabilities by itself. Use:

```python
costs.reconcile_usage(
    "OPERATION_ID", human, reconciliation_id="YOUR_STABLE_RECONCILIATION_ID",
    measurement_id="YOUR_FINAL_MEASUREMENT_ID", units="FINAL_UNITS", rate_version="EXACT_SCOPE_RATE_VERSION",
    measured_at="USAGE_TIME_IN_ORIGINAL_PERIOD", provenance="FINAL_REPORT_METHOD",
    reconciled_at="ACTUAL_FINAL_ATTESTATION_TIME", evidence_id="SOURCE_FREE_REPORT_ID", outcome="failed",
    settle_admission=True, commitment_ids=(), uncertainty_ids=("EXACT_UNRESOLVED_ENTRY_ID",),
    measurement_basis="synthetic",
)
```

This is a signature template. It is not evidence to paste without changes. Name only actual unresolved portions on that operation. At least one target is necessary: an admission, a commitment or an uncertainty. Provider scopes need `measurement_basis="provider_reported"`. The default synthetic attestation cannot settle them.

The original period and rates stay authoritative, even after the period closes. Actual overage must stay visible. Reconciliation restores neither a missing response nor task or source authority. It never reopens a dispatched identity.

If the expected meter failed, attest the restored health separately after its named failures have final accounting: `recover_meter(operation_id, human, recovery_id=..., failure_ids=(...), recovered_at=..., provenance=..., evidence_id=..., measurement_basis=...)`. It clears only those health failures. It releases no other liability and gives no retry. To verify, read `reconciliations`, `meter_recoveries`, `unresolved`, the admission and the allowance. Changed IDs or bodies cause a conflict. Unknown charges do not expire automatically.

There is no write-off or invoice API. There is no guaranteed bound for billing lag, and no guarantee of zero overshoot for delayed or unbounded charges.

Provider model scopes need `openai`/`responses`/`weighted_token`, a matching route rate version and explicit weights. Deferred TikTok keyword and profile scopes need `brightdata`/`tiktok-keyword`/`declared-record-bound`. A keyword or nickname attempt has at most one unit. The nickname route `brightdata-tiktok-profile` binds to the same primary scope with one unit. The route `brightdata-tiktok-detail` binds to the same scope with `max_units="10"`. Official X needs `x`/`recent-search`/`declared-post-bound`, with the binding `x-recent-search` and `max_units="10"`.

Every deferred response keeps its commitment until final evidence arrives. Returned rows or posts never settle billing. Real rates and bounds are operator inputs. No commercial defaults are installed. [Full accounting contract](costs.md).

## 23. Export, record and reopen quality review

**Prerequisites/status.** Through its normal workflow, provision an actual saved item that is currently permitted. It must be a generated current-KB recommendation, a KB answer or a semantic alert. A sample file alone is not a selected review corpus. The actual validation of language and marketer use by a named human is **still pending**. Test actors, translations and packet creation do not pass it.

The operational tool supports those three kinds. It does not support quantitative alert packets. Record quantitative or journey feedback in the actual review procedure or session record.

```bash
uv run --locked python tools/operational_quality.py --help
uv run --locked python tools/operational_quality.py --actor ACTUAL_REVIEWER export answer ANSWER_ID --request-id YOUR_EXPORT_REQUEST
uv run --locked python tools/operational_quality.py --actor ACTUAL_REVIEWER record PACKET_ID HUMAN_REVIEW.json --request-id YOUR_REVIEW_REQUEST
uv run --locked python tools/operational_quality.py --actor ACTUAL_REVIEWER read PACKET_ID
```

For the other export kinds, use `recommendation SHORTLIST_ID` or `semantic_alert ALERT_ID`. `--include-synthetic` is a global option before the action. Use it only for deliberate simulated evidence. Record `packet_id`, the complete frozen membership and dependencies, the returned unanswered `review_template`, the record IDs and revisions, and all denominators.

Copy **only** the template object into `HUMAN_REVIEW.json`. Then supply these items:

- the actual reviewer, attestation, time and method
- the translations, and the attribution of the human or automation translator or model
- the item labels (`supported`, `unsupported`, `ambiguous`, `not_assessable`)
- ambiguity, material error and correction
- optionally, real marketer usefulness, time and counts of inspected posts

Keep the full denominator, also for a partial review. Do not invent annotations.

**Technical path.** Tool → `OperationalReviews.export/record/read` → result-owner transactional readers → exact full input/source/interpretation dependencies → review packet/serial annotations in PostgreSQL. The CLI currently calls migration on **every action**, including `read`. For an inventory with strictly no migration, use `OperationalReviews(db, "local", recent=...).read(packet_id, human)` after the schemas exist. A supplied `recent` must use the same workspace and database and a deliberate retention clock. The review owner accepts no provider or model credential. It calls no translation or model service.

The safe IDs, method and attribution stay after a loss of support. Any actual input, including unselected or unresolved inputs, controls the visibility of derivative annotations. A loss of retention permanently clears the stored annotation bodies. JSON exports and submission files that an operator makes need their own retention cleanup.

**P1 preview.** The P1 screen can export a packet of a generated current-KB shortlist (LC3) and show the packet preview at `/learning/packets/PACKET_ID` (LR5). `/learning` lists the packets of the workspace (LR4), without packets exported with `--include-synthetic`. The preview shows at most 200 members, 50 records, 200 review items and 100 source observations, each with its count. It cuts `original_text`, `translation`, `error` and `correction` above 2,000 code points at 2,000 code points and names their paths in `truncated_fields`. It does not cut another text, for example `ambiguity`. `original_language` is `not_recorded`: the screen does not guess a language. P1 makes no review record. To record a review, use the `record` command above; the packet view shows this instruction. A lost permission removes the texts and review items and keeps the exporter, the reviewers, the versions and the purge flags. The preview is withheld only when the owner metadata is broken or the display lease expired.

Exact request retries reopen the packet or record. New review IDs append corrections, with a bound of 50 records for each packet and 5,000 packets for each workspace. Reopen before you use an export. Inspect the selected, submitted, currently countable and unavailable denominators. Separately inspect the technical, translation-assisted, Japanese-original and marketer-usefulness dimensions.

Recorded annotations do not establish source truth or generalization. Qualified adjudication of the Japanese original is separate. It stays `not_validated` here.

For the older evaluation (manual work before assisted work, on the same corpus), use `tools/pilot_evaluation.py --help` and the [evaluation procedure](evaluation.md). Do the actual manual baseline **before** assistance. Disclose prior exposure. Keep the real times and counts, and the useful observation and the decision about a reusable candidate or a deliberate deferral. Also keep the missing evidence and the corrections.

If prior exposure invalidates the baseline, leave that gate pending. A proposed measurement and notes are not acceptance of human quality. [Packet contract](evaluation.md#operational-result-review-packets).

## 24. Configure model and live-source operations

### File configuration and readiness

Use one validated local file for the server and the CLI. The [version-1 schema, full key table and override rules](development.md#toml-version-1) describe every accepted field. The [exact secret-reference rules](development.md#exact-secret-references-and-legacy-precedence) distinguish these examples: model `LLM_API_KEY`, X `X_BEARER_TOKEN`, keyword `BRIGHT_DATA_API_TOKEN`, profile `BRIGHTDATA_API_TOKEN`, email `SMTP_PASSWORD` and database `SMI_DATABASE_URL`. The file chooses each name explicitly. No file-mode alias uses the credential of one route for another route. You can omit unused references.

```bash
uv run --locked smi-ingest --config pilot.toml readiness
uv run --locked smi-review --config pilot.toml
```

Readiness diagnoses local prerequisites before startup. It does no collection or setup. A loopback server that runs shows the same JSON at `/readiness`. Read the mode, the enabled or installed state and the named missing prerequisites of each route. Provider acceptance stays unverified, even when the local prerequisites pass. Invalid keys, types, bounds or version, and missing declared secrets, stop the startup with sanitized named reasons.

Missing cost, catalog or business setup stays a no-call prerequisite that the owner guards. Explicit migration, catalog registration and accounting setup are still necessary. For the shipped scope and ceiling commands and the separate source-route binding, follow [section 22.1](#221-explicit-scope-rates-binding-and-allowance).

Explicit flags override the corresponding file fields and update the effective non-secret digest of the file. There is one exception. `submit-campaign-task` with an explicit `--offline-manifest` also turns off an enabled simulated keyword route of the file for that one command ([section 4.4](#44-acknowledge-and-execute-one-independent-offline-task)). Defaults that you omit keep the file values. Negative live-gate flags disable only their corresponding gate. `run-offline-task` always stays offline. New default values in topic forms and new catalog defaults for campaigns and investigations do not rewrite revisions, briefs or admitted work that exist. File settings and environment references do not activate live topics or schedules, and they do not approve assistant scope.

The shipped fixture model demonstrates three local workflows with published support and synthetic accounting. It returns additive criteria that the operator configures. It keeps the deterministic candidate order and selects the first exact support ID. Treat these as composition checks. They do not show language understanding, recommendation quality or a useful semantic answer.

The independent validators that exist, the source policy and the explicit interpretation selection stay authoritative. The [email channel](#25-inbox-and-email-notifications) is installed, and it stays off until a person activates it.

### 24.1 Explicit local simulated model setup

The installed `smi-review --config pilot.toml` path supplies validated model and source configuration and exact environment references. Without a file or trusted constructor arguments, the CLI has no implicit model route and finds no model key. The [file schema](development.md#validated-pilot-configuration) supports criteria, ranked shortlists and nonempty extractive answers. It does this through an explicitly simulated fixture model or a provider contract with the mark `verified` or `operator_declared`. The product did not check the bounds of an `operator_declared` contract. Semantic X assessments need provider model composition or trusted Python construction. The fixture model leaves them unavailable.

This fully local setup demonstrates the shared public transport port with an explicitly scripted output. It does **no network I/O**. Run it in the Python session from section 6 after migration. The rates, weights, token contract and model IDs below are fictional test configuration. They are not current commercial pricing or evidence of quality.

```python
import json
from datetime import datetime, timedelta, timezone
from smi_campaigns.responses import ResponsesRoute
from smi_costs import CostScope, UsageAccounting

model_costs = UsageAccounting(db)
model_now = datetime.now(timezone.utc)
model_start = (model_now - timedelta(days=1)).isoformat()
model_end = (model_now + timedelta(days=1)).isoformat()
model_costs.configure_scope(CostScope(
    "guide-model-simulation", "synthetic-openai", "responses-simulation", "metered", "USD",
    model_start, model_end, unit="weighted_token", rate_version="guide-model-rates-v1", unit_rate="0.001",
), human)
model_costs.configure_ceiling("guide-model-simulation", human, amount="100", currency="USD",
    period_start=model_start, period_end=model_end)
route = ResponsesRoute(
    model="guide-synthetic-model-v1", model_version="guide-synthetic-revision-v1",
    scope_id="guide-model-simulation", rate_version="guide-model-rates-v1",
    input_weight="1", cached_weight="0.5", cache_write_weight="1", output_weight="2",
    max_input_tokens=4000, max_output_tokens=500, max_request_bytes=100000,
    max_response_bytes=20000, timeout_seconds=2,
    measurement_policy="synthetic-transport-input-bound-v1",
)

class ScriptedResponses:
    execution_mode = "simulated"

    def __init__(self, output):
        self.output = output

    def create(self, request, *, credential, timeout_seconds, max_response_bytes):
        output = self.output(request)
        response = {"model": request["model"], "status": "completed", "output": [{
            "type": "message", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": json.dumps(output)}],
        }], "usage": {"input_tokens": 100, "output_tokens": 40, "total_tokens": 140,
            "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0}}}
        raw = json.dumps(response).encode()
        if len(raw) > max_response_bytes:
            raise ValueError("scripted_response_too_large")
        return raw

credential = "synthetic-demo-value-not-a-provider-key"
transport = ScriptedResponses(lambda request: {
    "support_ids": [], "limitation": "missing_information",
})
```

This specific scripted output is valid for a KB answer with a missing-information result. It deliberately claims no semantic judgment. Inject it into `KnowledgeAssistant` as in section 13. For another operation, choose a **separate schema-appropriate scripted transport**. Arbitrary answer output cannot satisfy the validation of ranking, criteria or semantic results. Real tests in section 25 supply complete fixture implementations for all four consumers.

For natural-language criteria on a brief with a nonempty `original_input`, this is a valid explicit scripted addition:

```python
from smi_campaigns import CampaignStore
criteria_transport = ScriptedResponses(lambda request: {"criteria": [{
    "id": "prefer-skincare", "label": "Prefer literal skincare topic support",
    "kind": "topic_mention", "value": "skincare", "required": False,
    "operator": "include", "unknown_handling": "acknowledge",
}]})
campaigns = CampaignStore(db, model_route=route, model_transport=criteria_transport, model_credential=credential)
interpreted = campaigns.interpret_criteria("CAMPAIGN_ID", "BRIEF_ID", human,
    expected_version=1, request_id="guide-criteria-1")
print(interpreted)
```

Inspect `interpretation_id`, the exact original input and profile, and the model, method, schema, outcome, usage and operation. The browser action is **Interpret the natural-language criteria** on the interpretation screen. It sends `POST /api/v1/campaigns/{campaign_id}/interpretations` (R3). It shows the successful appended additions before a **separate explicit selection** for comparison or recommendation. It keeps the unchanged human criteria and the market, platform and product scope. It gives no task authority.

A concurrent brief successor can make a result stale. Claims commit before I/O. Retries keep blocked, invalid, uncertain or in-progress outcomes without another dispatch.

To make configured capabilities available in the browser, use the public server constructor. Do not use fictional flags:

```python
from smi_review import ReviewApp
from smi_review.server import make_server
app = ReviewApp(db, actor_id=human.actor_id, model_route=route,
    model_transport=transport, model_credential=credential)
with make_server(app, 8765) as server:
    print(server.url, flush=True)
    server.serve_forever()
```

Select the schema-appropriate `transport` for the workflow that you demonstrate. Pass the optional offline, schedule and monitoring settings in the same constructor, as documented above. If you use the same port, stop the server that runs first. A scripted response is a software demonstration. It is never actual validation of language or usefulness.

### 24.2 Provider model boundary

Live Responses execution is installed behind `ResponsesHTTPTransport(enabled=False)` by default. Only a trusted construction that is independently authorized can dispatch. It needs `enabled=True`, a transient credential and a matching `execution_mode="provider"` route and scope. The contract with the mark `verified` has these values:

- the exact model snapshot `gpt-5.4-mini-2026-03-17`
- `model_version` equal to that snapshot
- `model_contract_version="openai-gpt-5.4-mini-2026-03-17:2026-10-20"`
- `measurement_policy="verified-model-context-v1"`
- `max_input_tokens=272000`
- a finite output cap of at most 10,000 under this journey
- a cache-write weight equal to the uncached-input weight

These are the values that **this code verifies**. The list does not claim that the snapshot or the prices are the latest offering. A file that holds the model name accepts only this contract. An environment variable can select another model with no code change, and that model has the mark `operator_declared`. No model default or commercial price is installed.

The operator supplies all byte, time and token bounds of the route, the rates and weights, the provider-reported `openai`/`responses` scope and the shared ceiling. The HTTPS transport makes one request to the configured endpoint. The default endpoint is `https://api.openai.com/v1`, and the request goes to `/v1/responses`. The request has a strict schema, no tools, state, stream or background, `store=false`, the default tier and disabled truncation. There is no paid preflight or automatic retry.

Valid final usage can settle a result that is invalid, refused, incomplete or stale. Missing or invalid usage, model or tier, or a lost response, keeps the liability or the meter failure. Reconciliation cannot recover a response. The software tests use simulated connections. In the bounded live probe of 2026-12-29 and 2026-12-30, seven model requests of the product succeeded. Live readiness and human model quality are not established. [Model contract](campaigns.md#bounded-natural-language-interpretation), [cost basis](costs.md#responses-token-measurement-and-provider-provenance).

#### Change the model and the endpoint

Three environment variables set the model route. The configuration file names them, and the product reads no other variable for this route. The [complete example](development.md#model-name-and-endpoint-from-the-environment) shows the file.

| Variable | Key in `[routes.model]` | Value |
| --- | --- | --- |
| `LLM_API_KEY` | `credential_env` | The credential of the endpoint |
| `LLM_MODEL` | `model_env` | The exact dated name of the model |
| `LLM_ENDPOINT` | `endpoint_env` | The base address of the API. For OpenAI, use `https://api.openai.com/v1` |

To use another model, do these steps:

1. Set `LLM_MODEL` to the exact dated name of the model, for example `gpt-5.4-mini-2026-03-17` and not `gpt-5.4-mini`. The response must name exactly the model of the request.
2. Compare the token bounds and the weights in the contract table with the documentation of the model. The product cannot check them for a model with the mark `operator_declared`.
3. Compare the `unit_rate` and the `rate_version` of the cost scope with the prices of the model. If the prices are different, make a new cost scope with its own `rate_version`. Put its ID and its `rate_version` in the contract table.
4. Do not put a secret in the address or in the model name. The database, the readiness output and a quality packet can show the two values.
5. Run `smi-ingest --config pilot.toml readiness`. Examine `model`, `endpoint`, `endpoint_default` and `model_contract` in the row `model`.
6. Start the server and the runtime again. They read the variables only at the start.

The endpoint gets the credential and the full request. Use only an endpoint that you trust.

#### What the endpoint must report

The product can calculate the cost only from a complete report. The response must contain these fields:

- the model name of the request
- `service_tier` with the value `default`
- the input, output and total token counts
- the cached, `cache_write_tokens` and reasoning token counts.

If one of them is absent, or if the response names another model, the attempt gets the status `meter_failure`. The provider can charge for such a call, thus the call can have a cost. The product keeps the reservation. It then blocks each later call of the same cost scope with `cost_coverage_unavailable`, until the operator reconciles the usage and recovers the meter ([cost corrections](costs.md#responses-token-measurement-and-provider-provenance)).

If the endpoint answers with a status other than 200, the reason of the attempt is `model_http_status_<number>`. The number is the HTTP status, for example 429. The reservation stays held, and there is no retry.

### 24.3 Direct live adapters and queued live keyword/profile work

**Direct adapter commands can contact external services and consume credits.** They are separate from the offline smoke path. Use them only after the operator has source access and use permission, and accepts their scope and cost. Installed examples:

| Direct manifest | Exact operation and limits / recovery |
| --- | --- |
| `examples/live/tiktok-oembed-manifest.json` | `smi-ingest ingest MANIFEST --max-requests 10`. Supplied direct TikTok URLs, at most ten references or attempts, response caps of 8 seconds and 64 KiB, one transient retry and no 429 retry. The reference-only transient policy stores no title, author, caption, metrics, raw response or canonical creator facts. Replay is unavailable |
| `examples/live/tiktok-web-manifest.json` | `smi-ingest ingest MANIFEST --max-requests 2`. Direct pages, at most ten attempts including one transient retry, response caps of 8 seconds and 1 MiB, and no retained raw HTML. Bot challenges and partial coverage are explicit |
| `examples/live/brightdata-tiktok-manifest.json` | `uv run --env-file .env smi-ingest ingest MANIFEST --max-requests 12`. The existing direct profile and posts adapter reads **`BRIGHTDATA_API_TOKEN`**. At most two paid scrapes for each creator, three creators and ten requested posts for each creator. For a pending snapshot, use `resume RUN_ID`, which includes the saved minimum wait (at least 30 seconds after the running response). There is no automatic retry of a paid scrape |

Here `MANIFEST` means the path in that row. A successful page or HTTP response does not prove a complete history or performance coverage of comparison grade. No automatic provider fallback is installed. The narrower oEmbed route needs no developer login and no paid key. But it still does network I/O, and it gives no broader retention or use rights.

The [curated sample README](../examples/curated/jp-kbeauty-tiktok-2026-10-05/README.md) keeps the supplied URLs and manifests behind its historical export. If you run them again, this is a new live collection. It does not reproduce the offline input.

Queued live query work uses the separate `brightdata-tiktok-keyword` route. It needs an exact proposal approval or a recorded live schedule authority. `save-proposal ... --enable-live-discovery` with a live manifest that the operator selects can enable admission. The operator then inspects, approves and submits the proposal with the normal exact IDs. Admission never executes a request.

The worker command `run-live-discovery-task TASK_ID --enable-live-discovery --authorize-live-operation --authorize-source-use` also reads **`BRIGHT_DATA_API_TOKEN`** (with underscore). It reads this variable only when all three switches are set. That variable is different from the `BRIGHTDATA_API_TOKEN` placeholder of the older direct adapter in `.env.example`. Do not assume that one variable configures both. This guide discovers no credential. If an authorized operator manages that environment, use global `uv run --env-file ...` explicitly.

The live worker setup also needs these items:

- a current process and retention policy
- the exact saved route, hash and bounds
- a commercial provider cost binding and ceiling
- actual external authority

A new keyword scope returns at most one bounded TikTok post. Pending snapshot progress and download keep independent one-use HTTP cost commitments and not-before fences. Unknown provider capture times stay unknown. They cannot support freshness avoidance.

A live probe of 2026-12-29 returned five rows and published no post. The complete probe of 2026-12-29 and 2026-12-30 published one post with the present mapper, `brightdata-tiktok-keyword:v2`. The final charges and the live language quality are not verified. Schedule `configure(..., live=True)` records the exact route authority. A change to a file or runtime switch cannot activate an offline configuration. A due tick still only acknowledges work.

The optional **one missing nickname** extension has no CLI enablement flag. Trusted Python composition uses these three parts:

- `OfflineRoute(..., supplementation=SupplementationPolicy(...))`
- an exact human proposal `profile_supplement=ProfileSupplement(profile_url, native_id)` from `smi_tasks.supplementation`
- `LiveDiscoveryConfig(..., profile_supplementation_authorized=True)` on `OfflineTaskWorker(..., live_discovery=config)`

The target must be a canonical TikTok profile URL and numeric ID that primary support corroborates. With the version `missing-nickname-v1`, the extension fills only the provider `nickname`. It stops when a supported field exists, or when the configured information value is not sufficient. It also stops for capability, permission, limits or cost. It does not refresh a supported field that is stale.

The task screen shows this request as step 2 of the [acquisition plan](tasks.md#acquisition-plans), with the reason and the stop class. The information value is an operator estimate and not a measurement.

The profile `tiktok:public` and keyword `brightdata:tiktok-posts` identities and provenance stay separate. There is no inferred equivalence, and the nickname kind gives no profile metrics. Bind the profile route to the primary declared provider scope. The original task limits stay cumulative. A 202 is pending and not resumed. Ambiguous or lost work never gets a paid reissue. [Source details and remaining gates](source-integrations.md), [task nickname contract](tasks.md#one-missing-profile-nickname).

The same extension can collect one of two **other detail kinds**. Set `field` to `profile_metrics` (the follower, following, like and video counts) or to `post_history` (up to 10 posts with their counts), with `version = "supplementary-detail-v1"` and `route = "brightdata-tiktok-detail"`. Then do these steps:

1. Bind `brightdata-tiktok-detail` to the primary scope with `max_units="10"`. One request commits one unit for each requested record. The final charge is unknown.
2. If a live schedule is active, activate each live schedule again. A change of the detail policy stops an active live schedule at its next tick.
3. Make a proposal with the exact profile URL and native ID, and let a person approve it. A task collects one kind.
4. Read step 2 on the task screen. `field_support` shows which counts the source returned. `earlier_unknown` shows the earlier tasks with no known result for this target. A person sees this number only in the plan after the approval.

The posts are not a complete history of the account. The system does not send a request again when its result is unknown. No rollback to a build before S28 is possible after the binding of step 1. [Task contract of the detail kinds](tasks.md#other-detail-kinds).

## 25. Check, build and troubleshoot

### 25.1 Verification and packaging

```bash
uv sync --locked
npm ci --prefix tools --ignore-scripts
uv run --locked python tools/check.py --static
docker compose up -d --wait postgres
uv run --locked python tools/check.py
```

The integrity guard runs first. Choose the intended available comparison commit with `--base REV` or `SMI_CHECK_BASE`. The default `HEAD~1` needs that parent to exist. For shallow clones, fetch the necessary history. A root commit needs an explicit comparison commit. The guard never substitutes another window.

See [development verification](development.md) for prerequisites, approval and recorded checks.


The shared local and CI command runs these stages in this order. [Development verification](development.md) gives the details of each stage.

1. `guard`: the integrity guard.
2. `lint`: the Ruff lint with the rule sets E9, F, B, S, UP, SIM and PERF.
3. `types`: mypy on the changed Python files.
4. `imports`: the import contracts.
5. `docs`: local documentation links, physical ERD table coverage, relative instruction symlinks and documentation freshness.
6. `client_catalog` and `node`: the Node catalog and module tests.
7. `database`: one sanitized PostgreSQL preflight.
8. `python`: pytest, which runs serially and measures coverage.
9. `coverage`: the coverage of the changed lines (90 % or more).

`--static` does not run the `database`, `python` and `coverage` stages. PostgreSQL tests create and drop unique temporary schemas. They need a development or test database with permission to create and drop schemas. To use another test instance, set **`SMI_TEST_DATABASE_URL`** explicitly. If you set only the application `SMI_DATABASE_URL`, it does not select the test instance.

Tests do not seed the review workspace of a user. Broad verification uses real PostgreSQL with simulated source and model I/O. A suite that passes does not prove provider account readiness, Japanese semantics, marketer usefulness or live performance. Historical test counts are not a new run.

For clock-sensitive tests, use [relative fixture time](development.md#relative-fixture-time). To record every failure, use the [complete failure inventory](development.md#complete-failure-inventory). Before you claim a current pass, run the checks again against the current code and database.

For a focused investigation, run the relevant files. Each file still needs its stated PostgreSQL fixture:

| Concern | Useful test entry points |
| --- | --- |
| Import, exact support, publication and query | `tests/test_evidence_sets.py`, `tests/test_knowledge.py`, `tests/test_publications.py`, `tests/test_knowledge_queries.py` |
| Current comparisons, generated and model recommendations, and curation | `tests/test_current_comparisons.py`, `tests/test_recommendations.py`, `tests/test_criteria_interpretation.py`, `tests/test_ranked_recommendations.py`, `tests/test_shortlist_curation.py` |
| Inbox screen and email channel | `tests/test_s29_reads.py`, `tests/test_s29_commands.py`, `tests/test_s29_notifications.py`, `tests/test_s29_delivery.py`, `tests/test_s29_transport.py`, `tests/test_s29_runtime.py`, `tests/test_s29_screen.py`, `tests/test_s29_docs.py` |
| Coverage and regeneration, worker fencing and recovery, and inbox | `tests/test_campaign_coverage.py`, `tests/test_campaign_regeneration.py`, `tests/test_tasks.py`, `tests/test_task_concurrency.py`, `tests/test_completion_inbox.py` |
| Assistant gap journey and publication before answer | `tests/test_assistant.py`, `tests/test_assistant_enrichment.py` |
| Schedule and day accounting, avoidance and gated live work | `tests/test_schedules.py`, `tests/test_schedule_allowance.py`, `tests/test_discovery_history.py`, `tests/test_live_discovery.py`, `tests/test_live_schedules.py`, `tests/test_supplementation.py` |
| Recent X, the volume and controversy alert methods, context, promotion and periodic gates | `tests/test_recent_monitoring.py`, `tests/test_quantitative_alerts.py`, `tests/test_semantic_alerts.py`, `tests/test_alert_investigations.py`, `tests/test_monitoring_promotion.py`, `tests/test_live_recent.py` |
| Semantic shift owner, validator, reads, M1 and M2 | `tests/test_s24_method.py`, `tests/test_s24_validator.py`, `tests/test_s24_eligibility.py`, `tests/test_s24_execution.py`, `tests/test_s24_results.py`, `tests/test_s24_reads.py`, `tests/test_s24_m1_routes.py`, `tests/test_s24_investigations.py`, `tests/test_s24_app.py` |
| Costs, explorers, HTTP safety and separation of actual review | `tests/test_cost_admission.py`, `tests/test_cost_reconciliation.py`, `tests/test_graph.py`, `tests/test_task_lineage.py`, `tests/test_review.py`, `tests/test_operational_reviews.py`, `tests/test_pilot_evaluation.py` |

For example, `uv run --locked pytest -q tests/test_assistant_enrichment.py tests/test_task_concurrency.py` exercises that bounded integration surface. Run the shared check before you complete code changes. To produce distribution artifacts, run `uv build`. It uses the configured Hatchling backend to build the wheel and the sdist into `dist/`. It packages all eight owners and runs no server or worker. No containerized build of the application, web server or worker is supplied. [Development reference](development.md).

### 25.2 Troubleshooting by observed state

| Observation | Check / next operation |
| --- | --- |
| Database connection/setup unavailable | Start PostgreSQL. Confirm the host port **6543**, the chosen existing schema and an explicit `smi-ingest migrate`. Do not paste DSNs or credentials into bug reports |
| Server cannot start | Make sure that the actor is valid and that the port is free. Stop the old server or use `--port 8766`. The default is loopback only |
| Browser POST rejected after restart | Reopen the loopback page to get the current CSRF token. Use the exact local Host and a same-origin form. Do not bypass 403 protections |
| 409 version/request conflict | Reopen the history and the current heads. For a retry, keep the original request and body. Alternatively, start a new successor deliberately with a new request and the current expected versions |
| Current KB empty although import succeeded | Import, normalization and preparation do not publish. Publish the **ingestion** run. For literal derived criteria, include the supported caption interpretations explicitly |
| Invalid publication/run ID | Do not confuse the import or ingestion `run_id` with the knowledge preparation `run_id`. Use actual local observation IDs, not original export IDs |
| Synthetic values missing | Enable synthetic visibility at creation and at reopen. Metadata can stay visible without values |
| Caption/profile/audience result unknown | Inspect the exact source and method gaps. Literals, kana and PR markers do not prove language, geography, contracts, sales or complete history |
| Generated shortlist exists but discovery refused/queued | This is the expected save-first behavior. Read the disposition. For new work, configure the capability and authority. Alternatively, explicitly execute the task that the system already returned |
| Task stays queued | Without `smi-runtime run`, no consumer runs automatically. Invoke the one-shot worker with that **existing** task ID, or start the [continuous local runtime](#24-continuous-local-runtime) |
| Task running/recoverable after interruption | Inspect the ownership and the committed phase. A connected owner still holds the lock. After a disconnect, resume the same task. This keeps the original attempt, run and receipt |
| Task waits on money/policy/runtime | Inspect the current reason of the control or gate. Correct that prerequisite. Resume only the same task, and only if it can resume. Do not broaden the saved scope or reissue uncertain paid work |
| Publication committed but completion pending | Recovery of the same worker and task validates the atomic receipt. Then it finishes the later completion event without a new collection |
| `no_usable_update` | Inspect the empty, unchanged, cap-excluded or unsupported coverage. It is not a source failure, and it does not prove that the content is absent from the market |
| Model route unavailable | Use `--config pilot.toml` or explicit Python composition. Inspect readiness. A key in `.env` alone enables nothing |
| Invalid/incomplete/uncertain model result | Read the exact saved claim, cost and limitations. The same request never dispatches again. Final accounting and health recovery do not recreate the result |
| Keyword tick makes no task | Check the local due time, the fixed accounting timezone, the occurrence history of the same day and the refusal. The system does not replay earlier missed days |
| Old monitoring fixture yields empty/unavailable result | Obey the original timestamps, the seven-day window admission and the capture-based retention. Use a deliberate isolated demo with a fixed clock, or new permitted local test evidence |
| Alert not assessable/no alert | Check the baseline comparability, coverage, threshold and current support. The bundled partial fixture cannot prove a volume spike or a semantic controversy |
| Historical text/reasons/counts vanish | The current source, derivation and retention policy governs copies. Reopen the safe lineage. Do not reconstruct purged bodies from exports or retries |
| Cost scope blocks despite higher ceiling | Inspect the unresolved dispatched, declared or unknown liabilities, the active period and the meter failure. Get final evidence. Reconcile the named portions. Recover the meter health separately |
| Test preflight fails despite working app | Tests read `SMI_TEST_DATABASE_URL`, need schema permission and use separate temporary schemas. The DSN and schema settings of the app are not test configuration |

Supported local error responses include these:

- validation failure
- `409` conflict
- `404` missing record
- sanitized `503` setup or database failure
- `403` Host, origin or CSRF rejection
- `413`/`415` unsupported or oversized input

For diagnosis, keep the IDs, method versions, state and reason without source content, and the exact command. Source text and secrets belong only in permitted views. For behavior that this guide does not list, check the relevant owner contract and the [readiness roadmap](roadmap.md). Do this before you assume that an automatic service, external action or future capability exists.
