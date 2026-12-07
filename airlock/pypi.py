"""Talk to PyPI: get a package's releases and when each one was uploaded.

PyPI has a free JSON API: https://pypi.org/pypi/<package>/json
For every version it lists the uploaded files, each with an upload time and
a "yanked" flag (yanked = the maintainer pulled it, usually because it was broken
or malicious).
"""

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime

PYPI_URL = "https://pypi.org/pypi/{name}/json"


class PackageNotFound(Exception):
    pass


@dataclass
class Release:
    version: str
    uploaded: datetime  # when the first file of this version was uploaded
    yanked: bool        # True only if every file of this version was yanked


def fetch_package_json(name: str, timeout: float = 10.0) -> dict:
    """Download the package's metadata from PyPI."""
    url = PYPI_URL.format(name=name)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise PackageNotFound(f"'{name}' does not exist on PyPI") from None
        raise


def parse_releases(data: dict) -> list:
    """Turn PyPI's JSON into a list of Release objects.

    A version can have several files (a wheel per platform, an sdist...).
    We treat the version's upload time as its EARLIEST file, because that is
    when the version first became installable.
    """
    releases = []
    for version, files in data.get("releases", {}).items():
        if not files:  # versions with no files can't be installed
            continue
        uploaded = min(
            datetime.fromisoformat(f["upload_time_iso_8601"].replace("Z", "+00:00"))
            for f in files
        )
        yanked = all(f.get("yanked", False) for f in files)
        releases.append(Release(version, uploaded, yanked))
    return releases
