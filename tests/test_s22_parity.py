"""S22 AC15: the parity rows of the page frame on the monitoring shell (P82, P83, P114 and P125).

``tests/fixtures/s22/legacy-<state>.html`` are the five retired monitoring pages, rendered by the server at the S22 base
commit (``tests/fixtures/s22/make_legacy.py``). ``tests/client/investigation-parity.test.mjs`` maps each item of each page
to its P row and checks the M2 place of each row. The rows of this file belong to the server: the shell that the five
addresses serve has the frame of each old page (P125), has no English workflow notice (P82) and no server form (P83), and
keeps the navigation link to ``/`` (P114). The test reads no database.
"""

import re
from pathlib import Path

import pytest

from smi_review import views

FIXTURES = Path(__file__).parent / "fixtures" / "s22"
STATES = sorted(path.stem.removeprefix("legacy-") for path in FIXTURES.glob("legacy-*.html"))


def legacy(state: str) -> str:
    """The old page of ``state`` without the first line, which names the base commit (E93)."""
    first, _, page = (FIXTURES / f"legacy-{state}.html").read_text(encoding="utf-8").partition("\n")
    assert first.startswith("<!-- S22 legacy page rendered by ReviewApp at "), state
    return page


def frame(page: str) -> tuple[str, str]:
    """The page outside ``<main>``: the head without its title, the header and the navigation, then the inspector and the footer."""
    head, found, rest = page.partition('<main id="main">')
    assert found, "the page has a main element"
    _, found, tail = rest.partition("</main>")
    assert found, "the main element ends"
    return re.sub(r"<title>[^<]*</title>", "<title></title>", head), tail


def shell(actor_id: str) -> str:
    """The page that the five addresses serve (S22 AC15): the monitoring shell of ``ReviewApp`` for ``actor_id``."""
    return views.page("Market monitoring", views.monitoring_shell(60, 15), actor_id, translated=True)


def test_e93_each_state_of_the_parity_map_has_a_legacy_page():
    assert len(STATES) == 21


@pytest.mark.parametrize("state", STATES)
def test_p125_the_shell_has_the_frame_of_each_legacy_page(state):
    page = legacy(state)
    reviewer = re.search(r"Reviewer:</span> <strong>([^<]+)</strong>", page)
    assert reviewer is not None, state
    assert frame(shell(reviewer[1])) == frame(page)
    assert "aria-label=\"Evidence\"" in frame(page)[1] and "<footer" in frame(page)[1]


def test_p82_p83_p114_the_shell_has_no_english_notice_and_no_form_and_keeps_the_link_to_the_workspace():
    page = shell("monitoring-operator")
    old = legacy("window-operator")
    # P82: dropped, because M2 has EN and KO text.
    assert "legacy-notice" in old and "legacy-content" in old
    assert "legacy-notice" not in page and "legacy-content" not in page and "shell.legacyNote" not in page
    # P83: the client command envelope replaces the hidden CSRF token and the request ID.
    assert 'name="csrf"' in old and 'name="request_id"' in old
    assert "<form" not in page and 'name="csrf"' not in page and "request_id" not in page
    # P114: the installed navigation link of the shell to "/" replaces "Open campaign workspace".
    assert "Open campaign workspace" in legacy("not-found")
    assert '<a class="wordmark" href="/">' in page
    assert re.search(r'<a href="/" data-destination="[a-z-]+"', page)
    assert "Open campaign workspace" not in page
