"""The S12 campaign decision facade: eight commands and nine reads over public owners; it holds no SQL.

``DecisionWorkspace.routes()`` returns the R1-R17 registrations for ``ApiRouter``:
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
    discovery. No request field selects either actor.
    """

    def __init__(self, campaigns: CampaignStore, tasks: AcquisitionTasks, recommendations: CampaignRecommendations,
                 inbox: CompletionInbox, knowledge: KnowledgeStore, *, reviewer: Callable[[], ActorContext], automation: ActorContext):
        self.campaigns, self.tasks, self.recommendations = campaigns, tasks, recommendations
        self.inbox, self.knowledge = inbox, knowledge
        self.reviewer, self.automation = reviewer, automation

    def routes(self) -> tuple[Route, ...]:
        """R1-R8, the source-free reads and the governed reads, in that order."""
        return (*Commands(self).routes(), *History(self).routes(), *governed.routes(self))
