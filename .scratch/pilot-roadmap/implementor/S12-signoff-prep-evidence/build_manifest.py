import hashlib, json, re, subprocess, sys
# Usage: build_manifest.py <repo> <base> <head> <guard-log> <out>. Covers exactly the (path, rule) pairs of the guard log.
repo, base, head, log, out = sys.argv[1:6]
cover = {}
for line in open(log, encoding='utf-8'):
    if line.startswith('comparison '): continue
    m = re.match(r'^"([^"]+)":\d+: ([A-Z_]+): ', line)
    assert m, line
    assert m[2] in {'PROTECTED_CHANGE', 'TEST_CHANGE', 'ASSERTION_CHANGE'}, line
    cover.setdefault(m[1], set()).add(m[2])
def g(*a): return subprocess.run(['git', '-C', repo, *a], capture_output=True, check=True).stdout
def side(rev, path):
    line = g('ls-tree', '-z', rev, '--', path).rstrip(b'\0')
    if not line: return None, None
    meta, name = line.split(b'\t', 1); assert name.decode() == path
    mode, kind, oid = meta.decode().split()
    assert kind == 'blob', (rev, path, kind)
    return hashlib.sha256(g('cat-file', 'blob', oid)).hexdigest(), mode
paths = []
for p in sorted(cover):
    bh, bm = side(base, p); ah, am = side(head, p)
    paths.append({'path': p, 'before_sha256': bh, 'after_sha256': ah, 'before_mode': bm, 'after_mode': am, 'rules': sorted(cover[p])})
m = {'schema_version': 1, 'approvals': [{'ticket': 'S12', 'base_sha': base, 'paths': paths}]}
data = (json.dumps(m, indent=2) + '\n').encode()
open(out, 'wb').write(data)
print(len(paths), sum(len(p['rules']) for p in paths), hashlib.sha256(data).hexdigest())
