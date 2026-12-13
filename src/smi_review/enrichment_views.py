"""The enrichment follow-up block of the answer page; the S14 scope review screen serves the journey, its scope and its approval."""

from .views import e


def answer_actions(context, *, include_synthetic=False):
    """Offer acquisition only for a supported gap and keep existing journeys visible."""
    answer = context['answer']
    suffix = '?include_synthetic=yes' if include_synthetic else ''
    content = '<h2>Enrichment follow-up</h2>'
    if context['gap']:
        content += f'<p>Knowledge gap: {e(context["gap"])}. <a href="/knowledge/answers/{e(answer["answer_id"])}/enrichment/new{suffix}">Propose bounded enrichment</a></p>'
    else:
        content += '<p>No supported knowledge-gap proposal is available for this result. Model/configuration or accounting failures require their own recovery.</p>'
    for journey in context['journeys']:
        content += f'<p><a href="/assistant-enrichments/{e(journey["journey_id"])}{suffix}">Saved enrichment journey</a> · {e(journey["task"]["status"] if journey["task"] else "Awaiting exact proposal approval")}</p>'
    return content
