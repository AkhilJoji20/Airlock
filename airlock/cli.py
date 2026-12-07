"""Command line: `airlock check <package>`.

Exit codes:
    0  a version passed the cooldown
    1  no version is old enough yet
    2  error (package not found, no network...)
"""

import argparse
import sys
from datetime import datetime, timezone

from . import __version__
from .cooldown import DEFAULT_COOLDOWN_DAYS, age_in_days, choose_version
from .pypi import PackageNotFound, fetch_package_json, parse_releases


def check(name, cooldown_days, allow_prereleases, out=print) -> int:
    try:
        data = fetch_package_json(name)
    except PackageNotFound as e:
        out(f"[error]    {e}")
        return 2
    except OSError as e:
        out(f"[error]    could not reach PyPI: {e}")
        return 2

    now = datetime.now(timezone.utc)
    decision = choose_version(parse_releases(data), cooldown_days, now, allow_prereleases)
    pkg = data["info"]["name"]

    if decision.latest is None:
        out(f"[error]    {pkg} has no installable stable releases")
        return 2

    out(f"[cooldown] policy: reject versions younger than {cooldown_days} days")
    out(f"[cooldown] latest on PyPI: {pkg} {decision.latest.version}")

    for r in decision.rejected:
        out(f"[cooldown] {r.version} uploaded {r.uploaded:%Y-%m-%d %H:%M} UTC "
            f"({age_in_days(r, now):.1f} days ago)  REJECTED")

    if decision.chosen is None:
        out(f"VERDICT: BLOCKED  no version of {pkg} is older than {cooldown_days} days yet")
        return 1

    c = decision.chosen
    out(f"[cooldown] {c.version} uploaded {c.uploaded:%Y-%m-%d} "
        f"({age_in_days(c, now):.1f} days ago)  PASS")
    if decision.rejected:
        out(f"VERDICT: USE OLDER  {pkg} {c.version} (newer versions are too fresh)")
    else:
        out(f"VERDICT: OK  {pkg} {c.version}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="airlock",
        description="Sandboxed installer for Python packages (in progress).",
    )
    parser.add_argument("--version", action="version", version=f"airlock {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="check which version of a package passes the cooldown")
    p_check.add_argument("package", help="package name on PyPI, e.g. requests")
    p_check.add_argument("--days", type=int, default=DEFAULT_COOLDOWN_DAYS,
                         help=f"cooldown in days (default {DEFAULT_COOLDOWN_DAYS})")
    p_check.add_argument("--pre", action="store_true", help="allow pre-releases (alpha, beta, rc)")

    args = parser.parse_args(argv)
    if args.command == "check":
        return check(args.package, args.days, args.pre)
    return 2


if __name__ == "__main__":
    sys.exit(main())
