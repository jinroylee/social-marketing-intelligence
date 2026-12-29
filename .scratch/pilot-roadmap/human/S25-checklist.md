# S25 working sheet: human browser checklist

Ticket: `implementation-roadmap/specs/25-interaction-checkpoint.md`.
This sheet was assembled on 2026-12-29 at commit `9ae8468a` of the branch `coord/pilot-roadmap`. Line numbers in the "Source" columns are from that commit.

## 1. Purpose

- A human tester does each item of this sheet in a real browser on the local application.
- The items check the interaction of the graph, the chart, the campaign screens and the chat screens. Automated tests cannot prove the layout, the pointer behavior, the focus and the language.
- The sheet adds no item. Each row comes from the file and line in its "Source" column.

Rules from the sources:

- **A model cannot be the human tester.** Agent source checks and Node tests are not this checkpoint (`implementation-roadmap/specs/25-interaction-checkpoint.md:46`).
- Do not write a pass that you did not see. "Do not manufacture an acceptance receipt" (`docs/client-review-checklist.md:7`).
- For the campaign items (S12) and the chat items (S15), the marketer is the preferred tester. A marketer is the end user who plans brand promotion with social media creators. If no marketer is available, a named human reviewer does these items (`implementation-roadmap/specs/25-interaction-checkpoint.md:28`).
- Record accessibility observations apart from functional results (`implementation-roadmap/specs/25-interaction-checkpoint.md:64`). Use section 4.7.
- Record language quality limits apart from software results (`docs/client-review-checklist.md:16`). Use section 4.8.

## 2. Record header

Fill in one header for each run. Start a new header when the build identity changes.

| Field | Value |
| --- | --- |
| Tester name (a human) | |
| Date | |
| Build identity (output of `git rev-parse HEAD` in the repository at test time) | |
| Browser and version | |
| Platform (operating system and version) | |
| Viewport widths used (the source asks for the viewport, `docs/client-review-checklist.md:7`) | |
| Database used (`smi`, `smi_demo` or another name) | |
| Configuration file used (path, or "none") | |
| Language pass (EN / KO) | |

Result values: write `pass`, `fail` or `not run`. For `not run`, write the reason (for example "needs data").
Evidence: write a screenshot name or a short note. Suggested screenshot name: `<item ID>-<en or ko>-<number>.png`, for example `S18-03-ko-1.png`.

## 3. Setup

### 3.1 Commands

Do these steps from the repository root.

1. Run `make setup`. Do this the first time and when the database is old. It installs the dependencies, starts PostgreSQL and migrates the database.
2. Run `make sample`. It loads the curated sample (public TikTok sample data, a catalog, interpretations and one publication).
3. Run `make app-offline`. It starts the browser server with all operator roles and the offline fixtures.
4. Open `http://127.0.0.1:8780` in the browser.
5. Run `git rev-parse HEAD`. Write the output in the record header.

More facts:

- `make help` lists all targets.
- Add `DB_NAME=smi_demo` to use the demo database: `make app-offline DB_NAME=smi_demo`. The demo database has seeded campaigns, tasks, alerts, a graph and conversations.
- The web server does not execute queued work. `make task-run TASK=<id>` executes one offline task.
- To restart the server, press Ctrl-C in its terminal. Then run the start command again.
- The interface has an EN/KO language switch in the header.

### 3.2 Configuration that `make app-offline` does not give

`make app-offline` passes no configuration file unless you set `CONFIG=<path>`. This has two effects. The sheet states them from the documents and the code; no person tested them for this sheet.

- **Conversation storage is off.** The S15 items need a configuration with a `[conversations]` section and `enabled = true` (`docs/client-review-checklist.md:54`, `docs/development.md:359`). Without it, `/knowledge/questions` shows only the text that asking needs conversation storage (`docs/local-review.md:1153`).
- **No model route is configured.** Item S12-02 (interpretation) and the ranked method of S12-03 need a model route. This is an inference from `.scratch/pilot-roadmap/contracts/S12-contract.md:290` ("No model route configured ... each records `blocked`") and from the demo notes.

The demo run used a configuration that has both: `~/smi-architecture-artifact/demo-kit/pilot.toml` (simulated model, `[conversations]` enabled). The demo notes give this start command, which worked in the demo run on port 8791:

```sh
D=/private/tmp/claude-501/s/053420427986/scratchpad/demo
. $D/env.sh
uv run --locked smi-review --config $D/pilot.toml      # http://127.0.0.1:8791
```

That directory is temporary. If it is gone, read section 1 of `/Users/makinarocks/smi-architecture-artifact/demo-notes.md`.
The command `make app-offline DB_NAME=smi_demo CONFIG=<path of that pilot.toml>` is a possible alternative. Nobody tested it. Ask the coordinator to confirm one start command before you start S12-02 and section 4.4.

### 3.3 Caution: the database server is shared

The local Docker PostgreSQL holds the databases of the build agents too. Some items say "Stop the database" (S10-05, S12-08). `make db-stop` stops PostgreSQL for all databases. **Ask the coordinator before you stop the database.** Do not stop it while a build runs.

### 3.4 Timing values

- "Wait for the next revalidation": the default interval is 15 seconds (`docs/local-review.md:1427`).
- "Wait for the deadline" or "display deadline": the default maximum display age is 30 seconds (`docs/local-review.md:1427`).
- A revalidation is the periodic read that checks if the screen can still show source data.
- The conversation screen saves a draft 1,000 ms after the last input (`docs/local-review.md:1149`). It reads a preparing turn again every 3,000 ms (`docs/local-review.md:1147`).

### 3.5 Terms

The definitions are from `GLOSSARY.md` and the checklist. Each term is explained again at its first use in a section.

| Term | Meaning in a few words |
| --- | --- |
| Marketer | The end user. A person who plans brand promotion with social media creators. |
| Creator | A person or group that publishes content on social platforms. Also called an influencer (`GLOSSARY.md:43`). |
| Campaign brief | The input record that a marketer writes to start campaign planning: brand, product, objective, market, platforms and selection criteria (`GLOSSARY.md:37`). |
| Criterion | One rule to select creators, for example "mentions this product". |
| Interpretation | A saved reading of the brief in which a model adds criteria. The human criteria stay unchanged (`GLOSSARY.md:40`). |
| Comparison | The evaluation of candidate creator accounts against the same brief (`GLOSSARY.md:79`). A candidate is one account in a comparison. |
| Shortlist | The saved list of candidate creator accounts for a campaign (`GLOSSARY.md:46`). |
| Curation | A human selects and orders the accounts of a shortlist. |
| Discovery | A bounded search for new creator accounts. The "discovery disposition" is the recorded outcome of the discovery request of one shortlist. |
| Regeneration offer | An offer to make a new shortlist after a discovery task brought new knowledge. |
| Conversation | A saved thread of knowledge questions of one marketer (`GLOSSARY.md:109`). |
| Turn | One question in a conversation, with its one answer (`GLOSSARY.md:112`). |
| Knowledge graph | A view of entities (accounts, content, brands, products) and their relationships, with the evidence for each connection (`GLOSSARY.md:124`). |
| Monitoring topic | A recurring market question that an operator authorizes (`GLOSSARY.md:130`). |
| Window | The bounded time interval of one data collection of a topic (`GLOSSARY.md:133`). |
| Saturated window, lower bound | The collection reached its record limit. The real count is "at least" the shown number. |
| Inspector | The evidence region on the right side of the screen. |
| Governed value | A value that comes from source data. The screen can show it only while the source policy permits display. |
| Display policy | The stored permission to show a piece of source data. "Withdraw" means that the permission ends. |

### 3.6 Database for each section

Row counts were read from the two databases on 2026-12-29 with read-only queries. They can change.

| Section | Database | Facts and gaps |
| --- | --- | --- |
| 4.1 Shared cases | `smi` or `smi_demo` | The source says "use permitted local data" and keeps live providers disabled (`docs/client-review-checklist.md:5`). `make app-offline` uses no live provider. |
| 4.2 S10 | `smi_demo` | One campaign with a comparison and three shortlist revisions. S10-01 needs two campaigns: see the item. |
| 4.3 S12 | `smi_demo`, or a new campaign in `smi` | S12-02 needs a model route (section 3.2). S12-07 needs data that no database has. |
| 4.4 S15 | `smi_demo` with a configuration that enables conversations (section 3.2) | One conversation with two turns. On 2026-12-29 the database `smi` had no conversation tables; `make setup` migrates it. |
| 4.5 S18 | `smi` after `make sample`, or `smi_demo` | The source asks for "published support for two accounts that share a mentioned brand". Nobody confirmed that the sample has this. If the search of S18-01 shows no shared brand, write "needs data". |
| 4.6 S21 | `smi_demo`, topic `hero-cushion` (`/monitoring/topics/hero-cushion`) | Six complete one-hour windows (2026-12-28 17:00 to 23:00 UTC). No saturated window, no empty window, no activation, thus no missed interval and no paused period. See the items. |

If the temporary demo evidence directory is gone, the inspector shows payloads as unavailable in `smi_demo` (demo notes, section 1). Write this in the evidence column if you see it.

### 3.7 Procedures that the sources do not give

The sources name these actions but give no command or SQL statement. Do not guess. Ask the owner of the spec for the exact procedure. If you cannot get it, write `not run` with the reason.

- "Withdraw the display policy ... in the database" (SH-06, S10-04, S12-06, S15-09, S18-10, S21-06).
- "Make the response fail after the server can have saved" (S12-08).
- A shortlist with the discovery disposition `not_recorded` (S12-03).
- The checks of foreign-origin writes and of CSRF recovery (SH-07).

Hints that are not from the sources:

- "Stop the network": the developer tools of the browser have an offline mode in the Network panel.
- "Enable reduced motion": on macOS, open System Settings, then Accessibility, then Display, then select Reduce motion.

## 4. Checklist

### 4.1 Shared cases

Source: `docs/client-review-checklist.md:9-16`. One result column. The source does not ask for a separate EN and KO pass here; the items contain their own language steps.

| ID | Steps | Expected result | Source | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| SH-01 | 1. Open `/`.<br>2. Open a new campaign brief (the input record that starts campaign planning).<br>3. Open each destination of the left navigation. | The desktop destinations stay on the screen. The central workflow is in English. The inspector is empty and says so. The header has the workspace, the language switch and the inbox. Each existing destination opens. No fixture campaign and no invented count shows.<br>**known defect: on `/`, a blank band shows above the page heading when the inspector is empty; the left destinations and the inspector do not stay in view on long pages.** | `docs/client-review-checklist.md:9` | | |
| SH-02 | 1. In the brief form, type original Korean or Japanese prose.<br>2. Choose values in the select controls.<br>3. Switch between EN and KO many times. | The shell labels, the accessibility names and the document language change. The controls, the typed text, the selection and the request identity stay. A legacy body stays marked as English. Source text keeps its original language. After a successful switch, the loading status does not show again. | `docs/client-review-checklist.md:10` | | |
| SH-03 | 1. Press Tab from the top of the page.<br>2. Use the skip link.<br>3. Go through the controls with the keyboard only.<br>4. Examine the controls with a screen reader. | The focus is visible with a 3px outline. The focus order is logical. The focus is never trapped. The screen reader reads the known source-language annotations correctly.<br>Record observations in section 4.7 too. | `docs/client-review-checklist.md:11` | | |
| SH-04 | 1. Do the review at desktop width.<br>2. Set the width to 650px, then to 375px.<br>3. Use long Korean and Japanese labels.<br>4. Enable reduced motion in the operating system. | The text wraps. Tables scroll. Forms are usable. The inspector has a usable place. The text contrast is sufficient. The colors are Signal `#E6002A`, Petal `#F4ABAF`, Graphite `#3E3A39` and White. The CJK fonts are local fonts. With reduced motion, no idle animation runs.<br>**known defect: campaign screens join labels and values with no separator; the "Limits of this result" codes overflow to the right; long IDs are cut at the right edge of the inspector; the header table of `/knowledge/conversations/ID` is wider than the page.** | `docs/client-review-checklist.md:12` | | |
| SH-05 | 1. Open a screen that shows source data.<br>2. Go to another page.<br>3. Use the browser Back action. | The restored presentation controls work. Each governed screen (a screen that shows source data) clears its old copies before it reads again. The locale stays in the page. | `docs/client-review-checklist.md:13` | | |
| SH-06 | 1. Keep a screen with source data open.<br>2. Cause a known invalidation (see section 3.7).<br>3. Let a dependency expire.<br>4. Make a revalidation fail (stop the server or go offline). | Each dependent label, tooltip, explanation and chart or graph copy clears by its deadline. The selected IDs and the original drafts stay. A late response does not bring back a removed value. A status that has no source data stays independent.<br>**needs data: the procedure for the invalidation and the expiry is not in the sources.** | `docs/client-review-checklist.md:14` | | |
| SH-07 | 1. Open the Network panel of the developer tools.<br>2. Reload the page on the loopback address.<br>3. Read the request list and the response headers.<br>4. Try a write from a foreign origin.<br>5. Cause a CSRF refusal and recover. | The page uses only local modules and the local API. No source URL fetch, redirect, CDN download or font download occurs. The responses have `no-store` and a restrictive CSP. The foreign-origin write fails. The CSRF recovery shows no raw server or provider text.<br>**needs data: the procedure for steps 4 and 5 is not in the sources.** | `docs/client-review-checklist.md:15` | | |
| SH-08 | 1. Open each completed screen with the intended user.<br>2. Review the EN and KO wording.<br>3. Review the CJK layout. | The wording and the layout are acceptable to the intended user. The application does not translate original evidence. Write quality limits in section 4.8, not as software results.<br>**known defect: almost all identifiers on the screen are full UUIDs; a person cannot tell records apart without opening them.**<br>**run again after S28** for the proposal approval card and the proposal form, if this review includes them. | `docs/client-review-checklist.md:16` | | |

### 4.2 S10 campaign workspace and inspector

Source: `docs/client-review-checklist.md:22-26`. Screen description: `docs/local-review.md:1281`. One result column; the source does not ask for a separate EN and KO pass.

| ID | Steps | Expected result | Source | Result | Evidence |
| --- | --- | --- | --- | --- | --- |
| S10-01 | 1. Open `/` with two saved campaigns.<br>2. Read each campaign head.<br>3. Open `/` on a database with no dataset or no catalog.<br>4. Restart the server.<br>5. Reload the page. | Each campaign shows its head. The create-brief link shows. With no dataset or no catalog, the guidance "Load your evidence first" shows. No dataset panel and no total campaign count shows. After the restart, the same campaigns show in the same order.<br>**needs data: a second saved campaign (each database had one on 2026-12-29; S12-01 creates one, or run `make campaign DB_NAME=<name>`); a database with no dataset or no catalog (`make db-create DB_NAME=<new name>`, then `make migrate DB_NAME=<new name>`; read in the Makefile, not run).**<br>**known defect: on `/`, a blank band shows above the page heading when the inspector is empty.** | `docs/client-review-checklist.md:22` | | |
| S10-02 | 1. Open a campaign.<br>2. Open a candidate (one creator account) from its comparison list.<br>3. Read the URL.<br>4. Use the browser Back action.<br>5. Open the candidate again and reload.<br>6. Open a URL with a bad ID. | The URL holds `campaign` and `candidate`. Back closes the inspector. A reload opens the inspector again. The bad ID shows the not-found text.<br>**known defect: on the campaign screens, labels and values run together with no separator (example: "aprilskinBrief 2 · 3 saved shortlist revisionsCreated by...").** | `docs/client-review-checklist.md:23` | | |
| S10-03 | 1. Open the inspector of a candidate.<br>2. Read each section.<br>3. Find a long caption.<br>4. Find a text that contains markup. | The observed, derived and human sections are separate. The dates are separate. The member list shows with its reasons. The truncated notice and the body notice show. A long caption has a shortened marker. Text with markup shows literally (as text, not as formatting).<br>**known defect: with the inspector open, long IDs are cut off at the right edge of the inspector.** | `docs/client-review-checklist.md:24` | | |
| S10-04 | 1. Keep the inspector open.<br>2. Withdraw the display policy of one member in the database.<br>3. Wait for the next revalidation (15 seconds).<br>4. Withdraw every member.<br>5. Stop the server.<br>6. Wait for the deadline (30 seconds). | After step 3: the values of that member and the candidate judgments disappear, and the partial text shows. After step 4: the restricted text shows with member IDs only. After step 6: the stale text shows and the values are cleared.<br>**needs data: the withdrawal procedure is not in the sources (section 3.7).** | `docs/client-review-checklist.md:25` | | |
| S10-05 | 1. Switch EN and KO on the index.<br>2. Do the same on the detail, the inspector and the brief form.<br>3. Open another page.<br>4. Stop the database (read section 3.3 first).<br>5. Switch the language. | Values, IDs and drafts stay. No evidence read starts (watch the Network panel). The other page uses the saved language. With the database stopped, the unsaved notice shows. | `docs/client-review-checklist.md:26` | | |

### 4.3 S12 campaign decisions

Source: `docs/client-review-checklist.md:32-40`. Screen description: `docs/local-review.md:43`. Do each item one time in EN and one time in KO (`docs/client-review-checklist.md:30`). The marketer is the preferred tester.

Terms: a shortlist is the saved list of candidate creator accounts for a campaign. Curation means that a human selects and orders the accounts of a shortlist.

| ID | Steps | Expected result | Source | EN result | KO result | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| S12-01 | 1. Open **New campaign brief** (KO: **새 캠페인 브리프**).<br>2. Type Korean or Japanese prose and an emoji in the objective.<br>3. Type the same kind of text in a criterion.<br>4. Switch EN and KO many times.<br>5. Select **Save the brief** (KO: **브리프 저장**).<br>6. Restart the server.<br>7. Reload the page. | After step 4: each draft value, the request ID and the selection stay. After step 7: the same brief shows in the brief history. | `docs/client-review-checklist.md:32` | | | |
| S12-02 | 1. Open the interpretation screen of the brief. (An interpretation is a saved reading of the brief in which a model adds criteria.)<br>2. Read the criteria.<br>3. Select **Use this interpretation** (KO: **이 해석 사용**).<br>4. Read the URL.<br>5. Select **Use only the human criteria**.<br>6. Read the recommend form. | The human criteria and the model-generated additions are separate. After step 3, the URL holds `interpretation`. After step 5, the selection changes. The recommend form has no preselected method.<br>**needs data: a configuration with a model route (section 3.2).**<br>**known defect: in the demo run, the button "Use this interpretation" was not found after a reload.** | `docs/client-review-checklist.md:33` | | | |
| S12-03 | 1. Choose a method.<br>2. Select **Recommend and save** (KO: **추천하고 저장**).<br>3. Read the shortlist screen.<br>4. On a shortlist with the disposition `not_recorded`, find the retry control. | The shortlist screen shows: the human constraints, the method label and order, the producer, the support and gaps of each item, quantity, relevance and freshness, and the discovery disposition (the recorded outcome of the discovery request). For `not_recorded`, **Try the discovery admission again** (KO: **탐색 접수 다시 시도**) shows.<br>**needs data: a shortlist with the disposition `not_recorded` (section 3.7).**<br>**known defect: labels and values run together with no separator; the "Limits of this result" codes overflow to the right; the campaign header shows "0 saved shortlist revisions" after a save until a reload.** | `docs/client-review-checklist.md:34` | | | |
| S12-04 | 1. Open the comparison screen.<br>2. Select the next control.<br>3. Select the previous control.<br>4. Read the criteria and the candidates.<br>5. Open the evidence inspector from one candidate. | The pages change. The criteria show one time at the top. Each candidate shows one judgment for each criterion. The inspector opens.<br>**known defect: labels and values run together with no separator; long IDs are cut off at the right edge of the inspector.** | `docs/client-review-checklist.md:35` | | | |
| S12-05 | 1. From the shortlist, open the curation dialog.<br>2. Look for a draft save control.<br>3. Try to save without the confirmation.<br>4. Select the confirmation.<br>5. Select **Save the confirmed shortlist** (KO: **확정한 후보 목록 저장**).<br>6. Open the same shortlist in two tabs and open the dialog in each.<br>7. Save a curation in the second tab.<br>8. Save in the first tab. | Step 2: there is no draft save. Step 3: the refusal text shows. Step 5: the shortlist saves. Step 8: the 409 text shows with the two versions; the selection, the reasons and the request ID stay.<br>**known defect: the campaign header shows "0 saved shortlist revisions" after a save until a reload.** | `docs/client-review-checklist.md:36` | | | |
| S12-06 | 1. Keep the shortlist screen open.<br>2. Withdraw the display policy of the support of one selected account in the database.<br>3. Wait for the next revalidation (15 seconds).<br>4. Stop the server.<br>5. Wait for the display deadline (30 seconds). | After step 3: the reason, rationale, gaps and evidence of that account disappear; its ID and position stay. After step 5: all governed values clear.<br>**needs data: the withdrawal procedure is not in the sources (section 3.7).** | `docs/client-review-checklist.md:37` | | | |
| S12-07 | 1. Complete an offline coverage discovery task with a usable update (`make task-run TASK=<id>`).<br>2. Open the regeneration offer from the inbox.<br>3. Select **Regenerate and save a successor** (KO: **재생성하고 후속 목록 저장**).<br>4. Open the original shortlist.<br>5. Open the offer again. | Step 3: the successor link shows. Step 4: the original shortlist did not change. Step 5: the action is not offered again.<br>**needs data: a discovery task that ends with a usable update. In `smi_demo` the discovery tasks ended with `no_usable_update`, and the inbox shows "Regeneration offer unavailable". The bundled keyword corpus has October dates, so a 7-day lookback finds no post.**<br>This item changes data. A second language pass needs a second usable update. | `docs/client-review-checklist.md:38` | | | |
| S12-08 | 1. Start a command (for example a save).<br>2. Stop the database while the command runs (read section 3.3 first), or make the response fail after the server can have saved.<br>3. Read the screen.<br>4. Wait. | The `decisions.uncertain` text shows (the text that says the result is not known). The screen offers to send the same request again. The screen does not start a new request by itself.<br>**needs data: the procedure to make the response fail is not in the sources (section 3.7).** | `docs/client-review-checklist.md:39` | | | |
| S12-09 | 1. Open a screen URL with a bad ID, for example `/?view=shortlist&shortlist=abc`.<br>2. Open some decision screens one after the other.<br>3. Use Back and Forward.<br>4. Review all reason texts and status texts with the intended user. | Step 1: the not-found text shows. Step 3: Back and Forward follow the screens. Step 4: the texts are acceptable in EN and KO; write quality limits in section 4.8.<br>**known defect: almost all identifiers on the screen are full UUIDs.** | `docs/client-review-checklist.md:40` | | | |

### 4.4 S15 conversations

Source: `docs/client-review-checklist.md:56-67`. Screen description: `docs/local-review.md:1142`. Do each item one time in EN and one time in KO (`docs/client-review-checklist.md:54`). The marketer is the preferred tester.

Precondition: the server configuration has a `[conversations]` section with `enabled = true` (section 3.2).
Terms: a conversation is a saved thread of questions. A turn is one question in it, with its one answer.

| ID | Steps | Expected result | Source | EN result | KO result | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| S15-01 | 1. Open `/knowledge/questions`.<br>2. Type a Korean title.<br>3. Select **Start the conversation** (KO: **대화 시작**).<br>4. Start a second conversation with a Japanese title. | The rail (the conversation list) shows the two conversations, newest first, with the exact titles. | `docs/client-review-checklist.md:56` | | | |
| S15-02 | 1. Open conversation A.<br>2. Type a question with a Korean input method (IME).<br>3. Press Enter while the composition is open.<br>4. End the composition.<br>5. Press Enter.<br>6. Press Shift+Enter in a new text. | Step 3: nothing is sent. Step 5: one turn appears, and the screen prepares its answer with no other action. Step 6: a new line appears. | `docs/client-review-checklist.md:57` | | | |
| S15-03 | 1. Send a question.<br>2. While the turn is `preparing`, read the state text.<br>3. Type in the composer.<br>4. Wait until the turn is final.<br>5. Open **Sources of this turn** (KO: **이 턴의 출처**). | Step 2: the text **The answer is in preparation** (KO: **답변 준비 중**) shows. Step 3: the composer accepts input. Step 4: the screen reads the log again until the turn is final. Step 5: the sources show the original question, the context list (included, omitted and cancelled prior questions with their reasons and the bounds), the query and input IDs, the method, schema and model versions and the dates. No raw code or JSON shows.<br>**known defect: `/knowledge/conversations/ID` shows filters and coverage as raw JSON, and the conversation header is a table wider than the page.**<br>With the offline fixtures, the `preparing` state can be too short to see. If so, write that in the evidence column. | `docs/client-review-checklist.md:58` | | | |
| S15-04 | 1. In A, send a follow-up that refers to the first question.<br>2. Open the sources of the new turn.<br>3. Read the context and the findings. | The context of the new turn shows the first question as included. The findings of the new turn come only from its own question, not from the words of the prior question. | `docs/client-review-checklist.md:59` | | | |
| S15-05 | 1. Type a note in A. Do not send it.<br>2. Open B.<br>3. Open A again.<br>4. Switch EN and KO.<br>5. Wait more than one second.<br>6. Restart the server.<br>7. Reload the page. | After step 4: the note, the caret and the scroll position of each thread stay. After step 7: the note comes back from the saved draft. | `docs/client-review-checklist.md:60` | | | |
| S15-06 | 1. Open A in two tabs.<br>2. Type different text in each tab.<br>3. Read the two tabs.<br>4. Select **Keep my text** (KO: **내 텍스트 유지**).<br>5. Cause the conflict again.<br>6. Select **Load the stored draft** (KO: **저장된 초안 불러오기**). | Step 3: one tab shows the draft conflict text and the two actions. Step 4: the text of that tab stays. Step 6: the stored text loads. | `docs/client-review-checklist.md:61` | | | |
| S15-07 | 1. Paste a text longer than 4,000 bytes in the composer.<br>2. Try to send it. | The too-long text shows. The text stays in the box. Nothing is sent or saved. | `docs/client-review-checklist.md:62` | | | |
| S15-08 | 1. Type a note.<br>2. Within one second, follow the navigation link to the task screen.<br>3. Come back to the conversation. | The note is there. | `docs/client-review-checklist.md:63` | | | |
| S15-09 | 1. Keep a turn with findings open.<br>2. Withdraw the display policy of one input of its answer in the database.<br>3. Do this also for an input that the model did not select.<br>4. Wait for the next revalidation (15 seconds).<br>5. Open the inspector view of the turn (`?turn=`). | The findings clear. The turn state becomes the unavailable text. The inspector view of the turn also clears.<br>**needs data: the withdrawal procedure is not in the sources (section 3.7).** | `docs/client-review-checklist.md:64` | | | |
| S15-10 | 1. Open B in a second tab and keep it open.<br>2. In the first tab, try to delete B without the confirmation.<br>3. Select the confirmation.<br>4. Select **Delete the conversation** (KO: **대화 삭제**).<br>5. In the second tab, wait for the next revalidation.<br>6. Open the old answer page of a B turn. | Step 2: the deletion does not occur. Step 5: the deleted text shows, and the thread clears. Step 6: the question is gone, and the findings stay governed.<br>This item deletes data. The second language pass needs a new conversation B. | `docs/client-review-checklist.md:65` | | | |
| S15-11 | 1. Restart the server without the `[conversations]` section (for example `make app-offline DB_NAME=<name>` with no `CONFIG`).<br>2. Open `/knowledge/questions`.<br>3. Open `/knowledge/answers/ANSWER_ID` of a saved answer. | Step 2: the text that asking needs conversation storage shows. Step 3: the saved answer still opens. | `docs/client-review-checklist.md:66` | | | |
| S15-12 | 1. Run `uv run --locked smi-ingest --config pilot.toml expire-conversations --limit 10` (use the path of your configuration file).<br>2. Run `git status`.<br>3. Review all state texts, reason texts and composer messages with the intended user. | Step 1: the command prints one JSON line. Step 2: `git status` stays clean. Step 3: the texts are acceptable in EN and KO; write quality limits in section 4.8. | `docs/client-review-checklist.md:67` | | | |

### 4.5 S18 knowledge graph

Source: `docs/client-review-checklist.md:86-95`. Screen description: `docs/local-review.md:1000`. Do each item one time in EN and one time in KO (`docs/client-review-checklist.md:84`).

Precondition: published support for two accounts that share a mentioned brand (`docs/client-review-checklist.md:84`).
Terms: the knowledge graph shows entities (accounts, content, brands, products) and their relationships. A branch is the set of neighbors that opens when you expand one entity.
Each source step names a Node test as its proof. The Node test does not prove the rendered layout, the browser focus ring or the screen reader output. That is what you check.

| ID | Steps | Expected result | Source | EN result | KO result | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| S18-01 | 1. Open `/knowledge/graph`.<br>2. Type a literal text.<br>3. Select **Account**.<br>4. Select **Search entities**.<br>5. In a new search, select **Search entities** two times quickly. | Step 4: the URL becomes `/knowledge/graph?search=SEARCH_ID`. The seed matches (the first search results) show on the canvas and in the list. Step 5: one search is saved. | `docs/client-review-checklist.md:86` | | | |
| S18-02 | 1. Drag a node with the pointer.<br>2. Start a drag and make the browser cancel it (the source does not say how; write what you did).<br>3. Select **Pin** on a node.<br>4. Select **Lay out again**. | Step 1: the node moves and its edges follow. Step 2: the node goes back. Step 4: the pinned node keeps its place, and its name says pinned.<br>**known defect: after two expansions, the node labels and edge labels overlap in the "By relationship" layout.** | `docs/client-review-checklist.md:87` | | | |
| S18-03 | 1. Put the pointer over one node.<br>2. Turn the mouse wheel.<br>3. Select **Zoom in**.<br>4. Select **Zoom out**. | Step 2: the node stays under the pointer while the scale changes. Steps 3 and 4: the view zooms about the centre. | `docs/client-review-checklist.md:88` | | | |
| S18-04 | 1. Select **Fit**.<br>2. Enable reduced motion in the operating system.<br>3. Select **Fit** again. | Step 1: every visible entity is in view, and the camera moves in at most 300 ms. Step 3: the camera changes in one step with no animation.<br>Record the reduced-motion observation in section 4.7 too. | `docs/client-review-checklist.md:89` | | | |
| S18-05 | Use the keyboard only.<br>1. Tab to the canvas.<br>2. Move between entities with the arrow keys.<br>3. Press Enter to select.<br>4. Press `e` to expand.<br>5. Press `p` to pin.<br>6. Press `c` on the branch root to collapse.<br>7. Press `c` on an entity that is not a root.<br>8. Put the focus in a text field and press one of these keys.<br>9. Tab to the list row of an entity and press an arrow key.<br>10. Press an arrow key on a relationship row.<br>11. Tab to a button inside a list row (for example **Expand**, **Pin** or **Load more**) and press Enter. | Steps 3 to 6: the inspector shows the selected entity, and the branch opens and closes. Step 7: the live region (the screen reader announcement) says that the entity is not a branch root. Step 8: nothing occurs on the canvas. Step 9: the focus goes to the list row of the nearest entity in that direction (to its node when that row is on another list page). Step 10: nothing occurs. Step 11: that button acts, and the row is not selected.<br>**known defect: after two expansions, labels overlap in the "By relationship" layout; content nodes show only numeric IDs.**<br>Record keyboard and focus observations in section 4.7 too. | `docs/client-review-checklist.md:90` | | | |
| S18-06 | Use the list only.<br>1. Select an entity from its list row.<br>2. Expand it from its row.<br>3. Pin it from its row.<br>4. Collapse it from its row.<br>5. Select **Load more**.<br>6. Select **Previous** and **Next** for the list pages. | Each row has the controls that its item allows. The page index stays valid when items go away.<br>**known defect: after two expansions, labels overlap in the "By relationship" layout; content nodes show only numeric IDs.** | `docs/client-review-checklist.md:91` | | | |
| S18-07 | 1. Select an entity.<br>2. Read the inspector.<br>3. Select **Open original source**.<br>4. Select a relationship.<br>5. Read the inspector. | Step 2: the inspector shows the identity, the label basis, the attributes with conflicts and the support dates. Step 3: the link opens a new tab. Step 5: the relationship shows its source, predicate, basis and target.<br>**known defect: content nodes show only numeric IDs.** | `docs/client-review-checklist.md:92` | | | |
| S18-08 | 1. Stop the network.<br>2. Select **Load more** of a branch.<br>3. Restore the network.<br>4. Select **Retry**. | Step 2: the branch shows the failed text and **Retry**. Step 4: the same read runs again, and the live region says that the read was retried. | `docs/client-review-checklist.md:93` | | | |
| S18-09 | 1. Select an entity.<br>2. Select a second entity.<br>3. Use the browser Back action.<br>4. Use the browser Forward action.<br>5. Open an old bookmark `/knowledge/graph/SEARCH_ID?entity=...`. | Steps 3 and 4: the selection follows the URL, and no new history entry appears. Step 5: the screen opens the same search with no selection. | `docs/client-review-checklist.md:94` | | | |
| S18-10 | 1. Keep the screen open.<br>2. Withdraw the display policy of one shown entity.<br>3. Wait for the next revalidation (15 seconds).<br>4. Stop the server.<br>5. Wait for the deadline (30 seconds). | After step 3: the label, edges, name and inspector values of that entity go away, and the focus moves to the canvas. After step 5: every governed value clears, and only the camera controls stay.<br>**needs data: the withdrawal procedure is not in the sources (section 3.7).** | `docs/client-review-checklist.md:95` | | | |

### 4.6 S21 interval history (monitoring chart)

Source: `docs/client-review-checklist.md:116-123`. Screen description: `docs/local-review.md:779`. Do each item one time in EN and one time in KO (`docs/client-review-checklist.md:114`). The source gives the state "not run" for this section.

Precondition from the source: the panel **Stream over time** (KO: **시간에 따른 스트림**) of a topic with a collected window, a saturated window, an empty window, a missed interval and a paused period.
**needs data: `smi_demo` has six complete windows only. It has no saturated window, no empty window, no missed interval and no paused period (section 3.6).** Do each item with the data that exists. Write `not run` for the part that needs the missing data.
Terms: a monitoring topic is a recurring market question. A window is the time interval of one data collection. A saturated window reached its record limit, so its count shows as "at least N". The panel is on the topic page, below the collection attempts.

| ID | Steps | Expected result | Source | EN result | KO result | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| S21-01 | 1. Open the topic page (in `smi_demo`: `/monitoring/topics/hero-cushion`).<br>2. Look at the chart at a wide width.<br>3. Look at the chart at a narrow width. | The axis texts, the legend and the markers are legible. Each marker has its own shape (a value, a zero, a lower bound, a missing interval and a gap have different shapes, `docs/local-review.md:798`).<br>The source does not give the widths. The shared case SH-04 uses 650px and 375px.<br>**needs data: lower bound, zero, missing interval and gap markers.** | `docs/client-review-checklist.md:116` | | | |
| S21-02 | 1. Open the table of the panel.<br>2. Compare each chart point with its table row. | Each value, each "at least" and each missing reason is the same in the chart and in the table.<br>**needs data: a saturated window ("at least") and a missing interval.** | `docs/client-review-checklist.md:117` | | | |
| S21-03 | 1. Select a point that is not the latest. | The inspector opens the evidence of that window. The summary says that the window is selected. The mark for the latest window stays.<br>**known defect: on the topic page, synthetic captures show "Source reference" links to `https://x.com/i/status/<synthetic id>`.** | `docs/client-review-checklist.md:118` | | | |
| S21-04 | Use the keyboard only.<br>1. Tab to the chart.<br>2. Press the arrow keys.<br>3. Press Home, then End.<br>4. Press Enter on a point.<br>5. Press Space on another point. | The focus is visible. The focus moves by one interval in time order. Enter and Space select the interval.<br>Record keyboard and focus observations in section 4.7 too. | `docs/client-review-checklist.md:119` | | | |
| S21-05 | 1. Select **Older intervals**.<br>2. Select **Newest intervals**. | One page shows at a time. The focus does not get lost.<br>**needs data: more intervals than one page, if the smallest page (6 intervals) holds all intervals of the topic.** | `docs/client-review-checklist.md:120` | | | |
| S21-06 | 1. Keep the panel open.<br>2. Revoke the display right of the source policy.<br>3. Wait for the next revalidation (15 seconds). | The values go away from the chart, the summary and the table together.<br>**needs data: the revocation procedure is not in the sources (section 3.7).** | `docs/client-review-checklist.md:121` | | | |
| S21-07 | 1. Select a point.<br>2. Open the table.<br>3. Change the language. | The texts change. The selection, the focus and the open table stay. | `docs/client-review-checklist.md:122` | | | |
| S21-08 | 1. Read all texts of the panel with the intended user. | The user can say what a missing interval, a lower bound and a zero mean. The user can say that the chart does not measure the market. Write quality limits in section 4.8.<br>**needs data: a missing interval, a lower bound and a zero on the screen.** | `docs/client-review-checklist.md:123` | | | |

### 4.7 Accessibility observations

S25-A03 asks for these apart from the functional results (`implementation-roadmap/specs/25-interaction-checkpoint.md:64`). Write one row for each observation: keyboard, focus ring, screen reader output, contrast, reduced motion, text size.

| Item ID | Screen | Assistive technology or setting | Observation | Evidence |
| --- | --- | --- | --- | --- |
| | | | | |

### 4.8 Language quality notes

The checklist asks for these apart from software results (`docs/client-review-checklist.md:16`). The application does not translate original evidence.

| Item ID | Language | Text on the screen | Note of the intended user | Evidence |
| --- | --- | --- | --- | --- |
| | | | | |

## 5. How to record a failure

Rules from the spec:

- File each failure against its owning spec (`implementation-roadmap/specs/25-interaction-checkpoint.md:42` and `:60`).
- A failed item keeps its evidence and its owner. After a fix, run the affected items again at the new build identity (`implementation-roadmap/specs/25-interaction-checkpoint.md:50`).
- Publish the issue under the local tracker (`docs/agents/issue-tracker.md`): one file for each issue under `.scratch/<feature>/issues/`. The coordinator can do this from your failure record.
- An item with a "known defect" note is still a `fail` if you see the defect. Write the failure record and refer to the note.

Owning spec of each section:

| Item prefix | Owning spec |
| --- | --- |
| SH | `implementation-roadmap/specs/04-client-foundation.md` (inferred: the shared shell, locale and freshness rules come from S04; SH-05 names S10 for locale continuity across navigation) |
| S10 | `implementation-roadmap/specs/10-workspace-and-evidence.md` |
| S12 | `implementation-roadmap/specs/12-campaign-decisions.md` |
| S15 | `implementation-roadmap/specs/15-conversations.md` |
| S18 | `implementation-roadmap/specs/18-interactive-graph.md` |
| S21 | `implementation-roadmap/specs/21-monitoring-history.md` |

Failure template. Copy it one time for each failure.

```text
Item ID:        (for example S18-05, with the language: EN or KO)
What happened:  (what you did and what you saw; one fact in each sentence)
Expected:       (the expected result of the item)
Evidence:       (screenshot name or note; build identity; browser; viewport)
```

## 6. Missing sources and items to run again

### 6.1 Missing sources

The S25 scope sentence (`implementation-roadmap/specs/25-interaction-checkpoint.md:28`) names these checks. No browser checklist step for them was found. This sheet has no item for them.

- **Overlapping branches (S18).** The S18 checklist section has no step that expands two overlapping branches and collapses one. The only source is the Node reducer test of S18-A01 (`implementation-roadmap/specs/18-interactive-graph.md:55`). The contract clause for the S25 checklist does not list it (`.scratch/pilot-roadmap/contracts/S18-contract.md:198`).
- **Stale-page discard (S18).** The S18 checklist section has no step that changes filters during a slow page and then gets the old response late. The only source is the Node reducer test of S18-A02 (`implementation-roadmap/specs/18-interactive-graph.md:59`). S18-08 (retry) and S18-10 (withdrawal) are the nearest steps; they are not the same check.
- **Narrow CJK layouts (S21).** S21-01 says "narrow" and gives no width and no CJK label. The shared case SH-04 has the widths 650px and 375px and long Korean and Japanese labels.
- **Gap behavior (S21).** S21-01, S21-02 and S21-08 mention markers, missing reasons and missing intervals. No step tells the tester how to make or find a gap, and `smi_demo` has none.

Procedures that the sources name but do not give: see section 3.7.

No separate S25 checklist was found in the contracts `S10`, `S12`, `S15`, `S18` and `S21` or in the specs `10`, `12`, `15`, `18` and `21`. Each of them points to its section of `docs/client-review-checklist.md`.

### 6.2 Checklists that are not in this sheet

These sections say that they belong to S25/S35, but the S25 scope sentence does not name them. This sheet does not include them.

- `docs/client-review-checklist.md`: S14 scope review (line 42), S16 discovery operations (line 69), S20 monitoring workspace (line 97), S22 investigation and promotion (line 125), S24 semantic shift (line 150), S26 spending (line 160), S30 measurement and learning (line 175), S29 inbox and email (line 198).
- `docs/local-review.md:1268`: the T1 browser checklist of the task screen (S13).

The S14 section is the only checklist that covers the proposal approval card and the proposal form. S28 changes these two places.

### 6.3 Items to run again on the final build

- **Run again after S28:** SH-08, for the proposal approval card and the proposal form. No other item of this sheet covers these two places.
- S28 also adds catalog texts for detail field names in the conversation and graph views (`.scratch/pilot-roadmap/contracts/S28-contract.md:288`). If the S28 build changes these views, look at S15-12 and S18-07 again.
- Each failed item, after its fix, at the new build identity (`implementation-roadmap/specs/25-interaction-checkpoint.md:50`).
- Each item with a "known defect" note, after the defect is fixed: SH-01, SH-04, SH-08, S10-01, S10-02, S10-03, S12-02, S12-03, S12-04, S12-05, S12-09, S15-03, S18-02, S18-05, S18-06, S18-07, S21-03.
- Each item with the result `not run`, when its data or its procedure is available: SH-06, SH-07, S10-01, S10-04, S12-02, S12-03, S12-06, S12-07, S12-08, S15-09, S18-10, S21-01, S21-02, S21-05, S21-06, S21-08.
- The results feed S35 "at the same build identity" (`implementation-roadmap/specs/25-interaction-checkpoint.md:42`). If the build identity of S35 is different from the build identity of this run, ask the quality owner which items to run again. The spec does not say.
