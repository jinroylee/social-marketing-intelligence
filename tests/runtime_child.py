"""Child process for S09 real-process tests: run `smi-runtime` with trusted Python test seams.

argv[1] is a JSON spec: `argv` (smi-runtime arguments), optional `phase`/`action`/`marker`
(a worker `before_commit` hook that kills, hangs or sleeps once at that phase), optional
`http_log` and `http_reply` (a simulated HTTPS boundary that records each request), and
optional `result` (a file that receives the command's return code).
No credential, trust store or real network endpoint is used.
"""

import io
import json
import os
from pathlib import Path
import signal
import sys
import time

spec = json.loads(sys.argv[1])

if spec.get('http_log'):
    from urllib.request import OpenerDirector

    def send(opener, request, data=None, timeout=None):
        with open(spec['http_log'], 'a') as log:
            log.write(json.dumps({'method': request.get_method(), 'url': request.full_url}) + '\n')
        status, body = spec['http_reply']
        response = io.BytesIO(json.dumps(body).encode())
        response.status, response.headers = status, {}
        return response
    OpenerDirector.open = send


def before_commit(phase):
    marker = spec.get('marker')
    if phase != spec.get('phase') or marker is None or Path(marker).exists():
        return
    Path(marker).write_text(str(os.getpid()))
    action = spec.get('action')
    if action == 'kill':
        os.kill(os.getpid(), signal.SIGKILL)
        # Delivery is asynchronous: never return into the transaction, or it could commit first.
        while True:
            time.sleep(1)
    elif action == 'hang':
        time.sleep(600)
    elif action == 'sleep':
        time.sleep(spec.get('seconds', 2))


class _Composition:
    def __init__(self, composed):
        self._composed = composed

    def __getattr__(self, name):
        return getattr(self._composed, name)

    def runtime(self, **options):
        runtime = self._composed.runtime(**options)
        factory = runtime.worker_factory

        def observed():
            worker = factory()
            worker.before_commit = before_commit
            return worker
        runtime.worker_factory = observed
        return runtime


def compose(config, *, dsn=None):
    from smi_review.configuration import compose as real
    return _Composition(real(config, dsn=dsn))


def child():
    """Run the command; record its return code in `spec['result']` (this file never exits the process itself)."""
    from smi_runtime.cli import main
    code = main(spec['argv'], compose=compose)
    if spec.get('result'):
        Path(spec['result']).write_text(str(code))
    return code


if __name__ == '__main__':
    child()
