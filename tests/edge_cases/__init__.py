"""Shared Hypothesis strategies and metamorphic helpers for the edge-case catalog (H4).

Importing the package loads the ``smi-check`` profile (``edge_cases.profile``). ``CATALOG_ROWS`` maps each
catalog row ID of classes C1, C2 and C3 to the strategy or helper that a contract row names, or to
``NotApplicable``. The row IDs are literals: a catalog row added later is not detected (known limit KL3).
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from hypothesis import given
from hypothesis.strategies import SearchStrategy

from . import profile
from . import composition, hostile, metamorphic, text

__all__ = ['CATALOG_ROWS', 'NotApplicable', 'composition', 'hostile', 'metamorphic', 'profile', 'run_property', 'text']


@dataclass(frozen=True)
class NotApplicable:
    """A catalog row that no strategy can express, with a reason of at most 12 words."""

    reason: str


CATALOG_ROWS: dict[str, Callable[..., Any] | NotApplicable] = {
    'C1.1': text.cjk_attached_latin, 'C1.2': text.embedded_latin_term, 'C1.3': text.composed_decomposed,
    'C1.4': text.width_forms, 'C1.5': text.casefold_specials, 'C1.6': text.single_cjk_and_particle,
    'C1.7': text.empty_like_text, 'C1.8': text.negated_term,
    'C2.1': composition.explicit_with_derivable, 'C2.2': composition.capped_filtered_terms,
    'C2.3': metamorphic.assert_never_adds, 'C2.4': composition.around_bound, 'C2.5': composition.partial_sections,
    'C2.6': composition.seed_controls, 'C2.7': composition.around_bound, 'C2.8': composition.cap_overflow,
    'C3.1': hostile.deep_json, 'C3.2': hostile.abbreviations, 'C3.3': hostile.huge_integers,
    'C3.4': hostile.hostile_paths, 'C3.5': hostile.malformed_documents, 'C3.6': hostile.oversized_input,
    'C3.7': hostile.stored_json_tamper,
    'C3.8': NotApplicable('H4 reads no other language; no reader exists to generate for.'),
    'C3.9': hostile.near_miss_paths,
}


def run_property(strategy: SearchStrategy[Any], check: Callable[[Any, Any], None], implementation: Any) -> None:
    """Run ``check(implementation, example)`` for the examples that ``strategy`` generates under the profile.

    A failing example raises the ``AssertionError`` of ``check`` once (``report_multiple_bugs=False``), after
    Hypothesis shrinks it and prints the ``@reproduce_failure`` blob.
    """
    @given(strategy)
    def property_test(example):
        check(implementation, example)
    property_test()
