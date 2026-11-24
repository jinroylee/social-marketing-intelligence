"""`python -m smi_runtime` runs the same entry point as the `smi-runtime` script."""

from .cli import main

raise SystemExit(main())
