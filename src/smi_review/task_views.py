"""Escaped local offline-task submission and source-free operational lineage."""

import json
import uuid
from dataclasses import asdict

from .schedule_views import allowance_panel
from .views import e, error_message, hidden, value


def index(tasks):
    """List durable acknowledgments and their distinct terminal outcomes."""
    content = '<h1>Acquisition tasks</h1><p>Submission accepts bounded work. Collection alone does not establish a usable knowledge update.</p>'
    for task in tasks:
        content += f'<p><a href="/tasks/{e(task["task_id"])}">{e(task["task_id"])}</a> · {e(task["status"])} · {e(task["outcome"] or "Pending")}</p>'
    return content if tasks else content + '<p>No submitted tasks. Open a campaign to submit configured offline work.</p>'


def submit_form(campaign, brief, csrf, route, submitted=None, error=None):
    """Show trusted campaign/configuration scope before acknowledging work."""
    content = f'<h1>Submit offline acquisition</h1><p>Campaign <a href="/?campaign={e(campaign["campaign_id"])}">{e(campaign["campaign_id"])}</a> · brief version {e(brief["version"])}</p>'
    if error:
        content += error_message(error)
    if brief['version'] != campaign['brief_version']:
        content += f'<p>This brief is stale. <a href="/campaigns/{e(campaign["campaign_id"])}/tasks/new">Review the current brief before submitting a new task.</a></p>'
    if route is None:
        return content + '<p>Offline task route is not configured. Ask the local operator to configure a synthetic fixture manifest.</p>'
    _, digest, manifest = route.snapshot()
    if route.capability()['query_discovery']:
        return content + '<p>Keyword discovery requires an explicit query, subject and publication-time scope. <a href="/proposals/new">Supply and review an exact discovery proposal.</a></p>'
    content += '<p>This synthetic development route performs local fixture reads only. A separate bounded worker executes the queued task.</p>'
    content += f'<p>Route: fixture-json · configuration {e(route.version)} · manifest {e(digest)}</p>'
    content += f'<p>Limits: {e(json.dumps(asdict(route.limits)))}</p><p>References: {e(json.dumps([i.get("reference", "") for i in manifest["items"]]))}</p>'
    content += f'<form action="/campaigns/{e(campaign["campaign_id"])}/tasks" method="post">'
    content += hidden('csrf', csrf) + hidden('request_id', value(submitted, 'request_id', str(uuid.uuid4()))) + hidden('brief_id', brief['id'])
    return content + f'<label>Purpose<textarea name="purpose" required maxlength="1000">{e(value(submitted, "purpose", "Fill campaign evidence coverage"))}</textarea></label><button type="submit">Submit offline task</button></form>'


def detail(task):
    """Show exact attribution, phases, counts and permitted-publication navigation."""
    title = 'Acquisition task' if task['scope']['route'] == 'brightdata-tiktok-keyword' else 'Offline acquisition task'
    content = f'<h1>{title}</h1><p>{e(task["task_id"])}</p><p><a href="/tasks">All tasks</a></p>'
    content += f'<p><a href="/tasks/{e(task["task_id"])}/lineage">Pipeline lineage</a> · <a href="/tasks/{e(task["task_id"])}/costs">Usage and costs</a></p>'
    content += f'<p>Status: {e(task["status"])} · Outcome: {e(task["outcome"] or "Pending")}</p>'
    if task['scope']['route'] == 'brightdata-tiktok-keyword':
        content += '<p>Bright Data TikTok keyword discovery. Original capture/measurement times may be unknown; pending final charges retain commitments. Publication describes the actual bounded eligible update; market coverage remains unknown.</p>'
    else:
        content += '<p>Synthetic development inputs. Retrieved material becomes usable only after ingestion and publication. No usable update does not establish market absence.</p>'
    coverage = dict(task['coverage'])
    interpretation = coverage.pop('interpretation', None)
    if interpretation:
        content += interpretation_panel(interpretation, published=bool(coverage.get('published_members')))
    for label, item in (('Workspace', task['workspace_id']), ('Origin', task['origin']), ('Proposal approval', task['proposal_approval']), ('Initiator', task['initiator']), ('Submitted', task['submitted_at']),
                        ('Scope version', task['scope_version']), ('Immutable scope', task['scope']), ('Limits', task['limits']),
                        ('Attempt limit', task['attempt_limit']), ('Execution', task['execution']), ('Progress', task['progress']), ('Coverage', coverage), ('Failure', task['failure']), ('Attempts', task['attempts'])):
        content += f'<p>{e(label)}: {e(json.dumps(item, ensure_ascii=False))}</p>'
    if task.get('supplementation'):
        content += '<h2>Selective supplementation</h2><p>Actual decision and result; additional source support retains its own identity. Unknown fields and account equivalence remain explicit.</p>'
        content += f'<p>{e(json.dumps(task["supplementation"], ensure_ascii=False))}</p>'
    history = task['discovery_history']
    if history:
        content += '<h2>Discovery retrieval history</h2>'
        content += f'<p>{e(json.dumps(history, ensure_ascii=False))}</p>'
        if history['decision'] == 'skip':
            content += '<p>No new publication was created by this avoidance decision.</p>'
        if history['prior_task_id']:
            content += f'<p><a href="/tasks/{e(history["prior_task_id"])}">Prior retrieval task</a></p>'
        if history['prior_publication_id']:
            content += f'<p><a href="/knowledge/publications/{e(history["prior_publication_id"])}?include_synthetic=yes">Prior publication (current permissions apply)</a></p>'
    if task['daily_allowance']:
        content += allowance_panel(task['daily_allowance'])
    if task['proposal_approval']:
        proposal_id = task['proposal_approval']['proposal_id']
        content += f'<p><a href="/proposals/{e(proposal_id)}">Exact approved proposal</a></p>'
    for publication_id in task['publication_ids']:
        content += f'<p><a href="/knowledge/publications/{e(publication_id)}?include_synthetic=yes">Publication {e(publication_id)}</a></p>'
    return content


def interpretation_panel(interpretation, *, published):
    """Render source-free coverage, keeping the private recovery manifest out of HTML."""
    statuses = {
        'pending': '<span data-i18n="task.interpretation.pending">Interpretation pending</span>',
        'prepared': '<span data-i18n="task.interpretation.prepared">Caption interpretation prepared</span>',
        'no_catalogs': '<span data-i18n="task.interpretation.noCatalogs">No registered catalogs</span>',
        'interpretation_failed': '<span data-i18n="task.interpretation.failed">Caption interpretation failed</span>',
    }
    counts = interpretation['coverage']
    content = '<section><h2 data-i18n="task.interpretation.title">Caption interpretation coverage</h2>'
    content += f'<p>{statuses[interpretation["status"]]}</p>'
    content += f'<p><span data-i18n="task.interpretation.catalogs">Selected catalogs</span>: {len(interpretation["catalogs"])}</p>'
    content += f'<p><span data-i18n="task.interpretation.processed">Processed caption/catalog pairs</span>: {counts.get("processed", 0)}</p>'
    content += f'<p><span data-i18n="task.interpretation.missingCaption">Missing caption/catalog pairs</span>: {counts.get("missing_caption", 0)}</p>'
    content += f'<p><span data-i18n="task.interpretation.zeroMatches">Caption/catalog pairs with no literal matches</span>: {counts.get("zero_matches", 0)}</p>'
    content += f'<p><span data-i18n="task.interpretation.notRetained">Pairs excluded by retention</span>: {counts.get("not_retained", 0)}</p>'
    content += f'<p><span data-i18n="task.interpretation.published">Published claims</span>: {len(interpretation["interpretation_ids"]) if published else 0}</p>'
    return content + '</section>'
