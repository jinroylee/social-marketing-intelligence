"""Execute the real pre-correction compiler against the corrected D1 fixture."""
import subprocess
import sys
import types
from pathlib import Path
from smi_knowledge import Catalog
old = types.ModuleType('s07_before_scope')
sys.modules[old.__name__] = old
exec(subprocess.check_output(['git', 'show', '325c200:src/smi_knowledge/queries/scope.py'], text=True), old.__dict__)
catalog = Catalog.load(Path('examples/catalogs/beauty-v1.json'))
identity = catalog.document['catalog_id']
scope = old.derive_scope(human_brief={'catalog_id': identity, 'brand_id': 'tirtir',
    'objective': 'TIRTIR cushion creators, but not Hero Cushion',
    'criteria': [{'kind': 'product_mention', 'operator': 'exclude', 'value': 'aprilskin-hero-cushion'}]},
    catalog_contexts=({'catalog_id': identity, 'digest': catalog.digest, 'document': catalog.document},))
print('Old compiler:', scope.compiler_version, 'targets:', scope.derived_targets, 'terms:', scope.logical_terms, flush=True)
assert (identity, 'product', 'aprilskin-hero-cushion') not in scope.derived_targets
