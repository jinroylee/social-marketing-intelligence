"""The released email templates (S29 AC7). A released version keeps its bytes: a change of a text is a new version.

``render`` writes the whole message itself. The bytes thus do not depend on the version of the standard library, and each
retry of a delivery sends the message whose digest the delivery pinned.
"""

from __future__ import annotations

import base64
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import format_datetime
from typing import Any

from . import codes

TEMPLATE_VERSION = 'source-free-outcome-v1'

_SUBJECTS = {
    (codes.TASK_COMPLETION, codes.USABLE_UPDATE): {'en': 'Task completed: usable update', 'ko': '작업 완료: 사용 가능한 업데이트'},
    (codes.TASK_COMPLETION, codes.PARTIAL_UPDATE): {'en': 'Task completed: partial update', 'ko': '작업 완료: 부분 업데이트'},
    (codes.TASK_COMPLETION, codes.NO_USABLE_UPDATE): {'en': 'Task completed: no usable update', 'ko': '작업 완료: 사용 가능한 업데이트 없음'},
    (codes.TASK_COMPLETION, codes.FAILURE): {'en': 'Task failed', 'ko': '작업 실패'},
    (codes.VOLUME, codes.ALERT_CREATED): {'en': 'Monitoring alert saved: volume method', 'ko': '모니터링 알림 저장됨: 게시량 방법'},
    (codes.CONTROVERSY, codes.ALERT_CREATED): {'en': 'Monitoring alert saved: controversy method', 'ko': '모니터링 알림 저장됨: 논란 방법'},
    (codes.ENGAGEMENT, codes.ALERT_CREATED): {'en': 'Monitoring alert saved: engagement method', 'ko': '모니터링 알림 저장됨: 참여 방법'},
    (codes.SEMANTIC_SHIFT, codes.ALERT_CREATED): {'en': 'Monitoring alert saved: semantic shift method', 'ko': '모니터링 알림 저장됨: 의미 변화 방법'},
}
_BODY = {
    'en': {'recorded': 'Recorded: {time} UTC', 'link': 'Open the notification: {link}',
           'reach': 'The link works only where the review application is reachable.', 'free': 'This message holds no source evidence.',
           'reissue': 'An earlier message about this event can exist.'},
    'ko': {'recorded': '기록 시각: {time} UTC', 'link': '알림 열기: {link}',
           'reach': '이 링크는 리뷰 애플리케이션에 접속할 수 있는 곳에서만 열립니다.', 'free': '이 메시지에는 원본 근거가 없습니다.',
           'reissue': '이 이벤트에 대한 이전 메시지가 있을 수 있습니다.'},
}


@dataclass(frozen=True)
class MessageFacts:
    """The source-free values of one message. ``references`` is the Message-ID of the original for a reissue."""

    owner_kind: str
    outcome: str
    event_id: str
    recorded_at: datetime
    created_at: datetime
    message_id: str
    references: str | None = None


def _encoded_words(text: str) -> str:
    """An ASCII text as it is; another text as RFC 2047 encoded words of at most 75 characters."""
    if text.isascii():
        return text
    chunks, chunk = [], ''
    for character in text:
        if len((chunk + character).encode()) > 45:
            chunks.append(chunk)
            chunk = ''
        chunk += character
    return '\r\n '.join(f'=?utf-8?b?{base64.b64encode(part.encode()).decode()}?=' for part in [*chunks, chunk])


def _outcome_v1(document: Mapping[str, Any], facts: MessageFacts) -> bytes:
    language = document['language']
    subject, body = _SUBJECTS[facts.owner_kind, facts.outcome][language], _BODY[language]
    recorded = facts.recorded_at.astimezone(UTC).replace(tzinfo=None).isoformat(sep=' ', timespec='seconds')
    lines = [subject, '', body['recorded'].format(time=recorded), body['link'].format(link=f"{document['link_base']}/inbox/{facts.event_id}"), '',
             body['reach'], body['free'], *([body['reissue']] if facts.references else [])]
    encoded = base64.b64encode('\r\n'.join([*lines, '']).encode()).decode()
    headers = [('From', document['sender']), ('To', document['recipient']), ('Subject', _encoded_words(subject)),
               ('Date', format_datetime(facts.created_at.astimezone(UTC))), ('Message-ID', facts.message_id),
               *([('References', facts.references)] if facts.references else []), ('MIME-Version', '1.0'),
               ('Content-Type', 'text/plain; charset="utf-8"'), ('Content-Transfer-Encoding', 'base64'), ('Auto-Submitted', 'auto-generated')]
    return '\r\n'.join([*(f'{name}: {value}' for name, value in headers), '', *(encoded[i:i + 76] for i in range(0, len(encoded), 76)), '']).encode('ascii')


# The installed template versions. Add a version; do not change the function of a released one.
TEMPLATES = {TEMPLATE_VERSION: _outcome_v1}


def render(template_version: str, document: Mapping[str, Any], facts: MessageFacts) -> bytes:
    """The complete message in its wire form: ASCII bytes, each line with CR LF. An unknown version raises ``KeyError``."""
    return TEMPLATES[template_version](document, facts)
