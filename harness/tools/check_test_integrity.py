"""Refuse unapproved test weakening and protected verification changes."""

import argparse
from pathlib import Path
import sys

if __package__ in {None, ''}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness.tools.h1.guard import inspect


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, '"<arguments>":1: INPUT_INVALID: Use complete documented flags and valid commits.\n')


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--base')
    parser.add_argument('--head')
    parser.add_argument('--repo', type=Path, default=Path.cwd())
    parser.add_argument('--approval-ref', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.approval_ref is not None:
        print('"<approval-context>":1: APPROVAL_INVALID: Only the fixed human-provisioned trust channel grants approval.')
        return 1
    result = inspect(args.repo, args.base, args.head)
    print(f'comparison base={result.base or "unresolved"} head={result.head}')
    for violation in result.violations:
        print(violation.render())
    return result.exit_code


if __name__ == '__main__':
    raise SystemExit(main())
