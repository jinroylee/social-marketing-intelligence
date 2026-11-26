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

Each S10/S12/S15/S18/S20/S21/S26/S29 consumer adds its own cases for interaction and governed copies. A missing owner port for expiry or frontier is a blocker for that response with source data. It is not permission to invent a lease. [Shared contract](local-review.md#shared-client-foundation).
