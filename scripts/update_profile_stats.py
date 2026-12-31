#!/usr/bin/env python3
"""Refresh factual shell-echo ecosystem metadata inside README.md.

Uses only the Python standard library so GitHub Actions runs with zero external
dependencies and zero reliance on rate-limited third-party card services.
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
START_MARKER = "<!-- ECOSYSTEM_STATS:START -->"
END_MARKER = "<!-- ECOSYSTEM_STATS:END -->"

FEATURED_REPOS = [
    ("veronica", "Governance Plane", "https://shell-echo.github.io/veronica/"),
    ("sandbox", "Execution Plane", "https://shell-echo.github.io/sandbox/"),
    (
        "browser-client-monorepo",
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

CORE_SYSTEMS_BADGE_RE = re.compile(
    r"(https://img\.shields\.io/badge/Core_Systems-)\d+(_Active-[^\"']+\" alt=\")\d+( Active Systems\")"
)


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


def format_date(iso_ts: str | None) -> str:
    if not iso_ts:
        return "—"
    return iso_ts[:10]


def build_table(repos_by_name: dict[str, dict], total_docs: int | None) -> str:
    lines: list[str] = []
    lines.append("#### Core Ecosystem Snapshot")
    lines.append("")
    lines.append("| System | Layer | Language | License | Stars | Updated | Docs |")
    lines.append("| :--- | :--- | :--- | :--- | :---: | :---: | :--- |")

    for repo_name, layer, docs_url in FEATURED_REPOS:
        meta = repos_by_name.get(repo_name, {})
        lang = meta.get("language") or "—"
        spdx = (meta.get("license") or {}).get("spdx_id") or "—"
        stars = meta.get("stargazers_count", 0)
        updated = format_date(meta.get("pushed_at"))
        repo_url = f"https://github.com/{OWNER}/{repo_name}"
        lines.append(
            f"| [`{repo_name}`]({repo_url}) | {layer} | {lang} | {spdx} | {stars} | {updated} | [Docs]({docs_url}) |"
        )

    lines.append("")
    lines.append("#### Additional Public Repositories")
    lines.append("")
    lines.append("| Repository | Language | Stars | Summary |")
    lines.append("| :--- | :--- | :---: | :--- |")

    for repo_name in SECONDARY_REPOS:
        meta = repos_by_name.get(repo_name)
        if not meta:
            continue
        lang = meta.get("language") or "—"
        stars = meta.get("stargazers_count", 0)
        raw_desc = SUMMARY_OVERRIDES.get(repo_name) or meta.get("description") or "—"
        desc = raw_desc.replace("|", "\\|").strip()
        repo_url = f"https://github.com/{OWNER}/{repo_name}"
        lines.append(f"| [`{repo_name}`]({repo_url}) | {lang} | {stars} | {desc} |")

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


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or None
    repos = fetch_json(
        f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner",
        token=token,
    )
    repos_by_name = {r["name"]: r for r in repos if isinstance(r, dict) and "name" in r}

    total_docs: int | None = None
    try:
        sync_meta = fetch_json("https://shell-echo.github.io/sync-meta.json")
        if isinstance(sync_meta, dict) and isinstance(sync_meta.get("totalDocs"), int):
            total_docs = sync_meta["totalDocs"]
    except (urllib.error.URLError, ValueError, TimeoutError):
        total_docs = None

    block = f"{START_MARKER}\n{build_table(repos_by_name, total_docs)}\n{END_MARKER}"
    original = README_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        flags=re.DOTALL,
    )
    if not pattern.search(original):
        print(f"Markers {START_MARKER} / {END_MARKER} not found in {README_PATH}", file=sys.stderr)
        return 1

    active_count = len(FEATURED_REPOS)
    updated = pattern.sub(block, original, count=1)
    updated = CORE_SYSTEMS_BADGE_RE.sub(
        rf"\g<1>{active_count}\g<2>{active_count}\g<3>",
        updated,
        count=1,
    )
    if updated != original:
        README_PATH.write_text(updated, encoding="utf-8")
        print("README.md ecosystem snapshot updated.")
    else:
        print("README.md ecosystem snapshot already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
