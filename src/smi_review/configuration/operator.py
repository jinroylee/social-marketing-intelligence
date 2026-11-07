"""Explicit local operator controls over the composed accounting and polling owners."""

import argparse
import json
import uuid

import psycopg

from smi_ingestion.evidence import EvidenceError

from .entrypoints import PilotArgumentParser, effective_config
from .settings import ConfigurationError
from .composition import PilotComposition, compose


COMMANDS = frozenset({
    'configure-cost-scope', 'bind-cost-route', 'set-cost-ceiling', 'read-allowance',
    'activate-x-topic', 'deactivate-x-topic', 'run-x-due',
})

# Only installed contracts supply diagnostic vocabulary. Owner exception text is never output.
REASONS = frozenset({
    'cost_scope_conflict', 'cost_scope_not_found', 'cost_route_conflict',
    'unsupported_cost_route_contract', 'invalid_cost_decimal', 'invalid_cost_time',
    'cost_scope_not_metered', 'cost_ceiling_scope_mismatch', 'invalid_cost_pause',
    'cost_control_missing', 'cost_scope_paused', 'cost_coverage_unavailable',
    'cost_allowance_exhausted', 'cost_accounting_period_inactive', 'cost_measurement_basis_mismatch',
    'cost_admission_conflict', 'cost_operation_already_executed', 'cost_operation_in_flight_or_uncertain',
    'monitoring_poll_activation_conflict', 'monitoring_topic_version_conflict',
    'monitoring_poll_already_active', 'monitoring_poll_activation_limit',
    'monitoring_poll_reactivation_required', 'monitoring_poll_authority_changed',
    'monitoring_poll_occurrence_limit', 'monitoring_poll_session_lost',
    'monitoring_poll_worker_required', 'monitoring_operator_required',
    'monitoring_topic_not_found', 'monitoring_source_policy_not_found',
    'invalid_recent_x_version', 'invalid_recent_x_window', 'recent_x_timezone_required',
    'recent_x_window_limit', 'recent_x_observation_limit', 'recent_x_capture_conflict', 'invalid_recent_x_request', 'invalid_recent_x_time',
    'recent_x_collection_not_permitted', 'live_x_literal_query_required',
    'live_x_recent_time_limit', 'live_x_indexing_delay', 'live_x_request_byte_limit',
    'live_x_disabled', 'live_x_operation_authorization_required',
    'live_x_source_use_authorization_required', 'live_x_credentials_required',
    'invalid_live_x_credential', 'live_x_cost_configuration_required',
    'live_x_source_cooldown', 'live_x_response_unavailable', 'live_x_transport_uncertain',
    'live_x_invalid_json', 'live_x_save_deadline',
    'live_x_response_byte_limit', 'live_x_pending_or_http_uncertain', 'live_x_partial_error',
    'live_x_response_record_limit', 'live_x_invalid_pagination', 'live_x_invalid_identity',
    'live_x_invalid_metrics', 'live_x_elapsed_limit', 'live_x_invalid_body', 'live_x_unavailable',
    'invalid_recent_x_record', 'invalid_recent_x_capture_id', 'invalid_recent_x_native_id',
    'invalid_recent_x_text', 'invalid_recent_x_metrics',
})
ALLOWANCE_FIELDS = frozenset({
    'currency', 'period_start', 'period_end', 'classification', 'ceiling_amount',
    'paused', 'actual_amount', 'outstanding_amount', 'declared_commitment_amount',
    'available_amount', 'over_ceiling_amount', 'enforced_monetary_control',
})
STATUSES = frozenset({'activated', 'duplicate', 'deactivated', 'not_due', 'busy',
                      'waiting', 'collected', 'uncertain', 'discarded', 'ownership_lost'})


def safe_reason(code: object) -> str:
    """Preserve installed fixed reasons and discard arbitrary owner text."""
    return code if isinstance(code, str) and code in REASONS else 'operator_command_failed'


class OperatorArgumentParser(PilotArgumentParser):
    """Keep accepted CLI syntax while preventing argparse from echoing submitted values."""

    def error(self, message):
        print(json.dumps({'status': 'failed', 'code': 'invalid_arguments'}))
        raise SystemExit(2)


def add_commands(commands) -> None:
    """Register the seven explicit controls without identity or implicit defaults."""
    scope = commands.add_parser('configure-cost-scope', help='Apply one named TOML cost definition')
    scope.add_argument('--section', required=True)
    binding = commands.add_parser('bind-cost-route', help='Bind an installed source adapter immutably')
    binding.add_argument('--adapter', required=True)
    binding.add_argument('--scope-id', required=True)
    binding.add_argument('--max-units', required=True)
    ceiling = commands.add_parser('set-cost-ceiling', help='Set the exact scope ceiling and pause state')
    ceiling.add_argument('--scope-id', required=True)
    for field in ('amount', 'currency', 'period-start', 'period-end'):
        ceiling.add_argument('--' + field, required=True)
    pause = ceiling.add_mutually_exclusive_group(required=True)
    pause.add_argument('--paused', dest='paused', action='store_true')
    pause.add_argument('--no-paused', dest='paused', action='store_false')
    allowance = commands.add_parser('read-allowance', help='Read current spend and unresolved commitments')
    allowance.add_argument('--scope-id', required=True)
    activate = commands.add_parser('activate-x-topic', help='Record operator authority for a configured topic revision')
    activate.add_argument('--topic-key', required=True)
    activate.add_argument('--expected-topic-version', type=int, required=True)
    activate.add_argument('--first-window-end', required=True)
    activate.add_argument('--request-id', required=True)
    deactivate = commands.add_parser('deactivate-x-topic', help='Disable future dispatch without releasing liability')
    deactivate.add_argument('--topic-key', required=True)
    due = commands.add_parser('run-x-due', help='Run one bounded automation selection pass')
    due.add_argument('--once', action='store_true', required=True)


class OperatorCommands:
    """Thin public-owner facade. Only due work uses the configured automation identity.

    Calls retain the owners' immutable retry, mutable ceiling and one-use dispatch
    semantics. Construction performs no migration, activation or accounting setup.
    """

    def __init__(self, composed: PilotComposition):
        self.composed = composed

    def execute(self, args: argparse.Namespace) -> dict:
        """Execute one parsed control and return an allowlisted source-free projection."""
        app = self.composed.app
        if args.command == 'configure-cost-scope':
            scope = dict(self.composed.config.cost_scopes).get(args.section)
            if scope is None:
                raise ConfigurationError('cost_definition_not_found')
            app.costs.configure_scope(scope, app.actor)
            return {'status': 'configured'}
        if args.command == 'bind-cost-route':
            result = app.costs.configure_route(args.adapter, args.scope_id, app.actor, max_units=args.max_units)
            return {'status': 'bound', 'max_units': result['max_units']}
        if args.command in {'set-cost-ceiling', 'read-allowance'}:
            if args.command == 'set-cost-ceiling':
                result = app.costs.configure_ceiling(args.scope_id, app.actor, amount=args.amount,
                    currency=args.currency, period_start=args.period_start, period_end=args.period_end, paused=args.paused)
            else:
                result = app.costs.allowance(args.scope_id, app.actor)
            projected = {key: result[key] for key in ALLOWANCE_FIELDS if key in result}
            projected['status'] = 'allowance'
            if result.get('blocked_reason'):
                projected['blocked_reason'] = safe_reason(result['blocked_reason'])
            return projected
        if args.command == 'activate-x-topic':
            result = app.recent_polling.activate(args.topic_key, app.actor,
                expected_topic_version=args.expected_topic_version,
                first_window_end=args.first_window_end, request_id=args.request_id)
        elif args.command == 'deactivate-x-topic':
            result = app.recent_polling.deactivate(args.topic_key, app.actor)
        elif args.command == 'run-x-due':
            result = app.recent_polling.run_due(app.worker)
        else:
            raise ValueError('unsupported operator command')
        projected = {'status': result['status'] if result.get('status') in STATUSES else 'failed'}
        if result.get('reason'):
            projected['reason'] = safe_reason(result['reason'])
        for key in ('activation_id', 'window_id', 'operation_id', 'occurrence_id'):
            if result.get(key):
                try:
                    projected[key] = str(uuid.UUID(str(result[key])))
                except ValueError:
                    pass
        return projected


def run(args: argparse.Namespace) -> int:
    """Handle configuration, database and owner failures without reflecting raw input."""
    try:
        if not args.config:
            raise ConfigurationError('configuration_required')
        if {'actor', 'workspace_id'} & args.explicit_options:
            raise ConfigurationError('identity_override_forbidden')
        config, dsn = effective_config(args)
        result = OperatorCommands(compose(config, dsn=dsn)).execute(args)
        status = result['status']
        code = 2 if status == 'uncertain' else 1 if status in {'failed', 'discarded', 'ownership_lost'} else 0
    except ConfigurationError as error:
        reason = error.code if error.code in {'configuration_required', 'identity_override_forbidden', 'cost_definition_not_found'} else 'configuration_error'
        result, code = {'status': 'failed', 'code': reason}, 1
    except EvidenceError as error:
        result, code = {'status': 'failed', 'code': safe_reason(error.code)}, 1
    except psycopg.Error:
        result, code = {'status': 'failed', 'code': 'database_error'}, 1
    except (ValueError, OSError, KeyError, TypeError):
        result, code = {'status': 'failed', 'code': 'invalid_input'}, 1
    except Exception:
        result, code = {'status': 'failed', 'code': 'operator_command_failed'}, 1
    print(json.dumps(result, sort_keys=True, default=str))
    return code
