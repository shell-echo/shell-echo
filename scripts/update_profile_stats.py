#!/usr/bin/env python3
"""Refresh factual shell-echo ecosystem metadata inside README.md.

Uses only the Python standard library so GitHub Actions runs with zero external
dependencies and zero reliance on rate-limited third-party card services.

Keeps high-signal engineering badges visible while aggregate GitHub stars are
below STAR_BADGE_THRESHOLD (100), and automatically promotes a live total-stars
badge once the ecosystem crosses that threshold.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OWNER = "shell-echo"
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
TOP_BADGES_START = "<!-- TOP_BADGES:START -->"
TOP_BADGES_END = "<!-- TOP_BADGES:END -->"
STATS_START = "<!-- ECOSYSTEM_STATS:START -->"
STATS_END = "<!-- ECOSYSTEM_STATS:END -->"

STAR_BADGE_THRESHOLD = 100

FEATURED_REPOS = [
    ("veronica", "Veronica", "Governance Plane", "https://shell-echo.github.io/veronica/"),
    ("sandbox", "Sandbox", "Execution Plane", "https://shell-echo.github.io/sandbox/"),
    (
        "browser-client-monorepo",
        "Browser Client",
        "Client Surface",
        "https://shell-echo.github.io/browser-client/",
    ),
]

SECONDARY_REPOS = [
    "sandbox-runtime-external-caller",
    "pdfium-flutter",
    "aliyun-number-auth",
    "python-server-template",
]

# Explicit English descriptions for repositories whose GitHub metadata is non-English.
SUMMARY_OVERRIDES = {
    "aliyun-number-auth": "Flutter plugin for Alibaba Cloud Number Auth SDK",
}


def fetch_json(url: str, token: str | None = None) -> dict | list:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "shell-echo-profile-updater",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_latest_release(repo_name: str, token: str | None = None) -> str | None:
    try:
        data = fetch_json(
            f"https://api.github.com/repos/{OWNER}/{repo_name}/releases/latest",
            token=token,
        )
        if isinstance(data, dict) and isinstance(data.get("tag_name"), str):
            tag = data["tag_name"].strip()
            return tag or None
    except (urllib.error.URLError, ValueError, TimeoutError):
        return None
    return None


def shields_escape(value: str) -> str:
    return value.replace("-", "--").replace("_", "__").replace(" ", "_")


def format_date(iso_ts: str | None) -> str:
    if not iso_ts:
        return "—"
    return iso_ts[:10]


def build_top_badges(active_count: int, total_stars: int) -> str:
    badges = [
        '  <a href="https://shell-echo.github.io/"><img src="https://img.shields.io/badge/Docs_Portal-shell--echo.github.io-059669?style=for-the-badge&amp;labelColor=18181b" height="26" alt="Docs Portal — shell-echo.github.io"></a>',
        f'  <a href="#01--veronica"><img src="https://img.shields.io/badge/Featured-{active_count}_Projects-27272a?style=for-the-badge&amp;labelColor=18181b" height="26" alt="Featured — {active_count} Projects"></a>',
    ]
    if total_stars >= STAR_BADGE_THRESHOLD:
        badges.append(
            f'  <a href="https://github.com/{OWNER}?tab=repositories"><img src="https://img.shields.io/github/stars/{OWNER}?style=for-the-badge&amp;logo=github&amp;logoColor=e4e4e7&amp;label=Stars&amp;labelColor=18181b&amp;color=27272a" height="26" alt="GitHub Stars"></a>'
        )
    else:
        badges.append(
            f'  <a href="https://github.com/{OWNER}?tab=repositories"><img src="https://img.shields.io/badge/License-MIT-27272a?style=for-the-badge&amp;labelColor=18181b" height="26" alt="License — MIT"></a>'
        )
    badges.append(
        '  <a href="https://shell-echo.github.io/"><img src="https://img.shields.io/badge/Self--Hosted-Zero_Lock--In-047857?style=for-the-badge&amp;labelColor=18181b" height="26" alt="Self-Hosted — Zero Lock-In"></a>'
    )
    return "<p>\n" + "\n".join(badges) + "\n</p>"


def update_release_badges(text: str, releases: dict[str, str | None]) -> str:
    updated = text
    for repo_name, display_name, _, _ in FEATURED_REPOS:
        tag = releases.get(repo_name)
        if not tag:
            continue
        escaped_tag = shields_escape(tag)
        pattern = re.compile(
            rf'<a href="https://github\.com/{re.escape(OWNER)}/{re.escape(repo_name)}/releases/tag/[^"]+">'
            r'<img src="https://img\.shields\.io/badge/Release-[^"]+-27272a\?style=for-the-badge&amp;labelColor=18181b" '
            r'height="26" alt="[^"]+"></a>'
        )
        replacement = (
            f'<a href="https://github.com/{OWNER}/{repo_name}/releases/tag/{tag}">'
            f'<img src="https://img.shields.io/badge/Release-{escaped_tag}-27272a?style=for-the-badge&amp;labelColor=18181b" '
            f'height="26" alt="{display_name} Release {tag}"></a>'
        )
        updated = pattern.sub(replacement, updated, count=1)
    return updated


def build_table(
    repos_by_name: dict[str, dict],
    releases: dict[str, str | None],
    total_docs: int | None,
    total_stars: int,
) -> str:
    show_stars = total_stars >= STAR_BADGE_THRESHOLD
    lines: list[str] = []
    lines.append("#### Featured Track Snapshot")
    lines.append("")
    if show_stars:
        lines.append("| System | Layer | Language | Release | License | Stars | Updated | Docs |")
        lines.append("| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |")
    else:
        lines.append("| System | Layer | Language | Release | License | Updated | Docs |")
        lines.append("| :--- | :--- | :--- | :---: | :---: | :---: | :--- |")

    for repo_name, _, layer, docs_url in FEATURED_REPOS:
        meta = repos_by_name.get(repo_name, {})
        lang = meta.get("language") or "—"
        spdx = (meta.get("license") or {}).get("spdx_id") or "—"
        stars = meta.get("stargazers_count", 0)
        updated = format_date(meta.get("pushed_at"))
        repo_url = f"https://github.com/{OWNER}/{repo_name}"
        tag = releases.get(repo_name)
        release_cell = (
            f"[`{tag}`](https://github.com/{OWNER}/{repo_name}/releases/tag/{tag})"
            if tag
            else "—"
        )
        if show_stars:
            lines.append(
                f"| [`{repo_name}`]({repo_url}) | {layer} | {lang} | {release_cell} | {spdx} | {stars} | {updated} | [Docs]({docs_url}) |"
            )
        else:
            lines.append(
                f"| [`{repo_name}`]({repo_url}) | {layer} | {lang} | {release_cell} | {spdx} | {updated} | [Docs]({docs_url}) |"
            )

    lines.append("")
    lines.append("#### Additional Public Repositories")
    lines.append("")
    if show_stars:
        lines.append("| Repository | Language | Stars | Summary |")
        lines.append("| :--- | :--- | :---: | :--- |")
    else:
        lines.append("| Repository | Language | Updated | Summary |")
        lines.append("| :--- | :--- | :---: | :--- |")

    for repo_name in SECONDARY_REPOS:
        meta = repos_by_name.get(repo_name)
        if not meta:
            continue
        lang = meta.get("language") or "—"
        stars = meta.get("stargazers_count", 0)
        updated = format_date(meta.get("pushed_at"))
        raw_desc = SUMMARY_OVERRIDES.get(repo_name) or meta.get("description") or "—"
        desc = raw_desc.replace("|", "\\|").strip()
        repo_url = f"https://github.com/{OWNER}/{repo_name}"
        if show_stars:
            lines.append(f"| [`{repo_name}`]({repo_url}) | {lang} | {stars} | {desc} |")
        else:
            lines.append(f"| [`{repo_name}`]({repo_url}) | {lang} | {updated} | {desc} |")

    meta_parts = [f"Synced `{datetime.now(timezone.utc).strftime('%Y-%m-%d')} UTC`"]
    if total_docs:
        meta_parts.append(
            f"`{total_docs}` docs indexed on [`shell-echo.github.io`](https://shell-echo.github.io/) ([source](https://github.com/shell-echo/shell-echo.github.io))"
        )
    else:
        meta_parts.append(
            "Docs portal: [`shell-echo.github.io`](https://shell-echo.github.io/) ([source](https://github.com/shell-echo/shell-echo.github.io))"
        )
    lines.append("")
    lines.append(f"<sub>{' · '.join(meta_parts)}</sub>")
    return "\n".join(lines)


def replace_block(text: str, start: str, end: str, body: str) -> str:
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), flags=re.DOTALL)
    if not pattern.search(text):
        raise ValueError(f"Markers {start} / {end} not found in {README_PATH}")
    return pattern.sub(f"{start}\n{body}\n{end}", text, count=1)


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or None
    repos = fetch_json(
        f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner",
        token=token,
    )
    repos_by_name = {r["name"]: r for r in repos if isinstance(r, dict) and "name" in r}
    total_stars = sum(
        int(r.get("stargazers_count", 0))
        for r in repos_by_name.values()
        if isinstance(r.get("stargazers_count"), int)
    )

    releases: dict[str, str | None] = {}
    for repo_name, _, _, _ in FEATURED_REPOS:
        releases[repo_name] = fetch_latest_release(repo_name, token=token)

    total_docs: int | None = None
    try:
        sync_meta = fetch_json("https://shell-echo.github.io/sync-meta.json")
        if isinstance(sync_meta, dict) and isinstance(sync_meta.get("totalDocs"), int):
            total_docs = sync_meta["totalDocs"]
    except (urllib.error.URLError, ValueError, TimeoutError):
        total_docs = None

    original = README_PATH.read_text(encoding="utf-8")
    try:
        updated = replace_block(
            original,
            TOP_BADGES_START,
            TOP_BADGES_END,
            build_top_badges(len(FEATURED_REPOS), total_stars),
        )
        updated = update_release_badges(updated, releases)
        updated = replace_block(
            updated,
            STATS_START,
            STATS_END,
            build_table(repos_by_name, releases, total_docs, total_stars),
        )
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if updated != original:
        README_PATH.write_text(updated, encoding="utf-8")
        print("README.md ecosystem snapshot updated.")
    else:
        print("README.md ecosystem snapshot already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
