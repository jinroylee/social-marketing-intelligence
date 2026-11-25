"""Pytest plugin: one PostgreSQL database for each pytest-xdist worker (not a test module).

``pyproject.toml`` (``addopts``) and ``tools/check.py`` load it with ``-p worker_databases``, so it is
imported before ``conftest.py`` in every process. In an xdist worker it points
``SMI_TEST_DATABASE_URL`` at ``<database>_<worker id>`` before ``conftest.py`` reads the variable.
The worker creates that database when it sets up its first test (a database left over from an
interrupted run is dropped first) and drops it at session end, so a worker that receives no test
creates none. Advisory locks, ``pg_locks`` rows of that database and test schemas then belong to
one worker. Without xdist (``-n 0`` or a plain ``pytest`` call) nothing changes.

A pytest child started by a test inherits ``SMI_TEST_WORKER_DATABASE`` and keeps the inherited
worker database. When xdist distributes tests, the controller first checks that the configured
role may create databases; otherwise the run stops once with ``MESSAGE`` and never runs serially.
No connection string is printed.
"""

from __future__ import annotations

from dataclasses import dataclass
import getpass
import os

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
import pytest

DEFAULT_DSN = 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi'
VARIABLE = 'SMI_TEST_DATABASE_URL'
MARKER = 'SMI_TEST_WORKER_DATABASE'
MESSAGE = 'Test PostgreSQL cannot create worker databases; grant CREATEDB or run without xdist.'
CONNECT_SECONDS = 10


@dataclass(frozen=True)
class WorkerDatabase:
    """The configured (base) connection and the worker's own database name and connection."""

    base: str
    name: str
    dsn: str


def worker_database(environ) -> WorkerDatabase | None:
    """Return the database of the xdist worker that ``environ`` describes; None outside a worker."""
    worker = environ.get('PYTEST_XDIST_WORKER')
    if not worker or MARKER in environ:
        return None
    base = environ.get(VARIABLE, DEFAULT_DSN)
    params = conninfo_to_dict(base)
    database = params.get('dbname') or params.get('user') or getpass.getuser()
    name = f'{database}_{worker}'
    return WorkerDatabase(base, name, make_conninfo(base, dbname=name))


def role_can_create(dsn: str) -> bool:
    """Return whether the role of ``dsn`` may create databases (CREATEDB or superuser)."""
    with psycopg.connect(dsn, connect_timeout=CONNECT_SECONDS) as connection:
        row = connection.execute(
            'SELECT rolcreatedb OR rolsuper FROM pg_roles WHERE rolname = current_user').fetchone()
    return bool(row and row[0])


def _recreate(target: WorkerDatabase) -> None:
    with psycopg.connect(target.base, autocommit=True, connect_timeout=CONNECT_SECONDS) as connection:
        name = sql.Identifier(target.name)
        connection.execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(name))
        connection.execute(sql.SQL('CREATE DATABASE {}').format(name))


def _drop(target: WorkerDatabase) -> None:
    with psycopg.connect(target.base, autocommit=True, connect_timeout=CONNECT_SECONDS) as connection:
        connection.execute(sql.SQL('DROP DATABASE IF EXISTS {} WITH (FORCE)').format(sql.Identifier(target.name)))


TARGET = worker_database(os.environ)
if TARGET is not None:
    os.environ[VARIABLE] = TARGET.dsn
    os.environ[MARKER] = TARGET.name


@pytest.hookimpl(tryfirst=True)
def pytest_sessionstart(session):
    """Stop a distributed run once, before any worker starts, when worker databases cannot be created.

    xdist registers its ``dsession`` plugin during configuration and starts the workers in its own
    (``trylast``) session start, so this check runs after the first and before the second.
    """
    config = session.config
    if hasattr(config, 'workerinput') or MARKER in os.environ or not config.pluginmanager.has_plugin('dsession'):
        return
    try:
        allowed = role_can_create(os.environ.get(VARIABLE, DEFAULT_DSN))
    except (psycopg.Error, ValueError):
        # An unavailable database fails the tests themselves; the shared check's database stage reports it first.
        return
    if not allowed:
        # A usage error prints the message one time and ends the run with exit 4 before any worker starts.
        raise pytest.UsageError(MESSAGE)


@pytest.fixture(scope='session', autouse=True)
def _worker_database():
    """Create this worker's database before its first test and drop it at session end."""
    if TARGET is None:
        yield None
        return
    try:
        _recreate(TARGET)
    except psycopg.Error:
        raise RuntimeError(MESSAGE) from None
    try:
        yield TARGET.name
    finally:
        _drop(TARGET)
