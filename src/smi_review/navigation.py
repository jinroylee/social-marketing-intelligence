"""One bundled destination registry shared by server fallback and client bootstrap."""

import json
from pathlib import Path


_DOCUMENT = (Path(__file__).parent / 'static/client/navigation.json').read_text()


def navigation() -> dict:
    """Return a fresh source-free registry; URLs are trusted bundled local destinations."""
    return json.loads(_DOCUMENT)
