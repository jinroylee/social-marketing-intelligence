"""S26 AC22, rows E152 and E153: the product documents state the S1 facts, and the installed-table count of the data model
equals the number of tables that the schema files create (so the ticket that merges second reads one source for the count)."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from smi_review.spending_reads import S1_REASONS

ROOT = Path(__file__).resolve().parents[1]


def doc(name: str) -> str:
    return (ROOT / 'docs' / name).read_text(encoding='utf-8')


def test_e152_the_documents_name_the_s1_screen_the_form_the_routes_and_the_reasons():
    guide, costs, review = doc('user-guide.md'), doc('costs.md'), doc('local-review.md')
    assert '### 22.2 Select a trusted scope in the S1 screen' in guide
    assert 'The S1 screen (`/costs`) can apply one named definition of the trusted file' in guide
    assert 'S26 adds five routes under `/api/v1`' in costs
    assert len(S1_REASONS) == 11 and 'The reasons of an S1 error are the 11 codes of `S1_REASONS`' in costs
    assert costs.count('Every synthetic detail keeps **No commercial charge**. A provider-reported detail shows '
                       '**Provider-reported usage valued at explicit configured rates.') == 2
    assert 'Shell with the S1 spending screen' in review
    assert 'The operation view and the task view show the known charge bounds' in review
    assert re.search(r'- Tool list: [^\n]*`cost\.allowance`', review)
    assert 'serves the task view of the S1 shell' in review


def test_e153_the_installed_table_count_equals_the_tables_of_the_schema_files():
    tables = set()
    for path in sorted((ROOT / 'src').rglob('*.sql')):
        tables |= {name.lower() for name in re.findall(r'(?i)create table (?:if not exists )?([a-z_.]+)', path.read_text(encoding='utf-8'))}
    assert 'cost_scope_requests' in tables
    assert f'The diagrams cover all {len(tables)} installed tables.' in doc('data-model.md')


def test_ac17_the_client_instructions_state_the_number_of_mutations():
    client = ROOT / 'tests' / 'client'
    names = re.findall(r"\['(M\d\d)',", (client / 'spending-form.test.mjs').read_text(encoding='utf-8'))
    names += re.findall(r"^test\('AC17, S26-GF1: the mutation (M\d\d) ", (client / 'spending-form-gf1.test.mjs').read_text(encoding='utf-8'), re.M)
    assert sorted(names) == [f'M{number:02}' for number in range(1, 27)]
    instructions = (ROOT / 'src/smi_review/static/client/AGENTS.md').read_text(encoding='utf-8')
    assert re.findall(r'(\d+) mutations', next(line for line in instructions.splitlines() if line.startswith('S26 adds'))) == [str(len(names))]


def test_ac22_the_cost_owner_table_count_equals_its_schema():
    tables = re.findall(r'(?im)^create table if not exists (\w+)', (ROOT / 'src/smi_costs/schema.sql').read_text(encoding='utf-8'))
    assert len(tables) == len(set(tables)) == 9 and 'cost_scope_requests' in tables
    assert re.findall(r'owns (\w+) tables', doc('costs.md')) == ['nine']
    assert re.findall(r'### Cost accounting — (\d+) tables', doc('data-model.md')) == ['9']


def test_ac7_the_documented_sc1_receipt_has_the_keys_of_the_adapter():
    tree = ast.parse((ROOT / 'src/smi_review/spending_reads.py').read_text(encoding='utf-8'))
    configure = next(node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == 'configure')
    receipt = next(node.value for node in ast.walk(configure) if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict)
                   and any(isinstance(target, ast.Name) and target.id == 'receipt' for target in node.targets))
    keys = [key.value for key in receipt.keys if isinstance(key, ast.Constant)]
    assert keys == ['status', 'request_id', 'definition', 'scope_id', 'definition_digest', 'recorded_at']
    row = next(line for line in doc('costs.md').splitlines() if line.startswith('| `POST /spending/scopes` (SC1)'))
    assert re.findall(r'The receipt is `\{([^}]*)\}`', row) == [', '.join(keys)]
