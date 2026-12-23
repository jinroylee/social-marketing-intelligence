"""One provisional, bounded quality-controversy method over recent X evidence."""

from .method import ControversyThreshold
from .store import PRODUCT_METHOD_VERSION, SemanticAlerts

__all__ = ['PRODUCT_METHOD_VERSION', 'ControversyThreshold', 'SemanticAlerts']
