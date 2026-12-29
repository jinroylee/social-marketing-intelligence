"""Pytest plugin: the third runtime process that a test starts makes its first tick 3 s late. No repository file changes."""
import os

import pytest


@pytest.fixture(autouse=True)
def _late_third(monkeypatch):
    import test_runtime_process as owner
    original, calls = owner.spawn, []

    def spawn(*args, **kwargs):
        calls.append(1)
        if len(calls) == 3:
            os.environ['G1_LATE_FIRST_TICK'] = '3'
        try:
            return original(*args, **kwargs)
        finally:
            os.environ.pop('G1_LATE_FIRST_TICK', None)
    monkeypatch.setattr(owner, 'spawn', spawn)
    yield
    print(f'\nlate_third: {len(calls)} runtimes started, the first tick of number 3 was 3 s late')
