"""`smi-runtime run|tick|health --config PATH [--dsn DSN] [--schema NAME]`.

`tick` runs one finite tick, waits for the tasks it started and stops cleanly.
`run` ticks every `defaults.runtime_interval_seconds` until SIGTERM or SIGINT.
`health` prints the source-free health projection. Flags and subcommands must be
spelled exactly; argument errors exit 2 before any file or database access.
"""

from __future__ import annotations

import argparse
import json
import signal
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from psycopg.conninfo import conninfo_to_dict

from smi_ingestion.evidence import EvidenceError

from . import codes

COMMANDS = ('run', 'tick', 'health')
USAGE = 'usage: smi-runtime {run,tick,health} --config PATH [--dsn DSN] [--schema NAME]\n'


class _ArgumentError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise _ArgumentError()


def _emit(document) -> None:
    print(json.dumps(document, sort_keys=True))


def _failed(code: str) -> dict:
    return {'status': codes.STATUS_FAILED, 'code': code}


def _parse(argv):
    if not argv or argv[0] not in COMMANDS:
        raise _ArgumentError()
    parser = _Parser(prog='smi-runtime ' + argv[0], allow_abbrev=False, add_help=False)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--dsn')
    parser.add_argument('--schema')
    args = parser.parse_args(argv[1:])
    args.command = argv[0]
    if args.dsn is not None:
        try:
            conninfo_to_dict(args.dsn)
        except (ValueError, psycopg.Error):
            raise _ArgumentError() from None
    return args


def _configuration(args):
    from smi_review.configuration import PilotConfig
    config = PilotConfig.load(args.config)
    if args.schema is not None:
        config = config.override({'database': {'schema': args.schema}})
    if args.dsn is not None:
        identity = tuple((k, v) for k, v in conninfo_to_dict(args.dsn).items() if k in {'host', 'port', 'dbname', 'user', 'sslmode'})
        config = config.override({}, database_identity=identity)
    return config


def main(argv: list[str] | None = None, *, compose=None, runtime_options=None) -> int:
    """Run one command. ``compose`` and ``runtime_options`` are trusted Python seams for tests."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv in (['--help'], ['-h']):
        sys.stdout.write(USAGE)
        return 0
    try:
        args = _parse(argv)
    except _ArgumentError:
        _emit(_failed(codes.INVALID_ARGUMENTS))
        return 2
    from smi_review.configuration import ConfigurationError
    from smi_review.configuration import compose as default_compose
    compose = compose or default_compose
    try:
        config = _configuration(args)
        if args.command == 'health':
            return _health(config, compose(config, dsn=args.dsn))
        if config.runtime is None:
            _emit({'status': codes.STATUS_BLOCKED, 'code': codes.RUNTIME_UNCONFIGURED})
            return 1
        runtime = compose(config, dsn=args.dsn).runtime(**(runtime_options or {}))
        return _tick(runtime) if args.command == 'tick' else _run(runtime)
    except ConfigurationError as error:
        _emit(_failed(error.code))
        return 1
    except EvidenceError as error:
        _emit(_failed(error.code if error.code in codes.STORED_REASONS else codes.RUNTIME_COMMAND_FAILED))
        return 1
    except Exception:  # sanitized: no raw exception, DSN or source text is printed
        _emit(_failed(codes.RUNTIME_COMMAND_FAILED))
        return 1


def _health(config, composed) -> int:
    from .store import RuntimeStore
    _emit(RuntimeStore(composed.db, config.workspace_id).health(datetime.now(timezone.utc)))
    return 0


def _tick(runtime) -> int:
    with runtime:
        result = runtime.tick(runtime.actor)
        runtime.wait()
    _emit(result)
    return 0


def _run(runtime) -> int:
    stop = threading.Event()
    previous = {sig: signal.signal(sig, lambda *_: stop.set()) for sig in (signal.SIGTERM, signal.SIGINT)}
    try:
        with runtime:
            runtime.run(stop)
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
    _emit({'status': codes.STOPPED})
    return 0
