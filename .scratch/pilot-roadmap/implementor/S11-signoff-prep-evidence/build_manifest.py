import hashlib, json, subprocess, sys
repo, base, head, out = sys.argv[1:5]
COVER = {
    'src/smi_ingestion/AGENTS.md': ['PROTECTED_CHANGE'],
    'src/smi_ingestion/adapters/AGENTS.md': ['PROTECTED_CHANGE'],
    'src/smi_ingestion/adapters/tiktok_keyword/AGENTS.md': ['PROTECTED_CHANGE'],
    'src/smi_review/api/AGENTS.md': ['PROTECTED_CHANGE'],
    'src/smi_review/configuration/AGENTS.md': ['PROTECTED_CHANGE'],
    'src/smi_tasks/AGENTS.md': ['PROTECTED_CHANGE'],
    'src/smi_tasks/discovery/AGENTS.md': ['PROTECTED_CHANGE'],
    'src/smi_tasks/schedules/AGENTS.md': ['PROTECTED_CHANGE'],
    'tests/test_runtime_health.py': ['TEST_CHANGE'],
}
assert sum(len(r) for r in COVER.values()) == 9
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
m = {'schema_version': 1, 'approvals': [{'ticket': 'S11', 'base_sha': base, 'paths': paths}]}
data = (json.dumps(m, indent=2) + '\n').encode()
open(out, 'wb').write(data)
print(hashlib.sha256(data).hexdigest())
