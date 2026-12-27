"""The notification owner: read state and email delivery of the committed events of a workspace (S29).

``Notifications`` registers events and holds the channel, attention and send-again commands with their reads. ``Delivery``
sends the due emails. ``AGENTS.md`` of this directory gives the rules.
"""

from .contracts import ChannelSettings, InvalidChannel, channel_document, usable_credential
from .delivery import Delivery
from .store import Notifications, migrate
from .transport import SimulatedTransport, SmtpTransport

__all__ = ['ChannelSettings', 'Delivery', 'InvalidChannel', 'Notifications', 'SimulatedTransport', 'SmtpTransport', 'channel_document', 'migrate',
           'usable_credential']
