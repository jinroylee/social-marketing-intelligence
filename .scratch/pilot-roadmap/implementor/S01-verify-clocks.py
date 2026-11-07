"""Run both clock subsets serially because advisory locks span test schemas."""

import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path


directory = Path(__file__).parent
base = datetime.now(timezone.utc).isoformat()
(directory / 'S01-clock-base.txt').write_text(base + '\n')
selection = 'clock_sensitive and not unbound_clock and not process_clock'
command = ['uv', 'run', '--locked', 'pytest', '-v', '-m', selection, '--tb=short']
codes = []
for shift in (0, 90):
    env = dict(os.environ, SMI_TEST_CLOCK_BASE=base, SMI_TEST_CLOCK_SHIFT_DAYS=str(shift))
    with (directory / f'S01-clock-shift-{shift}.log').open('w') as output:
        code = subprocess.run(command, env=env, stdout=output, stderr=subprocess.STDOUT, check=False).returncode
    codes.append(code)
    print(f'shift_days={shift} session_base={base} exit_code={code}', flush=True)
raise SystemExit(1 if any(codes) else 0)
