"""Diagnostic only: record each test report's wall time, worker, outcome and whether it is a connection reset."""
import json, os, time
PATH = os.environ.get('H5_DIAG_EVENTS')
def pytest_runtest_logreport(report):
    if PATH and (report.when == 'call' or report.outcome != 'passed'):
        text = str(report.longrepr) if report.longrepr else ''
        with open(PATH, 'a') as out:
            out.write(json.dumps({'t': time.time(), 'worker': os.environ.get('PYTEST_XDIST_WORKER'), 'when': report.when,
                                  'outcome': report.outcome, 'reset': 'server closed the connection unexpectedly' in text,
                                  'node': report.nodeid}) + '\n')
