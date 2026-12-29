"""Transient environment resolution, separate from pure settings and owner composition."""

import re

from smi_campaigns.responses import endpoint_text
from smi_ingestion.evidence import EvidenceError

from .settings import ConfigurationError, PilotConfig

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


def model_settings(config: PilotConfig, environ) -> tuple[dict[str, str], dict[str, ConfigurationError]]:
    """Read the variables that `[routes.model]` names: the values by `model` and `endpoint`, and the errors by variable name.

    The model comes before the endpoint. No error holds the value. The check for a declared secret comes before the
    check of the form, so that a credential in the wrong variable gets the reason that says so.
    """
    values: dict[str, str] = {}
    errors: dict[str, ConfigurationError] = {}
    references = config.model_references
    if references is None:
        return values, errors
    secrets = [environ.get(name) for name in (config.database_url_env, *(route.credential_env for _, route in config.routes)) if name is not None]
    for key, name in (('model', references.model_env), ('endpoint', references.endpoint_env)):
        if name is None or name in errors:
            continue
        value = environ.get(name)
        if not isinstance(value, str) or not value:
            errors[name] = ConfigurationError('missing_model_setting', name)
        elif any(secret and secret in value for secret in secrets):
            errors[name] = ConfigurationError('secret_in_model_setting', name)
        elif key == 'model':
            if re.fullmatch(r'[!-~]{1,200}', value):
                values[key] = value
            else:
                errors[name] = ConfigurationError('invalid_model_name', name)
        else:
            try:
                values[key] = endpoint_text(value)
            except EvidenceError:
                errors[name] = ConfigurationError('invalid_model_endpoint', name)
    return values, errors


def resolve_model(config: PilotConfig, environ) -> PilotConfig:
    """Resolve the model references one time, also for a disabled route; the first error stops the start."""
    if config.model_references is None:
        return config
    values, errors = model_settings(config, environ)
    if errors:
        raise next(iter(errors.values()))
    return config.with_model_settings(**values)
