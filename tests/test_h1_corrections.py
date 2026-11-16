"""Accepted H1 correction regressions over isolated Git and runner fixtures."""

import os
import subprocess
import sys

from h1_support import ROOT


def test_h1_fixtures_survive_parent_repository_baseline():
    baseline=subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
    env=dict(os.environ,SMI_CHECK_BASE=baseline)
    nodes=['tests/test_h1_record.py::test_R93_environment_overrides_are_not_forwarded',
        'tests/test_h1_integration.py::test_R44_R57_real_collectable_failures_survive_collection_error_and_inherited_subset']
    child=subprocess.run([sys.executable,'-m','pytest','-q','--tb=short',*nodes],cwd=ROOT,env=env,capture_output=True,text=True)
    assert child.returncode==0,child.stdout+child.stderr
    assert '2 passed' in child.stdout
