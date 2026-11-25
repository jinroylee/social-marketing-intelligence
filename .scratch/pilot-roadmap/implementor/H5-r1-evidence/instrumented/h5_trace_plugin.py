"""Diagnostic only: per worker, record the start and end of each test and whether a report is a connection reset."""
import json, os, time
DIRECTORY = os.environ.get('H5_TRACE_DIRECTORY')
def _write(kind, nodeid, **extra):
    if DIRECTORY:
        worker = os.environ.get('PYTEST_XDIST_WORKER', 'controller')
        with open(os.path.join(DIRECTORY, f'trace-{worker}.jsonl'), 'a') as out:
            out.write(json.dumps({'t': time.time(), 'kind': kind, 'node': nodeid, **extra}) + '\n')
def pytest_runtest_logstart(nodeid, location):
    if os.environ.get('PYTEST_XDIST_WORKER'):
        _write('start', nodeid)
def pytest_runtest_logfinish(nodeid, location):
    if os.environ.get('PYTEST_XDIST_WORKER'):
        _write('end', nodeid)
def pytest_runtest_logreport(report):
    if os.environ.get('PYTEST_XDIST_WORKER') and report.outcome != 'passed':
        _write('report', report.nodeid, when=report.when, outcome=report.outcome,
               reset='server closed the connection unexpectedly' in str(report.longrepr or ''))
