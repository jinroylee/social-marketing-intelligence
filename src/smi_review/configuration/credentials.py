"""Transient environment resolution, separate from pure settings and owner composition."""

import re

from smi_campaigns.responses import endpoint_text
from smi_ingestion.evidence import EvidenceError

from .settings import ConfigurationError, PilotConfig

LOCAL_DATABASE_URL = 'postgresql://smi:local_only_change_me@127.0.0.1:6543/smi'


def read_references(config: PilotConfig, environ) -> dict[str, str]:
    """Look up each variable that the configuration names one time, and return the values that are present.

    `secret_errors`, `resolve_secrets` and `resolve_model` then use this copy, so the checked value is the resolved value
    also when the environment changes. The model settings of a resolved configuration are not read again.
    """
    names = [config.database_url_env, *(route.credential_env for _, route in config.routes), *(name for _, name in _unread(config))]
    values = {name: environ.get(name) for name in dict.fromkeys(names) if name is not None}
    return {name: value for name, value in values.items() if value is not None}


def secret_errors(config, environ):
    """Name every unresolved declared reference without returning its value: the secrets, then the model name and the endpoint of `[routes.model]`.

    A configuration that already holds the model settings of its start (`resolve_model`) has no error for them: its variables are not read again.
    The check for a declared secret comes before the check of the form, so that a credential in the wrong variable gets the reason that says so.
    """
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
    secrets = [environ.get(name) for name in names if name is not None]
    for key, name in _unread(config):
        value = environ.get(name)
        if not isinstance(value, str) or not value:
            errors.setdefault(name, ConfigurationError('missing_model_setting', name))
        elif any(secret and secret in value for secret in secrets):
            errors.setdefault(name, ConfigurationError('secret_in_model_setting', name))
        elif key == 'model' and not re.fullmatch(r'[!-~]{1,200}', value):
            errors.setdefault(name, ConfigurationError('invalid_model_name', name))
        elif key == 'endpoint' and _endpoint(value) is None:
            errors.setdefault(name, ConfigurationError('invalid_model_endpoint', name))
    return errors


def _unread(config: PilotConfig) -> list[tuple[str, str]]:
    """The model references that the configuration has not resolved, as `model` or `endpoint` with the variable name; the model comes first."""
    references = config.model_references
    if references is None or config.model_endpoint is not None:
        return []
    return [(key, name) for key, name in (('model', references.model_env), ('endpoint', references.endpoint_env)) if name is not None]


def _endpoint(value: str) -> str | None:
    try:
        return endpoint_text(value)
    except EvidenceError:
        return None


def resolve_secrets(config, environ):
    """Resolve every declared reference exactly once, including disabled routes; an unresolved model setting stops here too."""
    errors = secret_errors(config, environ)
    if errors:
        raise next(iter(errors.values()))
    names = [config.database_url_env] + [route.credential_env for _, route in config.routes]
    return {name: environ[name] for name in names if name is not None}


def resolve_model(config: PilotConfig, environ, errors=()) -> PilotConfig:
    """The configuration with the model settings of the environment, for the names that are not in `errors` (`secret_errors`).

    `compose` calls it after `resolve_secrets`, so each reference is valid there. A file without a model reference stays as it is.
    """
    unread = _unread(config)
    if not unread:
        return config
    values = {key: environ[name] for key, name in unread if name not in errors}
    return config.with_model_settings(model=values.get('model'), endpoint=_endpoint(values['endpoint']) if 'endpoint' in values else None)
