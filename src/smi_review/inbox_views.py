"""Escaped completion messages composed by the policy-aware inbox owner."""

from .views import e

# The label of each monitoring notification kind; a notification with no `kind` is a volume alert.
ALERT_LABELS = {'semantic': 'Semantic X alert', 'engagement': 'X engagement alert', 'semantic_shift': 'Semantic shift X alert'}


def index(events, monitoring_notifications=()):
    """List bounded completion events without copying source or task-purpose text."""
    content = '<h1>Completion inbox</h1><p>Latest 100 task completions. Publication availability is checked when reopened.</p>'
    for event in events:
        content += f'<section class="panel"><a href="/inbox/{e(event["event_id"])}">Completion {e(event["created_at"])}</a>'
        content += detail(event, heading=False) + '</section>'
    if not events:
        content += '<p>No completed tasks yet.</p>'
    content += '<h2>Monitoring alerts</h2><p>Latest 100 durable local notifications per monitoring method; current source support is checked when reopened.</p>'
    for notification in monitoring_notifications:
        content += f'<section class="panel"><p><a href="{e(notification["href"])}">{ALERT_LABELS.get(notification.get("kind"), "X volume alert")} {e(notification["created_at"])}</a></p><p>{e(notification["message"])}</p></section>'
    return content


def detail(event, *, heading=True):
    """Show historical counts separately from current permitted publication links."""
    content = '<h1>Task completion</h1><p><a href="/inbox">Completion inbox</a></p>' if heading else ''
    content += f'<p>{e(event["message"])}</p><p><a href="{e(event["task_href"])}">Task {e(event["task_id"])}</a></p>'
    content += f'<p>Outcome: {e(event["outcome"])} · Completed: {e(event["created_at"])}</p>'
    coverage = event['coverage']
    content += '<p>' + ' · '.join(f'{label}: {e(coverage.get(field, "unknown"))}' for label, field in (
        ('Requested inputs', 'requested_inputs'), ('Collected', 'collected_observations'),
        ('Ingested', 'ingested_observations'), ('Quarantined', 'quarantined_observations'),
    )) + '</p><p>Coverage is limited to requested inputs. Market coverage is unknown.</p>'
    for publication in event['publications']:
        if publication['href']:
            content += f'<p><a href="{e(publication["href"])}">Publication {e(publication["publication_id"])}</a></p>'
        else:
            content += f'<p>Publication {e(publication["publication_id"])}: current support unavailable.</p>'
    discovery = event.get('campaign_discovery')
    if discovery:
        campaign = discovery["campaign_id"]
        content += (f'<p><a href="/?campaign={e(campaign)}">Campaign</a> · '
                    f'<a href="/?view=shortlist&amp;campaign={e(campaign)}&amp;shortlist={e(discovery["shortlist_id"])}">Original saved shortlist</a></p>')
        # The owner value ``regeneration_href`` gates the offer; the link opens the offer screen of this event.
        if discovery['regeneration_href']:
            content += f'<p>New published support is available. Saved recommendations stay unchanged. <a href="/?view=offer&amp;offer={e(event["event_id"])}">Offer to regenerate</a></p>'
        else:
            content += f'<p>Regeneration offer unavailable: {e(discovery["reason"])}. This completion offers no new currently usable evidence.</p>'
    return content

