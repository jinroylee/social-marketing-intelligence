"""Readiness facets of the installed source routes, built from the same reader as ``/readiness``."""

from typing import Any
from collections.abc import Callable

from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.capabilities import SourceCapabilities

from .readiness import installed_policy

# Registry routes whose configuration facet is the S02 state of a pilot route entry.
S02_ROUTES = {'x-recent-search': 'x_recent', 'brightdata-tiktok-keyword': 'brightdata_keyword',
              'brightdata-tiktok-profile': 'brightdata_profile', 'brightdata-tiktok-detail': 'brightdata_profile'}
DETAIL_ROUTES = ('brightdata-tiktok-profile', 'brightdata-tiktok-detail')
MANIFEST_ROUTES = ('offline-keyword-json', 'fixture-json')


def source_facets(config, projection: dict[str, Any], switches: dict[str, bool]) -> dict[str, dict[str, Any]]:
    """Return route ID -> the five independent facets plus missing prerequisites and the manifest check.

    ``projection`` is one ``readiness(config)`` result; ``switches`` holds the trusted runtime
    switch of each S02 route. No manifest file is read: a set manifest path counts as configured,
    and the file is checked when a task is admitted. The two detail routes share one S02 route: only the route of the
    configured policy has its facets, and the other one is ``not_configured``. Without an installed policy that is the
    nickname route.
    """
    policy = installed_policy(config)
    active_detail = policy.route if policy else 'brightdata-tiktok-profile'
    facets = {}
    for item in capabilities.entries():
        route = item['route_id']
        result = {'installed': True, 'configuration': 'not_configurable', 'missing_prerequisites': [],
                  'manifest_check': 'not_applicable', 'permission': 'unrecorded', 'access': 'not_applicable',
                  'activation': 'not_applicable'}
        if route in DETAIL_ROUTES and route != active_detail:
            result.update(configuration='not_configured')
        elif route in S02_ROUTES:
            name = S02_ROUTES[route]
            row, setting = projection['routes'][name], config.route(name)
            provider = setting.mode == 'provider'
            result.update(configuration=row['state'], missing_prerequisites=list(row['missing_prerequisites']),
                          permission=('recorded' if setting.operation_authorized and setting.source_use_authorized else 'denied')
                          if provider else 'not_applicable',
                          access='unknown' if provider else 'not_applicable',
                          activation=('activated' if switches.get(name) else 'not_activated') if provider else 'not_applicable')
        elif route in MANIFEST_ROUTES:
            result.update(configuration='configured' if config.offline_route is not None else 'not_configured',
                          manifest_check='at_task_admission', permission='not_applicable')
        facets[route] = result
    return facets


def source_capabilities(config, reader: Callable[[], dict[str, Any]], switches: dict[str, bool]) -> SourceCapabilities:
    """Compose the public capability read; every read calls ``reader`` (the ``/readiness`` reader) once."""
    return SourceCapabilities(config.workspace_id, lambda: source_facets(config, reader(), switches))
