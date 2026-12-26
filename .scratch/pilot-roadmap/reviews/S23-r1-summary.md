# S23 round 1 summary

Base `03400ef7e483d04f492b765ee41441cfb0e66faf`. Code head `ad94f8d5` on `integration/pilot-roadmap-b`. Recorder base `4daf748fb05e375a93d1c20d00dddacedb2e85ce`.

## Files

Product code:
- `src/smi_monitoring/engagement/` (new): `EngagementAlerts`, `EngagementDefinition`, the versions `matched-age-engagement-v1` and `matched-age-engagement-live-page-v1`, the codes, the method and the tables `monitoring_engagement_assessments`, `monitoring_engagement_requests` and `monitoring_engagement_alerts`.
- `src/smi_monitoring/store.py`: `migrate` creates the engagement tables. `src/smi_monitoring/alerts/store.py`: `comparability` is public.
- `src/smi_review/configuration/settings.py` and `composition.py`: the table `[monitoring.engagement]` and `PilotConfig.engagement_definition`.
- `src/smi_review/app.py`: the engagement owner, MC7, the history series `matched_age_likes` and the inbox order.
- `src/smi_review/monitoring_reads.py`: `methods.engagement` in MR1 and MR2, MR7 `method=engagement`, MR8 engagement, MC7 and the reason `engagement_definition_unconfigured`.
- `src/smi_review/inbox_views.py`: the engagement alert label.
- `src/smi_runtime/codes.py` and `runtime.py`: the component `engagement` after `volume`.
- `src/smi_review/static/client/`: `monitoring.mjs`, `monitoring-form.mjs` (`assessEngagement`), `monitoring-display.mjs`, `monitoring-history-view.mjs`, `catalogs.mjs` (EN and KO).

Documentation:
- `docs/monitoring.md` (section "Matched-age native engagement"), `local-review.md`, `data-model.md` (three tables, 101 installed tables), `architecture.md`, `development.md`, `evaluation.md`, `roadmap.md`, `source-integrations.md`, `tasks.md`, `user-guide.md`, ADR 0019 (amendment).
- `implementation-roadmap/traceability.md`, `traceability.json`, `source/plan_source.json`.
- AGENTS.md of `src/smi_monitoring/`, `src/smi_monitoring/engagement/` (new), `src/smi_monitoring/history/`, `src/smi_review/`, `src/smi_review/configuration/`, `src/smi_review/static/client/`, `src/smi_runtime/`.

Tests:
- New: `tests/test_s23_*.py` (10 files), `tests/s23_support.py`, `tests/s23_volume_record.py`, `tests/fixtures/s23/base-volume-record.json`, `tests/client/monitoring-engagement.test.mjs`.
- Changed: 26 existing test files (T1-T14, S23-D7, S23-D8, S23-D9, and the checker and mutation table of AC12). The list with lines is in `implementor/S23-r1-report.md`.

## Behaviour

- **Definition.** `[monitoring.engagement]` holds ten keys. Without it, the method is `unconfigured` with `engagement_definition_unconfigured`.
- **Assessment.** The owner compares the median likes of native X posts at a matched age in a detection window and a baseline window. It stores the assessment, the request and an alert when the change is significant.
- **Reads and command.** MR1 and MR2 carry `methods.engagement`. MR7 lists engagement assessments. MR8 shows one engagement assessment. MC7 `POST /monitoring/assessments/engagement` requests one assessment. `M1_REASONS` has 54 codes.
- **Runtime.** The component `engagement` assesses each new window pair. One failed item keeps the component `healthy` with `failed` 1.
- **History.** The series `matched_age_likes` gives one point for each window when the owner is configured.
- **Screen.** The M1 screen has the engagement form, list and detail in EN and KO. The form reducer has `assessEngagement`. The model checker covers it, with five new mutations.
- **Inbox.** Engagement alerts show in the inbox.

## Gate fix 1

Gate-fix head `beada6f7`.

- `docs/monitoring.md`: the sentence that excludes a combined engagement metric names the engagement method.
- `implementation-roadmap/traceability.md`, `traceability.json`, `source/plan_source.json`: the Installed foundation cell of PROP-33 and R2-STREAM names S23 as installed.
- `.scratch/pilot-roadmap/contracts/S23-contract.md`: one AC3 line. An incomplete live window with no recorded `metrics_retrieved_at` gives `collection_incomplete` and `measurement_time_unknown` together.
- Tests: `tests/test_s23_engagement_docs.py` (E110 requires the method in the same sentence; a new traceability state test) and `tests/test_s23_engagement_limits.py` (a new E24 variant with no recorded retrieval time).
