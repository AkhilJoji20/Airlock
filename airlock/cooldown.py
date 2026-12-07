"""Control 2: version cooldown.

Poisoned releases are usually found and pulled within hours or days. So we
simply refuse to install any version younger than N days (default 7) and use
the newest version that is old enough instead. We don't need to detect
anything: we just refuse to be first.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from packaging.version import InvalidVersion, Version

DEFAULT_COOLDOWN_DAYS = 7


@dataclass
class Decision:
    latest: object = None            # newest stable release on PyPI
    chosen: object = None            # newest release that passes the cooldown (None = nothing passes)
    rejected: list = field(default_factory=list)  # newer releases skipped for being too fresh


def age_in_days(release, now) -> float:
    return (now - release.uploaded).total_seconds() / 86400


def _sort_key(release):
    return Version(release.version)


def choose_version(releases, cooldown_days=DEFAULT_COOLDOWN_DAYS, now=None,
                   allow_prereleases=False) -> Decision:
    """Pick the newest release that is at least `cooldown_days` old.

    Skipped entirely: yanked releases, versions that aren't valid version
    numbers, and pre-releases (alpha/beta/rc) unless allow_prereleases=True.
    """
    now = now or datetime.now(timezone.utc)
    limit = timedelta(days=cooldown_days)

    candidates = []
    for r in releases:
        if r.yanked:
            continue
        try:
            v = Version(r.version)
        except InvalidVersion:
            continue
        if v.is_prerelease and not allow_prereleases:
            continue
        candidates.append(r)

    candidates.sort(key=_sort_key, reverse=True)  # newest version first

    decision = Decision(latest=candidates[0] if candidates else None)
    for r in candidates:
        if now - r.uploaded >= limit:
            decision.chosen = r
            break
        decision.rejected.append(r)
    return decision
