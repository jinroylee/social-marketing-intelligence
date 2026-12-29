"""Strict local TOML boundary. Loading never reads secrets, a database or a source."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
from pathlib import Path
import re
import tomllib
from typing import Any

from smi_assistant.conversations import ConversationSettings
from smi_costs import CostScope
from smi_campaigns import Criterion
from smi_campaigns.responses import DEFAULT_ENDPOINT, ResponsesRoute
from smi_ingestion.contracts import RunLimits
from smi_ingestion.evidence import EvidenceError
from smi_monitoring.alerts import VolumeThreshold
from smi_monitoring.engagement import EngagementDefinition
from smi_monitoring.engagement import codes as engagement_codes
from smi_monitoring.engagement.method import DEFINITION_FIELDS, invalid_field
from smi_monitoring.semantic import ControversyThreshold
from smi_monitoring.semantic.shift import SemanticShiftDefinition
from smi_monitoring.semantic.shift import codes as shift_codes
from smi_monitoring.semantic.shift.method import DEFINITION_BOUNDS
from smi_ingestion.adapters import capabilities
from smi_notifications.contracts import EMAIL_KEYS, InvalidChannel, channel_document
from smi_tasks import OfflineRoute
from smi_tasks.discovery import SelectionPolicy
from smi_tasks.supplementation import SupplementationPolicy
from smi_runtime import codes as runtime_codes
from smi_runtime.settings import BACKOFF_LIMITS, MAINTENANCE_LIMITS, TICK_LIMITS, MaintenanceBounds, RuntimeSettings, TickBounds


class ConfigurationError(ValueError):
    """A fixed reason and validated field name, without raw input or secrets."""

    def __init__(self, code: str, prerequisite: str = 'configuration'):
        self.code, self.prerequisite = code, prerequisite
        super().__init__(f'{code}:{prerequisite}')


def table(value, allowed, name):
    if not isinstance(value, dict):
        raise ConfigurationError('invalid_table', name)
    if set(value) - set(allowed):
        raise ConfigurationError('unknown_key', name)
    return value


def text(value, name, *, optional=False):
    if optional and value is None:
        return None
    if not isinstance(value, str) or not value.strip() or not 1 <= len(value) <= 200 or any(ord(c) < 32 for c in value):
        raise ConfigurationError('invalid_text', name)
    return value


def path_text(value, name, *, optional=False):
    """Validate a filesystem path without applying short-label length bounds."""
    if optional and value is None:
        return None
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ConfigurationError('invalid_text', name)
    return value


def integer(value, name, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ConfigurationError('invalid_bound', name)
    return value


def boolean(value, name):
    if type(value) is not bool:
        raise ConfigurationError('invalid_boolean', name)
    return value


def reference(value, name):
    if value is None:
        return None
    if not isinstance(value, str) or re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,127}', value) is None:
        raise ConfigurationError('invalid_secret_reference', name)
    return value


def _selection(value):
    """Parse ``[offline.selection]``: all seven keys, closed values, no defaults."""
    try:
        if not isinstance(value, dict) or set(value) != set(SelectionPolicy.__dataclass_fields__):
            raise EvidenceError('invalid_selection_policy')
        policy = SelectionPolicy(**value)
        policy.validate()
    except (EvidenceError, TypeError, ValueError):
        raise ConfigurationError('invalid_selection_policy', 'offline.selection') from None
    return policy


def _registry(value):
    """Check the optional expected capability registry version; absent means no check."""
    sources = table(value, ('capability_registry',), 'sources')
    if 'capability_registry' not in sources:
        return None
    if sources['capability_registry'] != capabilities.REGISTRY_VERSION or type(sources['capability_registry']) is not str:
        raise ConfigurationError('capability_registry_mismatch', 'sources.capability_registry')
    return sources['capability_registry']


def _offline_document(route):
    """Digest input of the offline route; an unset selection keeps the pre-S11 document."""
    if route is None:
        return None
    document = asdict(route)
    document.pop('selection')
    return document


def owner_validation(call, name):
    try:
        return call()
    except (EvidenceError, ValueError, TypeError, KeyError):
        raise ConfigurationError('invalid_owner_configuration', name) from None


@dataclass(frozen=True)
class RouteSettings:
    """Declared classification and independent process gates, never recorded authority."""

    mode: str = 'simulated'
    enabled: bool = False
    credential_env: str | None = None
    scope_id: str | None = None
    operation_authorized: bool = False
    source_use_authorized: bool = False
    fixture: Path | None = field(default=None, repr=False)

    @classmethod
    def parse(cls, value, name, base):
        doc = table(value, cls.__dataclass_fields__, name)
        mode = doc.get('mode', 'simulated')
        if mode not in ('simulated', 'provider'):
            raise ConfigurationError('invalid_mode', name)
        gates = {k: boolean(doc.get(k, False), name + '.' + k)
                 for k in ('enabled', 'operation_authorized', 'source_use_authorized')}
        fixture = path_text(doc.get('fixture'), name + '.fixture', optional=True)
        if fixture is not None and mode != 'simulated':
            raise ConfigurationError('incompatible_fixture', name)
        return cls(mode, credential_env=reference(doc.get('credential_env'), name + '.credential_env'),
                   scope_id=text(doc.get('scope_id'), name + '.scope_id', optional=True),
                   fixture=(base / fixture).resolve() if fixture else None, **gates)


@dataclass(frozen=True)
class ModelReferences:
    """The environment variables that `[routes.model]` names for the model and the endpoint; at least one is not null."""

    model_env: str | None = None
    endpoint_env: str | None = None


def _model_references(route: dict) -> ModelReferences | None:
    """Take the two model references out of the `[routes.model]` table; null when the file has neither."""
    names = {key: reference(route.pop(key), 'routes.model.' + key) for key in ('model_env', 'endpoint_env') if key in route}
    return ModelReferences(**names) if any(names.values()) else None


def _model_route(contract, mode: str, model_env: str | None) -> ResponsesRoute:
    """Parse `[routes.model.contract]`. With `model_env` the table has no model name, and the route has an empty name until the start."""
    where = 'routes.model.contract'
    values = dict(table(contract, set(ResponsesRoute.__dataclass_fields__) - {'execution_mode', 'endpoint', 'model_contract'}, where))
    if model_env is not None:
        if {'model', 'model_version', 'model_contract_version'} & set(values):
            raise ConfigurationError('incompatible_model_source', 'routes.model')
        values.update(model='', model_version='')
    if 'model_contract_version' in values:
        text(values['model_contract_version'], where + '.model_contract_version')
    route = owner_validation(lambda: ResponsesRoute(**values, execution_mode=mode), where)
    # Each name in the name form is permitted, so any name proves the bounds of the table.
    owner_validation(lambda: (route if model_env is None else route.with_model('any')).document(), where)
    return route


def _engagement(value):
    """Parse `[monitoring.engagement]` (S23 AC1) into the engagement definition; no key has a default.

    The keys are the definition fields except `platform`, which is always `x`. The first field in definition
    order that is missing, has a wrong type or is outside its set names the error; when every field is valid,
    the first extra key in sorted order (`platform` included) names it. The value rule is the owner's
    `invalid_field`, not a copy.
    """
    if not isinstance(value, dict):
        raise ConfigurationError('invalid_table', 'monitoring.engagement')
    first = invalid_field({**value, 'platform': 'x'})
    if first is None:
        extra = sorted(set(value) - (set(DEFINITION_FIELDS) - {'platform'}))
        first = extra[0] if extra else None
    if first is not None:
        raise ConfigurationError(engagement_codes.INVALID_ENGAGEMENT_DEFINITION, 'monitoring.engagement.' + first)
    return EngagementDefinition(platform='x', **value)


def _semantic_shift(value):
    """Parse `[monitoring.semantic_shift]` (S24 AC1) into the shift definition; no key has a default.

    The keys are exactly the four definition fields. The first field in field order that is missing,
    is not an integer (a bool included) or is outside its bound of the owner table `DEFINITION_BOUNDS`
    names the error; when every field is valid, the first extra key in sorted order names it.
    """
    if not isinstance(value, dict):
        raise ConfigurationError('invalid_table', 'monitoring.semantic_shift')
    bad = [name for name, (low, high) in DEFINITION_BOUNDS.items()
           if name not in value or type(value[name]) is not int or not low <= value[name] <= high]
    bad += sorted(set(value) - set(DEFINITION_BOUNDS))
    if bad:
        raise ConfigurationError(shift_codes.INVALID_SEMANTIC_SHIFT_DEFINITION, 'monitoring.semantic_shift.' + bad[0])
    return SemanticShiftDefinition(**value)


def _conversations(document):
    """Validate the optional `[conversations]` table (S15 AC2); every key is required and has no default."""
    section = table(document, ('enabled', 'retention_days', 'draft_retention_days', 'max_context_turns', 'max_context_bytes'), 'conversations')
    enabled = boolean(section.get('enabled'), 'conversations.enabled')
    retention = integer(section.get('retention_days'), 'conversations.retention_days', 1, 3650)
    draft = integer(section.get('draft_retention_days'), 'conversations.draft_retention_days', 1, retention)
    turns = integer(section.get('max_context_turns'), 'conversations.max_context_turns', 0, 10)
    size = integer(section.get('max_context_bytes'), 'conversations.max_context_bytes', 0, 16_384)
    return ConversationSettings(enabled, retention, draft, turns, size)


def _notifications(document, mode):
    """Parse `[notifications]` (S29 AC4) into the channel document; None without the table `[notifications.email]`.

    Each of the 15 keys is required. The rules and the order of the first failure belong to the notification owner. No error
    holds a value or an unknown key.
    """
    section = table(document, ('email',), 'notifications')
    if 'email' not in section:
        return None
    email = table(section['email'], EMAIL_KEYS, 'notifications.email')
    try:
        return channel_document(email, mode)
    except InvalidChannel as error:
        raise ConfigurationError(error.code, 'notifications.email.' + error.key) from None


def _runtime(document, actor):
    """Validate the optional `[runtime]` table; every key is required and has no default."""
    section = table(document, ('automation_id', 'components', 'restart_policy', 'max_backoff_seconds', 'tick', 'maintenance'), 'runtime')
    automation = text(section.get('automation_id'), 'runtime.automation_id')
    if automation == actor:
        # The configured human holds the schedule and monitoring operator roles.
        raise ConfigurationError(runtime_codes.INVALID_RUNTIME_ACTOR, 'runtime.automation_id')
    components = section.get('components')
    if not isinstance(components, list) or not components or any(not isinstance(name, str) for name in components):
        raise ConfigurationError(runtime_codes.INVALID_RUNTIME_COMPONENTS, 'runtime.components')
    if any(name not in runtime_codes.COMPONENTS for name in components):
        raise ConfigurationError(runtime_codes.RUNTIME_COMPONENT_UNINSTALLED, 'runtime.components')
    if len(set(components)) != len(components):
        raise ConfigurationError(runtime_codes.INVALID_RUNTIME_COMPONENTS, 'runtime.components')
    policy = section.get('restart_policy')
    if not isinstance(policy, str) or policy not in runtime_codes.RESTART_POLICIES:
        raise ConfigurationError('invalid_text', 'runtime.restart_policy')
    backoff = integer(section.get('max_backoff_seconds'), 'runtime.max_backoff_seconds', *BACKOFF_LIMITS)
    if 'tick' not in section:
        raise ConfigurationError('invalid_table', 'runtime.tick')
    tick = table(section['tick'], tuple(TICK_LIMITS), 'runtime.tick')
    bounds = TickBounds(**{name: integer(tick.get(name), 'runtime.tick.' + name, *limits) for name, limits in TICK_LIMITS.items()})
    if ('maintenance' in section) != (runtime_codes.MAINTENANCE in components):
        raise ConfigurationError(runtime_codes.INVALID_RUNTIME_COMPONENTS, 'runtime.maintenance')
    maintenance = None
    if 'maintenance' in section:
        values = table(section['maintenance'], tuple(MAINTENANCE_LIMITS), 'runtime.maintenance')
        maintenance = MaintenanceBounds(**{name: integer(values.get(name), 'runtime.maintenance.' + name, *limits)
                                           for name, limits in MAINTENANCE_LIMITS.items()})
    return RuntimeSettings(automation, tuple(components), policy, backoff, bounds, maintenance)


@dataclass(frozen=True, repr=False)
class PilotConfig:
    """Validated immutable configuration. Its repr exposes only the non-secret digest."""

    digest: str
    actor_id: str
    workspace_id: str
    database_url_env: str | None
    database_schema: str | None
    evidence_dir: Path
    port: int
    display_max_age_seconds: int
    revalidation_interval_seconds: int
    schedule_operator: bool
    monitoring_operator: bool
    catalog_id: str | None
    routes: tuple[tuple[str, RouteSettings], ...]
    cost_scopes: tuple[tuple[str, CostScope], ...]
    model_route: ResponsesRoute | None
    simulation_criteria: tuple[str, ...]
    offline_route: OfflineRoute | None
    limits: RunLimits
    volume_threshold: VolumeThreshold | None
    controversy_threshold: ControversyThreshold | None
    topic_defaults: tuple[tuple[str, int], ...]
    runtime_interval_seconds: int
    _document: str
    _base: Path
    _database_identity: tuple[tuple[str, str], ...] = ()
    runtime: RuntimeSettings | None = None
    conversations: ConversationSettings | None = None
    spending_operator: bool = False
    engagement_definition: EngagementDefinition | None = None
    semantic_shift_definition: SemanticShiftDefinition | None = None
    notification_channel: dict[str, Any] | None = None
    notification_operator: bool = False
    model_references: ModelReferences | None = None
    # The endpoint text after `with_model_settings`; null before it and for a file with no model reference.
    model_endpoint: str | None = None

    def __repr__(self):
        return f'PilotConfig(digest={self.digest!r})'

    def route(self, name: str) -> RouteSettings:
        """Return a known route's immutable declared settings."""
        return dict(self.routes)[name]

    @classmethod
    def load(cls, path: Path | str) -> PilotConfig:
        """Read at most 64 KiB of UTF-8 TOML; reject unknown keys and invalid owner bounds."""
        try:
            path = Path(path)
            with path.open('rb') as source:
                raw = source.read(65537)
        except (OSError, UnicodeError):
            raise ConfigurationError('configuration_unreadable') from None
        if len(raw) > 65536:
            raise ConfigurationError('configuration_too_large')
        try:
            doc = tomllib.loads(raw.decode('utf-8'))
        except (ValueError, RecursionError):
            raise ConfigurationError('configuration_unreadable') from None
        return cls.from_document(doc, base=path.resolve().parent)

    @classmethod
    def from_document(cls, document: dict, *, base: Path | None = None) -> PilotConfig:
        """Validate the same effective contract for files and legacy CLI adapters."""
        doc = table(document, ('version', 'local', 'database', 'review', 'routes', 'offline', 'monitoring', 'defaults', 'cost_scopes', 'runtime', 'sources', 'conversations', 'notifications'), 'configuration')
        if type(doc.get('version')) is not int or doc['version'] != 1:
            raise ConfigurationError('unsupported_version')
        base = (base or Path.cwd()).resolve()
        local = table(doc.get('local', {}), ('actor_id', 'workspace_id', 'evidence_dir', 'catalog_id'), 'local')
        actor = text(local.get('actor_id', 'local-marketer'), 'local.actor_id')
        workspace = text(local.get('workspace_id', 'local'), 'local.workspace_id')
        catalog = text(local.get('catalog_id'), 'local.catalog_id', optional=True)
        evidence = path_text(local.get('evidence_dir', '.evidence'), 'local.evidence_dir')
        database = table(doc.get('database', {}), ('url_env', 'schema'), 'database')
        env = reference(database.get('url_env'), 'database.url_env')
        schema = text(database.get('schema'), 'database.schema', optional=True)
        review = table(doc.get('review', {}), ('port', 'schedule_operator', 'monitoring_operator', 'spending_operator', 'notification_operator', 'display_max_age_seconds', 'revalidation_interval_seconds'), 'review')
        port = integer(review.get('port', 8765), 'review.port', 0, 65535)
        display_age = integer(review.get('display_max_age_seconds', 30), 'review.display_max_age_seconds', 1, 300)
        revalidation = integer(review.get('revalidation_interval_seconds', 15), 'review.revalidation_interval_seconds', 1, 300)
        if revalidation > display_age:
            raise ConfigurationError('invalid_freshness_bounds', 'review')
        schedule = boolean(review.get('schedule_operator', False), 'review.schedule_operator')
        monitoring = boolean(review.get('monitoring_operator', False), 'review.monitoring_operator')
        spending = boolean(review.get('spending_operator', False), 'review.spending_operator')
        notifying = boolean(review.get('notification_operator', False), 'review.notification_operator')
        routes = table(doc.get('routes', {}), ('model', 'x_recent', 'brightdata_keyword', 'brightdata_profile', 'email'), 'routes')
        parsed = []
        model_route: Any = None
        references: ModelReferences | None = None
        criteria: tuple[str, ...] = ()
        for name in ('model', 'x_recent', 'brightdata_keyword', 'brightdata_profile', 'email'):
            route_doc = dict(table(routes.get(name, {}), (*RouteSettings.__dataclass_fields__, *ModelReferences.__dataclass_fields__, 'contract', 'criteria') if name == 'model' else RouteSettings.__dataclass_fields__, 'routes.' + name))
            contract = route_doc.pop('contract', None) if name == 'model' else None
            supplied = route_doc.pop('criteria', []) if name == 'model' else []
            if name == 'model':
                references = _model_references(route_doc)
            setting = RouteSettings.parse(route_doc, 'routes.' + name, base)
            if name == 'model':
                if references is not None and setting.mode != 'provider':
                    raise ConfigurationError('incompatible_simulation', 'routes.model')
                model_env = references.model_env if references else None
                if contract is not None:
                    model_route = _model_route(contract, setting.mode, model_env)
                    if setting.scope_id is not None and setting.scope_id != model_route.scope_id:
                        raise ConfigurationError('incompatible_scope', 'routes.model')
                if (setting.enabled or model_env is not None) and model_route is None:
                    raise ConfigurationError('model_contract_required', 'routes.model')
                if not isinstance(supplied, list) or len(supplied) > 20:
                    raise ConfigurationError('invalid_simulation_criteria', 'routes.model')
                ids = []
                for criterion in supplied:
                    table(criterion, Criterion.__dataclass_fields__, 'routes.model.criteria')
                    if set(criterion) != set(Criterion.__dataclass_fields__):
                        raise ConfigurationError('invalid_simulation_criteria', 'routes.model')
                    owner_validation(lambda: Criterion(**criterion).validate(), 'routes.model.criteria')
                    ids.append(criterion['id'])
                if len(set(ids)) != len(ids):
                    raise ConfigurationError('invalid_simulation_criteria', 'routes.model')
                criteria = tuple(json.dumps(c, sort_keys=True) for c in supplied)
                if setting.enabled and setting.mode == 'simulated' and (model_route.model != 'pilot-fixture-responses-v1' or model_route.model_version != 'pilot-fixture-v1' or not criteria):
                    raise ConfigurationError('simulation_fixture_required', 'routes.model')
                if setting.mode == 'provider' and criteria:
                    raise ConfigurationError('incompatible_simulation', 'routes.model')
            if name == 'brightdata_profile' and setting.enabled and setting.mode == 'simulated':
                raise ConfigurationError('simulated_route_uninstalled', 'routes.brightdata_profile')
            if name in ('model', 'brightdata_keyword', 'brightdata_profile') and setting.fixture:
                raise ConfigurationError('unsupported_fixture', 'routes.' + name)
            if name == 'x_recent' and setting.enabled and setting.mode == 'simulated' and setting.fixture is None:
                raise ConfigurationError('fixture_required', 'routes.x_recent')
            parsed.append((name, setting))
        for key, variable in asdict(references).items() if references else ():
            if variable is not None and variable in {env, *(setting.credential_env for _, setting in parsed)}:
                raise ConfigurationError('secret_in_model_setting', 'routes.model.' + key)
        scopes = []
        definitions = doc.get('cost_scopes', {})
        if not isinstance(definitions, dict):
            raise ConfigurationError('invalid_table', 'cost_scopes')
        for name, definition in sorted(definitions.items()):
            text(name, 'cost_scopes')
            definition = table(definition, CostScope.__dataclass_fields__, 'cost_scopes')
            for key, value in definition.items():
                if key != 'unit_rate':
                    text(value, 'cost_scopes')
            scope = owner_validation(lambda: CostScope(**definition), 'cost_scopes')
            canonical_scope = owner_validation(scope.document, 'cost_scopes')
            scopes.append((name, CostScope(**{k: v for k, v in canonical_scope.items() if k != 'synthetic'})))
        offline = table(doc.get('offline', {}), ('manifest', 'version', 'limits', 'supplementation', 'selection'), 'offline')
        bounds = table(offline.get('limits', {}), RunLimits.__dataclass_fields__, 'offline.limits')
        supplied_limits = {k: integer(v, 'offline.limits.' + k, 1, 2**63 - 1) for k, v in bounds.items()}
        limits = RunLimits(**supplied_limits)
        owner_validation(limits.validate, 'offline.limits')
        supplementation = offline.get('supplementation')
        policy = None
        if supplementation is not None:
            policy = owner_validation(lambda: SupplementationPolicy(**table(supplementation, SupplementationPolicy.__dataclass_fields__, 'offline.supplementation')), 'offline.supplementation')
            owner_validation(policy.validate, 'offline.supplementation')
        manifest = path_text(offline.get('manifest'), 'offline.manifest', optional=True)
        route_version = text(offline.get('version', 'offline-fixture-v1'), 'offline.version')
        selection = _selection(offline['selection']) if 'selection' in offline else None
        offline_route = OfflineRoute((base / manifest).resolve(), route_version, supplementation=policy, selection=selection) if manifest else None
        if offline_route:
            offline_route = replace(offline_route, limits=replace(offline_route.limits, **supplied_limits))
            owner_validation(offline_route.validate, 'offline')
        thresholds = table(doc.get('monitoring', {}), ('volume', 'controversy', 'engagement', 'semantic_shift'), 'monitoring')
        volume, controversy = None, None
        if 'volume' in thresholds:
            volume = owner_validation(lambda: VolumeThreshold(**table(thresholds['volume'], VolumeThreshold.__dataclass_fields__, 'monitoring.volume')), 'monitoring.volume')
        if 'controversy' in thresholds:
            controversy = owner_validation(lambda: ControversyThreshold(**table(thresholds['controversy'], ControversyThreshold.__dataclass_fields__, 'monitoring.controversy')), 'monitoring.controversy')
        engagement = _engagement(thresholds['engagement']) if 'engagement' in thresholds else None
        semantic_shift = _semantic_shift(thresholds['semantic_shift']) if 'semantic_shift' in thresholds else None
        defaults = table(doc.get('defaults', {}), ('topic_cadence_minutes', 'topic_window_minutes', 'topic_max_records', 'topic_retention_hours', 'runtime_interval_seconds'), 'defaults')
        topic = tuple((k, integer(defaults.get('topic_' + k, default), 'defaults.topic_' + k, 1, cap)) for k, default, cap in (
            ('cadence_minutes', 60, 1440), ('window_minutes', 120, 10080), ('max_records', 50, 100), ('retention_hours', 24, 720)))
        interval = integer(defaults.get('runtime_interval_seconds', 60), 'defaults.runtime_interval_seconds', 1, 3600)
        runtime = _runtime(doc['runtime'], actor) if 'runtime' in doc else None
        if runtime is not None and runtime_codes.ENGAGEMENT in runtime.components and engagement is None:
            # S23 AC8: the engagement component needs the configured definition.
            raise ConfigurationError(engagement_codes.ENGAGEMENT_DEFINITION_UNCONFIGURED, 'runtime.components')
        conversations = _conversations(doc['conversations']) if 'conversations' in doc else None
        channel = _notifications(doc['notifications'], dict(parsed)['email'].mode) if 'notifications' in doc else None
        canonical = json.dumps(doc, sort_keys=True, separators=(',', ':'))
        effective = {'actor': actor, 'workspace': workspace, 'database_url_env': env, 'schema': schema,
            'catalog': catalog, 'evidence_dir': str((base / evidence).resolve()), 'port': port,
            'schedule_operator': schedule, 'monitoring_operator': monitoring,
            'display_max_age_seconds': display_age, 'revalidation_interval_seconds': revalidation,
            'routes': {name: asdict(setting) for name, setting in parsed},
            'cost_scopes': {name: scope.document() for name, scope in scopes},
            'model': model_route.configuration() if model_route else None, 'criteria': criteria,
            'offline': _offline_document(offline_route), 'limits': asdict(limits),
            'volume': asdict(volume) if volume else None, 'controversy': asdict(controversy) if controversy else None,
            'topic_defaults': topic, 'runtime_interval_seconds': interval, 'version': 1,
            'runtime': runtime.document() if runtime else None}
        if selection is not None:
            effective['selection'] = selection.document()
        registry = _registry(doc['sources']) if 'sources' in doc else None
        if registry is not None:
            effective['sources'] = {'capability_registry': registry}
        if conversations is not None:
            effective['conversations'] = conversations.document()
        if spending:
            # S26 AC8: the key joins the digest only when true, so a file without it keeps its digest.
            effective['spending_operator'] = True
        if engagement is not None:
            # S23 AC1 (G36): the key joins the digest only with the table, so a file without it keeps its digest.
            effective['engagement'] = asdict(engagement)
        if semantic_shift is not None:
            # S24 AC1: the key joins the digest only with the table, so a file without it keeps its digest.
            effective['semantic_shift'] = asdict(semantic_shift)
        if channel is not None:
            # S29 AC4: the key joins the digest only with the table, so a file without it keeps its digest.
            effective['notifications'] = channel
        if notifying:
            # S29 AC4: the key joins the digest only when true, as `spending_operator`.
            effective['notification_operator'] = True
        if references is not None:
            # M2 AC6: the names join the digest only when the file has one, so a file without them keeps its digest.
            effective['model_references'] = asdict(references)
        digest = hashlib.sha256(json.dumps(effective, sort_keys=True, default=str, separators=(',', ':')).encode()).hexdigest()
        return cls(digest, actor, workspace, env, schema, (base / evidence).resolve(), port, display_age, revalidation, schedule, monitoring, catalog,
                   tuple(parsed), tuple(scopes), model_route, criteria, offline_route, limits, volume, controversy, topic, interval, canonical, base,
                   runtime=runtime, conversations=conversations, spending_operator=spending, engagement_definition=engagement,
                   semantic_shift_definition=semantic_shift, notification_channel=channel, notification_operator=notifying, model_references=references)

    def with_model_settings(self, *, model: str | None = None, endpoint: str | None = None) -> PilotConfig:
        """The configuration with the model name and the endpoint text that the start read, and with their digest.

        A null value means that the file does not name the variable: the model of the file, or the default endpoint.
        """
        endpoint = endpoint or DEFAULT_ENDPOINT
        route = self.model_route
        if route is not None:
            route = replace(route if model is None else route.with_model(model), endpoint=None if endpoint == DEFAULT_ENDPOINT else endpoint)
        digest = hashlib.sha256(json.dumps([self.digest, {'model': model, 'endpoint': endpoint}], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        return replace(self, digest=digest, model_route=route, model_endpoint=endpoint)

    def override(self, updates: dict[str, dict], *, database_identity=()) -> PilotConfig:
        """Apply explicit CLI fields through the same validator and refresh the effective digest."""
        doc = json.loads(self._document)
        for section, values in updates.items():
            doc.setdefault(section, {}).update(values)
        result = self.from_document(doc, base=self._base)
        identity = tuple(sorted(database_identity or self._database_identity))
        digest = hashlib.sha256(json.dumps([result.digest, identity], sort_keys=True, separators=(',', ':')).encode()).hexdigest() if identity else result.digest
        return replace(result, digest=digest, _database_identity=identity)
