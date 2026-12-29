"""Exact human target and operator-owned value policy for the one detail kind of a task."""

from dataclasses import dataclass
import re
from urllib.parse import urlsplit

from smi_ingestion.evidence import EvidenceError


NICKNAME, PROFILE_METRICS, POST_HISTORY = 'nickname', 'profile_metrics', 'post_history'
# Policy version, then field, then the requested names in order. A changed list of names needs a new version; an old version stays.
DETAIL_NAMES: dict[str, dict[str, tuple[str, ...]]] = {
    'supplementary-detail-v1': {
        PROFILE_METRICS: ('brightdata.followers.v1', 'brightdata.following.v1', 'brightdata.likes.v1', 'brightdata.videos_count.v1'),
        POST_HISTORY: ('author_account', 'post_url', 'published_at', 'brightdata.play_count.v1', 'brightdata.digg_count.v1',
                       'brightdata.comment_count.v1', 'brightdata.share_count.v1', 'brightdata.collect_count.v1')}}
# The triples of version, field and route that can run.
INSTALLED_DETAILS = frozenset({
    ('missing-nickname-v1', NICKNAME, 'brightdata-tiktok-profile'),
    ('supplementary-detail-v1', PROFILE_METRICS, 'brightdata-tiktok-detail'),
    ('supplementary-detail-v1', POST_HISTORY, 'brightdata-tiktok-detail')})
KIND_RECORDS = {NICKNAME: 1, PROFILE_METRICS: 1, POST_HISTORY: 10}


@dataclass(frozen=True)
class ProfileSupplement:
    """Explicit supplied profile reference and expected stable ID; handles grant no identity."""

    profile_url: str
    native_id: str

    def validate(self) -> None:
        """Require one canonical direct profile URL and a numeric native identity."""
        try:
            parsed = urlsplit(self.profile_url)
            valid = (isinstance(self.native_id, str) and re.fullmatch(r'[0-9]{1,30}', self.native_id)
                and parsed.scheme == 'https' and parsed.netloc == 'www.tiktok.com'
                and re.fullmatch(r'/@[A-Za-z0-9._]{1,64}', parsed.path)
                and not parsed.query and not parsed.fragment)
        except (TypeError, ValueError, AttributeError):
            valid = False
        if not valid:
            raise EvidenceError('invalid_profile_supplement_scope')


@dataclass(frozen=True)
class SupplementationPolicy:
    """Trusted policy of one detail kind; value points are configured estimates, not source truth.

    ``field`` is one kind: ``nickname`` of any version, or a kind that ``DETAIL_NAMES`` has for the version. The route can
    be a name that is not installed for the kind: the detail step then stops with no request and no fallback.
    """

    version: str = 'missing-nickname-v1'
    field: str = 'nickname'
    route: str = 'brightdata-tiktok-profile'
    max_capture_age_seconds: int = 86400
    expected_information_value: int = 1
    minimum_information_value: int = 1

    def validate(self) -> None:
        """Validate the kind, its version and finite operator estimates before pinning approval."""
        if (not isinstance(self.version, str) or not 1 <= len(self.version) <= 100
                or not isinstance(self.field, str) or self.field != NICKNAME and self.field not in DETAIL_NAMES.get(self.version, {})
                or not isinstance(self.route, str) or not 1 <= len(self.route) <= 100
                or any(type(v) is not int or not 0 <= v <= 31_536_000 for v in (
                    self.max_capture_age_seconds, self.expected_information_value, self.minimum_information_value))):
            raise EvidenceError('invalid_supplementation_policy')


def is_installed(version: str, field: str, route: str) -> bool:
    """Whether a policy can run. ``nickname`` ignores the version, as each pinned nickname policy does."""
    if field == NICKNAME:
        return any((kind, name) == (field, route) for _, kind, name in INSTALLED_DETAILS)
    return (version, field, route) in INSTALLED_DETAILS


def requested_names(version: str, field: str) -> tuple[str, ...]:
    """The names that a policy requests, in order. A nickname policy requests the one name ``nickname``."""
    return (NICKNAME,) if field == NICKNAME else DETAIL_NAMES[version][field]


def planned_records(field: str, max_records: int) -> int:
    """The record bound of a detail request before a run exists: the broad step uses one record of the task limit."""
    return min(KIND_RECORDS[field], max_records - 1)
