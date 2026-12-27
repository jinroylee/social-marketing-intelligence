"""Escaped server-rendered forms and source-health-aware evidence panels."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from html import escape
from urllib.parse import urlsplit


ERRORS = {
    "scope_version_conflict": "This investigation scope changed. Reopen it and prepare an answer for the current question.",
    "insight_version_conflict": "Another insight revision was saved. Reopen the investigation before preparing a successor.",
    "measurement_plan_version_conflict": "Another plan revision was saved. Your edits remain below; reopen the current history before saving again.",
    "decision_note_version_conflict": "Another decision note was recorded. Your edits remain below; reopen current history before appending a new note.",
    "decision_note_support_unavailable": "The pinned shortlist support is unavailable or requires review. Source-dependent note text is withheld.",
    "planning_reference_mismatch": "Choose a shortlist from this campaign and, for plans, the current brief.",
    "measurement_plan_requires_gaps": "Record known missing measurement prerequisites; outcome access has not been verified.",
    "brief_version_conflict": "The brief changed while this page was open. Open the current campaign and prepare a comparison for the new brief.",
    "shortlist_version_conflict": "Another shortlist revision was saved while this page was open. Your edits remain below. Reopen the latest revision before saving again.",
    "shortlist_request_conflict": "This request was already used for a different save. Open the latest revision to begin another edit.",
    "campaign_regeneration_unavailable": "This completion has no currently usable published support. Reopen its task outcome or current campaign context before requesting another assessment.",
    "campaign_regeneration_request_conflict": "This request already belongs to different context or actors. Reopen the saved action, or reload current context for a new request.",
    "campaign_request_conflict": "This request was already used for a different brief. Open the campaign or start a new form.",
    "selection_reason_or_support_unavailable": "Each confirmed account needs an inclusion reason and currently available evidence.",
    "selection_requires_relevance_support": "Cite at least one positive relevance interpretation for every confirmed account.",
    "selection_unknowns_not_acknowledged": "Acknowledge every listed unknown for each selected account before confirming.",
    "selection_requirement_not_met": "A selected account contradicts a required exclusion, or a required unknown is set to defer.",
    "selection_support_not_permitted": "Source support no longer permits this decision. Review the current evidence before saving.",
    "invalid_selection_support": "Some cited evidence no longer belongs to an available candidate. Review the source panels.",
    "invalid_selection_unknowns": "Acknowledge only the unknowns listed for the available comparison candidate.",
    "comparison_support_changed": "Source support changed during preparation. Review the current dataset and try a new preparation.",
    "human_review_acknowledgement_required": "Confirm that this is your reviewed selection, or save an unconfirmed draft.",
    "invalid_brief.known_account": "Enter each known account as platform, namespace and native ID, separated by spaces.",
    "invalid_brief_window": "Use a full publication timestamp with a timezone, such as 2026-01-01T00:00:00+00:00.",
    "brief_window_requires_timezone": "Publication timestamps need an explicit timezone.",
    "database_unavailable": "The local database is unavailable or needs setup. Start PostgreSQL and run smi-ingest migrate, then reload.",
    "invalid_form": "The submitted form is invalid. Check the fields below or reopen the page.",
}


def e(value) -> str:
    return escape(str(value), quote=True)


def hidden(name, value) -> str:
    return f'<input type="hidden" name="{e(name)}" value="{e(value)}">'


def value(form, name, default=""):
    return form.get(name, [default])[0] if form else default


def selected(value, expected) -> str:
    return " selected" if value == expected else ""


def checked(condition) -> str:
    return " checked" if condition else ""


def options(items, current) -> str:
    return "".join(f'<option value="{e(key)}"{selected(key, current)}>{e(label)}</option>' for key, label in items)


def page(title, content, actor_id, workspace_id="local", *, translated=False) -> str:
    """Render the common shell without inline executable code or external resources.

    A legacy body is marked English (``legacy-content lang="en"``) under the English
    workflow notice. A ``translated`` body (the catalog-marked workspace of ``GET /``)
    has neither mark, so it follows the shell's active locale.
    """
    from .navigation import navigation
    groups = []
    registry = navigation()
    for group in registry['groups']:
        links = []
        for item in registry['destinations']:
            if item['group'] != group['id']:
                continue
            help_mark = f' data-i18n-title="{e(item["help_key"])}" title="Open a campaign to review measurement and learning."' if item.get('help_key') else ''
            links.append(f'<a href="{e(item["href"])}" data-destination="{e(item["id"])}" data-i18n="{e(item["label_key"])}"{help_mark}>{e(item["fallback"])}</a>')
        groups.append(f'<section><h2 data-i18n="{e(group["label_key"])}">{e(group["fallback"])}</h2><nav>{"".join(links)}</nav></section>')
    status = '<p data-client-status role="status" data-i18n="shell.loading">Loading interface</p><p data-locale-status role="status"></p>'
    if translated:
        body = f'{status}<div class="workspace-content">{content}</div>'
    else:
        body = ('<p class="legacy-notice" data-i18n="shell.legacyNote">This workflow is currently in English. Your original inputs and source text stay unchanged.</p>'
                f'{status}<div class="legacy-content" lang="en">{content}</div>')
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)} · Social Marketing Intelligence</title><link rel="stylesheet" href="/static/review.css"><script type="module" src="/static/client/entry.mjs"></script></head>
<body><a class="skip" href="#main" data-i18n="shell.skip">Skip to content</a>
<header class="workspace-header"><a class="wordmark" href="/">SMI<span>Social Marketing Intelligence</span></a>
<div class="workspace-context"><span data-i18n="shell.workspace">Local workspace</span>: {e(workspace_id)}<br><span data-i18n="shell.reviewer">Reviewer:</span> <strong>{e(actor_id)}</strong></div>
<div class="language-switch" role="group" aria-label="Interface language" data-i18n-label="shell.language"><button type="button" data-locale="en" lang="en">EN</button><button type="button" data-locale="ko" lang="ko">한국어</button></div>
<a href="/inbox" data-i18n="nav.inbox">Inbox</a></header>
<div class="app-shell"><aside class="workspace-nav" aria-label="Workspace destinations" data-i18n-label="shell.navigation">{"".join(groups)}</aside>
<main id="main">{body}</main>
<aside class="evidence-inspector" aria-label="Evidence" data-i18n-label="shell.inspector"><h2 data-i18n="shell.inspector">Evidence</h2><div data-evidence-inspector aria-live="polite"></div><p data-i18n="shell.emptyInspector" data-inspector-empty>Select a result to inspect its evidence when the workspace supports it.</p></aside></div>
<footer data-i18n="shell.footer">Evidence supports internal planning. Source language and interpretations remain provisional.</footer></body></html>'''


def request_error(message: str, local_url: str) -> str:
    """Render HTTP rejection recovery using the trusted server URL, never request headers."""
    return f'''<section class="panel"><h1>{e(message)}</h1>
<p>This request was not saved. Open the local workspace or a fresh brief form before trying again.</p>
<div class="actions"><a class="button" href="{e(local_url)}/">Open campaign workspace</a>
<a class="button secondary" href="{e(local_url)}/?view=new-brief">Create a brief</a></div></section>'''


def error_message(code) -> str:
    message = ERRORS.get(code)
    if message is None:
        if code.endswith("not_found"):
            message = "This record or reference was not found."
        elif code.startswith(("invalid_brief.", "invalid_investigation.", "invalid_measurement_plan.")):
            message = "Check the required field: " + code.split(".", 1)[1].replace("_", " ")
        else:
            message = "The action could not be completed. Review the current inputs and try again."
    return f'<div class="notice error" role="alert"><strong>Action needs attention</strong><p>{e(message)}</p><small>{e(code)}</small></div><p><a href="/">Open campaign workspace</a></p>'


def empty_inputs() -> str:
    return '''<p class="eyebrow">Local setup</p><h1>Load your evidence first</h1><p class="lede">A registered product catalog and frozen dataset provide the inputs for a campaign comparison.</p>
<section class="panel"><h2>Offline sample setup</h2><pre>uv run smi-ingest migrate
uv run smi-ingest import-snapshot examples/curated/jp-kbeauty-tiktok-2026-10-05/snapshot-manifest.json
uv run smi-ingest register-catalog examples/catalogs/beauty-v1.json</pre><p>Reload this workspace after setup. Preparation uses the loaded captions without source or model calls.</p></section>'''


def workspace_index() -> str:
    """Static mount points of the client campaign index and detail; data comes from /api/v1 reads."""
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="campaigns.eyebrow">Campaign decisions</p>'
            '<h1 data-i18n="campaigns.title">Evidence into a considered shortlist.</h1></div>'
            '<a class="button" href="/?view=new-brief" data-i18n="campaigns.create">Create a brief</a></div>'
            '<section data-workspace-index aria-live="polite"></section><section data-workspace-detail aria-live="polite"></section>')


def tasks_shell() -> str:
    """Static mount points of the task screen T1 (S13 AC11); data comes from the /api/v1/tasks reads.

    The page has no campaign index, so the workspace module mounts only the shared inspector.
    """
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="task.eyebrow">Pipeline</p>'
            '<h1 data-i18n="task.title">Acquisition tasks</h1></div></div>'
            '<section data-tasks aria-live="polite"></section><section data-workspace-detail aria-live="polite"></section>')


def discovery_shell(runtime_interval_seconds: int, revalidation_interval_seconds: int) -> str:
    """Static mount points of the S16 discovery operations screen D1 (AC13); data comes from the DR1-DR3 reads.

    ``discovery.mjs`` mounts on ``[data-discovery]`` and reads the two interval attributes (seconds) for the stale bound of the
    runtime health panel: 3 x the runtime interval plus the revalidation interval. The workspace module mounts the inspector.
    """
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="nav.discovery">Scheduled discovery</p>'
            '<h1 data-i18n="discovery.title">Scheduled discovery</h1></div></div>'
            f'<section data-discovery data-runtime-interval-seconds="{int(runtime_interval_seconds)}" '
            f'data-revalidation-interval-seconds="{int(revalidation_interval_seconds)}" aria-live="polite"></section>'
            '<section data-workspace-detail aria-live="polite"></section>')


def graph_shell() -> str:
    """Static mount points of the S18 graph screen (AC2); data comes from the GC1, GR1 and PR reads.

    ``graph.mjs`` mounts on ``[data-graph-screen]`` and builds the search form, the canvas, the list and the live region. The
    workspace module mounts the shared inspector, which shows the graph selections.
    """
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="nav.graph">Knowledge graph</p>'
            '<h1 data-i18n="nav.graph">Knowledge graph</h1></div></div>'
            '<section data-graph-screen class="graph-screen"></section>'
            '<section data-workspace-detail aria-live="polite"></section>')


def monitoring_shell(runtime_interval_seconds: int, revalidation_interval_seconds: int) -> str:
    """Static mount points of the S20 monitoring workspace M1 (AC11); data comes from the MR1-MR9 reads.

    ``monitoring.mjs`` mounts on ``[data-monitoring]``, selects its view from the page address and reads the two interval
    attributes (seconds) for the stale bound of the runtime health panel. The workspace module mounts the shared inspector.
    """
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="nav.monitoring">Market monitoring</p>'
            '<h1 data-i18n="nav.monitoring">Market monitoring</h1></div></div>'
            f'<section data-monitoring data-runtime-interval-seconds="{int(runtime_interval_seconds)}" '
            f'data-revalidation-interval-seconds="{int(revalidation_interval_seconds)}"></section>'
            '<section data-workspace-detail aria-live="polite"></section>')


SPENDING_ADDRESSES = ((re.compile(r'/costs'), 'overview', None, 'Usage and costs'),
                      (re.compile(r'/costs/([^/]+)'), 'operation', 'data-operation-id', 'Cost detail'),
                      (re.compile(r'/tasks/([^/]+)/costs'), 'task', 'data-task-id', 'Task costs'))


def spending_mount(path: str) -> tuple[str, str, str | None, str | None] | None:
    """The S1 view of a spending shell address (S26 AC1) as ``(page title, view, attribute, ID)``, or None for another path.

    A path segment that ``uuid.UUID`` reads (lowercase, uppercase, braced, 32 hex digits, ``urn:uuid:``) gives the canonical
    lowercase UUID, as the retired ``identifier()`` did; another segment stays as it is, and the client shows the not-found
    text without a read (S26-G37). The shell does not look up the operation or the task.
    """
    for pattern, view, attribute, title in SPENDING_ADDRESSES:
        match = pattern.fullmatch(path)
        if match is None:
            continue
        if attribute is None:
            return title, view, None, None
        try:
            identifier = str(uuid.UUID(match[1]))
        except ValueError:
            identifier = match[1]
        return title, view, attribute, identifier
    return None


def spending_shell(view: str, attribute: str | None, identifier: str | None) -> str:
    """Static mount points of the S26 spending screen S1 (AC1); data comes from the SR1-SR4 reads and SC1.

    ``spending.mjs`` mounts on ``[data-spending]`` and reads ``data-spending-view`` and, for ``operation`` and ``task``, the ID
    attribute. The shell holds no cost value. The workspace module mounts the shared inspector (the ``task_lineage`` link).
    """
    target = f' {attribute}="{e(identifier)}"' if attribute else ''
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="nav.spending">Spending</p></div></div>'
            f'<section data-spending data-spending-view="{e(view)}"{target} aria-live="polite"></section>'
            '<section data-workspace-detail aria-live="polite"></section>')


INBOX_EVENT = re.compile(r'/inbox/([^/]+)')


def inbox_mount(path: str) -> tuple[str, str, str | None] | None:
    """The page title, the view and the event ID of an inbox address (S29 AC16), or None for another path.

    A segment that ``uuid.UUID`` reads gives the canonical lowercase UUID. Another segment stays as it arrives (no
    percent-decoding), and the client shows the not-found text without a read. The shell does not look up the event.
    """
    if path == '/inbox':
        return 'Completion inbox', 'list', None
    match = INBOX_EVENT.fullmatch(path)
    if match is None:
        return None
    try:
        return 'Task completion', 'event', str(uuid.UUID(match[1]))
    except ValueError:
        return 'Task completion', 'event', match[1]


def inbox_shell(view: str, identifier: str | None) -> str:
    """Static mount points of the inbox screen N1 (S29 AC16); data comes from the NR1, NR2 and NR3 reads.

    ``inbox.mjs`` mounts on ``[data-inbox]`` and reads ``data-inbox-view`` and, for ``event``, ``data-event-id``. The shell holds no
    event value. The workspace module mounts the shared inspector (the kind ``outcome_link``).
    """
    target = f' data-event-id="{e(identifier)}"' if identifier is not None else ''
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="nav.inbox">Inbox</p></div></div>'
            f'<section data-inbox data-inbox-view="{e(view)}"{target}></section>'
            '<section data-workspace-detail aria-live="polite"></section>')


LEARNING_ADDRESSES = ((re.compile(r'/learning'), 'index', None),
                      (re.compile(r'/learning/packets/([^/]+)'), 'packet', 'data-packet-id'),
                      (re.compile(r'/campaigns/([^/]+)/planning'), 'campaign', 'data-campaign-id'))


def learning_mount(path: str) -> tuple[str, str | None, str | None] | None:
    """The P1 view of a learning shell address (S30 AC1) as ``(view, attribute, ID)``, or None for another path.

    A segment that ``uuid.UUID`` reads gives the canonical lowercase UUID. Another segment stays as it arrives (no
    percent-decoding), and the client shows the not-found text without a read. The shell does not look up the record.
    """
    for pattern, view, attribute in LEARNING_ADDRESSES:
        match = pattern.fullmatch(path)
        if match is None:
            continue
        if attribute is None:
            return view, None, None
        try:
            identifier = str(uuid.UUID(match[1]))
        except ValueError:
            identifier = match[1]
        return view, attribute, identifier
    return None


def learning_shell(view: str, attribute: str | None, identifier: str | None, revalidation_interval_seconds: int) -> str:
    """Static mount points of the S30 measurement and learning screen P1 (AC1); data comes from the LR1-LR5 reads.

    ``learning.mjs`` mounts on ``[data-learning]`` and reads ``data-learning-view``, the ID attribute of the view and the
    revalidation interval (seconds). The shell holds no plan, note or packet value.
    """
    target = f' {attribute}="{e(identifier)}"' if attribute else ''
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="nav.learning">Measurement &amp; learning</p></div></div>'
            f'<section data-learning data-learning-view="{e(view)}"{target} '
            f'data-revalidation-interval-seconds="{int(revalidation_interval_seconds)}" aria-live="polite"></section>'
            '<section data-workspace-detail aria-live="polite"></section>')


RESEARCH_ADDRESSES = ((re.compile(r'/proposals'), 'proposals', None),
                      (re.compile(r'/proposals/([^/]+)'), 'proposal', 'data-proposal-id'),
                      (re.compile(r'/knowledge/answers/([^/]+)/enrichment/new'), 'enrichment-new', 'data-answer-id'),
                      (re.compile(r'/assistant-enrichments/([^/]+)'), 'journey', 'data-journey-id'))


def research_mount(path: str) -> tuple[str, str | None, str | None] | None:
    """The scope review view of a shell address (S14-Q3) as ``(view, attribute, path ID)``, or None for another path.

    The path ID is not validated here: the client sends it to the S14 read, which answers not found.
    """
    for pattern, view, attribute in RESEARCH_ADDRESSES:
        match = pattern.fullmatch(path)
        if match:
            return view, attribute, match[1] if attribute else None
    return None


def research_shell(view: str, attribute: str | None, identifier: str | None, *, synthetic: bool = False) -> str:
    """Static mount points of the S14 scope review screen (AC14); data comes from the /api/v1 S14 reads.

    ``research.mjs`` mounts on ``[data-research]`` and reads ``data-research-view`` and the one ID
    attribute of the view; the workspace module mounts only the shared inspector. ``synthetic`` (the page
    query ``include_synthetic=yes`` of the answer page links) sets ``data-include-synthetic="true"``: the
    new-enrichment view then reads AR3 with ``synthetic=true`` and sends ``include_synthetic`` true in AC1.
    """
    target = (f' {attribute}="{e(identifier)}"' if attribute else '') + (' data-include-synthetic="true"' if synthetic else '')
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="research.eyebrow">Research</p>'
            '<h1 data-i18n="research.title">Enrichment proposals</h1></div></div>'
            f'<section data-research data-research-view="{e(view)}"{target} aria-live="polite"></section>'
            '<section data-workspace-detail aria-live="polite"></section>')


CONVERSATION_ADDRESSES = ((re.compile(r'/knowledge/questions'), 'questions', None),
                          (re.compile(r'/knowledge/conversations/([^/]+)'), 'conversation', 'data-conversation-id'),
                          (re.compile(r'/knowledge/answers/([^/]+)'), 'answer', 'data-answer-id'))


def conversation_mount(path: str) -> tuple[str, str | None, str | None] | None:
    """The conversation view of a shell address (S15 AC15) as ``(view, attribute, path ID)``, or None for another path.

    The path ID is not validated here: the client shows not found for an ID that is not a canonical UUID and the K1 read
    answers not found for an unknown one.
    """
    for pattern, view, attribute in CONVERSATION_ADDRESSES:
        match = pattern.fullmatch(path)
        if match:
            return view, attribute, match[1] if attribute else None
    return None


def conversation_shell(view: str, attribute: str | None, identifier: str | None, *, synthetic: bool = False) -> str:
    """Static mount points of the S15 conversation screen (AC13, AC15); data comes from the /api/v1 K1 reads.

    ``conversations.mjs`` mounts on ``[data-conversations]`` and reads ``data-conversations-view`` and the one ID attribute of
    the view. ``synthetic`` (the page query ``include_synthetic=yes`` of an answer link) sets ``data-include-synthetic="true"``:
    the answer view then reads CR4 with ``synthetic=true``. The workspace module mounts the shared inspector.
    """
    target = (f' {attribute}="{e(identifier)}"' if attribute else '') + (' data-include-synthetic="true"' if synthetic else '')
    return ('<div class="heading"><div><p class="eyebrow" data-i18n="nav.assistant">Knowledge assistant</p>'
            '<h1 data-i18n="conversation.rail.title">Conversations</h1></div></div>'
            f'<section data-conversations data-conversations-view="{e(view)}"{target} aria-live="polite"></section>'
            '<section data-workspace-detail aria-live="polite"></section>')


def dataset_comparison_page(campaign, current, datasets, csrf, error=None) -> str:
    """The frozen-dataset comparison form of the current brief; the result opens in the comparison screen."""
    campaign_id = campaign["campaign_id"]
    profiles = [('', 'Human structured profile')] + [(i['interpretation_id'], f"Model interpretation {i['interpretation_id']}")
                for i in campaign.get('interpretations', []) if i['status'] == 'succeeded' and i['brief_id'] == current['id']]
    content = (f'<p><a href="/?campaign={e(campaign_id)}">← Campaign history</a></p><p class="eyebrow">Prepare an evidence comparison</p>'
               f'<h1>Compare accounts within a frozen dataset</h1><p class="lede">Brief {e(current["version"])}: {e(current["document"]["objective"])}</p>'
               '<p>Preparation uses caption rules. Results remain provisional, with audience and commercial outcomes unknown. The result opens in the comparison screen.</p>')
    if error:
        content += error_message(error)
    if not datasets:
        return content + '<p>No dataset is loaded. Import a frozen snapshot before preparation.</p>'
    return content + (f'<form method="post" action="/campaigns/{e(campaign_id)}/comparisons">{hidden("csrf", csrf)}{hidden("request_id", str(uuid.uuid4()))}'
                      f'{hidden("brief_id", current["id"])}<label>Executable profile<select name="interpretation_id">{options(profiles, "")}</select></label>'
                      f'<label>Evidence dataset<select name="dataset_id">{options([(d["dataset_id"], f"{d['dataset_id']} · {d['posts']} selected posts") for d in datasets], datasets[0]["dataset_id"])}</select></label>'
                      '<button type="submit">Prepare rule-based comparison</button></form>')


def evidence_members(observation_ids, source):
    """Return only a complete, currently permitted set for one copied explanation."""
    ids = set(observation_ids)
    members = [m for m in source["members"] if m["observation_id"] in ids]
    if len(members) != len(ids) or any(m["availability"] != "available" or m["support_status"] != "current" or not m["policy"]["can_retain"] for m in members):
        return []
    return members


def source_link(reference):
    url = reference if isinstance(reference, str) else ""
    parsed = urlsplit(url)
    if parsed.scheme in {"https", "http"} and parsed.netloc and not parsed.username and not parsed.password:
        return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">Open original source ↗</a>'
    return '<span>Source link unavailable</span>'


def marked_caption(caption, claims):
    spans = sorted((c["span"]["start"], c["span"]["end"]) for c in claims if c["span"]["text"] == caption[c["span"]["start"]:c["span"]["end"]])
    merged = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    result, position = "", 0
    for start, end in merged:
        result += e(caption[position:start]) + '<mark>' + e(caption[start:end]) + '</mark>'
        position = end
    return result + e(caption[position:])


def evidence_panel(members, claims):
    content = '<details class="evidence"><summary>Original captions and provenance <span class="count">' + str(len(members)) + '</span></summary>'
    for member in members:
        caption = next((a for a in member["assertions"] if a["field"] == "caption" and a["state"] == "observed"), None)
        supported = [c for c in claims if caption is not None and c["source_assertion_id"] == caption["assertion_id"]]
        published = next((a["value"] for a in member["assertions"] if a["field"] == "published_at" and a["state"] == "observed"), "Unknown")
        captured = datetime.fromisoformat(member["captured_at"].replace("Z", "+00:00")) if member["captured_at"] else None
        age = f'{max(0, (datetime.now(timezone.utc) - captured).days)} days ago' if captured else 'Unknown capture time'
        caption_content = f'<p class="caption">{marked_caption(caption["value"], supported)}</p><p class="muted">Translation pending. Original-language interpretation remains provisional.</p>' if caption else '<p>Caption not available in this supporting observation.</p>'
        content += f'<article class="post"><div class="row-title">{source_link(member["source_reference"])}<span class="badge">Observed text</span></div>{caption_content}<dl class="facts"><div><dt>Published</dt><dd>{e(published)}</dd></div><div><dt>Captured</dt><dd>{e(member["captured_at"])} · {age}</dd></div><div><dt>Acquisition</dt><dd>{e(member["provider"])} / {e(member["adapter"])}</dd></div></dl><details><summary>Support references</summary><p>Observation: {e(member["observation_id"])}<br>Assertion IDs: {e([a["assertion_id"] for a in member["assertions"]])}<br>Metric IDs: {e([m["metric_id"] for m in member["metrics"]])}<br>Original observation: {e(member.get("origin_observation_id", member["observation_id"]))}</p></details></article>'
    return content + '</details>'
