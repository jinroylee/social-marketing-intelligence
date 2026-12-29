"""One trusted composition graph for review, explicit workers and CLI operations."""

from dataclasses import dataclass, field
from functools import cached_property
import os
from types import SimpleNamespace
from typing import Any

import psycopg
from psycopg.conninfo import conninfo_to_dict

from smi_campaigns.responses import DEFAULT_ENDPOINT, ResponsesHTTPTransport
from smi_ingestion.adapters.registry import AdapterRegistry, default_registry
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError, EvidenceStore
from smi_ingestion.runner import IngestionRunner
from smi_monitoring.polling import LiveXConfig, RecentPolling
from smi_monitoring.recent import OfflineXRoute
from smi_ingestion.evidence_sets import EvidenceSetReader
from smi_knowledge import KnowledgeStore
from smi_monitoring.alerts import PRODUCT_METHOD_VERSION, QuantitativeAlerts
from smi_monitoring import engagement as engagement_owner
from smi_monitoring.recent import RecentMonitoring
from smi_notifications import ChannelSettings, Delivery, Notifications, usable_credential
from smi_runtime import LocalRuntime
from smi_runtime import codes as runtime_codes
from smi_tasks import AcquisitionTasks, LiveDiscoveryConfig, OfflineTaskWorker, TaskAuthority
from smi_tasks.schedules import ScheduledDiscovery

from ..app import ReviewApp
from .settings import ConfigurationError, PilotConfig
from .simulation import FixtureResponsesTransport
from .credentials import LOCAL_DATABASE_URL, read_references, resolve_model, resolve_secrets
from .readiness import readiness
from .sources import source_capabilities



@dataclass(repr=False)
class PilotComposition:
    """Current public owners and immutable settings; no database or provider dispatch."""

    config: PilotConfig
    app: ReviewApp
    db: Database
    live_discovery: LiveDiscoveryConfig = field(repr=False)
    _environment: dict[str, str] = field(repr=False)
    _registry: AdapterRegistry = field(repr=False)

    @cached_property
    def evidence(self) -> EvidenceStore:
        """Materialize configured payload storage only when an evidence operation needs it."""
        return EvidenceStore(self.db, self.config.evidence_dir)

    @cached_property
    def runner(self) -> IngestionRunner:
        """Construct the ingestion graph on first explicit ingestion use."""
        return IngestionRunner(self.evidence, CanonicalWriter(self.db), self._registry)

    def task_worker(self, *, live=False):
        """Create an explicit worker. The offline entry point cannot inherit live gates."""
        return OfflineTaskWorker(self.db, self.config.evidence_dir, self.config.workspace_id,
                                 live_discovery=self.live_discovery if live else LiveDiscoveryConfig())

    def readiness(self):
        """Re-read local prerequisites without dispatch, activation or business setup."""
        return readiness(self.config, environ=self._environment, database=self.db)

    def runtime(self, *, clock=None, monotonic=None):
        """Construct the configured continuous runtime; ``runtime_unconfigured`` without `[runtime]`.

        Only the configured runtime automation gains schedule-tick, runnable-listing,
        polling-worker, volume-detection, engagement-assessment and email-sending authority,
        in these runtime owners only.
        Construction opens no connection and starts no work.
        """
        settings = self.config.runtime
        if settings is None:
            raise ConfigurationError(runtime_codes.RUNTIME_UNCONFIGURED, 'runtime')
        config, db, workspace = self.config, self.db, self.config.workspace_id
        automation = settings.automation_id
        keyword = config.route('brightdata_keyword')
        tasks = AcquisitionTasks(db, workspace, route=config.offline_route,
            live_discovery_enabled=keyword.enabled and keyword.mode == 'provider',
            authority=TaskAuthority(schedule_automations=frozenset({automation}), runtime_automations=frozenset({automation})))
        recent = RecentMonitoring(db, workspace)
        x = config.route('x_recent')
        polling = RecentPolling(recent, config=LiveXConfig(x.enabled and x.mode == 'provider', x.operation_authorized,
            x.source_use_authorized, self._environment.get(x.credential_env)), workers=frozenset({self.app.worker.actor_id, automation}))
        alerts = QuantitativeAlerts(recent, threshold=config.volume_threshold, clock=clock, automations=frozenset({automation}),
                                    method_version=PRODUCT_METHOD_VERSION)
        engagement = engagement_owner.EngagementAlerts(recent, definition=config.engagement_definition, clock=clock,
                                                       method_version=engagement_owner.PRODUCT_METHOD_VERSION, automations=frozenset({automation}))
        components = settings.components
        maintenance = runtime_codes.MAINTENANCE in components
        notifications = self._runtime_notifications(automation) if runtime_codes.NOTIFICATIONS in components else None
        return LocalRuntime(db, workspace, settings, interval_seconds=config.runtime_interval_seconds,
            configuration_digest=config.digest, tasks=tasks,
            worker_factory=lambda: OfflineTaskWorker(db, config.evidence_dir, workspace, live_discovery=self.live_discovery),
            schedule=ScheduledDiscovery(tasks, clock=clock) if runtime_codes.SCHEDULE in components else None,
            polling=polling, recent=recent, alerts=alerts, engagement=engagement,
            evidence=EvidenceStore(db, config.evidence_dir) if maintenance else None,
            knowledge=KnowledgeStore(db, workspace) if maintenance else None,
            evidence_sets=EvidenceSetReader(db, workspace) if maintenance else None,
            notifications=notifications, notification_limit=self.app.notifications.batch_size,
            clock=clock, monotonic=monotonic)

    def _runtime_notifications(self, automation: str) -> SimpleNamespace:
        """The one notification owner of the runtime: the event ports of the application, and the sender with the credential."""
        channel, authority = self.app.notifications.channel, frozenset({automation})
        owner = Notifications(self.db, self.config.workspace_id, owners=self.app.notifications.owners, channel=channel, automations=authority)
        sender = Delivery(self.db, self.config.workspace_id, channel=channel, automations=authority,
                          credential=self._environment.get(self.config.route('email').credential_env or ''))
        return SimpleNamespace(sync=owner.sync, run_due=sender.run_due, purge=owner.purge)


def _channel(config: PilotConfig, secrets) -> ChannelSettings:
    """The email channel with one boolean for its credential; the value goes to `Delivery` only."""
    email = config.route('email')
    return ChannelSettings(config.notification_channel, email.enabled, email.operation_authorized, usable_credential(secrets.get(email.credential_env or '')),
                           email.scope_id is not None)


def compose(config: PilotConfig, *, environ=None, dsn=None, legacy_profile_credentials=False) -> PilotComposition:
    """Resolve credentials and the model settings, and construct owners without migration, admission or execution."""
    environ = read_references(config, os.environ if environ is None else environ)
    secrets = resolve_secrets(config, environ)
    config = resolve_model(config, environ)
    url = dsn if dsn is not None else secrets.get(config.database_url_env, LOCAL_DATABASE_URL)
    try:
        conninfo_to_dict(url)
    except (psycopg.Error, ValueError):
        raise ConfigurationError('invalid_database_configuration', 'database') from None
    db = Database(url, config.database_schema)
    model = config.route('model')
    route = config.model_route if model.enabled else None
    transport: Any = None
    credential = None
    if route:
        if model.mode == 'simulated':
            transport = FixtureResponsesTransport(route, config.simulation_criteria)
            credential = 'local-fixture-no-provider-credential'
        else:
            credential = secrets.get(model.credential_env)
            transport = ResponsesHTTPTransport(enabled=True, endpoint=config.model_endpoint or DEFAULT_ENDPOINT)
    x = config.route('x_recent')
    keyword, profile = config.route('brightdata_keyword'), config.route('brightdata_profile')
    if keyword.enabled and keyword.mode == 'simulated':
        if config.offline_route is None:
            raise ConfigurationError('fixture_required', 'routes.brightdata_keyword')
        try:
            _, _, manifest = config.offline_route.snapshot()
        except (OSError, ValueError, EvidenceError):
            raise ConfigurationError('invalid_offline_route', 'offline') from None
        if manifest['adapter'] != 'offline-keyword-json':
            raise ConfigurationError('incompatible_route_mode', 'routes.brightdata_keyword')
    app = ReviewApp(db, config.actor_id, config.workspace_id, offline_route=config.offline_route,
        live_discovery_enabled=keyword.enabled and keyword.mode == 'provider', schedule_operator=config.schedule_operator,
        recent_x_route=OfflineXRoute(x.fixture) if x.enabled and x.mode == 'simulated' and x.fixture is not None else None,
        monitoring_operator=config.monitoring_operator, monitoring_threshold=config.volume_threshold,
        monitoring_engagement_definition=config.engagement_definition,
        monitoring_semantic_shift_definition=config.semantic_shift_definition,
        spending_operator=config.spending_operator, cost_scopes=config.cost_scopes,
        monitoring_controversy_threshold=config.controversy_threshold,
        model_route=route, model_transport=transport, model_credential=credential,
        default_catalog_id=config.catalog_id, topic_defaults=dict(config.topic_defaults), semantic_model_enabled=model.mode != 'simulated', display_max_age_seconds=config.display_max_age_seconds,
        revalidation_interval_seconds=config.revalidation_interval_seconds, conversations=config.conversations,
        runtime_interval_seconds=config.runtime_interval_seconds, notification_channel=_channel(config, secrets),
        notification_operator=config.notification_operator,
        notification_sender=config.runtime is not None and runtime_codes.NOTIFICATIONS in config.runtime.components)
    app.recent_polling = RecentPolling(app.recent, config=LiveXConfig(x.enabled and x.mode == 'provider',
        x.operation_authorized, x.source_use_authorized, secrets.get(x.credential_env)),
        workers=frozenset({app.worker.actor_id}))
    live = LiveDiscoveryConfig(keyword.enabled and keyword.mode == 'provider', keyword.operation_authorized,
        keyword.source_use_authorized, secrets.get(keyword.credential_env),
        profile.enabled and profile.mode == 'provider' and profile.operation_authorized and profile.source_use_authorized and profile.credential_env is not None,
        profile_api_key=secrets.get(profile.credential_env))
    profile_token = secrets.get(profile.credential_env) if (profile.mode == 'provider' and profile.enabled
        and profile.operation_authorized and profile.source_use_authorized) else None
    registry = default_registry() if legacy_profile_credentials else default_registry(profile_token_provider=lambda: profile_token)
    composed = PilotComposition(config, app, db, live, secrets, registry)
    app.readiness_reader = composed.readiness
    switches = {'x_recent': x.enabled and x.mode == 'provider', 'brightdata_keyword': live.enabled,
                'brightdata_profile': live.profile_supplementation_authorized}
    app.workspace.source_capabilities = source_capabilities(config, composed.readiness, switches)
    app.workspace.configuration_digest = config.digest
    return composed
