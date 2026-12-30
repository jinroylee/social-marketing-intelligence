"""Run or reuse verified full-check evidence for a clean committed revision."""

from pathlib import Path
import signal
import sys

if __package__ in {None, ''}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness.tools.check_test_integrity import Parser
from tools.repository import Invalid
from harness.tools.h1.recording import RerunAvailable, record


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--base')
    parser.add_argument('--label', default='')
    parser.add_argument('--rerun', action='store_true')
    args = parser.parse_args(argv)
    try:
        code, status, path = record(args.repo, base=args.base, label=args.label, rerun=args.rerun)
        print(f'check_record: {status}' + (f' record={path}' if path else ''))
        if status == 'RECORD_INVALID' and path is not None:
            print('After restoring inputs, use --rerun to append a new attempt.')
        return code
    except RerunAvailable:
        print('check_record: RECORD_INVALID: After restoring inputs, use --rerun to append a new attempt.')
        return 2
    except (Invalid, OSError, ValueError, KeyError, TypeError):
        print('check_record: RECORD_INVALID: Verify comparison inputs, trusted context and immutable artifacts/index; '
              'restore invalid infrastructure before retrying.')
        return 2


if __name__ == '__main__':
    def interrupted(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    raise SystemExit(main())
