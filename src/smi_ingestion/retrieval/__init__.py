"""Governed literal retrieval features; publication eligibility stays with knowledge."""

from .candidates import AUTOMATIC_MATCHING_PROFILE, LiteralCandidates
from .lifecycle import rebuild
from .terms import INDEX_VERSION, NORMALIZATION_VERSION, normalize

__all__ = ['AUTOMATIC_MATCHING_PROFILE', 'LiteralCandidates', 'INDEX_VERSION', 'NORMALIZATION_VERSION', 'normalize', 'rebuild']
