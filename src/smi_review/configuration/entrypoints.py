"""Translate explicit legacy flags into the shared validated settings boundary."""

import argparse
import json
import os
from pathlib import Path

import psycopg

from psycopg.conninfo import conninfo_to_dict

from .credentials import LOCAL_DATABASE_URL
from .settings import ConfigurationError, PilotConfig


def _mark_explicit(namespace, destination):
    setattr(namespace, '_explicit_' + destination, True)


class _StoreArgument(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        setattr(namespace, self.dest, values)
        if option_string is not None:
            _mark_explicit(namespace, self.dest)


class _BooleanArgument(argparse.BooleanOptionalAction):
    def __call__(self, parser, namespace, values, option_string=None):
        super().__call__(parser, namespace, values, option_string)
        _mark_explicit(namespace, self.dest)


class PilotArgumentParser(argparse.ArgumentParser):
    """Preserve defaults and record canonical destinations for explicitly parsed options."""

    def add_argument(self, *args, **kwargs):
        if kwargs.get('action') in (None, 'store'):
            kwargs['action'] = _StoreArgument
        elif kwargs.get('action') is argparse.BooleanOptionalAction:
            kwargs['action'] = _BooleanArgument
        return super().add_argument(*args, **kwargs)

    def parse_args(self, args=None, namespace=None):
        """Collect individual markers after argparse merges global and subcommand namespaces."""
        result = super().parse_args(args, namespace)
        result.explicit_options = frozenset(key.removeprefix('_explicit_') for key in vars(result)
                                           if key.startswith('_explicit_'))
        for destination in result.explicit_options:
            delattr(result, '_explicit_' + destination)
        return result


def effective_config(args):
    """Preserve legacy defaults; only explicitly parsed destinations override a file."""
    def explicit(name):
        return name in args.explicit_options
    config = PilotConfig.load(args.config) if args.config else PilotConfig.from_document({'version': 1})
    doc = json.loads(config._document)

    def assign(section, key, value):
        doc.setdefault(section, {})[key] = value

    mappings = [('actor', 'local', 'actor_id'), ('workspace_id', 'local', 'workspace_id'),
                ('evidence_dir', 'local', 'evidence_dir'), ('schema', 'database', 'schema'),
                ('port', 'review', 'port'), ('schedule_operator', 'review', 'schedule_operator'),
                ('monitoring_operator', 'review', 'monitoring_operator'),
                ('spending_operator', 'review', 'spending_operator'),
                ('notification_operator', 'review', 'notification_operator'),
                ('offline_manifest', 'offline', 'manifest'), ('offline_route_version', 'offline', 'version')]
    for attr, section, key in mappings:
        if hasattr(args, attr) and (not args.config or explicit(attr)):
            value = getattr(args, attr)
            if value is not None:
                assign(section, key, str(value.resolve()) if isinstance(value, Path) else value)
    if hasattr(args, 'monitoring_volume_threshold') and args.monitoring_volume_threshold is not None:
        try:
            assign('monitoring', 'volume', json.loads(args.monitoring_volume_threshold))
        except (ValueError, TypeError):
            raise ConfigurationError('invalid_owner_configuration', 'monitoring.volume') from None
    if getattr(args, 'recent_x_fixture', None) is not None:
        doc.setdefault('routes', {})['x_recent'] = {'mode': 'simulated', 'enabled': True, 'fixture': str(args.recent_x_fixture.resolve())}
    for attr, key in (('enable_live_discovery', 'enabled'), ('authorize_live_operation', 'operation_authorized'), ('authorize_source_use', 'source_use_authorized')):
        if hasattr(args, attr) and explicit(attr):
            route = doc.setdefault('routes', {}).setdefault('brightdata_keyword', {})
            route[key] = getattr(args, attr)
            route.setdefault('mode', 'provider')
    if not args.config and getattr(args, 'command', None) == 'run-live-discovery-task':
        if args.enable_live_discovery and args.authorize_live_operation and args.authorize_source_use:
            if os.environ.get('BRIGHT_DATA_API_TOKEN'):
                doc.setdefault('routes', {}).setdefault('brightdata_keyword', {})['credential_env'] = 'BRIGHT_DATA_API_TOKEN'
    if getattr(args, 'command', None) == 'ingest':
        for attr in ('max_records', 'max_requests', 'max_bytes'):
            if not args.config or explicit(attr):
                doc.setdefault('offline', {}).setdefault('limits', {})[attr] = getattr(args, attr)
    keyword = config.route('brightdata_keyword')
    if getattr(args, 'command', None) == 'submit-campaign-task' and explicit('offline_manifest') and keyword.enabled and keyword.mode == 'simulated':
        # This command admits only supplied references. Its explicit manifest replaces the keyword corpus of the file, so the simulated
        # keyword route is off for this one invocation. `compose` keeps its route check for each other command.
        assign('routes', 'brightdata_keyword', {**doc['routes']['brightdata_keyword'], 'enabled': False})
    config = PilotConfig.from_document(doc, base=config._base)
    dsn = args.dsn if not args.config or explicit('dsn') else None
    if dsn is None and not args.config:
        dsn = os.environ.get('SMI_DATABASE_URL', LOCAL_DATABASE_URL)
    if dsn is not None:
        try:
            connection = conninfo_to_dict(dsn)
        except (ValueError, psycopg.Error):
            # psycopg reports raw connection input in its parse exception.
            raise ConfigurationError('invalid_database_configuration', 'database') from None
        identity = tuple((k, v) for k, v in connection.items() if k in {'host', 'port', 'dbname', 'user', 'sslmode'})
        config = config.override({}, database_identity=identity)
    if hasattr(args, 'actor'):
        args.actor = config.actor_id
    if hasattr(args, 'workspace_id'):
        args.workspace_id = config.workspace_id
    if hasattr(args, 'evidence_dir'):
        args.evidence_dir = config.evidence_dir
    if hasattr(args, 'offline_manifest'):
        args.offline_manifest = config.offline_route.manifest_path if config.offline_route else None
        args.offline_route_version = config.offline_route.version if config.offline_route else 'offline-fixture-v1'
    for attr in ('max_records', 'max_requests', 'max_bytes'):
        if hasattr(args, attr):
            setattr(args, attr, getattr(config.limits, attr))
    if hasattr(args, 'enable_live_discovery'):
        args.enable_live_discovery = config.route('brightdata_keyword').enabled and config.route('brightdata_keyword').mode == 'provider'
    return config, dsn
