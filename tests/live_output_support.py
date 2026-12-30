"""Hold a child process that wrote a short output, until the test saw that output."""

import contextlib
import os
import select
import signal
import subprocess
import sys
import time

PAYLOAD=b'\x00\xffprogress-without-newline'


def producer(ready,release):
    return f"""import os,time
os.write(1,{PAYLOAD!r})
with open({str(ready)!r},'w') as f:f.write(str(os.getpid()))
while not os.path.exists({str(release)!r}):time.sleep(.01)
"""


def live_payload(program,cwd,ready,release,observe):
    """Hold the producer until visibility assertions finish, including on failure."""
    process=subprocess.Popen([sys.executable,'-c',program],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    data=b'';group=None
    try:
        deadline=time.monotonic()+10
        while not ready.exists() and time.monotonic()<deadline:
            assert process.poll() is None, 'wrapper exited before producer readiness'
            time.sleep(.01)
        assert ready.exists(), 'producer did not signal readiness'
        group=os.getpgid(int(ready.read_text()))
        deadline=time.monotonic()+10
        while len(data)<len(PAYLOAD):
            remaining=deadline-time.monotonic()
            assert remaining>0, 'flushed short payload was withheld until child exit'
            readable,_,_=select.select([process.stdout],[],[],remaining)
            assert readable, 'flushed short payload was withheld until child exit'
            chunk=os.read(process.stdout.fileno(),len(PAYLOAD)-len(data))
            assert chunk, 'wrapper closed stdout before producer release'
            data+=chunk
        assert data==PAYLOAD and process.poll() is None and not release.exists()
        observe()
    finally:
        release.touch()
        try:
            tail,errors=process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            for pgid in {process.pid,group}-{None}:
                with contextlib.suppress(ProcessLookupError):os.killpg(pgid,signal.SIGKILL)
            tail,errors=process.communicate(timeout=10)
    assert process.returncode==0, errors.decode(errors='replace')
    return data+tail
