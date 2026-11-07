"""Transient environment resolution, separate from pure settings and owner composition."""

from .settings import ConfigurationError

LOCAL_DATABASE_URL = 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi'


def secret_errors(config, environ):
    """Name every unresolved declared reference without returning its value."""
    names = [config.database_url_env] + [route.credential_env for _, route in config.routes]
    errors = {}
    for name in names:
        if name is None:
            continue
        value = environ.get(name)
        if not isinstance(value, str) or not value:
            errors[name] = ConfigurationError('missing_secret', name)
        elif name != config.database_url_env and (len(value) > 4096 or any(not 33 <= ord(c) <= 126 for c in value)):
            errors[name] = ConfigurationError('invalid_secret', name)
    return errors


def resolve_secrets(config, environ):
    """Resolve every declared reference exactly once, including disabled routes."""
    errors = secret_errors(config, environ)
    if errors:
        raise next(iter(errors.values()))
    names = [config.database_url_env] + [route.credential_env for _, route in config.routes]
    return {name: environ[name] for name in names if name is not None}
