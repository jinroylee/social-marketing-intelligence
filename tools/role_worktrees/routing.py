"""Exact non-secret handoff facts for coordinator-owned herdr callers."""

from pathlib import Path
import re

from .model import Refused


def handoff(status,dispatch_id):
    """Resolve one generation/dispatch without routing a terminal or reading input content."""
    if not isinstance(dispatch_id,str) or re.fullmatch('[A-Za-z0-9_-]{1,64}',dispatch_id) is None:
        raise Refused(2,'invalid_input')
    if not status.get('ready') or not status.get('present'):
        raise Refused(1,'absent')
    directory=Path(status['paths']['outputs'])/'dispatches'/dispatch_id
    return {'schema_version':1,'role':status['role'],'generation':status['generation'],
        'dispatch_id':dispatch_id,'source':status['paths']['source'],
        'request':str(directory/'request.txt'),'result':str(directory/'result.md'),
        'terminal':status['terminal'],'database_label':status['label'],
        'credential_env':status['credential_env'],'lease':status['lease'],'inputs':status['inputs'],
        'profile':status['profile'],
        'activation_required':True}


def matches(route, completion):
    """Match explicit role/generation/dispatch facts, never a retained result filename alone."""
    keys=('role','generation','dispatch_id')
    return isinstance(completion,dict) and all(completion.get(key)==route[key] for key in keys)
