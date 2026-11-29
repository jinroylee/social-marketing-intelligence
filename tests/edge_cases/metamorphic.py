"""Metamorphic assertions that compare two outputs of the function under test (catalog class C2)."""

from collections.abc import Callable, Iterable, Sequence
from typing import Any


def assert_never_adds(without: Iterable[Any], with_constraint: Iterable[Any]) -> list[Any]:
    """Assert C2.3: the result with an added constraint is a subset of the result without it.

    The result without the constraint must not be empty, because an empty set makes the check prove nothing.
    Returns the constrained result. Raises ``AssertionError`` that names the added items.
    """
    base, narrowed = list(without), list(with_constraint)
    assert base, 'The result without the constraint is empty; the subset check proves nothing.'
    extra = [item for item in narrowed if item not in base]
    assert not extra, f'The added constraint added items: {extra!r}'
    return narrowed


def assert_cap_after_filter(result: Iterable[Any], items: Sequence[Any], keep: Callable[[Any], bool], cap: int) -> list[Any]:
    """Assert C2.2: ``result`` is the first ``cap`` items, in the given order, of the items that ``keep`` keeps.

    ``items`` is the input in the documented order, before the filter and the cap. The kept items must not be
    empty. Returns the cap-then-filter result for the same items, so that a row can state both orders.
    Raises ``AssertionError`` that names the missing and the extra items.
    """
    kept = [item for item in items if keep(item)]
    assert kept, 'The filter keeps no item; the order check proves nothing.'
    expected, actual = kept[:cap], list(result)
    missing = [item for item in expected if item not in actual]
    extra = [item for item in actual if item not in expected]
    assert actual == expected, f'Filter-then-cap mismatch: missing {missing!r}, extra {extra!r}'
    return [item for item in items[:cap] if keep(item)]
