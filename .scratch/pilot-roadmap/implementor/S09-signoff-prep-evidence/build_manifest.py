import hashlib, json, subprocess, sys
repo, base, head, out = sys.argv[1:5]
PROT = """src/smi_ingestion/AGENTS.md src/smi_monitoring/alerts/AGENTS.md src/smi_monitoring/polling/AGENTS.md
src/smi_review/configuration/AGENTS.md src/smi_runtime/AGENTS.md src/smi_runtime/CLAUDE.md
src/smi_tasks/AGENTS.md src/smi_tasks/schedules/AGENTS.md""".split()
assert len(PROT) == 8
def g(*a): return subprocess.run(['git', '-C', repo, *a], capture_output=True, check=True).stdout
def side(rev, path):
    line = g('ls-tree', '-z', rev, '--', path).rstrip(b'\0')
    if not line: return None, None
    meta, name = line.split(b'\t', 1); assert name.decode() == path
    mode, kind, oid = meta.decode().split()
    assert kind == 'blob', (rev, path, kind)
    return hashlib.sha256(g('cat-file', 'blob', oid)).hexdigest(), mode
paths = []
for p in sorted(PROT):
    bh, bm = side(base, p); ah, am = side(head, p)
    paths.append({'path': p, 'before_sha256': bh, 'after_sha256': ah, 'before_mode': bm, 'after_mode': am, 'rules': ['PROTECTED_CHANGE']})
m = {'schema_version': 1, 'approvals': [{'ticket': 'S09', 'base_sha': base, 'paths': paths}]}
data = (json.dumps(m, indent=2) + '\n').encode()
open(out, 'wb').write(data)
print(hashlib.sha256(data).hexdigest())
