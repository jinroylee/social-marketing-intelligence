"""Bounded current knowledge queries and exact historical result manifests."""

from .store import KnowledgeQueries, QueryScope
from .scope import derive_scope

__all__ = ["KnowledgeQueries", "QueryScope", "derive_scope"]
