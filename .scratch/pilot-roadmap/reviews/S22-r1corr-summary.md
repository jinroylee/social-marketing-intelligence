# S22-r1corr summary

What changed in correction round 1 of S22:

- C2: a window whose topic configuration or capture names its source policy with a value that is not text (for example `{}` or `[]`) is a damaged window. IR1 and IR2 answer with markers, and IC1 and IC2 give 409 `monitoring_state_unreadable` with no row. Before, these requests gave 503.
- C1: a stored KB time that Python cannot hold (`infinity`, or a time after the year 9999) is damage. IR2 shows the KB result as unreadable, with no stored withheld flag, and shows it again after a repair. A revoked member beside it still gives `withheld`. IC2 of a promoted capture gives 409 `monitoring_state_unreadable` with no row. Only this database decode error counts as damage; other database errors still give 503.
- D2: a new IC1 whose KB search meets a KB row with a damaged time or a damaged stored policy gives 409 `monitoring_state_unreadable` with no row.
- C3: a withdrawn capture, a capture body removed with a stored reason, or a readable source policy that denies process, display or retain gives `withheld` and stores the flag, also when another capture of the same alert window is damaged. Damage alone still gives `unreadable` with no flag. The explanation stays null while the damage exists.
- C4: `docs/local-review.md` now says what the M2 screen keeps. The command and selection state holds IDs, codes, flags and numbers only. The applied answers of the open view stay in memory until a withheld read or the end of a lease removes them. The screen uses no browser storage.

Files: `src/smi_monitoring/recent/documents.py`, `src/smi_monitoring/context/store.py`, `src/smi_monitoring/promotion/store.py`, `src/smi_monitoring/context/AGENTS.md`, `docs/monitoring.md`, `docs/local-review.md`, and new tests in `tests/s22_support.py` and five `tests/test_s22_*.py` files.

Checks: 373 S22 Python tests passed; 125 client investigation tests passed; ruff, mypy and the document check passed; the recorder stopped at the guard with the S22 entries only.
