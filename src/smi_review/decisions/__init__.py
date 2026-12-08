"""The S12 campaign decision facade: eight commands and eleven reads over public owners; it holds no SQL.

``DecisionWorkspace.routes()`` returns the R1-R19 registrations for ``ApiRouter``:
the commands (``commands``), the source-free reads (``history``) and the governed
shortlist and comparison reads (``governed``).
"""

from __future__ import annotations

from collections.abc import Callable

from smi_campaigns import CampaignStore
from smi_ingestion.evidence_sets import ActorContext
from smi_knowledge import KnowledgeStore
from smi_tasks import AcquisitionTasks, CampaignRecommendations, CompletionInbox

from ..api.router import Route
from . import governed
from .commands import Commands
from .faults import REASONS, campaign_fault
from .history import History

__all__ = ['DecisionWorkspace', 'REASONS', 'campaign_fault']


class DecisionWorkspace:
    """Compose the S12 owner calls for one local reviewer and the server automation.

    ``reviewer`` returns the configured human reviewer at request time (a test can
    replace ``ReviewApp.actor`` after construction). ``automation`` is the server
    automation actor: it prepares comparisons, recommends, regenerates and admits
    discovery. No request field selects either actor. ``default_catalog_id`` is the
    trusted configured default of a new brief (R18); null means the first catalog.
    """

    def __init__(self, campaigns: CampaignStore, tasks: AcquisitionTasks, recommendations: CampaignRecommendations,
                 inbox: CompletionInbox, knowledge: KnowledgeStore, *, reviewer: Callable[[], ActorContext], automation: ActorContext,
                 default_catalog_id: str | None = None):
        self.campaigns, self.tasks, self.recommendations = campaigns, tasks, recommendations
        self.default_catalog_id = default_catalog_id
        self.inbox, self.knowledge = inbox, knowledge
        self.reviewer, self.automation = reviewer, automation

    def routes(self) -> tuple[Route, ...]:
        """R1-R8, the source-free reads and the governed reads, in that order."""
        return (*Commands(self).routes(), *History(self).routes(), *governed.routes(self))
