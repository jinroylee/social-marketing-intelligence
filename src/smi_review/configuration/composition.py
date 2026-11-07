"""One trusted composition graph for review, explicit workers and CLI operations."""

from dataclasses import dataclass, field
from functools import cached_property
import os

import psycopg
from psycopg.conninfo import conninfo_to_dict

from smi_campaigns.responses import ResponsesHTTPTransport
from smi_ingestion.adapters.registry import AdapterRegistry, default_registry
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError, EvidenceStore
from smi_ingestion.runner import IngestionRunner
from smi_monitoring.polling import LiveXConfig, RecentPolling
from smi_monitoring.recent import OfflineXRoute
from smi_tasks import LiveDiscoveryConfig, OfflineTaskWorker

from ..app import ReviewApp
from .settings import ConfigurationError, PilotConfig
from .simulation import FixtureResponsesTransport
from .credentials import LOCAL_DATABASE_URL, resolve_secrets
from .readiness import readiness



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


def compose(config: PilotConfig, *, environ=None, dsn=None, legacy_profile_credentials=False) -> PilotComposition:
    """Resolve credentials and construct owners without migration, admission or execution."""
    environ = os.environ if environ is None else environ
    secrets = resolve_secrets(config, environ)
    url = dsn if dsn is not None else secrets.get(config.database_url_env, LOCAL_DATABASE_URL)
    try:
        conninfo_to_dict(url)
    except (psycopg.Error, ValueError):
        raise ConfigurationError('invalid_database_configuration', 'database') from None
    db = Database(url, config.database_schema)
    model = config.route('model')
    route = config.model_route if model.enabled else None
    transport, credential = None, None
    if route:
        if model.mode == 'simulated':
            transport = FixtureResponsesTransport(route, config.simulation_criteria)
            credential = 'local-fixture-no-provider-credential'
        else:
            credential = secrets.get(model.credential_env)
            transport = ResponsesHTTPTransport(enabled=True)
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
        recent_x_route=OfflineXRoute(x.fixture) if x.enabled and x.mode == 'simulated' else None,
        monitoring_operator=config.monitoring_operator, monitoring_threshold=config.volume_threshold,
        monitoring_controversy_threshold=config.controversy_threshold,
        model_route=route, model_transport=transport, model_credential=credential,
        default_catalog_id=config.catalog_id, topic_defaults=dict(config.topic_defaults), semantic_model_enabled=model.mode != 'simulated', display_max_age_seconds=config.display_max_age_seconds,
        revalidation_interval_seconds=config.revalidation_interval_seconds)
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
    return composed
