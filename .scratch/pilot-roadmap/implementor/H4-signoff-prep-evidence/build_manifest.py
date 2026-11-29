import hashlib, json, subprocess, sys
repo, base, head, out = sys.argv[1:5]
COVER = {
    'tests/edge_cases/AGENTS.md': ['PROTECTED_CHANGE'],
    'tests/edge_cases/CLAUDE.md': ['PROTECTED_CHANGE'],
}
def g(*a): return subprocess.run(['git', '-C', repo, *a], capture_output=True, check=True).stdout
def side(rev, path):
    line = g('ls-tree', '-z', rev, '--', path).rstrip(b'\0')
    if not line: return None, None
    meta, name = line.split(b'\t', 1); assert name.decode() == path
    mode, kind, oid = meta.decode().split()
    assert kind == 'blob', (rev, path, kind)
    return hashlib.sha256(g('cat-file', 'blob', oid)).hexdigest(), mode
paths = []
for p in sorted(COVER):
    bh, bm = side(base, p); ah, am = side(head, p)
    paths.append({'path': p, 'before_sha256': bh, 'after_sha256': ah, 'before_mode': bm, 'after_mode': am, 'rules': COVER[p]})
m = {'schema_version': 1, 'approvals': [{'ticket': 'H4', 'base_sha': base, 'paths': paths}]}
data = (json.dumps(m, indent=2) + '\n').encode()
open(out, 'wb').write(data)
print(hashlib.sha256(data).hexdigest())
