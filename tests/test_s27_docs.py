"""S27 AC1, AC17 and AC18: the documents, the module boundaries and the values that S27 does not change."""

import ast
import re
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

from smi_ingestion import cli
from smi_ingestion.adapters import capabilities
from smi_tasks.plans import AcquisitionPlan, codes

ROOT = Path(__file__).parents[1]
PLANS = ROOT / 'src/smi_tasks/plans'
TABLES = ('acquisition_plans', 'acquisition_plan_steps', 'acquisition_plan_decisions')


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


def tracked(*paths):
    names = subprocess.run([shutil.which('git'), 'ls-files', '-co', '--exclude-standard', *paths], capture_output=True, text=True, check=True,
                           cwd=ROOT).stdout.split()
    return [name for name in names if (ROOT / name).is_file() and not (ROOT / name).is_symlink()]


# Documents ------------------------------------------------------------------------------------------------------------

def test_e144_the_documents_state_the_changed_interfaces():
    stated = {
        'docs/tasks.md': ['AcquisitionPlan.read(task_id, actor)', 'AcquisitionPlan.check_steps(task_id, steps, actor)', 'invalid_acquisition_plan_steps',
                          'acquisition_plan_not_available', 'evidence_not_saved', 'result_statement', 'operator estimate', 'trend stays deferred',
                          'no live readiness', 'can each pay for one profile request', '`smi-ingest reconcile-knowledge --task-runs [--limit N]`'],
        'docs/costs.md': ['can each pay for one request', 'monetary_refusal', 'response_unknown'], 'docs/architecture.md': ['`smi_tasks.plans`'],
        'docs/source-integrations.md': ['tasks.md#acquisition-plans'], 'docs/knowledge.md': ['KnowledgeStore.reconcile_support_runs(actor'],
        'docs/development.md': ['four maintenance stages', '4 × `max_items`'], 'docs/user-guide.md': ['--task-runs', '4 × `max_items`', 'operator estimate'],
        'docs/local-review.md': ['[data-task-plan]', 'data-plan-state', 'data-plan-step', 'data-plan-field', 'data-plan-statement'],
        'docs/roadmap.md': ['A finite plan with one broad step and one nickname step', 'no live readiness'], 'docs/functional-requirements.md': ['finite acquisition plan'],
        'docs/README.md': ['adr/0028-finite-acquisition-plans.md'], 'docs/adr/0016-explicit-bounded-profile-supplementation.md': ['0028-finite-acquisition-plans.md'],
        'docs/adr/0028-finite-acquisition-plans.md': ['append-only', 'operator', '0016-explicit-bounded-profile-supplementation.md']}
    for name, texts in stated.items():
        content = read(name)
        assert [text for text in texts if text not in content] == [], name


def test_ac13_the_knowledge_guide_separates_a_bounded_call():
    """S27-R1-C5: with a limit, a second call can purge more copies (E116: 2, 2, 1)."""
    [paragraph] = [line for line in read('docs/knowledge.md').splitlines() if line.startswith('`KnowledgeStore.reconcile_support_runs(')]
    assert 'A second call returns 0.' not in paragraph
    assert 'Without `limit`, one call purges each copy that is due, so a second call returns 0.' in paragraph
    assert 'Repeat the call until it returns fewer than `limit`.' in paragraph


def test_ac10_the_documents_name_the_task_that_gets_no_plan():
    """S27-R1-C6: E185 holds the behaviour. A task with prepared publication support finishes with no plan row."""
    [decision] = [line for line in read('docs/adr/0028-finite-acquisition-plans.md').splitlines() if 'gets a plan at its next run' in line]
    [table] = [line for line in read('docs/data-model.md').splitlines() if line.startswith('- `acquisition_plans` holds ')]
    guide = read('docs/tasks.md').split('\n## Acquisition plans\n')[1].split('\n## ')[0].splitlines()
    [state] = [line for line in guide if line.startswith('| `not_started` |')]
    [written] = [line for line in guide if line.startswith('The worker writes the plan at its first run')]
    for text in (decision, table, state, written):
        assert 'prepared publication support' in text
    assert not [line for line in guide if line.startswith('Each keyword task has one')]
    [absent] = [line for line in guide if line.startswith('| `not_recorded` |')]
    assert 'ended before the worker wrote a plan' in absent
    assert '`legacy` or `not_recorded`' in decision
    assert 'one row for each task with a keyword scope that a worker ran' not in table
    assert '`source_capability_changed`' in table and '`task_configuration_changed`' in table


@pytest.mark.parametrize('name', ['smi_tasks', 'smi_tasks/plans', 'smi_tasks/supplementation', 'smi_tasks/discovery', 'smi_ingestion',
                                  'smi_ingestion/adapters/tiktok_keyword', 'smi_knowledge', 'smi_runtime', 'smi_review', 'smi_review/static/client'])
def test_e144_each_changed_owner_has_its_instruction_pair(name):
    folder = ROOT / 'src' / name
    assert (folder / 'CLAUDE.md').is_symlink() and (folder / 'CLAUDE.md').readlink() == Path('AGENTS.md')
    assert re.search(r'S27|reconcile_support_runs|invalid_discovery_checkpoint|plan owner|acquisition plan', (folder / 'AGENTS.md').read_text(), re.I)


RETIRED = ['are not reconciled by reconcile-knowledge', 'ProfileSupplementation', 'Selective supplementation', 'three stages', 'three maintenance stages']


def test_e145_no_active_text_states_a_retired_fact():
    active = {name: read(name) for name in tracked('docs', 'src', 'README.md', 'AGENTS.md') if name.endswith(('.md', '.py', '.mjs', '.toml', '.sql'))}
    assert len(active) > 200
    assert [(name, text) for name, content in active.items() for text in RETIRED if text in content] == []
    assert [name for name, content in active.items() if re.search(r'3 × [^.\n]*max_items', content)] == []
    # The column name stays only where it is called a legacy column or an old document.
    named = {name: [line for line in content.splitlines() if 'acquisition_tasks.supplementation' in line] for name, content in active.items()}
    assert {name for name, lines in named.items() if lines} == {
        'docs/data-model.md', 'src/smi_tasks/plans/AGENTS.md', 'src/smi_tasks/plans/store.py', 'src/smi_tasks/supplementation/AGENTS.md'}
    assert '`acquisition_tasks.supplementation` is a legacy column.' in active['docs/data-model.md']
    links = [name for name, content in active.items() if 'tasks.md#one-missing-profile-nickname' in content]
    assert len(links) >= 5 and '\n## One missing profile nickname\n' in active['docs/tasks.md'] and '\n## Acquisition plans\n' in active['docs/tasks.md']


def test_e146_the_data_model_counts_and_describes_the_three_tables():
    model = read('docs/data-model.md')
    assert 'all 114 installed tables' in model and 'all 98 installed tables' not in model
    schema = (PLANS / 'schema.sql').read_text()
    for table in TABLES:
        assert model.count(f'\n    {table} {{\n') == 1 and model.count(f'\n| `{table}` |') == 1, table
        columns = re.findall(r'^    ([a-z_]+) (?:uuid|text|integer|jsonb|timestamptz)', schema.split(f'EXISTS {table} (')[1].split('\n);')[0], re.M)
        block = model.split(f'\n    {table} {{\n')[1].split('\n    }')[0]
        assert [line.split()[1] for line in block.splitlines()] == columns and len(columns) > 8, table


def test_e147_the_documented_sets_equal_the_code_sets():
    section = read('docs/tasks.md').split('\n## Acquisition plans\n')[1].split('\n## ')[0]

    def table(title):
        return re.findall(r'^\| `([a-z_]+)` \|', section.split(f'### {title}\n')[1].split('\n### ')[0], re.M)
    assert table('Stop classes') == list(codes.STOP_CLASSES) and set(table('Plan reads')) == set(codes.PLAN_STATES)
    for name in (*codes.STEP_STATES, *codes.AVOIDANCE_REASONS, *codes.STATEMENT_CODES, *codes.STEP_PURPOSES.values(), *codes.STEP_KINDS):
        assert f'`{name}`' in section, name
    assert codes.STATEMENT_CODES['market_coverage'] == ('unknown',)
    for name in ('docs/knowledge.md', 'docs/user-guide.md'):
        assert '`--task-runs`' in read(name) and '`--limit`' in read(name)


def test_e148_the_documented_commands_run_as_written(stack, monkeypatch, capsys):
    commands = [shlex.split(line) for name in ('docs/knowledge.md', 'docs/user-guide.md') for line in read(name).splitlines()
                if line.startswith('uv run') and '--task-runs' in line]
    assert len(commands) == 2
    monkeypatch.setattr(cli, 'Database', lambda *args, **kwargs: stack[0])
    from smi_knowledge import KnowledgeStore
    KnowledgeStore(stack[0]).migrate()
    for command in commands:
        arguments = command[command.index('smi-ingest') + 1:]
        monkeypatch.setattr('sys.argv', ['smi-ingest', *arguments])
        assert cli.main() in (None, 0)
        assert '0' in capsys.readouterr().out


# Module boundaries ----------------------------------------------------------------------------------------------------

def imports(path):
    """The absolute names of the modules that one source file imports."""
    package = path.relative_to(ROOT / 'src').with_suffix('').parts[:-1]
    found = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            base = '.'.join((*package[:len(package) - node.level + 1], *([node.module] if node.module else []))) if node.level else node.module
            found |= {base, *(f'{base}.{alias.name}' for alias in node.names)}
    return found


def test_e219_the_imports_and_the_schema_of_the_plan_package():
    files = sorted(PLANS.glob('*.py'))
    assert [path.name for path in files] == ['__init__.py', 'codes.py', 'store.py']
    forbidden = {f'smi_tasks.{name}' for name in ('store', 'worker', 'progress', 'status', 'lineage')}
    assert {name for path in files for name in imports(path)} & forbidden == set()
    schedules = sorted((ROOT / 'src/smi_tasks/schedules').glob('*.py'))
    assert schedules and not [name for path in schedules for name in imports(path) if name.startswith('smi_tasks.plans')]
    schema = (PLANS / 'schema.sql').read_text()
    assert tuple(re.findall(r'CREATE TABLE IF NOT EXISTS (\w+)', schema)) == TABLES and schema.count('CREATE TABLE') == 3


def test_e154_nothing_writes_the_legacy_column():
    sources = {name: read(name) for name in tracked('src') if name.endswith(('.py', '.sql'))}
    assert len(sources) > 100 and not [name for name, content in sources.items() if 'ProfileSupplementation' in content]
    # A writer is an SQL text. A Python keyword argument with the same name is not one.
    writers = re.compile(r'(?:\bSET\b[^;]*?[\s,]|\bSET\s+)supplementation\s*=|INSERT INTO acquisition_tasks\s*\([^)]*\bsupplementation\b')
    texts = [(name, node.value) for name, content in sources.items() if name.endswith('.py') for node in ast.walk(ast.parse(content))
             if isinstance(node, ast.Constant) and isinstance(node.value, str)]
    texts += [(name, content) for name, content in sources.items() if name.endswith('.sql')]
    assert [name for name, text in texts if writers.search(text)] == []
    assert writers.search('UPDATE acquisition_tasks SET status=%s, supplementation=%s')
    assert writers.search("UPDATE acquisition_tasks SET supplementation=%s") and writers.search('INSERT INTO acquisition_tasks(id,supplementation) VALUES')


def test_e155_only_the_plan_store_writes_the_plan_tables():
    inserts, others = {table: set() for table in TABLES}, []
    for name in tracked('src'):
        if not name.endswith('.py'):
            continue
        for node in ast.walk(ast.parse(read(name))):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            for verb, table in re.findall(r'(INSERT INTO|UPDATE|DELETE FROM|TRUNCATE)\s+(acquisition_plan(?:s|_steps|_decisions))\b', node.value):
                if verb == 'INSERT INTO':
                    inserts[table].add(name)
                elif (verb, table, name) != ('UPDATE', 'acquisition_plan_steps', 'src/smi_tasks/plans/store.py'):
                    others.append((verb, table, name))
    assert inserts == dict.fromkeys(TABLES, {'src/smi_tasks/plans/store.py'}) and others == []


# Values that stay -----------------------------------------------------------------------------------------------------

BASE_DIGESTS = {
    'fixture-json': '946b2b74eb799f8ee61540403b05f173d32853fe16d2b5584c71daab403d5e5d',
    'offline-keyword-json': 'c7703b10edb2dde2385630f5924711dfc1190e8e589b8db43af89fe2df7ec795',
    'brightdata-tiktok-keyword': 'b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982',
    'brightdata-tiktok-profile': '15d61100984d39f23e6388554a8d742796566e5dbe219f95fcb9322d41fb6013'}


def test_e149_the_capability_registry_does_not_change():
    assert capabilities.REGISTRY_VERSION == 'source-capabilities-v1' and len(capabilities.BASELINE_DIGESTS) == 12
    assert {route: capabilities.BASELINE_DIGESTS[route] for route in BASE_DIGESTS} == BASE_DIGESTS
    assert {route: capabilities.entry(route).digest() for route in capabilities.BASELINE_DIGESTS} == capabilities.BASELINE_DIGESTS
    assert (codes.PLAN_METHOD_VERSION, codes.LEGACY_METHOD_VERSION) == ('broad-detail-plan-v1', 'missing-nickname-v1')
    assert callable(AcquisitionPlan.check_steps)
