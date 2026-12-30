"""The runner of the shared check forwards the output of a stage and frames it with byte offsets."""

import hashlib
import json

from git_repo import ROOT
from live_output_support import PAYLOAD, live_payload, producer


def test_runner_forwards_flushed_output_before_child_exit(tmp_path):
    ready,release,frames=tmp_path/'ready',tmp_path/'release',tmp_path/'frames'
    program=f"""import sys
sys.path.insert(0,{str(ROOT)!r})
from tools.stage_runner import Runner
r=Runner({str(frames)!r})
sys.exit(r.finish(r.run('lint',[sys.executable,'-c',{producer(ready,release)!r}],cwd={str(tmp_path)!r})))
"""
    output=live_payload(program,tmp_path,ready,release,lambda:None)
    assert output==PAYLOAD and hashlib.sha256(output).digest()==hashlib.sha256(PAYLOAD).digest()
    assert [json.loads(line) for line in frames.read_text().splitlines()]==[
        dict(offset=0,kind='start',stage='lint'),dict(offset=len(PAYLOAD),kind='end',stage='lint',exit_code=0),dict(offset=len(PAYLOAD),kind='finish',exit_code=0)]
