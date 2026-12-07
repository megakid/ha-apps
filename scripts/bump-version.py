#!/usr/bin/env python3
"""Bump Network Optimizer and Network Optimizer Speedtest to a chosen upstream tag.

Stdlib-only (Python 3.10+). Never runs on a schedule; intended for manual CLI use
or GitHub Actions workflow_dispatch.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent
REPOS = {
    "network-optimizer": "ozark-connect/network-optimizer",
    "network-optimizer-speedtest": "ozark-connect/speedtest",
}
UPSTREAM_GITHUB = "Ozark-Connect/NetworkOptimizer"

SEMVER_RE = re.compile(
    r"^v?(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)(?:-(?P<pre>[0-9A-Za-z.-]+))?$"
)


def _http_json(url: str, headers: dict[str, str] | None = None) -> tuple[dict, dict[str, str]]:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        resp_headers = {k.lower(): v for k, v in resp.headers.items()}
        return body, resp_headers


def _ghcr_bearer_token(www_auth: str) -> str:
    params = dict(re.findall(r'(\w+)="([^"]+)"', www_auth))
    realm = params.get("realm")
    if not realm:
        raise RuntimeError(f"Could not parse WWW-Authenticate header: {www_auth}")
    query = {k: params[k] for k in ("service", "scope") if k in params}
    token_url = f"{realm}?{urllib.parse.urlencode(query)}"
    data, _ = _http_json(token_url)
    token = data.get("token") or data.get("access_token")
    if not token:
        raise RuntimeError(f"Empty bearer token from {realm}")
    return str(token)


def list_ghcr_tags(repo: str) -> set[str]:
    url = f"https://ghcr.io/v2/{repo}/tags/list?n=1000"
    headers: dict[str, str] = {}

    try:
        data, resp_headers = _http_json(url)
    except urllib.error.HTTPError as exc:
        if exc.code != 401:
            raise
        token = _ghcr_bearer_token(exc.headers.get("WWW-Authenticate", ""))
        headers = {"Authorization": f"Bearer {token}"}
        data, resp_headers = _http_json(url, headers=headers)

    tags: set[str] = set(data.get("tags") or [])
    while True:
        link = resp_headers.get("link", "")
        match = re.search(r'<([^>]+)>;\s*rel="next"', link)
        if not match:
            break
        next_url = urllib.parse.urljoin("https://ghcr.io", match.group(1))
        data, resp_headers = _http_json(next_url, headers=headers)
        tags.update(data.get("tags") or [])
    return tags


def parse_semver(tag: str) -> tuple[int, int, int, int, tuple[tuple[int, int | str], ...]] | None:
    m = SEMVER_RE.match(tag)
    if not m:
        return None
    major, minor, patch = int(m.group("major")), int(m.group("minor")), int(m.group("patch"))
    pre = m.group("pre")
    if pre is None:
        return (major, minor, patch, 1, ())
    # Split prerelease identifiers numerically when possible (e.g. preview19 -> ("preview", 19))
    parts: list[tuple[int, int | str]] = []
    for token in re.split(r"[.-]|(?<=\D)(?=\d)|(?<=\d)(?=\D)", pre):
        if not token:
            continue
        if token.isdigit():
            parts.append((0, int(token)))
        else:
            parts.append((1, token.lower()))
    return (major, minor, patch, 0, tuple(parts))


def select_latest(tags: Iterable[str], channel: str) -> str:
    candidates: list[tuple[tuple, str]] = []
    for raw in tags:
        # Upstream publishes tags without leading 'v' (e.g. 2.12.0, 2.12.0-preview19)
        if raw.startswith("v"):
            continue
        key = parse_semver(raw)
        if key is None:
            continue
        is_stable = key[3] == 1
        if channel == "stable" and not is_stable:
            continue
        candidates.append((key, raw))
    if not candidates:
        raise RuntimeError(f"No matching tags found for channel={channel!r}")
    candidates.sort(key=lambda item: item[0])
    return candidates[-1][1]


def fetch_release_notes(version: str) -> str | None:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "megakid-ha-apps"}
    gh_token = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if gh_token:
        headers["Authorization"] = f"Bearer {gh_token}"
    for tag in (f"v{version}", version):
        url = f"https://api.github.com/repos/{UPSTREAM_GITHUB}/releases/tags/{tag}"
        try:
            data, _ = _http_json(url, headers=headers)
            body = (data.get("body") or "").strip()
            if body:
                return body
        except urllib.error.HTTPError:
            continue
    return None


def replace_once(path: Path, pattern: str, replacement: str, dry_run: bool) -> bool:
    original = path.read_text(encoding="utf-8")
    updated, count = re.subn(pattern, replacement, original, flags=re.MULTILINE)
    if count == 0:
        raise RuntimeError(f"Pattern {pattern!r} not found in {path}")
    if updated == original:
        return False
    if not dry_run:
        path.write_text(updated, encoding="utf-8")
    return True


def update_changelog(path: Path, version: str, notes: str | None, dry_run: bool) -> bool:
    original = path.read_text(encoding="utf-8")
    header = f"## {version}"
    if re.search(rf"^##\s+{re.escape(version)}\s*$", original, flags=re.MULTILINE):
        return False
    entry = f"{header}\n\n"
    if notes:
        entry += f"{notes}\n\n"
    else:
        entry += f"- Bump upstream image to `{version}`.\n\n"

    if original.startswith("# "):
        first_nl = original.find("\n")
        updated = original[: first_nl + 1] + "\n" + entry + original[first_nl + 1 :].lstrip("\n")
    else:
        updated = f"# Changelog\n\n{entry}{original}"

    if not dry_run:
        path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Bump Network Optimizer HA apps version.")
    parser.add_argument(
        "--channel",
        choices=("stable", "preview"),
        default="stable",
        help="Release channel when --version is not provided (default: stable).",
    )
    parser.add_argument(
        "--version",
        default="",
        help="Explicit upstream version tag (e.g. 2.12.0 or 2.12.0-preview19). Overrides --channel.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print changes without writing files.")
    parser.add_argument(
        "--skip-verify",
        action="store_true",
        help="Skip GHCR tag existence check (only valid with --version).",
    )
    args = parser.parse_args()

    explicit = args.version.strip().lstrip("v")
    if explicit:
        target = explicit
        if not args.skip_verify:
            for app_name, ghcr_repo in REPOS.items():
                tags = list_ghcr_tags(ghcr_repo)
                if target not in tags:
                    raise SystemExit(f"Tag {target!r} not found in ghcr.io/{ghcr_repo} ({app_name})")
    else:
        tag_sets = [list_ghcr_tags(repo) for repo in REPOS.values()]
        common_tags = set.intersection(*tag_sets)
        target = select_latest(common_tags, args.channel)

    print(f"Target version: {target}")

    changed_files: list[Path] = []
    edits = [
        (
            ROOT / "network-optimizer" / "config.yaml",
            r'^version:\s*"[^"]+"$',
            f'version: "{target}"',
        ),
        (
            ROOT / "network-optimizer" / "build.yaml",
            r"ghcr\.io/ozark-connect/network-optimizer:[^\s]+",
            f"ghcr.io/ozark-connect/network-optimizer:{target}",
        ),
        (
            ROOT / "network-optimizer" / "Dockerfile",
            r"^ARG BUILD_FROM=ghcr\.io/ozark-connect/network-optimizer:[^\s]+$",
            f"ARG BUILD_FROM=ghcr.io/ozark-connect/network-optimizer:{target}",
        ),
        (
            ROOT / "network-optimizer-speedtest" / "config.yaml",
            r'^version:\s*"[^"]+"$',
            f'version: "{target}"',
        ),
    ]

    for path, pattern, replacement in edits:
        if replace_once(path, pattern, replacement, args.dry_run):
            changed_files.append(path)

    if changed_files:
        notes = fetch_release_notes(target)
        for app_dir in ("network-optimizer", "network-optimizer-speedtest"):
            changelog = ROOT / app_dir / "CHANGELOG.md"
            if update_changelog(changelog, target, notes, args.dry_run):
                changed_files.append(changelog)

    if changed_files:
        prefix = "[dry-run] Would update" if args.dry_run else "Updated"
        for p in changed_files:
            print(f"{prefix}: {p.relative_to(ROOT)}")
    else:
        print("Already up to date.")

    github_output = os.getenv("GITHUB_OUTPUT")
    if github_output and not args.dry_run:
        with open(github_output, "a", encoding="utf-8") as fh:
            fh.write(f"version={target}\n")
            fh.write(f"changed={'true' if changed_files else 'false'}\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
