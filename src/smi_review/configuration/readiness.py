"""Safe local prerequisite reads. Nothing here probes a provider or grants authority."""

from datetime import datetime, timezone
from decimal import Decimal
import os

import psycopg

from smi_campaigns.responses import DEFAULT_ENDPOINT
from smi_costs import UsageAccounting
from smi_ingestion.db import Database
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_knowledge import KnowledgeStore
from smi_runtime import codes as runtime_codes
from smi_tasks.supplementation import SupplementationPolicy, is_installed, planned_records

from .credentials import LOCAL_DATABASE_URL, read_references, resolve_model, secret_errors


SOURCE_CONTRACTS = {
    'x_recent': ('x-recent-search', 'x', 'recent-search', 'declared-post-bound'),
    'brightdata_keyword': ('brightdata-tiktok-keyword', 'brightdata', 'tiktok-keyword', 'declared-record-bound'),
    'brightdata_profile': ('brightdata-tiktok-profile', 'brightdata', 'tiktok-keyword', 'declared-record-bound'),
}


def installed_policy(config) -> SupplementationPolicy | None:
    """The configured detail policy when its version, field and route can run, else None."""
    policy = config.offline_route.supplementation if config.offline_route is not None else None
    return policy if policy is not None and is_installed(policy.version, policy.field, policy.route) else None


def model_settings(config, errors) -> dict:
    """The model name, the endpoint and the mark of a configuration with the model settings; a value whose reference is in `errors` is null."""
    references, route = config.model_references, config.model_route
    model = route if route is not None and references.model_env not in errors else None
    endpoint = config.model_endpoint if references.endpoint_env not in errors else None
    return {'model': model.model if model else None, 'endpoint': endpoint,
            'endpoint_default': None if endpoint is None else endpoint == DEFAULT_ENDPOINT,
            'model_contract': (model.model_contract or 'verified') if model else None}


def readiness(config, *, environ=None, database=None):
    """Return only mode, installed state, digest and fixed prerequisite diagnostics.

    This works before startup and never resolves source responses, changes business
    state, or asserts live acceptance. Credentials and owner receipts stay private.
    """
    environ = read_references(config, os.environ if environ is None else environ)
    errors = secret_errors(config, environ)
    references = config.model_references
    names = [] if references is None else [name for name in (references.model_env, references.endpoint_env) if name is not None]
    resolved = resolve_model(config, environ, errors)
    # The digest of a reference that is not resolved stays the digest of the file.
    if not any(name in errors for name in names):
        config = resolved
    database_reason = None
    if config.database_url_env in errors and database is None:
        database_reason = 'database_configuration_unavailable'
    url = database.dsn if database else (environ.get(config.database_url_env, LOCAL_DATABASE_URL) if config.database_url_env else LOCAL_DATABASE_URL)
    try:
        from psycopg.conninfo import make_conninfo
        db = Database(make_conninfo(url, connect_timeout=3), database.schema if database else config.database_schema)
    except (ValueError, psycopg.Error):
        db = None
        database_reason = 'invalid_database_configuration'
    actor = ActorContext(config.workspace_id, config.actor_id, 'human')
    costs = UsageAccounting(db, config.workspace_id)
    catalog_reason = None
    if database_reason:
        catalog_reason = database_reason
    elif config.catalog_id:
        try:
            KnowledgeStore(db, config.workspace_id).catalog(config.catalog_id, actor)
        except EvidenceError:
            catalog_reason = 'catalog_not_registered'
        except (psycopg.Error, ValueError):
            catalog_reason = 'database_unavailable_or_unmigrated'
    else:
        catalog_reason = 'catalog_not_bound'
    rows = {}
    for name, setting in config.routes:
        missing = []
        for reference in (config.database_url_env, setting.credential_env, *(names if name == 'model' else ())):
            if reference in errors:
                missing.append(str(errors[reference]))
        if database_reason and setting.enabled:
            missing.append(database_reason)
        installed = True  # Each route has a transport since S29. The state set keeps `uninstalled` for a route that has none.
        if name == 'model' and setting.enabled:
            missing.extend([catalog_reason] if catalog_reason else [])
            if config.model_route is None:
                missing.append('model_contract_required')
        if name == 'brightdata_keyword' and setting.enabled and setting.mode == 'simulated' and config.offline_route is None:
            missing.append('offline_keyword_fixture_required')
        if name == 'email' and setting.enabled:
            if config.notification_channel is None:
                missing.append('email_configuration_required')
            if setting.scope_id is not None:
                missing.append('email_cost_accounting_uninstalled')
        if setting.enabled and setting.mode == 'provider':
            for key, reason in (('credential_env', 'credential_reference_required'),
                                ('operation_authorized', 'operation_authorization_required'),
                                ('source_use_authorized', 'source_use_authorization_required')):
                if (name == 'model' and key != 'credential_env') or (name == 'email' and key == 'source_use_authorized'):
                    continue
                if not getattr(setting, key):
                    missing.append(reason)
        if setting.enabled and name != 'email' and not database_reason:
            try:
                scope_id = config.model_route.scope_id if name == 'model' and config.model_route else setting.scope_id
                control = policy = None
                if name in SOURCE_CONTRACTS and setting.mode == 'provider':
                    adapter, provider, service, unit = SOURCE_CONTRACTS[name]
                    policy = installed_policy(config) if name == 'brightdata_profile' else None
                    adapter = policy.route if policy else adapter
                    control = costs.route_control(adapter, actor)
                    if control is None:
                        missing.append('cost_route_binding_missing')
                    elif scope_id and control['scope_id'] != scope_id:
                        missing.append('cost_route_binding_mismatch')
                    scope_id = scope_id or (control['scope_id'] if control else None)
                if name == 'model' or setting.mode == 'provider':
                    if scope_id is None:
                        missing.append('cost_scope_missing')
                    else:
                        scope = costs.scope(scope_id, actor)
                        expected = 'provider_reported' if setting.mode == 'provider' else 'synthetic'
                        if scope['classification'] != 'metered' or scope.get('measurement_basis', 'synthetic') != expected:
                            missing.append('cost_scope_basis_mismatch')
                        if name == 'model':
                            if scope['unit'] != 'weighted_token' or scope['rate_version'] != config.model_route.rate_version:
                                missing.append('cost_scope_contract_mismatch')
                            if setting.mode == 'provider' and (scope['provider'], scope['service']) != ('openai', 'responses'):
                                missing.append('cost_scope_contract_mismatch')
                        elif (scope['provider'], scope['service'], scope['unit']) != (provider, service, unit):
                            missing.append('cost_scope_contract_mismatch')
                        allowance = costs.allowance(scope_id, actor)
                        if allowance['blocked_reason']:
                            missing.append(allowance['blocked_reason'])
                        if allowance['available_amount'] is not None and scope.get('unit_rate') is not None:
                            units = config.model_route.max_units() if name == 'model' else control['max_units'] if control else None
                            if control and policy:
                                # The binding holds the largest request; the plan commits only the records that it can ask for.
                                units = planned_records(policy.field, config.offline_route.limits.max_records) if policy.field == 'post_history' else 1
                            if units is not None and Decimal(allowance['available_amount']) < Decimal(units) * Decimal(scope['unit_rate']):
                                missing.append('cost_allowance_exhausted')
                        now = datetime.now(timezone.utc)
                        if not datetime.fromisoformat(scope['period_start']) <= now < datetime.fromisoformat(scope['period_end']):
                            missing.append('cost_period_inactive')
                        if name == 'brightdata_profile' and control:
                            primary = costs.route_control('brightdata-tiktok-keyword', actor)
                            if not primary or primary['scope_id'] != control['scope_id']:
                                missing.append('shared_cost_configuration_required')
            except EvidenceError:
                missing.append('cost_scope_missing')
            except (psycopg.Error, ValueError):
                missing.append('database_unavailable_or_unmigrated')
        rows[name] = {'mode': setting.mode, 'enabled': setting.enabled, 'installed': installed,
            'state': 'disabled' if not setting.enabled else 'uninstalled' if not installed else 'blocked' if missing else 'local_prerequisites_satisfied',
            'missing_prerequisites': sorted(set(missing)),
            'live_acceptance': 'unverified' if setting.mode == 'provider' else 'not_applicable'}
        if name == 'model' and references is not None:
            rows[name] |= model_settings(resolved, errors)
        if name in ('x_recent', 'brightdata_keyword'):
            rows[name]['recorded_authority'] = 'required_per_topic_or_schedule_and_task'
        if name == 'model' and setting.mode == 'simulated':
            rows[name]['unsupported_capabilities'] = ['semantic_detection', 'language_understanding', 'recommendation_quality']
    return {'configuration_digest': config.digest, 'routes': rows, 'runtime': runtime_readiness(config)}


def runtime_readiness(config):
    """Project the configured runtime without claiming live readiness or reading the database."""
    if config.runtime is None:
        return {'installed': True, 'state': runtime_codes.READINESS_BLOCKED, 'missing_prerequisites': ['runtime']}
    return {'installed': True, 'state': runtime_codes.READINESS_CONFIGURED, 'automation_id': config.runtime.automation_id,
            'components': list(config.runtime.components), 'restart_policy': config.runtime.restart_policy}
