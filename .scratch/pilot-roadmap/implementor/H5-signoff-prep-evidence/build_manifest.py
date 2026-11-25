"""Build tools/check_approvals.json from the guard's own diagnostics: one entry per path, its exact rules."""
import hashlib, json, re, subprocess, sys
repo, base, head, guard_log, out = sys.argv[1:6]
rules = {}
for line in open(guard_log):
    match = re.match(r'^"(?P<path>[^"]+)":\d+: (?P<rule>[A-Z_]+): ', line)
    if match:
        rules.setdefault(match['path'], set()).add(match['rule'])
def g(*a): return subprocess.run(['git', '-C', repo, *a], capture_output=True, check=True).stdout
def side(rev, path):
    line = g('ls-tree', '-z', rev, '--', path).rstrip(b'\0')
    if not line: return None, None
    meta, name = line.split(b'\t', 1); assert name.decode() == path
    mode, kind, oid = meta.decode().split()
    assert kind == 'blob', (rev, path, kind)
    return hashlib.sha256(g('cat-file', 'blob', oid)).hexdigest(), mode
paths = []
for p in sorted(rules):
    bh, bm = side(base, p); ah, am = side(head, p)
    paths.append({'path': p, 'before_sha256': bh, 'after_sha256': ah, 'before_mode': bm, 'after_mode': am,
                  'rules': sorted(rules[p])})
m = {'schema_version': 1, 'approvals': [{'ticket': 'H5', 'base_sha': base, 'paths': paths}]}
data = (json.dumps(m, indent=2) + '\n').encode()
open(out, 'wb').write(data)
print(hashlib.sha256(data).hexdigest(), len(paths))
