"""The approved profile target and the operator policy of the one detail kind; ``smi_tasks.plans`` executes them."""

from .policy import ProfileSupplement, SupplementationPolicy, is_installed, planned_records

__all__ = ['ProfileSupplement', 'SupplementationPolicy', 'is_installed', 'planned_records']
