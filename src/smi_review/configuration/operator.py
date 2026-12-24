"""Explicit local operator controls over the composed accounting and polling owners."""

import argparse
import json
import uuid

import psycopg

from smi_ingestion.evidence import EvidenceError

from .entrypoints import PilotArgumentParser, effective_config
from .settings import ConfigurationError
from .composition import PilotComposition, compose
from smi_costs import codes as cost_codes
# The shared scope selection lives outside this package, so `ReviewApp` reaches it without the parser (contract I10);
# this module names it for the CLI.
from ..spending_scopes import CostDefinitionRefusal, apply_cost_definition
from smi_monitoring.polling import codes as polling_codes
from smi_monitoring.recent import codes as recent_codes


COMMANDS = frozenset({
    'configure-cost-scope', 'bind-cost-route', 'set-cost-ceiling', 'read-allowance',
    'activate-x-topic', 'deactivate-x-topic', 'run-x-due', 'expire-conversations',
})
MAX_EXPIRY_LIMIT = 10_000

# Only installed contracts supply diagnostic vocabulary. Owner exception text is never output.
REASONS = frozenset({
    cost_codes.COST_SCOPE_CONFLICT, cost_codes.COST_SCOPE_NOT_FOUND, cost_codes.COST_ROUTE_CONFLICT,
    cost_codes.UNSUPPORTED_COST_ROUTE_CONTRACT, cost_codes.INVALID_COST_DECIMAL, cost_codes.INVALID_COST_TIME,
    cost_codes.COST_SCOPE_NOT_METERED, cost_codes.COST_CEILING_SCOPE_MISMATCH, cost_codes.INVALID_COST_PAUSE,
    cost_codes.COST_CONTROL_MISSING, cost_codes.COST_SCOPE_PAUSED, cost_codes.COST_COVERAGE_UNAVAILABLE,
    cost_codes.COST_ALLOWANCE_EXHAUSTED, cost_codes.COST_ACCOUNTING_PERIOD_INACTIVE, cost_codes.COST_MEASUREMENT_BASIS_MISMATCH,
    cost_codes.COST_ADMISSION_CONFLICT, cost_codes.COST_OPERATION_ALREADY_EXECUTED, cost_codes.COST_OPERATION_IN_FLIGHT_OR_UNCERTAIN,
    polling_codes.MONITORING_POLL_ACTIVATION_CONFLICT, recent_codes.MONITORING_TOPIC_VERSION_CONFLICT,
    polling_codes.MONITORING_POLL_ALREADY_ACTIVE, polling_codes.MONITORING_POLL_ACTIVATION_LIMIT,
    polling_codes.MONITORING_POLL_REACTIVATION_REQUIRED, polling_codes.MONITORING_POLL_AUTHORITY_CHANGED,
    polling_codes.MONITORING_POLL_OCCURRENCE_LIMIT, polling_codes.MONITORING_POLL_SESSION_LOST,
    polling_codes.MONITORING_POLL_WORKER_REQUIRED, recent_codes.MONITORING_OPERATOR_REQUIRED,
    recent_codes.MONITORING_TOPIC_NOT_FOUND, recent_codes.MONITORING_SOURCE_POLICY_NOT_FOUND,
    recent_codes.INVALID_RECENT_X_VERSION, recent_codes.INVALID_RECENT_X_WINDOW, recent_codes.RECENT_X_TIMEZONE_REQUIRED,
    recent_codes.RECENT_X_WINDOW_LIMIT, recent_codes.RECENT_X_OBSERVATION_LIMIT, recent_codes.RECENT_X_CAPTURE_CONFLICT, recent_codes.INVALID_RECENT_X_REQUEST, recent_codes.INVALID_RECENT_X_TIME,
    recent_codes.RECENT_X_COLLECTION_NOT_PERMITTED, polling_codes.LIVE_X_LITERAL_QUERY_REQUIRED,
    polling_codes.LIVE_X_RECENT_TIME_LIMIT, polling_codes.LIVE_X_INDEXING_DELAY, polling_codes.LIVE_X_REQUEST_BYTE_LIMIT,
    polling_codes.LIVE_X_DISABLED, polling_codes.LIVE_X_OPERATION_AUTHORIZATION_REQUIRED,
    polling_codes.LIVE_X_SOURCE_USE_AUTHORIZATION_REQUIRED, polling_codes.LIVE_X_CREDENTIALS_REQUIRED,
    polling_codes.INVALID_LIVE_X_CREDENTIAL, polling_codes.LIVE_X_COST_CONFIGURATION_REQUIRED,
    polling_codes.LIVE_X_SOURCE_COOLDOWN, polling_codes.LIVE_X_RESPONSE_UNAVAILABLE, polling_codes.LIVE_X_TRANSPORT_UNCERTAIN,
    polling_codes.LIVE_X_INVALID_JSON, polling_codes.LIVE_X_SAVE_DEADLINE,
    polling_codes.LIVE_X_RESPONSE_BYTE_LIMIT, polling_codes.LIVE_X_PENDING_OR_HTTP_UNCERTAIN, polling_codes.LIVE_X_PARTIAL_ERROR,
    polling_codes.LIVE_X_RESPONSE_RECORD_LIMIT, polling_codes.LIVE_X_INVALID_PAGINATION, polling_codes.LIVE_X_INVALID_IDENTITY,
    polling_codes.LIVE_X_INVALID_METRICS, polling_codes.LIVE_X_ELAPSED_LIMIT, polling_codes.LIVE_X_INVALID_BODY, polling_codes.LIVE_X_UNAVAILABLE,
    recent_codes.INVALID_RECENT_X_RECORD, recent_codes.INVALID_RECENT_X_CAPTURE_ID, recent_codes.INVALID_RECENT_X_NATIVE_ID,
    recent_codes.INVALID_RECENT_X_TEXT, recent_codes.INVALID_RECENT_X_METRICS,
})
ALLOWANCE_FIELDS = frozenset({
    'currency', 'period_start', 'period_end', 'classification', 'ceiling_amount',
    'paused', 'actual_amount', 'outstanding_amount', 'declared_commitment_amount',
    'available_amount', 'over_ceiling_amount', 'enforced_monetary_control',
})
STATUSES = frozenset({polling_codes.ACTIVATED, polling_codes.DUPLICATE, polling_codes.DEACTIVATED, polling_codes.NOT_DUE, polling_codes.BUSY,
                      polling_codes.WAITING, polling_codes.COLLECTED, polling_codes.UNCERTAIN, polling_codes.DISCARDED, polling_codes.OWNERSHIP_LOST})


def safe_reason(code: object) -> str:
    """Preserve installed fixed reasons and discard arbitrary owner text."""
    return code if isinstance(code, str) and code in REASONS else 'operator_command_failed'


class OperatorArgumentParser(PilotArgumentParser):
    """Keep accepted CLI syntax while preventing argparse from echoing submitted values."""

    def error(self, message):
        print(json.dumps({'status': 'failed', 'code': 'invalid_arguments'}))
        raise SystemExit(2)


def expiry_limit(raw: str) -> int:
    """A decimal integer from 1 to 10,000 (``--limit`` of ``expire-conversations``); argparse reports any other value."""
    if not raw.isascii() or not raw.isdecimal() or len(raw) > 5 or not 1 <= int(raw) <= MAX_EXPIRY_LIMIT:
        raise argparse.ArgumentTypeError('invalid limit')
    return int(raw)


def add_commands(commands) -> None:
    """Register the eight explicit controls without identity or implicit defaults."""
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
    # No abbreviation: `--lim 5` is refused, so a typing error cannot select an unintended bound (S15 E28).
    expiry = commands.add_parser('expire-conversations', help='Remove expired conversations, drafts and turn questions', allow_abbrev=False)
    expiry.add_argument('--limit', type=expiry_limit, default=None)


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
            try:
                return apply_cost_definition(self.composed.config, app.costs, app.actor, args.section)
            except CostDefinitionRefusal as refusal:
                raise ConfigurationError(refusal.reason) from None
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
        if args.command == 'expire-conversations':
            counts = app.conversations.expire(limit=args.limit)
            return {'status': 'expired', 'conversations': counts['conversations'], 'drafts': counts['drafts'], 'answers': counts['answers']}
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
        code = 2 if status == polling_codes.UNCERTAIN else 1 if status in {'failed', polling_codes.DISCARDED, polling_codes.OWNERSHIP_LOST} else 0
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
