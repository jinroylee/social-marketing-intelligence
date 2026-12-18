# Human client review checklist

This checklist belongs to S25/S35 and to later screen reviews. No agent has executed it. U5 declines browser automation. Node modules, element contracts and HTTP headers do not establish the acceptance of the rendered result, accessibility, language or browser security.

Use the [local setup guide](user-guide.md), an explicitly migrated development workspace and a registered catalog. Start the file-configured review server. Then open its loopback URL in a browser that a human operates. Use permitted local data. If there is no separate authorization, keep actual provider and model execution disabled.

For each case, record the revision, browser, viewport, locale, reviewer and observed result. Do not manufacture an acceptance receipt.

1. Open a new campaign brief. A campaign brief is the input record that a marketer writes to start campaign planning (see the [glossary](../GLOSSARY.md)). Confirm these items: persistent desktop destinations, a central English workflow, a truthful empty inspector and a header with workspace, language and inbox. Confirm that all existing destinations stay reachable without fixture campaigns or invented counts.
2. Enter original Korean or Japanese prose and choose semantic values. Switch between EN and KO many times. Confirm that the shell labels, the accessibility names and the document language change. Confirm that the controls, input text, selection and request identity stay intact. The legacy body stays identified as English, and source text keeps its original language. After a successful switch, the loading status must not appear again.
3. Use keyboard navigation and the skip link. Confirm a visible 3px focus, a logical focus order and no trap. Examine the controls with a screen reader. Confirm that the known source-language annotations stay correct.
4. Do the review at desktop width and at the narrow 650px/375px widths, with long Korean and Japanese labels. Examine the text wrap, table scroll, form usability, inspector placement and text contrast. Confirm the Signal, Petal, Graphite and White colors and the local CJK fonts. Enable reduced motion. No idle animation is necessary.
5. Use the browser history to go away from the page and then back to it. Confirm that the restored presentation controls work. Confirm that each governed consumer clears old copies before revalidation. S04 keeps the locale in the page. S10 owns the continuity of the locale across navigation.
6. After a consumer that shows source data implements the public metadata contract, keep it open through a known invalidation, a dependency expiry and a failed or offline revalidation. Confirm that each dependent label, tooltip, explanation and chart or graph copy clears by its deadline. Confirm that the selected IDs and original drafts stay. A late response must not restore a newer tombstone. Examine a status that is genuinely source-free independently.
7. Examine the network and security behavior of the browser on loopback. Confirm that the page uses only local modules and the local API. Confirm that no source URL fetch, redirect, CDN download or font download occurs. Verify the enforcement of no-store and of the restrictive CSP, the failure of foreign-origin writes and the CSRF recovery without raw server or provider text.
8. For each completed screen, review the EN/KO wording and the CJK layout with the intended user. The application does not translate original evidence automatically. Record quality limits separately from software test results.

## S10 campaign workspace and inspector

These cases belong to S25/S35. They are not a build gate.

1. Open `/` with two saved campaigns. Confirm each campaign head, the create-brief link and, with no dataset or no catalog, the "Load your evidence first" guidance. Confirm that no dataset panel or total campaign count appears. Restart the server and reload. Confirm the same campaigns and order.
2. Open a campaign and a candidate from its comparison list. Confirm that the URL holds `campaign` and `candidate`, that Back closes the inspector and that a reload reopens it. Open a URL with a bad ID and confirm the not-found text.
3. In the inspector, confirm the separate observed, derived and human sections, the separate dates, the member list with its reasons and the truncated and body notices. Long captions show a shortened marker. Markup-bearing text appears literally.
4. Keep the inspector open, withdraw the display policy of one member in the database, and wait for the next revalidation. Confirm that the values of that member and the candidate judgments disappear and that the partial text appears. Withdraw every member and confirm the restricted text with member IDs only. Stop the server and wait for the deadline; confirm the stale text and cleared values.
5. Switch EN and KO on the index, detail, inspector and brief form. Confirm that values, IDs and drafts stay and that no evidence read starts. Open another page and confirm the saved language. Stop the database and switch; confirm the unsaved notice.

## S12 campaign decisions

These cases belong to S25/S35. They are not a build gate. Do each case one time in EN and one time in KO. Use the decision screens of `/` ([decision screens](local-review.md#decision-screens)). A shortlist is the saved list of candidate creator accounts for a campaign. Curation means that a human selects and orders the accounts of a shortlist.

1. Open **New campaign brief** (KO: **새 캠페인 브리프**). Enter Korean or Japanese prose and an emoji in the objective and in a criterion. Switch EN and KO many times. Confirm that every draft value, the request ID and the selection stay. Save the brief with **Save the brief** (KO: **브리프 저장**). Restart the server, reload and confirm the same brief in the brief history.
2. On the interpretation screen, confirm that the human criteria and the model-generated additions are separate. Select **Use this interpretation** (KO: **이 해석 사용**) and confirm that the URL holds `interpretation`. Select **Use only the human criteria** and confirm the change. Confirm that the recommend form has no preselected method.
3. Choose a method and select **Recommend and save** (KO: **추천하고 저장**). Confirm the shortlist screen: the human constraints, the method label and order, the producer, the support and gaps of each item, quantity, relevance and freshness, and the discovery disposition. For a `not_recorded` disposition, confirm **Try the discovery admission again** (KO: **탐색 접수 다시 시도**).
4. Open the comparison screen. Page through the candidates with the next and previous controls. Confirm that the criteria appear one time at the top and that each candidate shows one judgment for each criterion. Open the evidence inspector from one candidate.
5. From the shortlist, open the curation dialog. Confirm that there is no draft save. Try to save without the confirmation and confirm the refusal text. Confirm and save with **Save the confirmed shortlist** (KO: **확정한 후보 목록 저장**). In a second tab, save another curation first, then save in the first tab. Confirm the 409 text with both versions and that the selection, the reasons and the request ID stay.
6. Keep the shortlist screen open. Withdraw the display policy of the support of one selected account in the database. Wait for the next revalidation. Confirm that the reason, rationale, gaps and evidence of that account disappear and that its ID and position stay. Stop the server and wait for the display deadline; confirm that all governed values clear.
7. Complete an offline coverage discovery task with a usable update. Open the regeneration offer from the inbox. Select **Regenerate and save a successor** (KO: **재생성하고 후속 목록 저장**). Confirm the successor link and that the original shortlist did not change. Open the offer again and confirm that the action is not offered again.
8. Stop the database while a command runs, or make the response fail after the server can have saved. Confirm the `decisions.uncertain` text and that the screen offers to send the same request again. Confirm that it does not start a new request by itself.
9. Open a screen URL with a bad ID, for example `view=shortlist` with `shortlist=abc`. Confirm the not-found text. Confirm that Back and Forward follow the screens. Review all reason texts and status texts in EN and KO with the intended user.

## S14 scope review (A1)

These cases belong to S25/S35. They are not a build gate, and no agent executed them in S14. Do each case one time in EN and one time in KO. Use the A1 screen ([A1](local-review.md#research-proposals-and-the-a1-screen)).

1. Ask a KB question that has no published support in the conversation screen. In the sources of the turn, follow **Propose bounded enrichment for this answer**. Enter Korean or Japanese text in the query and a subject. Save the scope. Confirm that the journey view shows the exact query, subjects and window, the route description, the limits, the spending basis and the uncertainty codes, with no raw code or JSON.
2. On the scope review, try to approve without the confirmation and confirm the refusal text. Confirm and approve. Confirm that no task exists yet and that the screen offers the submission. Restart the server, reload and submit. Confirm the task link and the queued status.
3. Open a second tab and approve the same proposal with another request. Confirm the conflict text and that the first approval stays.
4. Keep the evidence view of a journey open. Withdraw the display policy of one answer support in the database and wait for the next revalidation. Confirm that the findings clear and that the withheld text shows.
5. Open `/proposals/abc` and `/assistant-enrichments/abc`. Confirm the not-found text. Review all reason texts and status texts in EN and KO with the intended user.

## S15 conversations

These cases belong to S25/S35. They are not a build gate, and no agent executed them in S15. Do each case one time in EN and one time in KO. Use the conversation screen ([conversations](local-review.md#conversations-and-the-k1-screen)) on a server whose configuration has a `[conversations]` section with `enabled = true`. A conversation is a saved thread of questions; a turn is one question in it (see the [glossary](../GLOSSARY.md)).

1. Open `/knowledge/questions`. Start two conversations with **Start the conversation** (KO: **대화 시작**), one with a Korean title and one with a Japanese title. Confirm that the rail shows both, newest first, with the exact titles.
2. In conversation A, type a question with a Korean input method. Press Enter while the composition is open. Confirm that nothing is sent. End the composition and press Enter. Confirm that one turn appears and that the screen prepares its answer without another action. Press Shift+Enter and confirm a new line.
3. While a turn is `preparing`, confirm the state text **The answer is in preparation** (KO: **답변 준비 중**) and that the composer accepts input. Confirm that the screen reads the log again until the turn is final. Then open **Sources of this turn** (KO: **이 턴의 출처**). Confirm the original question, the context list (included, omitted and cancelled prior questions with their reasons and the bounds), the query and input IDs, the method, schema and model versions and the dates, with no raw code or JSON.
4. Send a follow-up in A that refers to the first question. Confirm that the context of the new turn shows the first question as included. Confirm that the findings of the new turn come only from its own question, not from the words of the prior question.
5. Type a note in A and do not send it. Open B, then A again. Switch EN and KO. Confirm that the note, the caret and the scroll position of each thread stay. Wait more than one second, restart the server and reload. Confirm that the note comes back from the saved draft.
6. Open A in two tabs. Type different text in each tab. Confirm the draft conflict text in one tab and the two actions **Keep my text** (KO: **내 텍스트 유지**) and **Load the stored draft** (KO: **저장된 초안 불러오기**). Confirm the result of each action.
7. Paste a text longer than 4,000 bytes. Confirm the too-long text, that the text stays in the box and that nothing is sent or saved.
8. Type a note and, within one second, follow the navigation link to the task screen. Come back and confirm the note.
9. Keep a turn with findings open. Withdraw the display policy of one input of its answer in the database, also an input that the model did not select. Wait for the next revalidation. Confirm that the findings clear, that the turn state becomes the unavailable text and that the inspector view of the turn (`?turn=`) also clears.
10. Delete conversation B: try without the confirmation, then select the confirmation and **Delete the conversation** (KO: **대화 삭제**). Keep B open in a second tab and wait for its next revalidation. Confirm the deleted text and that the thread clears. Open the old answer page of a B turn and confirm that the question is gone and the findings stay governed.
11. Restart the server without the `[conversations]` section. Open `/knowledge/questions` and confirm the text that asking needs conversation storage. Open `/knowledge/answers/ANSWER_ID` of a saved answer and confirm that it still opens.
12. Run `uv run --locked smi-ingest --config pilot.toml expire-conversations --limit 10`. Confirm the one JSON line and that `git status` stays clean. Review all state texts, reason texts and composer messages in EN and KO with the intended user.

## S16 discovery operations

These cases belong to S25/S35. They are not a build gate, and no agent executed them in S16. Do each case one time in EN and one time in KO. Use the D1 screen ([scheduled discovery](local-review.md#scheduled-discovery-and-the-d1-screen)) on a server started with `--schedule-operator` and the offline keyword manifest. Scheduled discovery is the recurring keyword discovery that a schedule operator authorizes (see the [glossary](../GLOSSARY.md)).

1. Open `/schedules` on an empty workspace. Confirm the form defaults (UTC, 09:00, 7 and 50), the empty allowance, occurrence and tick texts, and no raw code or JSON.
2. Enter `1e1` as the lookback days. Confirm the integer text and that **Save successor configuration** (KO: **후속 설정 저장**) sends nothing. Enter valid values and two keyword rows, one with a Korean query. Save. Confirm the saved receipt, version 1 and the fixed time zone note.
3. Select **Acknowledge due tasks** (KO: **예정 작업 확인**) after the daily time. Confirm the created count, one occurrence with **Open task** and **Inspect lineage**, and that the lineage opens in the inspector.
4. Open the screen in two tabs. Change a value in tab A and save in tab B. Confirm in tab A the newer version text, the kept edits and, after a save, the conflict text with **Load the current version** and **Keep my edits and save again**.
5. Stop the network after a save. Confirm only **Check if it was recorded** and **Send the same request again**. Restore the network and confirm the result.
6. On a server with `--enable-live-discovery`, select the confirmation and **Activate live** (KO: **라이브 활성화**). Confirm the live mode, the live note, the route facet and that a settings save shows the live block. Deactivate and confirm the offline mode.
7. Start `smi-runtime run`, then stop it. Confirm that the health panel shows the stopped state with "last recorded" values. Kill a running instance and wait more than three runtime intervals; confirm the stale state.
8. Change a field and close the tab. Confirm the browser leave question. Review all texts of the screen in EN and KO with the intended user.

Each S10/S12/S14/S15/S18/S20/S21/S26/S29 consumer adds its own cases for interaction and governed copies. A missing owner port for expiry or frontier is a blocker for that response with source data. It is not permission to invent a lease. [Shared contract](local-review.md#shared-client-foundation).
