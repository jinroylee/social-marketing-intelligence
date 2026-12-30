"""Run the explicitly provisioned H2 real-database/concurrency acceptance."""

from pathlib import Path
import sys

if __package__ in {None, ''}:
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))

from harness.tools.role_worktrees.acceptance import main

if __name__=='__main__':raise SystemExit(main())
