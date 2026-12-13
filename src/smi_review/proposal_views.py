"""The supplied enrichment proposal form (``GET /proposals/new``); the S14 scope review screen reviews and approves the saved proposal."""

import uuid

from .views import e, error_message, hidden, options, value


def supplied_form(csrf, route, submitted=None, error=None, *, live_enabled=False):
    """Accept direct supplied scope; route and authority remain server configuration."""
    content = '<h1>Supply an enrichment proposal</h1><p>Save a supplied proposal for review. Saving does not approve or submit acquisition. Each saved revision is immutable; changes need a new proposal.</p>'
    if error:
        content += error_message(error)
    if route is None:
        return content + '<p>Offline task route is not configured.</p>'
    capability = route.capability()
    if capability['route'] == 'brightdata-tiktok-keyword' and live_enabled is not True:
        return content + '<p>Live discovery admission is disabled in this review server.</p>'
    if capability['route'] == 'brightdata-tiktok-keyword':
        content += '<p>Bright Data TikTok keyword discovery: one keyword input, at most one returned post, and local all-term caption/time eligibility. Subject IDs identify the approved investigation context. Source use, execution authorization, credentials and cost admission remain required; configuration is not live readiness. Capture times may be unknown; market coverage remains unknown.</p>'
    elif capability['query_discovery']:
        content += '<p>Bounded offline keyword discovery: one literal all-term caption query, exact subjects and a half-open publication-time window (at most 366 days). Without a selection policy, results follow the synthetic source response order; with a pinned selection policy (priority selection_policy), they follow the bounded recency and engagement order. Market coverage remains unknown.</p>'
    else:
        content += f'<p>Supplied-reference collection only. Query discovery unavailable: {e(capability["unavailable_reason"])}</p>'
    content += '<form action="/proposals" method="post">' + hidden('csrf', csrf) + hidden('request_id', value(submitted, 'request_id', str(uuid.uuid4())))
    content += f'<label>Purpose<textarea name="purpose" required maxlength="1000">{e(value(submitted, "purpose"))}</textarea></label>'
    intents = [('refresh', 'Refresh'), ('fill', 'Fill gaps'), ('expansion', 'Expansion')]
    intent = value(submitted, 'intent', 'refresh')
    if intent not in {key for key, _ in intents}:
        intents.append((intent, intent))
    content += f'<label>Intent<select name="intent">{options(intents, intent)}</select></label>'
    content += f'<label>Subject IDs, one per line<textarea name="subject_ids">{e(value(submitted, "subject_ids"))}</textarea></label>'
    content += f'<label>Search queries, one per line<textarea name="search_queries">{e(value(submitted, "search_queries"))}</textarea></label>'
    if capability['query_discovery']:
        for name, label in (('published_from', 'Published from (inclusive, timestamp with timezone)'), ('published_before', 'Published before (exclusive, timestamp with timezone)')):
            content += f'<label>{e(label)}<input name="{e(name)}" value="{e(value(submitted, name))}" required maxlength="100"></label>'
    if capability['route'] == 'brightdata-tiktok-keyword' and route.supplementation is not None:
        content += '<p>Optional nickname supplementation: approve one exact profile URL and stable native ID. The discovered identity must corroborate this target. Profile support retains its own namespace; account equivalence remains unestablished.</p>'
        for name, label in (('profile_url', 'Exact profile URL'), ('profile_native_id', 'Expected stable native account ID')):
            content += f'<label>{e(label)}<input name="{e(name)}" value="{e(value(submitted, name))}" maxlength="200"></label>'
    return content + '<button type="submit">Save proposal for review</button></form>'
