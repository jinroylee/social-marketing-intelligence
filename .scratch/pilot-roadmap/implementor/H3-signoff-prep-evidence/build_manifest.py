import hashlib, json, subprocess, sys
repo, base, head, out = sys.argv[1:5]
PROT = """src/smi_campaigns/interpretation/AGENTS.md src/smi_costs/AGENTS.md src/smi_ingestion/AGENTS.md
src/smi_knowledge/queries/AGENTS.md src/smi_monitoring/polling/AGENTS.md src/smi_monitoring/recent/AGENTS.md
src/smi_monitoring/semantic/AGENTS.md src/smi_review/api/AGENTS.md src/smi_review/configuration/AGENTS.md
src/smi_review/static/client/AGENTS.md tools/AGENTS.md tools/check_docs.py tools/docs_freshness.py
tools/docs_freshness_allowlist.toml tools/generate_client_registry.py tools/h1/git_inputs.py
tools/registry_literal_exceptions.toml""".split()
TEST = ["tests/client/http-integration.mjs", "tests/client/task-coverage.mjs"]
assert len(PROT) == 17
def g(*a): return subprocess.run(['git', '-C', repo, *a], capture_output=True, check=True).stdout
def side(rev, path):
    line = g('ls-tree', '-z', rev, '--', path).rstrip(b'\0')
    if not line: return None, None
    meta, name = line.split(b'\t', 1); assert name.decode() == path
    mode, kind, oid = meta.decode().split()
    assert kind == 'blob', (rev, path, kind)
    return hashlib.sha256(g('cat-file', 'blob', oid)).hexdigest(), mode
paths = []
for p, rule in sorted([(p, 'PROTECTED_CHANGE') for p in PROT] + [(p, 'TEST_CHANGE') for p in TEST]):
    bh, bm = side(base, p); ah, am = side(head, p)
    paths.append({'path': p, 'before_sha256': bh, 'after_sha256': ah, 'before_mode': bm, 'after_mode': am, 'rules': [rule]})
m = {'schema_version': 1, 'approvals': [{'ticket': 'H3', 'base_sha': base, 'paths': paths}]}
data = (json.dumps(m, indent=2) + '\n').encode()
open(out, 'wb').write(data)
print(hashlib.sha256(data).hexdigest())
