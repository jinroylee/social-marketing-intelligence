"""The fixed Hypothesis profile of the shared check and its storage directory.

Importing this module registers and loads the ``smi-check`` profile. It also points Hypothesis storage at a
new temporary directory outside the repository, so that no ``.hypothesis/`` directory appears in the tree.
"""

import atexit
import shutil
import tempfile
from typing import Any

from hypothesis import settings
from hypothesis.configuration import set_hypothesis_home_dir

PROFILE = 'smi-check'
VALUES: dict[str, Any] = {'max_examples': 100, 'deadline': None, 'derandomize': True, 'database': None, 'print_blob': True,
          'report_multiple_bugs': False}

STORAGE = tempfile.mkdtemp(prefix='smi-hypothesis-')
atexit.register(shutil.rmtree, STORAGE, ignore_errors=True)
set_hypothesis_home_dir(STORAGE)
settings.register_profile(PROFILE, **VALUES)
settings.load_profile(PROFILE)
