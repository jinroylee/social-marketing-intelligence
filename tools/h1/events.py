"""Runner-owned byte offsets frame child output without trusting printed markers."""

import json
import subprocess
import sys


class Runner:
    def __init__(self, events=None):
        self.offset = 0
        self.events = open(events, 'xb') if events is not None else None

    def event(self, **value):
        if self.events:
            self.events.write((json.dumps({'offset': self.offset, **value}) + '\n').encode())
            self.events.flush()

    def write(self, data, *, stderr=False):
        output = sys.stderr if stderr else sys.stdout
        if hasattr(output, 'buffer'):
            output.buffer.write(data)
            output.buffer.flush()
        else:
            output.write(data.decode('utf-8', errors='replace'))
            output.flush()
        self.offset += len(data)

    def run(self, stage, command, *, cwd):
        self.event(kind='start', stage=stage)
        try:
            process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            while chunk := process.stdout.read1(65536):
                self.write(chunk)
            code = process.wait()
        except OSError:
            self.write(b'Check stage executable is unavailable. Install the documented locked prerequisites.\n', stderr=True)
            code = 2
        self.event(kind='end', stage=stage, exit_code=code)
        return code

    def finish(self, code):
        self.event(kind='finish', exit_code=code)
        if self.events:
            self.events.close()
        return code
