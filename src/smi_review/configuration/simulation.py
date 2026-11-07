"""Explicit fixture selection for local composition checks, without language inference."""

import json

from smi_campaigns.responses.http import ResponseBoundExceeded
from smi_ingestion.evidence import EvidenceError


class FixtureResponsesTransport:
    """Return configured criteria and exact current-input IDs, never provider fallback.

    Candidate order is the supplied deterministic order. Answer selection is the
    first supplied support ID, regardless of question meaning. Neither is quality
    evidence. Unsupported schemas fail rather than simulate semantic detection.
    """

    execution_mode = 'simulated'

    def __init__(self, route, criteria):
        self.route, self.criteria = route, criteria

    def create(self, request, *, credential, timeout_seconds, max_response_bytes):
        """Build one bounded synthetic response with independently validated output."""
        name = request['text']['format']['name']
        if name == 'campaign_criteria':
            output = {'criteria': [json.loads(c) for c in self.criteria]}
        elif name == 'campaign_supported_ranking':
            inputs = json.loads(request['input'][0]['content'][0]['text'])
            vocabulary = {'satisfied': 'supported_fit', 'not_satisfied_on_evidence': 'contradicted_preference', 'unknown': 'limited_evidence'}
            output = {'candidates': [{'candidate_id': c['candidate_id'], 'reasons': [
                {'criterion_id': j['criterion_id'], 'judgment': vocabulary[j['state']],
                 'support_ids': j['support_ids'] if j['state'] != 'unknown' else []} for j in c['judgments']]}
                for c in inputs['candidates']]}
        elif name == 'knowledge_answer':
            inputs = json.loads(request['input'][0]['content'][0]['text'])
            ids = [s['support_id'] for s in inputs['support'][:1]]
            output = {'support_ids': ids, 'limitation': 'bounded_support' if ids else 'missing_information'}
        else:
            raise EvidenceError('fixture_schema_unavailable')
        raw = json.dumps({'model': self.route.model, 'status': 'completed',
            'output': [{'type': 'message', 'role': 'assistant', 'status': 'completed',
                        'content': [{'type': 'output_text', 'text': json.dumps(output)}]}],
            'usage': {'input_tokens': 1, 'output_tokens': 1, 'total_tokens': 2,
                      'input_tokens_details': {'cached_tokens': 0, 'cache_write_tokens': 0},
                      'output_tokens_details': {'reasoning_tokens': 0}}}).encode()
        if len(raw) > max_response_bytes:
            raise ResponseBoundExceeded()
        return raw
