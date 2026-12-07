"""Application routes composing public stores, without owning decision rules."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any
from datetime import datetime
import secrets
from urllib.parse import parse_qs, urlsplit

import psycopg

from smi_assistant import KnowledgeAssistant
from smi_tasks.assistant import AssistantEnrichment
from smi_costs import UsageAccounting
from smi_campaigns import Brief, CampaignStore, Criterion, Selection
from smi_campaigns.interpretation import ResponsesRoute, ResponsesTransport
from smi_campaigns.planning import CampaignPlanning, DecisionNote, MeasurementPlan
from smi_ingestion.contracts import ExternalKey
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError, EvidenceStore
from smi_ingestion.evidence_sets import ActorContext, EvidenceSetReader
from smi_knowledge import KnowledgePublications, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.graph import KnowledgeGraph
from . import graph_views
from smi_monitoring import MonitoringStore
from smi_monitoring.context import AlertInvestigations
from smi_monitoring.promotion import MonitoringPromotion
from smi_monitoring.recent import OfflineXRoute, RecentMonitoring
from smi_monitoring.polling import RecentPolling
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.semantic import ControversyThreshold, SemanticAlerts
from smi_tasks.schedules import ScheduledDiscovery
from smi_tasks import AcquisitionTasks, TaskLineage, CampaignRecommendations, CompletionInbox, EnrichmentProposal, OfflineRoute, TaskAuthority, ProfileSupplement

from . import lineage_views, context_views, semantic_views, alert_views, recent_views, enrichment_views, answer_views, cost_views, inbox_views, monitoring_views, planning_views, proposal_views, publication_views, query_views, schedule_views, task_views, views
from .forms import identifier, one
from .http import Response, BUNDLED_ASSETS, asset_response
from .api import ApiRouter, PresentationSettings, is_api_target
from .decisions import DecisionWorkspace
from .graph_routes import graph_page_routes
from .preferences import LocalePreferences
from .workspace import ReviewWorkspace


def brief_from_form(form: dict[str, list[str]]) -> Brief:
    """Parse explicit human fields; actor and confirmation fields are rejected."""
    count = int(one(form, "criterion_count"))
    if not 1 <= count <= 30:
        raise EvidenceError("invalid_brief.criteria")
    allowed = {"csrf", "request_id", "expected_version", "criterion_count", "catalog_id", "brand_id", "product_ids",
               "objective", "target_market", "platforms", "known_accounts", "publication_from", "publication_to",
               "campaign_dates", "budget", "currency", "audience_detail", "original_input"}
    columns = {"id", "label", "kind", "value", "required", "operator", "unknown_handling"}
    allowed.update(f"criterion_{i}_{column}" for i in range(count) for column in columns)
    if not form.keys() <= allowed:
        raise EvidenceError("invalid_form")
    criteria = tuple(Criterion(
        one(form, f"criterion_{i}_id"), one(form, f"criterion_{i}_label"), one(form, f"criterion_{i}_kind"),
        one(form, f"criterion_{i}_value").strip() or None, one(form, f"criterion_{i}_required") == "yes",
        one(form, f"criterion_{i}_operator"), one(form, f"criterion_{i}_unknown_handling"),
    ) for i in range(count))
    accounts = []
    for line in one(form, "known_accounts").splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 3:
            raise EvidenceError("invalid_brief.known_account")
        accounts.append(ExternalKey(parts[0], parts[1], "account", parts[2]))
    return Brief(one(form, "catalog_id"), one(form, "brand_id"), tuple(form.get("product_ids", [])),
                 one(form, "objective"), one(form, "target_market"),
                 tuple(p.strip() for p in one(form, "platforms").split(",") if p.strip()), criteria, tuple(accounts),
                 {key: one(form, key).strip() or None for key in ("campaign_dates", "budget", "currency", "audience_detail")},
                 one(form, "publication_from").strip() or None, one(form, "publication_to").strip() or None,
                 one(form, "original_input") or None)


def selections_from_form(form: dict[str, list[str]]) -> tuple[Selection, ...]:
    """Parse selected candidates and their individually cited/acknowledged review inputs."""
    allowed = {"csrf", "request_id", "expected_version", "selected", "action", "reviewed", "source_shortlist_id"}
    for key in form:
        if key in allowed:
            continue
        prefix, separator, suffix = key.partition("_")
        if not separator or prefix not in {"reason", "support", "unknown", "position"}:
            raise EvidenceError("invalid_form")
        identifier(suffix)
    selected = form.get('selected', [])
    if one(form, 'source_shortlist_id'):
        positions = [int(one(form, 'position_' + cid)) for cid in selected]
        if any(p < 1 for p in positions) or len(set(positions)) != len(positions):
            raise EvidenceError('invalid_selection_order')
        selected = [cid for _, cid in sorted(zip(positions, selected))]
    return tuple(Selection(identifier(cid), one(form, f"reason_{cid}").strip() or None,
                           tuple(form.get(f"support_{cid}", [])), tuple(form.get(f"unknown_{cid}", [])))
                 for cid in selected)


class ReviewApp:
    """One trusted local marketer's browser application; all saves go through domain stores."""

    def __init__(self, db: Database, actor_id: str = "local-marketer", workspace_id: str = "local", *, offline_route: OfflineRoute | None = None,
                 live_discovery_enabled: bool = False, schedule_operator: bool = False, schedule_clock: Callable[[], datetime] | None = None,
                 recent_x_route: OfflineXRoute | None = None, monitoring_operator: bool = False, monitoring_clock: Callable[[], datetime] | None = None, monitoring_threshold: VolumeThreshold | None = None, monitoring_controversy_threshold: ControversyThreshold | None = None,
                 model_route: ResponsesRoute | None = None, model_transport: ResponsesTransport | None = None, model_credential: str | None = None, default_catalog_id: str | None = None, topic_defaults: dict | None = None, semantic_model_enabled: bool = True,
                 display_max_age_seconds: int = 30, revalidation_interval_seconds: int = 15):
        self.default_catalog_id = default_catalog_id
        self.topic_defaults = topic_defaults
        self.readiness_reader: Callable[[], Any] | None = None
        self.actor = ActorContext(workspace_id, actor_id, "human")
        self.actor.require_workspace(workspace_id)
        self.worker = ActorContext(workspace_id, "local-rule-preparation", "automation")
        self.campaigns = CampaignStore(db, workspace_id, model_route=model_route, model_transport=model_transport, model_credential=model_credential)
        self.knowledge = KnowledgeStore(db, workspace_id)
        self.publications = KnowledgePublications(db, workspace_id)
        self.queries = KnowledgeQueries(db, workspace_id)
        self.graph = KnowledgeGraph(db, workspace_id)
        self.assistant = KnowledgeAssistant(db, workspace_id, model_route=model_route, model_transport=model_transport, model_credential=model_credential)
        self.evidence = EvidenceSetReader(db, workspace_id)
        self.monitoring = MonitoringStore(db, workspace_id)
        self.recent = RecentMonitoring(db, workspace_id, route=recent_x_route, operators=frozenset({actor_id}) if monitoring_operator else frozenset(), clock=monitoring_clock)
        self.recent_polling = RecentPolling(self.recent)
        self.alerts = QuantitativeAlerts(self.recent, threshold=monitoring_threshold, clock=monitoring_clock)
        self.semantic_alerts = SemanticAlerts(self.recent, threshold=monitoring_controversy_threshold, model_route=model_route if semantic_model_enabled else None,
            model_transport=model_transport, model_credential=model_credential, clock=monitoring_clock)
        self.alert_investigations = AlertInvestigations(self.recent)
        self.promotions = MonitoringPromotion(self.recent, EvidenceStore(db, None))
        self.monitoring_operator = monitoring_operator
        self.planning = CampaignPlanning(db, workspace_id)
        self.tasks = AcquisitionTasks(db, workspace_id, route=offline_route, live_discovery_enabled=live_discovery_enabled, authority=TaskAuthority(campaign_humans=frozenset({actor_id}),
            campaign_automations=frozenset({self.worker.actor_id}), proposal_approvers=frozenset({actor_id}), schedule_operators=frozenset({actor_id}) if schedule_operator else frozenset()))
        self.enrichment = AssistantEnrichment(self.assistant, self.tasks)
        self.schedules = ScheduledDiscovery(self.tasks, clock=schedule_clock)
        self.schedule_operator = schedule_operator
        self.recommendations = CampaignRecommendations(self.campaigns, self.tasks)
        self.inbox = CompletionInbox(db, workspace_id)
        self.lineage = TaskLineage(db, workspace_id)
        self.costs = UsageAccounting(db, workspace_id, task_attribution=self.tasks.resolve_cost_attribution)
        self.csrf = secrets.token_urlsafe(32)
        self.preferences = LocalePreferences(db, workspace_id)
        self.workspace = ReviewWorkspace(self.campaigns, self.evidence, self.knowledge, self.preferences)
        self.decisions = DecisionWorkspace(self.campaigns, self.tasks, self.recommendations, self.inbox, self.knowledge,
                                           reviewer=lambda: self.actor, automation=self.worker)
        self.api = ApiRouter(actor=self.actor, csrf=self.csrf,
            routes=(*self.workspace.routes(), *graph_page_routes(self.graph), *self.decisions.routes()),
            preferences=self.preferences,
            capabilities=frozenset(name for name, enabled in (
                ('schedule_operator', schedule_operator), ('monitoring_operator', monitoring_operator)) if enabled),
            presentation=PresentationSettings(display_max_age_seconds, revalidation_interval_seconds))

    def page(self, title: str, content: str, status: int = 200, *, translated: bool = False) -> Response:
        return Response(status, views.page(title, content, self.actor.actor_id, self.actor.workspace_id, translated=translated).encode())

    def _campaign(self, campaign_id: str):
        campaign = self.campaigns.read_campaign(campaign_id, self.actor)
        return campaign, campaign["briefs"][-1]

    def _campaign_page(self, campaign_id, submitted=None, error=None, status=200):
        campaign, current = self._campaign(campaign_id)
        capability = self.campaigns.interpretation_capability(self.actor)
        return self.page("Campaign", views.campaign_page(campaign, current, self.evidence.list_sets(self.actor), self.csrf,
                                                         model_configured=capability['status'] == 'configured', model_mode=capability['execution_mode'], submitted=submitted, error=error), status)

    def _regeneration_page(self, event_id, submitted=None, error=None, status=200):
        offer = self.recommendations.regeneration_offer(event_id, self.actor)
        return self.page("Regenerate campaign recommendations", inbox_views.regeneration(offer, self.csrf, submitted, error), status)

    def _brief_page(self, campaign_id: str | None, query, submitted=None, error=None, status=200):
        campaign, current = self._campaign(campaign_id) if campaign_id else (None, None)
        catalogs = self.knowledge.list_catalogs(self.actor)
        catalog_id = one(submitted, "catalog_id") if submitted else one(query, "catalog_id", current["document"]["catalog_id"] if current else self.default_catalog_id or "")
        if not catalog_id and catalogs:
            catalog_id = catalogs[0]["catalog_id"]
        if not catalog_id:
            return self.page("Create a brief", views.empty_inputs(), status)
        catalog = self.knowledge.catalog(catalog_id, self.actor).document
        return self.page("Revise brief" if campaign else "Create a brief",
                         views.brief_form(catalog, catalogs, self.csrf, campaign, current, submitted, error), status)

    def _comparison_page(self, comparison_id, query, submitted=None, error=None, status=200):
        comparison = self.campaigns.read_comparison(comparison_id, self.actor)
        campaign, _ = self._campaign(comparison["campaign_id"])
        brief = next(b for b in campaign["briefs"] if b["id"] == comparison["brief_id"])
        source = comparison["knowledge_query"] or self.evidence.read(comparison["dataset_id"], self.actor)
        previous = None
        source_shortlist_id = one(submitted, 'source_shortlist_id') if submitted is not None else one(query, 'shortlist_id')
        if source_shortlist_id:
            previous = self.campaigns.read_shortlist(identifier(source_shortlist_id), self.actor)
            if previous["comparison_id"] != comparison_id:
                raise EvidenceError("selection_not_in_comparison")
        return self.page("Review comparison", views.comparison_page(comparison, campaign, brief, source, self.csrf,
                                                                    previous, submitted, error), status)

    def _scope_page(self, investigation_id, query, submitted=None, error=None, status=200):
        investigation = self.monitoring.read_investigation(investigation_id, self.actor) if investigation_id else None
        current = investigation["scopes"][-1] if investigation else None
        catalogs = self.knowledge.list_catalogs(self.actor)
        catalog_id = one(submitted, "catalog_id") if submitted else one(query, "catalog_id", current["document"]["catalog_id"] if current else self.default_catalog_id or "")
        if not catalog_id and catalogs:
            catalog_id = catalogs[0]["catalog_id"]
        if not catalog_id:
            return self.page("Create investigation", views.empty_inputs(), status)
        catalog = self.knowledge.catalog(catalog_id, self.actor).document
        return self.page("Investigation scope", monitoring_views.scope_form(catalog, catalogs, self.csrf, investigation, current, submitted, error), status)

    def _planning_page(self, campaign_id, submitted=None, kind=None, error=None, status=200):
        campaign, current = self._campaign(campaign_id)
        records = self.planning.read(campaign_id, self.actor)
        if submitted is not None and kind == "note":
            try:
                selected = self.campaigns.read_shortlist(identifier(one(submitted, "shortlist_id")), self.actor)
                if selected["campaign_id"] != campaign_id or selected["review_required"]:
                    submitted = {**submitted, "text": [""]}
            except (EvidenceError, ValueError):
                submitted = {**submitted, "text": [""]}
        return self.page("Measurement and learning", planning_views.planning_page(campaign, current, records, self.csrf, submitted, kind, error), status)

    def _task_page(self, campaign_id, submitted=None, error=None, status=200):
        campaign, brief = self._campaign(campaign_id)
        if submitted:
            brief = next((b for b in campaign['briefs'] if b['id'] == one(submitted, 'brief_id')), brief)
        return self.page("Submit offline acquisition", task_views.submit_form(campaign, brief, self.csrf, self.tasks.route, submitted, error), status)

    def _recent_topic_page(self, key, query=None, submitted=None, error=None, status=200):
        topic = self.recent.read_topic(key, self.actor)
        topic['periodic_polling'] = self.recent_polling.read(key, self.actor)
        timeline = self.recent.timeline(key, self.actor, offset=int(one(query or {}, 'offset', '0')))
        return self.page('Recent X topic', recent_views.topic(topic, timeline, self.csrf, self.monitoring_operator, submitted, error), status)

    def handle(self, method: str, target: str, form: dict[str, list[str]] | None = None) -> Response:
        """Route validated requests; surface sanitized errors and preserve recoverable edits."""
        if is_api_target(target):
            return self.api.handle(method, target)
        parsed = urlsplit(target)
        path, query = parsed.path, parse_qs(parsed.query, keep_blank_values=True)
        try:
            if method == "GET":
                return self._get(path, query)
            if method == "POST" and form is not None:
                return self._post(path, form)
            return self.page("Request unavailable", views.error_message("invalid_form"), 405)
        except (EvidenceError, ValueError, psycopg.Error) as error:
            code = error.code if isinstance(error, EvidenceError) else "database_unavailable" if isinstance(error, psycopg.Error) else "invalid_form"
            status = 503 if isinstance(error, psycopg.Error) else 404 if code.endswith("not_found") else 409 if "conflict" in code else 422
            if method == "POST" and form is not None and not isinstance(error, psycopg.Error):
                try:
                    match = re.fullmatch(r"/inbox/([^/]+)/regenerate", path)
                    if match:
                        allowed = {"csrf", "request_id", "brief_id", "interpretation_id", "expected_brief_version", "expected_shortlist_version"}
                        return self._regeneration_page(identifier(match[1]), {k: v for k, v in form.items() if k in allowed}, code, status)
                    match = re.fullmatch(r'/monitoring/(alerts|semantic-alerts)/([^/]+)/investigations', path)
                    if match:
                        kind = 'quantitative' if match[1] == 'alerts' else 'semantic'
                        allowed = {'request_id', 'include_synthetic'}
                        return self.page('Investigate using existing KB', context_views.form(kind, identifier(match[2]), self.csrf, {k: v for k, v in form.items() if k in allowed}, code), status)
                    match = re.fullmatch(r'/monitoring/windows/([^/]+)/promote', path)
                    if match:
                        allowed = {'request_id', 'selected'}
                        window = self.recent.read_window(identifier(match[1]), self.actor)
                        return self.page('Recent X window', recent_views.window(window, self.csrf, self.monitoring_operator, {k: v for k, v in form.items() if k in allowed}, code), status)
                    if path == '/monitoring/semantic-assessments':
                        allowed = {'request_id', 'window_id'}
                        return self.page('Semantic X assessments', semantic_views.index(self.semantic_alerts.history(self.actor), self.csrf, self.monitoring_operator, self.semantic_alerts.threshold, {k: v for k, v in form.items() if k in allowed}, code), status)
                    if path == '/monitoring/assessments':
                        allowed = {'request_id', 'detection_window_id', 'baseline_window_id'}
                        return self.page('Quantitative X assessments', alert_views.index(self.alerts.history(self.actor), self.csrf, self.monitoring_operator, self.alerts.threshold, {k: v for k, v in form.items() if k in allowed}, code), status)
                    if path == '/monitoring/topics':
                        allowed = {'topic_key', 'settings', 'request_id', 'expected_version'}
                        return self.page('Recent X topics', recent_views.index(self.recent.list_topics(self.actor), self.csrf, self.monitoring_operator, {k: v for k, v in form.items() if k in allowed}, code, defaults=self.topic_defaults), status)
                    match = re.fullmatch(r'/monitoring/topics/([a-z0-9_-]+)(/poll)?', path)
                    if match:
                        allowed = {'topic_key', 'settings', 'request_id', 'expected_version', 'window_end'}
                        return self._recent_topic_page(match[1], submitted={k: v for k, v in form.items() if k in allowed}, error=code, status=status)
                    if path == "/schedules":
                        allowed = {"expected_version", "timezone", "daily_at", "lookback_days", "daily_allowance", "keywords", "execution_mode"}
                        return self.page("Keyword schedule", schedule_views.settings(self.schedules.read(self.actor), self.csrf,
                            self.schedule_operator, {k: v for k, v in form.items() if k in allowed}, code), status)
                    if path == "/proposals":
                        return self.page("Supply enrichment proposal", proposal_views.supplied_form(self.csrf, self.tasks.route, form, code, live_enabled=self.tasks.live_discovery_enabled), status)
                    match = re.fullmatch(r"/proposals/([^/]+)/approve", path)
                    if match:
                        proposal = self.tasks.read_proposal(identifier(match[1]), self.actor)
                        return self.page("Review enrichment proposal", proposal_views.detail(proposal, self.csrf, form, code), status)
                    match = re.fullmatch(r"/campaigns/([^/]+)/tasks", path)
                    if match:
                        return self._task_page(identifier(match[1]), form, code, status)
                    match = re.fullmatch(r"/knowledge/answers/([^/]+)/enrichments", path)
                    if match:
                        allowed = {"request_id", "intent", "subject_ids", "search_query", "published_from", "published_before", "include_synthetic"}
                        synthetic = one(form, "include_synthetic") == "yes"
                        context = self.enrichment.context(identifier(match[1]), self.actor, include_synthetic=synthetic)
                        return self.page("Propose bounded enrichment", enrichment_views.proposal_form(context, self.csrf, {k: v for k, v in form.items() if k in allowed}, code, include_synthetic=synthetic), status)
                    match = re.fullmatch(r"/assistant-enrichments/([^/]+)/approve", path)
                    if match:
                        synthetic = one(form, "include_synthetic") == "yes"
                        journey = self.enrichment.read(identifier(match[1]), self.actor, include_synthetic=synthetic)
                        return self.page("Assistant enrichment journey", enrichment_views.detail(journey, self.csrf, form, code, include_synthetic=synthetic), status)
                    if path == "/knowledge/questions":
                        allowed = {"request_id", "question", "text", "include_synthetic"}
                        return self.page("Ask current knowledge", answer_views.question_form(self.csrf, {k: v for k, v in form.items() if k in allowed}, code), status)
                    if path == "/knowledge/graph":
                        return self.page("Knowledge graph", graph_views.search_form(self.csrf, {k: v for k, v in form.items() if k in graph_views.FIELDS}, code), status)
                    if path == "/knowledge/search":
                        return self.page("Search current knowledge", query_views.search_form(self.csrf, form, code), status)
                    if path == "/campaigns":
                        return self._brief_page(None, {}, form, code, status)
                    match = re.fullmatch(r"/campaigns/([^/]+)/(?:interpretations|current-comparisons|recommendations|ranked-recommendations)", path)
                    if match:
                        return self._campaign_page(identifier(match[1]), form, code, status)
                    match = re.fullmatch(r"/campaigns/([^/]+)/briefs", path)
                    if match:
                        return self._brief_page(identifier(match[1]), {}, form, code, status)
                    match = re.fullmatch(r"/comparisons/([^/]+)/shortlists", path)
                    if match:
                        return self._comparison_page(identifier(match[1]), {}, form, code, status)
                    if path == "/investigations":
                        return self._scope_page(None, {}, form, code, status)
                    match = re.fullmatch(r"/investigations/([^/]+)/scopes", path)
                    if match:
                        return self._scope_page(identifier(match[1]), {}, form, code, status)
                    match = re.fullmatch(r"/campaigns/([^/]+)/(plans|notes)", path)
                    if match:
                        return self._planning_page(identifier(match[1]), form, "plan" if match[2] == "plans" else "note", code, status)
                except (EvidenceError, ValueError, psycopg.Error):
                    pass
            match = re.fullmatch(r"/knowledge/graph/([^/]+)", path)
            if method == 'GET' and match and not isinstance(error, psycopg.Error):
                try:
                    controls, previous, submitted = graph_views.error_navigation(query)
                    graph = self.graph.read(identifier(match[1]), self.actor, **controls)
                    return self.page("Knowledge graph", graph_views.detail(graph,
                        include_synthetic=controls['include_synthetic'], previous=previous, submitted=submitted, error=code), status)
                except (EvidenceError, ValueError, psycopg.Error):
                    pass
            return self.page("Action needs attention", views.error_message(code), status)

    def _get(self, path, query):
        if path == '/readiness' and self.readiness_reader is not None:
            return Response(200, json.dumps(self.readiness_reader(), sort_keys=True).encode(), content_type='application/json')
        match = re.fullmatch(r'/monitoring/alert-investigations/([^/]+)', path)
        if match:
            synthetic = one(query, 'include_synthetic') == 'yes'
            record = self.alert_investigations.read(identifier(match[1]), self.actor, include_synthetic=synthetic)
            return self.page('Saved alert investigation', context_views.detail(record, include_synthetic=synthetic))
        if path == '/monitoring/semantic-assessments':
            return self.page('Semantic X assessments', semantic_views.index(self.semantic_alerts.history(self.actor), self.csrf, self.monitoring_operator, self.semantic_alerts.threshold))
        match = re.fullmatch(r'/monitoring/(semantic-assessments|semantic-alerts)/([^/]+)', path)
        if match:
            record = self.semantic_alerts.read_alert(identifier(match[2]), self.actor) if match[1] == 'semantic-alerts' else self.semantic_alerts.read_assessment(identifier(match[2]), self.actor)
            content = semantic_views.detail(record)
            if record['alert_id']:
                content += context_views.form('semantic', record['alert_id'], self.csrf)
            return self.page('Semantic X assessment', content)
        if path == '/monitoring/assessments':
            return self.page('Quantitative X assessments', alert_views.index(self.alerts.history(self.actor), self.csrf, self.monitoring_operator, self.alerts.threshold))
        match = re.fullmatch(r'/monitoring/(assessments|alerts)/([^/]+)', path)
        if match:
            record = self.alerts.read_alert(identifier(match[2]), self.actor) if match[1] == 'alerts' else self.alerts.read_assessment(identifier(match[2]), self.actor)
            content = alert_views.detail(record)
            if record['alert_id']:
                content += context_views.form('quantitative', record['alert_id'], self.csrf)
            return self.page('Quantitative X assessment', content)
        if path == '/monitoring/topics':
            return self.page('Recent X topics', recent_views.index(self.recent.list_topics(self.actor), self.csrf, self.monitoring_operator, defaults=self.topic_defaults))
        match = re.fullmatch(r'/monitoring/topics/([a-z0-9_-]+)', path)
        if match:
            return self._recent_topic_page(match[1], query)
        match = re.fullmatch(r'/monitoring/windows/([^/]+)', path)
        if match:
            return self.page('Recent X window', recent_views.window(self.recent.read_window(identifier(match[1]), self.actor), self.csrf, self.monitoring_operator))
        match = re.fullmatch(r'/monitoring/promotions/([^/]+)', path)
        if match:
            return self.page('Monitoring promotion result', recent_views.promotion_result(self.promotions.read(identifier(match[1]), self.actor)))
        match = re.fullmatch(r'/monitoring/observations/([^/]+)', path)
        if match:
            return self.page('Recent X capture', recent_views.observation(self.recent.read_observation(identifier(match[1]), self.actor)))
        if path == "/schedules":
            return self.page("Keyword schedule", schedule_views.settings(self.schedules.read(self.actor), self.csrf, self.schedule_operator))
        if path == "/costs":
            return self.page("Usage and costs", cost_views.index(self.costs.list(self.actor)))
        match = re.fullmatch(r"/costs/([^/]+)", path)
        if match:
            return self.page("Cost detail", cost_views.detail(self.costs.read(identifier(match[1]), self.actor)))
        match = re.fullmatch(r"/tasks/([^/]+)/lineage", path)
        if match:
            if not query.keys() <= {'include_synthetic'} or (query and query.get('include_synthetic') != ['yes']):
                raise EvidenceError('invalid_form')
            trace = self.lineage.read(identifier(match[1]), self.actor, include_synthetic=one(query, 'include_synthetic') == 'yes')
            return self.page('Task pipeline lineage', lineage_views.detail(trace))
        match = re.fullmatch(r"/tasks/([^/]+)/costs", path)
        if match:
            task = self.tasks.read(identifier(match[1]), self.actor)
            return self.page("Task costs", cost_views.index(self.costs.list(self.actor, task_id=task['task_id'])))
        match = re.fullmatch(r"/inbox/([^/]+)/regenerate", path)
        if match:
            return self._regeneration_page(identifier(match[1]))
        if path == "/inbox":
            return self.page("Completion inbox", inbox_views.index(self.inbox.list(self.actor), self.alerts.notifications(self.actor) + self.semantic_alerts.notifications(self.actor)))
        match = re.fullmatch(r"/inbox/([^/]+)", path)
        if match:
            return self.page("Task completion", inbox_views.detail(self.inbox.read(identifier(match[1]), self.actor)))
        if path == "/proposals":
            return self.page("Enrichment proposals", proposal_views.index(self.tasks.list_proposals(self.actor)))
        if path == "/proposals/new":
            return self.page("Supply enrichment proposal", proposal_views.supplied_form(self.csrf, self.tasks.route, live_enabled=self.tasks.live_discovery_enabled))
        match = re.fullmatch(r"/proposals/([^/]+)", path)
        if match:
            return self.page("Review enrichment proposal", proposal_views.detail(self.tasks.read_proposal(identifier(match[1]), self.actor), self.csrf))
        if path == "/tasks":
            return self.page("Acquisition tasks", task_views.index(self.tasks.list(self.actor)))
        match = re.fullmatch(r"/tasks/([^/]+)", path)
        if match:
            task = self.tasks.read(identifier(match[1]), self.actor)
            return self.page("Offline acquisition task", task_views.detail(task)
                             + cost_views.task_summary(self.costs.list(self.actor, task_id=task['task_id'])))
        match = re.fullmatch(r"/campaigns/([^/]+)/tasks/new", path)
        if match:
            return self._task_page(identifier(match[1]))
        match = re.fullmatch(r"/knowledge/answers/([^/]+)/enrichment/new", path)
        if match:
            synthetic = one(query, "include_synthetic") == "yes"
            return self.page("Propose bounded enrichment", enrichment_views.proposal_form(self.enrichment.context(identifier(match[1]), self.actor, include_synthetic=synthetic), self.csrf, include_synthetic=synthetic))
        match = re.fullmatch(r"/assistant-enrichments/([^/]+)", path)
        if match:
            synthetic = one(query, "include_synthetic") == "yes"
            return self.page("Assistant enrichment journey", enrichment_views.detail(self.enrichment.read(identifier(match[1]), self.actor, include_synthetic=synthetic), self.csrf, include_synthetic=synthetic))
        if path == "/knowledge/questions":
            return self.page("Ask current knowledge", answer_views.question_form(self.csrf))
        match = re.fullmatch(r"/knowledge/answers/([^/]+)", path)
        if match:
            include_synthetic = one(query, "include_synthetic") == "yes"
            answer_id = identifier(match[1])
            answer = self.assistant.read(answer_id, self.actor, include_synthetic=include_synthetic)
            actions = enrichment_views.answer_actions(self.enrichment.context(answer_id, self.actor, include_synthetic=include_synthetic), include_synthetic=include_synthetic) if answer['requested_by']['actor_id'] == self.actor.actor_id else ''
            return self.page("Saved KB answer", answer_views.detail(answer, include_synthetic=include_synthetic) + actions)
        if path == "/knowledge/graph":
            return self.page("Knowledge graph", graph_views.search_form(self.csrf))
        match = re.fullmatch(r"/knowledge/graph/([^/]+)", path)
        if match:
            controls, previous = graph_views.navigation_from_query(query)
            graph = self.graph.read(identifier(match[1]), self.actor, **controls)
            return self.page("Knowledge graph", graph_views.detail(graph,
                include_synthetic=controls['include_synthetic'], previous=previous))
        if path == "/knowledge/search":
            return self.page("Search current knowledge", query_views.search_form(self.csrf))
        match = re.fullmatch(r"/knowledge/results/([^/]+)", path)
        if match:
            include_synthetic = one(query, "include_synthetic") == "yes"
            return self.page("Saved knowledge search", query_views.detail(
                self.queries.read(identifier(match[1]), self.actor, include_synthetic=include_synthetic), include_synthetic=include_synthetic))
        if path == "/knowledge/publications":
            return self.page("Knowledge publications", publication_views.index(self.publications.list(self.actor)))
        match = re.fullmatch(r"/knowledge/publications/([^/]+)", path)
        if match:
            return self.page("Knowledge publication", publication_views.detail(self.publications.read(identifier(match[1]), self.actor, include_synthetic=one(query, "include_synthetic") == "yes")))
        if path == "/investigations":
            return self.page("Market investigations", monitoring_views.index(self.monitoring.list_investigations(self.actor)))
        if path == "/investigations/new":
            return self._scope_page(None, query)
        match = re.fullmatch(r"/investigations/([^/]+)(/edit)?", path)
        if match:
            investigation_id = identifier(match[1])
            if match[2]:
                return self._scope_page(investigation_id, query)
            investigation = self.monitoring.read_investigation(investigation_id, self.actor)
            return self.page("Investigation", monitoring_views.investigation_page(investigation, self.evidence.list_sets(self.actor), self.csrf))
        match = re.fullmatch(r"/insights/([^/]+)", path)
        if match:
            insight = self.monitoring.read_insight(identifier(match[1]), self.actor)
            investigation = self.monitoring.read_investigation(insight["investigation_id"], self.actor)
            scope = next(s for s in investigation["scopes"] if s["id"] == insight["scope_id"])
            source = self.evidence.read(insight["dataset_id"], self.actor)
            return self.page("Snapshot insight", monitoring_views.insight_page(insight, scope, source))
        match = re.fullmatch(r"/campaigns/([^/]+)/planning", path)
        if match:
            return self._planning_page(identifier(match[1]))
        if path in BUNDLED_ASSETS:
            return asset_response(path)
        if path == "/":
            # The client index reads /api/v1/campaigns; this probe keeps an unavailable store a 503 page.
            self.campaigns.campaign_page(self.actor, limit=1)
            return self.page("Campaign workspace", views.workspace_index(), translated=True)
        if path == "/campaigns/new":
            return self._brief_page(None, query)
        match = re.fullmatch(r"/campaigns/([^/]+)(/edit)?", path)
        if match:
            campaign_id = identifier(match[1])
            if match[2]:
                return self._brief_page(campaign_id, query)
            return self._campaign_page(campaign_id)
        match = re.fullmatch(r"/comparisons/([^/]+)", path)
        if match:
            return self._comparison_page(identifier(match[1]), query)
        match = re.fullmatch(r"/shortlists/([^/]+)", path)
        if match:
            shortlist = self.campaigns.read_shortlist(identifier(match[1]), self.actor)
            campaign, _ = self._campaign(shortlist["campaign_id"])
            brief = next(b for b in campaign["briefs"] if b["id"] == shortlist["brief_id"])
            comparison = self.campaigns.read_comparison(shortlist["comparison_id"], self.actor)
            source = comparison["knowledge_query"] or self.evidence.read(comparison["dataset_id"], self.actor)
            return self.page("Saved shortlist", views.shortlist_page(shortlist, brief, comparison, source, self.tasks.read_campaign_discovery(shortlist["shortlist_id"], self.actor)))
        raise EvidenceError("record_not_found")

    def _post(self, path, form):
        if not secrets.compare_digest(one(form, "csrf").encode(), self.csrf.encode()):
            raise EvidenceError("invalid_form")
        request_id = one(form, "request_id")
        match = re.fullmatch(r'/monitoring/(alerts|semantic-alerts)/([^/]+)/investigations', path)
        if match:
            if not form.keys() <= {'csrf', 'request_id', 'include_synthetic'} or one(form, 'include_synthetic') not in {'', 'yes'}:
                raise EvidenceError('invalid_form')
            synthetic = one(form, 'include_synthetic') == 'yes'
            record = self.alert_investigations.investigate('quantitative' if match[1] == 'alerts' else 'semantic', identifier(match[2]), self.actor, request_id=request_id, include_synthetic=synthetic)
            return Response(303, location='/monitoring/alert-investigations/' + record['investigation_id'] + ('?include_synthetic=yes' if synthetic else ''))
        if path == '/monitoring/semantic-assessments':
            if not form.keys() <= {'csrf', 'request_id', 'window_id'}:
                raise EvidenceError('invalid_form')
            record = self.semantic_alerts.detect(identifier(one(form, 'window_id')), self.actor, request_id=request_id)
            return Response(303, location='/monitoring/semantic-assessments/' + record['assessment_id'])
        if path == '/monitoring/assessments':
            if not form.keys() <= {'csrf', 'request_id', 'detection_window_id', 'baseline_window_id'}:
                raise EvidenceError('invalid_form')
            record = self.alerts.detect(identifier(one(form, 'detection_window_id')), identifier(one(form, 'baseline_window_id')) if one(form, 'baseline_window_id') else None, self.actor, request_id=request_id)
            return Response(303, location='/monitoring/assessments/' + record['assessment_id'])
        match = re.fullmatch(r'/monitoring/windows/([^/]+)/promote', path)
        if match:
            if not form.keys() <= {'csrf', 'request_id', 'selected'}:
                raise EvidenceError('invalid_form')
            record = self.promotions.promote(identifier(match[1]), tuple(form.get('selected', [])), self.actor, request_id=request_id)
            return Response(303, location='/monitoring/promotions/' + record['promotion_id'])
        match = re.fullmatch(r'/monitoring/topics/([a-z0-9_-]+)/poll', path)
        if match:
            if not form.keys() <= {'csrf', 'window_end'}:
                raise EvidenceError('invalid_form')
            result = self.recent.poll(match[1], one(form, 'window_end'), self.actor)
            return Response(303, location='/monitoring/windows/' + result['window_id'])
        match = re.fullmatch(r'/monitoring/topics/([a-z0-9_-]+)', path)
        if path == '/monitoring/topics' or match:
            if not form.keys() <= {'csrf', 'topic_key', 'settings', 'request_id', 'expected_version'}:
                raise EvidenceError('invalid_form')
            key = one(form, 'topic_key')
            if match and key != match[1]:
                raise EvidenceError('invalid_monitoring_topic_key')
            self.recent.configure(key, json.loads(one(form, 'settings')), self.actor, expected_version=int(one(form, 'expected_version')), request_id=request_id)
            return Response(303, location='/monitoring/topics/' + key)
        if path == "/schedules":
            if not form.keys() <= {"csrf", "expected_version", "timezone", "daily_at", "lookback_days", "daily_allowance", "keywords", "execution_mode"}:
                raise EvidenceError("invalid_form")
            document = {'timezone': one(form, 'timezone'), 'daily_at': one(form, 'daily_at'),
                        'lookback_days': int(one(form, 'lookback_days')), 'daily_allowance': int(one(form, 'daily_allowance')),
                        'keywords': json.loads(one(form, 'keywords'))}
            mode = one(form, 'execution_mode') or 'offline'
            if mode not in {'offline', 'live'}:
                raise EvidenceError('invalid_live_schedule_activation')
            self.schedules.configure(document, self.actor, expected_version=int(one(form, 'expected_version')), live=mode == 'live')
            return Response(303, location='/schedules')
        if path == "/schedules/tick":
            if not form.keys() <= {"csrf"}:
                raise EvidenceError("invalid_form")
            self.schedules.tick(self.actor)
            return Response(303, location='/schedules')
        match = re.fullmatch(r"/inbox/([^/]+)/regenerate", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "brief_id", "interpretation_id", "expected_brief_version", "expected_shortlist_version"}:
                raise EvidenceError("invalid_form")
            event_id = identifier(match[1])
            saved = self.recommendations.regenerate(event_id, self.actor, producer=self.worker,
                brief_id=identifier(one(form, "brief_id")), request_id=request_id,
                expected_brief_version=int(one(form, "expected_brief_version")),
                expected_shortlist_version=int(one(form, "expected_shortlist_version")),
                interpretation_id=identifier(one(form, "interpretation_id")) if one(form, "interpretation_id") else None)
            return Response(303, location=f"/shortlists/{saved['shortlist_id']}" if saved.get('shortlist_id') else f"/inbox/{event_id}/regenerate")
        if path == "/proposals":
            if not form.keys() <= {"csrf", "request_id", "purpose", "intent", "subject_ids", "search_queries", "published_from", "published_before", "profile_url", "profile_native_id"}:
                raise EvidenceError("invalid_form")
            proposal = EnrichmentProposal(one(form, "purpose"), one(form, "intent"),
                tuple(v.strip() for v in one(form, "subject_ids").splitlines() if v.strip()),
                tuple(v.strip() for v in one(form, "search_queries").splitlines() if v.strip()),
                one(form, "published_from") or None, one(form, "published_before") or None,
                ProfileSupplement(one(form, "profile_url"), one(form, "profile_native_id"))
                if one(form, "profile_url") or one(form, "profile_native_id") else None)
            saved = self.tasks.save_proposal(proposal, self.actor, request_id=request_id)
            return Response(303, location=f"/proposals/{saved['proposal_id']}")
        match = re.fullmatch(r"/proposals/([^/]+)/approve", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "scope_digest", "reviewed"}:
                raise EvidenceError("invalid_form")
            if one(form, "reviewed") != "yes":
                raise EvidenceError("proposal_human_approval_required")
            proposal_id = identifier(match[1])
            approval = self.tasks.approve_proposal(proposal_id, self.actor, scope_digest=one(form, "scope_digest"), request_id=request_id)
            submitted = self.tasks.submit_approved(proposal_id, self.actor, approval_id=approval['approval_id'],
                scope_digest=one(form, "scope_digest"), request_id=request_id)
            return Response(303, location=f"/tasks/{submitted['task_id']}")
        match = re.fullmatch(r"/campaigns/([^/]+)/tasks", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "brief_id", "purpose"}:
                raise EvidenceError("invalid_form")
            submitted = self.tasks.submit_campaign(identifier(match[1]), self.actor, brief_id=identifier(one(form, "brief_id")),
                                                    purpose=one(form, "purpose"), request_id=request_id)
            return Response(303, location=f"/tasks/{submitted['task_id']}")
        match = re.fullmatch(r"/knowledge/answers/([^/]+)/enrichments", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "intent", "subject_ids", "search_query", "published_from", "published_before", "include_synthetic"} or one(form, "include_synthetic") not in {"", "yes"}:
                raise EvidenceError("invalid_form")
            synthetic = one(form, "include_synthetic") == "yes"
            saved = self.enrichment.propose(identifier(match[1]), self.actor, request_id=request_id,
                intent=one(form, "intent"), subject_ids=tuple(v.strip() for v in one(form, "subject_ids").splitlines() if v.strip()),
                search_query=one(form, "search_query"), published_from=one(form, "published_from"), published_before=one(form, "published_before"), include_synthetic=synthetic)
            suffix = "?include_synthetic=yes" if synthetic else ""
            return Response(303, location=f"/assistant-enrichments/{saved['journey_id']}{suffix}")
        match = re.fullmatch(r"/assistant-enrichments/([^/]+)/approve", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "scope_digest", "reviewed", "include_synthetic"} or one(form, "include_synthetic") not in {"", "yes"}:
                raise EvidenceError("invalid_form")
            if one(form, "reviewed") != "yes":
                raise EvidenceError("proposal_human_approval_required")
            synthetic = one(form, "include_synthetic") == "yes"
            saved = self.enrichment.approve(identifier(match[1]), self.actor, scope_digest=one(form, "scope_digest"), request_id=request_id, include_synthetic=synthetic)
            suffix = "?include_synthetic=yes" if synthetic else ""
            return Response(303, location=f"/assistant-enrichments/{saved['journey_id']}{suffix}")
        if path == "/knowledge/questions":
            if not form.keys() <= {"csrf", "request_id", "question", "text", "include_synthetic"} or one(form, "include_synthetic") not in {"", "yes"}:
                raise EvidenceError("invalid_form")
            include_synthetic = one(form, "include_synthetic") == "yes"
            answer = self.assistant.ask(one(form, "question"), self.actor, request_id=request_id,
                scope=QueryScope(text=one(form, "text"), limit=20, max_age_seconds=2592000), include_synthetic=include_synthetic)
            suffix = "?include_synthetic=yes" if include_synthetic else ""
            return Response(303, location=f"/knowledge/answers/{answer['answer_id']}{suffix}")
        if path == "/knowledge/graph":
            synthetic = one(form, 'include_synthetic') == 'yes'
            result = self.graph.search(graph_views.scope_from_form(form), self.actor, request_id=request_id, include_synthetic=synthetic)
            suffix = '?include_synthetic=yes' if synthetic else ''
            return Response(303, location=f"/knowledge/graph/{result['search_id']}{suffix}")
        if path == "/knowledge/search":
            include_synthetic = one(form, "include_synthetic") == "yes"
            result = self.queries.search(query_views.scope_from_form(form), self.actor, request_id=request_id, include_synthetic=include_synthetic)
            suffix = "?include_synthetic=yes" if include_synthetic else ""
            return Response(303, location=f"/knowledge/results/{result['result_id']}{suffix}")
        if path == "/investigations" or re.fullmatch(r"/investigations/[^/]+/scopes", path):
            scope = monitoring_views.scope_from_form(form)
            if path == "/investigations":
                result = self.monitoring.start(scope, self.actor, request_id=request_id)
                investigation_id = result["investigation_id"]
            else:
                investigation_id = identifier(path.split("/")[2])
                self.monitoring.revise_scope(investigation_id, scope, self.actor, expected_version=int(one(form, "expected_version")), request_id=request_id)
            return Response(303, location=f"/investigations/{investigation_id}")
        match = re.fullmatch(r"/investigations/([^/]+)/insights", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "scope_id", "dataset_id", "expected_version"}:
                raise EvidenceError("invalid_form")
            investigation_id, scope_id = identifier(match[1]), identifier(one(form, "scope_id"))
            investigation = self.monitoring.read_investigation(investigation_id, self.actor)
            scope = next((s for s in investigation["scopes"] if s["id"] == scope_id), None)
            if scope is None:
                raise EvidenceError("investigation_scope_not_found")
            run = self.knowledge.prepare(one(form, "dataset_id"), scope["document"]["catalog_id"], self.worker, request_id=f"monitoring:{request_id}")
            prepared = self.monitoring.prepare_insight(investigation_id, scope_id, run["run_id"], self.worker,
                                                       expected_version=int(one(form, "expected_version")), request_id=request_id)
            return Response(303, location=f"/insights/{prepared['insight_id']}")
        match = re.fullmatch(r"/campaigns/([^/]+)/(plans|notes)", path)
        if match:
            campaign_id, shortlist_id = identifier(match[1]), identifier(one(form, "shortlist_id"))
            context = {"csrf", "request_id", "expected_version", "shortlist_id", "brief_id"}
            if match[2] == "plans":
                if not form.keys() <= context | MeasurementPlan.__dataclass_fields__.keys():
                    raise EvidenceError("invalid_form")
                fields = {key: one(form, key).strip() or None for key in MeasurementPlan.__dataclass_fields__ if key not in {"product_ids", "gaps"}}
                fields.update(product_ids=[s.strip() for s in one(form, "product_ids").split(",") if s.strip()],
                              gaps=[s.strip() for s in one(form, "gaps").splitlines() if s.strip()])
                self.planning.save_plan(campaign_id, identifier(one(form, "brief_id")), shortlist_id, MeasurementPlan.from_document(fields), self.actor,
                                        expected_version=int(one(form, "expected_version")), request_id=request_id)
            else:
                if not form.keys() <= context | {"text"}:
                    raise EvidenceError("invalid_form")
                self.planning.add_note(campaign_id, shortlist_id, DecisionNote(one(form, "text")), self.actor,
                                       expected_version=int(one(form, "expected_version")), request_id=request_id)
            return Response(303, location=f"/campaigns/{campaign_id}/planning")
        if path == "/campaigns":
            created = self.campaigns.start(brief_from_form(form), self.actor, request_id=request_id)
            return Response(303, location=f"/campaigns/{created['campaign_id']}")
        match = re.fullmatch(r"/campaigns/([^/]+)/briefs", path)
        if match:
            campaign_id = identifier(match[1])
            self.campaigns.revise_brief(campaign_id, brief_from_form(form), self.actor,
                                        expected_version=int(one(form, "expected_version")), request_id=request_id)
            return Response(303, location=f"/campaigns/{campaign_id}")
        match = re.fullmatch(r"/campaigns/([^/]+)/interpretations", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "brief_id", "expected_version"}:
                raise EvidenceError("invalid_form")
            campaign_id = identifier(match[1])
            self.campaigns.interpret_criteria(campaign_id, identifier(one(form, "brief_id")), self.actor,
                                              expected_version=int(one(form, "expected_version")), request_id=request_id)
            return Response(303, location=f"/campaigns/{campaign_id}")
        match = re.fullmatch(r"/campaigns/([^/]+)/(recommendations|ranked-recommendations)", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "brief_id", "interpretation_id", "expected_brief_version", "expected_shortlist_version"}:
                raise EvidenceError("invalid_form")
            saved = self.recommendations.recommend(identifier(match[1]), identifier(one(form, "brief_id")), self.worker,
                ranked=match[2] == "ranked-recommendations",
                expected_brief_version=int(one(form, "expected_brief_version")),
                expected_shortlist_version=int(one(form, "expected_shortlist_version")), request_id=request_id,
                interpretation_id=identifier(one(form, "interpretation_id")) if one(form, "interpretation_id") else None)
            return Response(303, location=f"/shortlists/{saved['shortlist_id']}" if saved.get("shortlist_id") else f"/campaigns/{match[1]}")
        match = re.fullmatch(r"/campaigns/([^/]+)/current-comparisons", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "brief_id", "interpretation_id"}:
                raise EvidenceError("invalid_form")
            prepared = self.campaigns.prepare_current_comparison(identifier(match[1]), identifier(one(form, "brief_id")),
                                                                 self.worker, request_id=request_id,
                                                                 interpretation_id=identifier(one(form, "interpretation_id")) if one(form, "interpretation_id") else None)
            return Response(303, location=f"/comparisons/{prepared['comparison_id']}")
        match = re.fullmatch(r"/campaigns/([^/]+)/comparisons", path)
        if match:
            if not form.keys() <= {"csrf", "request_id", "brief_id", "dataset_id", "interpretation_id"}:
                raise EvidenceError("invalid_form")
            campaign_id = identifier(match[1])
            campaign, _ = self._campaign(campaign_id)
            brief_id = identifier(one(form, "brief_id"))
            brief = next((b for b in campaign["briefs"] if b["id"] == brief_id), None)
            if brief is None:
                raise EvidenceError("campaign_brief_not_found")
            run = self.knowledge.prepare(one(form, "dataset_id"), brief["document"]["catalog_id"], self.worker,
                                         request_id=f"review:{request_id}")
            prepared = self.campaigns.prepare_comparison(campaign_id, brief_id, run["run_id"], self.worker, request_id=request_id,
                                                         interpretation_id=identifier(one(form, "interpretation_id")) if one(form, "interpretation_id") else None)
            return Response(303, location=f"/comparisons/{prepared['comparison_id']}")
        match = re.fullmatch(r"/comparisons/([^/]+)/shortlists", path)
        if match:
            action = one(form, "action")
            if action not in {"draft", "confirm"}:
                raise EvidenceError("invalid_form")
            if action == "confirm" and one(form, "reviewed") != "yes":
                raise EvidenceError("human_review_acknowledgement_required")
            result = self.campaigns.save_shortlist(identifier(match[1]), selections_from_form(form), self.actor,
                                                    confirmed=action == "confirm", expected_version=int(one(form, "expected_version")),
                                                    request_id=request_id,
                                                    source_shortlist_id=identifier(one(form, 'source_shortlist_id')) if one(form, 'source_shortlist_id') else None)
            return Response(303, location=f"/shortlists/{result['shortlist_id']}")
        raise EvidenceError("record_not_found")
