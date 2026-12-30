"""Compare the direct base against both independent candidate states."""

from dataclasses import dataclass
import os

from tools.repository import Invalid, commit, resolve_base, root

from .common import TOTAL_LIMIT, Violation
from .git_inputs import ascii_lower, covered, gate_config, monitored, protected, read_blob, test_path, tree, trust, views
from .syntax import EMPTY, differences, syntax


@dataclass
class Inspection:
    base: str | None
    head: str
    context_digest: str | None
    violations: list[Violation]

    @property
    def exit_code(self):
        return 2 if any(v.rule == 'INPUT_INVALID' for v in self.violations) else int(bool(self.violations))


def inspect(repo, base=None, head=None):
    """Inspect Git objects/files without importing or executing inspected tests."""
    resolved, context = None, None
    selected = 'unresolved-head' if head is not None else 'working-tree-and-index'
    try:
        repo = root(repo)
        resolved = resolve_base(repo, base)
        if head is not None:
            selected = commit(repo, head)
        approval = trust(repo)
        grants, context = approval.grants, approval.context_digest
        original = tree(repo, resolved)
        issues, charged, cache = set(), approval.input_bytes, {}
        if charged > TOTAL_LIMIT:
            raise Invalid(path='<approvals>')
        def read(blob, path):
            nonlocal charged
            key = (blob, path)
            if key not in cache:
                value = read_blob(repo, blob, path)
                charged += len(value or b'')
                if charged > TOTAL_LIMIT:
                    raise Invalid(path=path)
                cache[key] = value
            return cache[key]
        for candidate in views(repo, head):
            for path in sorted(set(original) | set(candidate)):
                before, after = original.get(path), candidate.get(path)
                if not monitored(path) or before == after:
                    continue
                old, new = read(before, path), read(after, path)
                old_mode, new_mode = before.mode if before else None, after.mode if after else None
                if (old, old_mode) == (new, new_mode):
                    continue
                found = []
                if protected(path) or (ascii_lower(path) == 'pyproject.toml' and gate_config(old, path) != gate_config(new, path)):
                    found.append((1, 'PROTECTED_CHANGE'))
                if test_path(path):
                    if path.endswith(('.py', '.js', '.mjs', '.cjs')):
                        if (before and old_mode == '120000') or (after and new_mode == '120000'):
                            raise Invalid(path=path)
                        prior = syntax(old, path) if old is not None else EMPTY
                        current = syntax(new, path) if new is not None else EMPTY
                        found.extend(differences(prior, current))
                        if old is not None and new is None:
                            found.append((1, 'TEST_CHANGE'))
                    elif old is not None:
                        found.append((1, 'TEST_CHANGE'))
                for line, rule in found:
                    if not covered(grants, resolved, path, old, new, old_mode, new_mode, rule):
                        issues.add(Violation(path, line, rule))
        # A replacement authority assertion is never a trust channel.
        if 'SMI_CHECK_APPROVAL_REF' in os.environ:
            issues.add(Violation('<approval-context>', 1, 'APPROVAL_INVALID'))
        return Inspection(resolved, selected, context, sorted(issues))
    except Invalid as error:
        return Inspection(resolved, selected, context, [Violation(error.path, 1, error.rule)])
    except (OSError, ValueError, TypeError, UnicodeError, RecursionError):
        return Inspection(resolved, selected, context, [Violation('<input>', 1, 'INPUT_INVALID')])
