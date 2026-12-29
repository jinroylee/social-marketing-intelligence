"""Build the approval manifest of the group S28, M2, L1 and D1 from a guard log and the Git objects of base and head.

Usage: python3 build_manifest.py <repo> <base> <head> <guard-log> <out>
"""
import collections, hashlib, json, re, subprocess, sys

repo, base, head, log, out = sys.argv[1:6]
ALLOWED = {'PROTECTED_CHANGE', 'TEST_CHANGE', 'ASSERTION_CHANGE', 'PARAMETER_CHANGE'}
cover = collections.defaultdict(collections.Counter)
for line in open(log, encoding='utf-8'):
    if line.startswith('comparison '):
        continue
    m = re.fullmatch(r'"([^"]+)":\d+: ([A-Z_]+): .*\n?', line)
    assert m and m.group(2) in ALLOWED, line
    cover[m.group(1)][m.group(2)] += 1
totals = collections.Counter()
for rules in cover.values():
    totals.update(rules)
print('totals', dict(sorted(totals.items())))


def git(*args):
    return subprocess.run(['git', '-C', repo, *args], capture_output=True, check=True).stdout


def side(rev, path):
    line = git('ls-tree', '-z', rev, '--', path).rstrip(b'\0')
    if not line:
        return None, None
    meta, name = line.split(b'\t', 1)
    assert name.decode() == path
    mode, kind, oid = meta.decode().split()
    assert kind == 'blob', (rev, path, kind)
    return hashlib.sha256(git('cat-file', 'blob', oid)).hexdigest(), mode


paths = []
for path in sorted(cover):
    before, before_mode = side(base, path)
    after, after_mode = side(head, path)
    paths.append({'path': path, 'before_sha256': before, 'after_sha256': after, 'before_mode': before_mode,
                  'after_mode': after_mode, 'rules': sorted(cover[path])})
manifest = {'schema_version': 1, 'approvals': [{'ticket': 'S28-M2-L1-D1', 'base_sha': base, 'paths': paths}]}
data = (json.dumps(manifest, indent=2) + '\n').encode()
open(out, 'wb').write(data)
for path in sorted(cover):
    print(path, dict(sorted(cover[path].items())))
print('sha256', hashlib.sha256(data).hexdigest())
