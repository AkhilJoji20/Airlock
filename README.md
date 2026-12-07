# Airlock 🛡️

![tests](https://github.com/AkhilJoji20/airlock/actions/workflows/tests.yml/badge.svg)

> 🚧 **Work in progress.** Version 0.1: the version cooldown works. The other controls are being built (see the roadmap).

**Airlock is a sandboxed installer for Python packages.** It's a wrapper around `pip install` that assumes every package might be malicious, and makes that assumption safe.

## Why

In 2026, official releases of popular libraries (litellm in March, mistralai and guardrails-ai in May) were replaced with credential-stealing versions for a few hours. They came from the real maintainers' accounts and passed integrity checks, so there was nothing for a scanner to detect. The people who got hit installed exactly the package they meant to, from exactly where they meant to get it.

Instead of asking *"is this package malicious?"*, which an attacker can fool, Airlock asks *"what if it is?"* and removes what malicious code would need to do harm.

**Detection can be evaded. Capability removal cannot.**

## The four controls

| # | Control | What it does | What it stops | Status |
|---|---|---|---|---|
| 1 | Wheels-only fetch | Download pre-built wheels only, so no `setup.py` runs | Code running at install time | 🔜 planned |
| 2 | **Version cooldown** | Refuse versions younger than 7 days, use the newest older one | Freshly poisoned releases | ✅ **working** |
| 3 | Sandboxed install | Install into a staging folder; build sdists in Docker with no network and no home folder | Code that has to run to install | 🔜 planned |
| 4 | Structural gate | Scan the staging folder for `.pth` files and import-time network code before copying | Payloads that fire later | 🔜 planned |

## What works now: `airlock check`

```bash
pip install -e .
airlock check requests
```

```
[cooldown] policy: reject versions younger than 7 days
[cooldown] latest on PyPI: requests 2.34.2
[cooldown] 2.34.2 uploaded 2026-05-14 (206.4 days ago)  PASS
VERDICT: OK  requests 2.34.2
```

When the newest version is too fresh, Airlock falls back to the newest version that's old enough:

```
airlock check requests --days 400
...
[cooldown] 2.33.0 uploaded 2026-03-25 15:10 UTC (256.6 days ago)  REJECTED
[cooldown] 2.32.5 uploaded 2025-08-18 (475.3 days ago)  PASS
VERDICT: USE OLDER  requests 2.32.5 (newer versions are too fresh)
```

| Option | Meaning |
|---|---|
| `--days N` | cooldown length (default 7) |
| `--pre` | allow pre-releases (alpha, beta, rc) |

Yanked releases are always skipped. The command exits with `0` if a version passes, `1` if every version is too fresh, and `2` on errors.

### How the cooldown works

1. Ask PyPI's JSON API (`https://pypi.org/pypi/<package>/json`) for every release.
2. Use the earliest file upload time of each version as its release date.
3. Skip yanked releases and pre-releases.
4. Go from newest to oldest and pick the first one at least N days old.

## Roadmap

- [x] Version cooldown with fallback (control 2)
- [ ] Wheels-only fetch with `pip download --only-binary=:all:` (control 1)
- [ ] Staging folder and Docker sandbox for sdists (control 3)
- [ ] Structural gate: `.pth` files and import-time network code (control 4)
- [ ] `airlock.yaml` policy file (cooldown, allowlist)
- [ ] Six harmless mock "malicious" packages to test against
- [ ] Evaluation: containment rate, false positives on the top 50 packages, overhead
- [ ] GitHub Action that fails a build on a blocked package

## Limitations

Airlock protects the moment of installation. A package that installs cleanly but turns malicious at runtime, inside an app that legitimately needs network and credentials, is out of scope. No install-time control can catch that.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

The tests use fake PyPI data and a fixed date, so they run offline.

## License

MIT
