"""Repeatable public ingestion/publication fixture for correctness and benchmarks."""

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch, ObservationDraft, RunLimits, SourcePolicy, SourceReference
from smi_ingestion.support import IngestedEvidence, SupportReference
from smi_knowledge import KnowledgePublications, KnowledgeStore


class RetrievalFixture:
    """Build source posts through public owners; SQL is not used to fabricate facts."""

    def __init__(self, db, evidence, actor, producer):
        self.db, self.evidence, self.actor, self.producer = db, evidence, actor, producer
        self.publications = KnowledgePublications(db, actor.workspace_id)
        self.publications.migrate()
        self.posts = []

    def batch(self, captions, *, account='ordinary', captured_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
              publish=True, catalog_ids=(), selected_fields=None, synthetic=False, retain=True):
        run = self.evidence.start_run(Path('retrieval-fixture.json'), 'retrieval-fixture-v1', 'retrieval-fixture', RunLimits(max_records=100, max_requests=100))
        observations = []
        with self.db.connect() as connection:
            for index, caption in enumerate(captions):
                number = len(self.posts)
                content = ExternalKey('test', 'public', 'content', f'post-{number}')
                author = ExternalKey('test', 'public', 'account', account)
                observation = self.evidence.save(run, index, ObservationDraft(str(number), 'retrieval-fixture', 'simulated', 'v1',
                    SourceReference(f'https://example.test/posts/{number}'), json.dumps({'caption': caption}).encode(), 'application/json',
                    captured_at, None, SourcePolicy('retrieval-fixture', True, retain, True), synthetic), {'index': index + 1},
                    complete=index == len(captions) - 1, retain_payload=False, connection=connection)
                fields = [FieldCandidate(content, 'caption', 'observed', caption, '$.caption'),
                          FieldCandidate(content, 'author_account', 'observed', asdict(author), '$.author')]
                CanonicalWriter(self.db).apply(observation.id, NormalizedBatch((content, author), tuple(fields), ()), 'retrieval-fixture:v1', connection=connection)
                observations.append(observation)
                self.posts.append(observation)
            self.evidence.finish(run, 'completed', connection=connection)
            support = IngestedEvidence(self.db, self.actor.workspace_id).select_run(run, self.actor, include_synthetic=True, connection=connection)
            if selected_fields is not None:
                narrowed = []
                members = IngestedEvidence(self.db, self.actor.workspace_id).read(support, self.actor, include_synthetic=True, connection=connection)
                for reference, member in zip(support, members):
                    narrowed.append(SupportReference(reference.observation_id, reference.derivation_id,
                        tuple(a['assertion_id'] for a in member['assertions'] if a['field'] in selected_fields), reference.metric_ids))
                support = tuple(narrowed)
            claims = ()
            if catalog_ids:
                knowledge = KnowledgeStore(self.db, self.actor.workspace_id)
                prepared = knowledge.prepare_support(support, catalog_ids, self.producer, request_id='fixture:' + run,
                    include_synthetic=True, connection=connection)
                claims = tuple(prepared['interpretation_ids'])
            publication = self.publications.publish(support, self.producer, request_id='fixture:' + run, interpretation_ids=claims,
                include_synthetic=True, connection=connection) if publish else None
        return observations, support, publication
