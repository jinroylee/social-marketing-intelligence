"""A real process that starts one attempt and ends at the point that its argument names (E75, E76, E211, E212). It never returns.

Arguments: the schema, the point (`prepared` or `dispatched`) and the port of a stub mail server or 0. The connection text comes
from the environment, as in `conftest.py`.
"""

import os
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from conftest import DSN
from s29_support import CREDENTIAL, delivery, run_due, trusting
from smi_ingestion.db import Database
from smi_notifications import SmtpTransport


def main(schema: str, point: str, port: str, certificate: str) -> None:
    class Stopped:
        def send(self, message, *, endpoint, credential, on_dispatch):
            if point == 'dispatched':
                if int(port):
                    # The stub receives the whole message; the process ends before it commits the result.
                    result = SmtpTransport(ssl_context=trusting(Path(certificate))).send(
                        message, endpoint=type(endpoint)('127.0.0.1', int(port), endpoint.security, endpoint.username, endpoint.timeout_seconds),
                        credential=credential, on_dispatch=on_dispatch)
                    assert result.code == 'accepted', result
                else:
                    on_dispatch()
            print('ready', flush=True)
            os.kill(os.getpid(), signal.SIGKILL)
    run_due(delivery(Database(DSN, schema), Stopped(), credential=CREDENTIAL))


main(*sys.argv[1:])
