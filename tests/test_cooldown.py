"""Tests for the cooldown check. They use fake PyPI data and a fixed "now",
so they never need the internet and always give the same result."""

from datetime import datetime, timedelta, timezone

from airlock.cooldown import choose_version
from airlock.pypi import parse_releases

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


def fake_pypi(*versions):
    """Build fake PyPI JSON. Each item is (version, days_ago) or (version, days_ago, yanked)."""
    releases = {}
    for item in versions:
        version, days_ago, *rest = item
        yanked = rest[0] if rest else False
        uploaded = NOW - timedelta(days=days_ago)
        releases[version] = [{
            "upload_time_iso_8601": uploaded.isoformat().replace("+00:00", "Z"),
            "yanked": yanked,
        }]
    return {"releases": releases}


def decide(data, days=7, **kwargs):
    return choose_version(parse_releases(data), days, NOW, **kwargs)


def test_old_latest_version_passes():
    d = decide(fake_pypi(("1.0.0", 100), ("1.1.0", 30)))
    assert d.chosen.version == "1.1.0"
    assert d.rejected == []


def test_fresh_version_is_rejected_and_older_one_chosen():
    # 2.4.6 came out 3 hours ago, like the poisoned mistralai release
    d = decide(fake_pypi(("2.4.5", 40), ("2.4.6", 0.125)))
    assert d.chosen.version == "2.4.5"
    assert [r.version for r in d.rejected] == ["2.4.6"]


def test_every_version_too_fresh_means_blocked():
    d = decide(fake_pypi(("0.1.0", 2), ("0.2.0", 1)))
    assert d.chosen is None
    assert len(d.rejected) == 2


def test_versions_sorted_by_number_not_text():
    # as text "1.10.0" < "1.9.0", but as a version 1.10.0 is newer
    d = decide(fake_pypi(("1.9.0", 200), ("1.10.0", 100)))
    assert d.latest.version == "1.10.0"


def test_yanked_release_is_skipped():
    d = decide(fake_pypi(("3.0.0", 60), ("3.0.1", 30, True)))
    assert d.chosen.version == "3.0.0"


def test_prereleases_skipped_unless_allowed():
    data = fake_pypi(("1.0.0", 90), ("2.0.0rc1", 30))
    assert decide(data).chosen.version == "1.0.0"
    assert decide(data, allow_prereleases=True).chosen.version == "2.0.0rc1"


def test_custom_cooldown_length():
    data = fake_pypi(("1.0.0", 60), ("1.1.0", 10))
    assert decide(data, days=7).chosen.version == "1.1.0"
    assert decide(data, days=14).chosen.version == "1.0.0"


def test_upload_time_is_earliest_file():
    # a version uploaded as a wheel first, then an sdist a day later
    data = {"releases": {"1.0.0": [
        {"upload_time_iso_8601": "2026-12-01T10:00:00Z", "yanked": False},
        {"upload_time_iso_8601": "2026-12-02T10:00:00Z", "yanked": False},
    ]}}
    (release,) = parse_releases(data)
    assert release.uploaded == datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
