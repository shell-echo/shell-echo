#!/usr/bin/env python3
"""Refresh factual shell-echo ecosystem metadata and 52-week signal activity SVGs.

Uses only the Python standard library so GitHub Actions runs with zero external
dependencies and zero reliance on rate-limited third-party card services.

Keeps high-signal engineering badges visible while aggregate GitHub stars are
below STAR_BADGE_THRESHOLD (100), automatically promotes a live total-stars
badge once the ecosystem crosses that threshold, and renders dual-theme
52-week emerald signal telemetry SVGs (assets/activity-{dark,light}.svg).
"""

from __future__ import annotations

import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OWNER = "shell-echo"
REPO_ROOT = Path(__file__).resolve().parent.parent
README_PATH = REPO_ROOT / "README.md"
ASSETS_DIR = REPO_ROOT / "assets"
ACTIVITY_DARK_PATH = ASSETS_DIR / "activity-dark.svg"
ACTIVITY_LIGHT_PATH = ASSETS_DIR / "activity-light.svg"

TOP_BADGES_START = "<!-- TOP_BADGES:START -->"
TOP_BADGES_END = "<!-- TOP_BADGES:END -->"
STATS_START = "<!-- ECOSYSTEM_STATS:START -->"
STATS_END = "<!-- ECOSYSTEM_STATS:END -->"

STAR_BADGE_THRESHOLD = 100
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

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

ACTIVITY_THEMES = {
    "dark": {
        "bg_start": "#0d0e11",
        "bg_mid": "#09090b",
        "bg_end": "#0b0e0d",
        "header_bg": "#111315",
        "border": "#27272a",
        "border_strong": "#3f3f46",
        "grid_line": "rgba(255,255,255,0.042)",
        "grid_v": "rgba(255,255,255,0.055)",
        "baseline": "rgba(52,211,153,0.24)",
        "text_primary": "#fafafa",
        "text_secondary": "#a1a1aa",
        "text_muted": "#71717a",
        "emerald_deep": "#059669",
        "emerald": "#10b981",
        "emerald_laser": "#34d399",
        "emerald_core": "#a7f3d0",
        "quiet_dot": "rgba(52,211,153,0.24)",
        "area_top_op": "0.24",
        "area_mid_op": "0.08",
        "crest_halo_op": "0.26",
        "scan_tail_op": "0.10",
        "scan_line_op": "0.48",
        "beam_mid_op": "0.72",
        "beam_core_op": "0.96",
        "bar_bot_op": "0.52",
        "peak_cap": "#a7f3d0",
    },
    "light": {
        "bg_start": "#ffffff",
        "bg_mid": "#fafafa",
        "bg_end": "#f4f6f5",
        "header_bg": "#fafafa",
        "border": "#e4e4e7",
        "border_strong": "#a1a1aa",
        "grid_line": "rgba(9,9,11,0.05)",
        "grid_v": "rgba(9,9,11,0.06)",
        "baseline": "rgba(5,150,105,0.24)",
        "text_primary": "#09090b",
        "text_secondary": "#52525b",
        "text_muted": "#71717a",
        "emerald_deep": "#047857",
        "emerald": "#059669",
        "emerald_laser": "#10b981",
        "emerald_core": "#a7f3d0",
        "quiet_dot": "rgba(5,150,105,0.24)",
        "area_top_op": "0.18",
        "area_mid_op": "0.05",
        "crest_halo_op": "0.18",
        "scan_tail_op": "0.06",
        "scan_line_op": "0.34",
        "beam_mid_op": "0.55",
        "beam_core_op": "0.86",
        "bar_bot_op": "0.58",
        "peak_cap": "#047857",
    },
}


class RateLimitError(Exception):
    """Raised when GitHub API signals HTTP 403/429 rate limiting."""


def _make_headers(token: str | None = None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "shell-echo-profile-updater",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_json(url: str, token: str | None = None) -> dict | list:
    req = urllib.request.Request(url, headers=_make_headers(token))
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
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError, TimeoutError):
        return None
    return None


def fetch_repo_participation(
    repo_name: str,
    token: str | None = None,
    max_attempts: int = 3,
    retry_delay: float = 1.5,
) -> list[int] | None:
    """Fetch 52-week weekly commit counts for one repository.

    Handles HTTP 202 (GitHub stats warming) with short retry and HTTP 204
    (empty repo) as 52 zeros. Raises RateLimitError on HTTP 403/429 so callers
    can preserve existing SVGs without partial corruption.
    """
    url = f"https://api.github.com/repos/{OWNER}/{repo_name}/stats/participation"
    for attempt in range(max_attempts):
        req = urllib.request.Request(url, headers=_make_headers(token))
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                if resp.status == 204:
                    return [0] * 52
                if resp.status == 202:
                    if attempt + 1 < max_attempts:
                        time.sleep(retry_delay)
                        continue
                    return None
                raw = resp.read().decode("utf-8").strip()
                if not raw:
                    return [0] * 52
                data = json.loads(raw)
                if not isinstance(data, dict):
                    return None
                series = data.get("all")
                if not (isinstance(series, list) and len(series) == 52):
                    series = data.get("owner")
                if isinstance(series, list) and len(series) == 52:
                    return [max(0, int(v)) for v in series]
                return None
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 429):
                raise RateLimitError(f"HTTP {exc.code} while fetching participation for {repo_name}") from exc
            if exc.code == 204:
                return [0] * 52
            return None
        except (urllib.error.URLError, http.client.HTTPException, OSError, TimeoutError):
            if attempt + 1 < max_attempts:
                time.sleep(retry_delay)
                continue
            return None
        except ValueError:
            return None
    return None


def fetch_weekly_activity(repos: list[dict], token: str | None = None) -> list[int] | None:
    """Aggregate 52-week commit counts across all non-fork public source repos."""
    source_repos = sorted(
        (
            r
            for r in repos
            if isinstance(r, dict)
            and isinstance(r.get("name"), str)
            and not r.get("fork", False)
            and not r.get("private", False)
        ),
        key=lambda r: r["name"],
    )
    if not source_repos:
        return None

    totals = [0] * 52
    for repo in source_repos:
        name = repo["name"]
        if repo.get("size") == 0:
            continue
        try:
            weekly = fetch_repo_participation(name, token=token)
        except RateLimitError as exc:
            print(f"Warning: {exc}; preserving existing activity SVGs.", file=sys.stderr)
            return None
        if weekly is None:
            print(
                f"Warning: incomplete participation stats for {name}; preserving existing activity SVGs.",
                file=sys.stderr,
            )
            return None
        totals = [acc + val for acc, val in zip(totals, weekly)]
    return totals


def render_activity_svg(weekly: list[int], mode: str) -> str:
    """Render a self-contained 1300x92 obsidian/platinum 52-week signal SVG."""
    if len(weekly) != 52:
        raise ValueError(f"Expected 52 weekly buckets, got {len(weekly)}")
    t = ACTIVITY_THEMES[mode]
    is_dark = mode == "dark"

    total_commits = sum(weekly)
    active_weeks = sum(1 for v in weekly if v > 0)
    max_commits = max(weekly) if weekly else 0
    peak_idx = weekly.index(max_commits) if max_commits > 0 else -1

    commit_label = "COMMIT" if total_commits == 1 else "COMMITS"
    week_label = "ACTIVE WEEK" if active_weeks == 1 else "ACTIVE WEEKS"

    # Plot coordinate system (viewBox 1300x92)
    x_start = 34.0
    x_end = 1266.0
    step = (x_end - x_start) / 51.0
    bar_w = 10.4
    y_base = 79.0
    max_bar_h = 41.0

    bar_elements: list[str] = []
    cap_elements: list[str] = []
    crest_points: list[tuple[float, float]] = []

    for idx, count in enumerate(weekly):
        cx = x_start + idx * step
        if count > 0 and max_commits > 0:
            # Smooth power-root curve keeps both quiet sprints and peaks legible
            norm = (count / max_commits) ** 0.58
            h = max(3.2, norm * max_bar_h)
            y_top = y_base - h
            bx = cx - bar_w / 2.0
            op = 0.60 + 0.38 * norm
            bar_elements.append(
                f'<rect x="{bx:.1f}" y="{y_top:.1f}" width="{bar_w:.1f}" '
                f'height="{h:.1f}" rx="2" fill="url(#barGrad)" opacity="{op:.2f}"/>'
            )
            if norm >= 0.62:
                cap_elements.append(
                    f'<rect x="{bx:.1f}" y="{y_top:.1f}" width="{bar_w:.1f}" '
                    f'height="1.8" rx="0.9" fill="{t["peak_cap"]}" opacity="0.92"/>'
                )
            crest_points.append((cx, y_top))
        else:
            # Calibrated quiet-week baseline dot so all 52 weeks remain plotted
            dw = 5.6
            dh = 2.2
            bar_elements.append(
                f'<rect x="{cx - dw / 2.0:.1f}" y="{y_base - dh:.1f}" width="{dw:.1f}" '
                f'height="{dh:.1f}" rx="1.1" fill="{t["quiet_dot"]}"/>'
            )
            crest_points.append((cx, y_base - 0.9))

    polyline_pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in crest_points)
    area_path = (
        f"M {crest_points[0][0]:.1f},{y_base:.1f} "
        + " ".join(f"L {x:.1f},{y:.1f}" for x, y in crest_points)
        + f" L {crest_points[-1][0]:.1f},{y_base:.1f} Z"
    )

    # Subtle quarterly graticule ticks (weeks 0, 13, 26, 39, 51)
    q_markers: list[str] = []
    for q_idx in (0, 13, 26, 39, 51):
        qx = x_start + q_idx * step
        q_markers.append(
            f'<line x1="{qx:.1f}" y1="35" x2="{qx:.1f}" y2="{y_base:.1f}" '
            f'stroke="{t["grid_v"]}" stroke-width="1" stroke-dasharray="2 3"/>'
        )
        q_markers.append(
            f'<line x1="{qx:.1f}" y1="{y_base:.1f}" x2="{qx:.1f}" y2="{y_base + 3.2:.1f}" '
            f'stroke="{t["emerald"]}" stroke-width="1" opacity="0.48"/>'
        )

    peak_marker = ""
    if peak_idx >= 0:
        px, py = crest_points[peak_idx]
        peak_marker = (
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="none" '
            f'stroke="{t["emerald_laser"]}" stroke-width="1" opacity="0.55"/>'
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.2" fill="{t["peak_cap"]}"/>'
        )

    last_x, last_y = crest_points[-1]
    terminal_beacon = (
        f'<circle class="led-ring" cx="{last_x:.1f}" cy="{last_y:.1f}" r="4.6" '
        f'fill="none" stroke="{t["emerald_laser"]}" stroke-width="1"/>'
        f'<circle class="led" cx="{last_x:.1f}" cy="{last_y:.1f}" r="2.4" fill="{t["emerald_laser"]}"/>'
    )

    crest_end_color = t["emerald_core"] if is_dark else t["emerald_deep"]
    stat_accent = t["emerald_laser"] if is_dark else t["emerald_deep"]

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1300 92" width="1300" height="92" role="img" aria-labelledby="title desc">
  <title id="title">shell-echo · Signal Telemetry — 52-Week Commit Pulse</title>
  <desc id="desc">Self-hosted 52-week commit activity strip across shell-echo public source repositories: {total_commits:,} {commit_label.lower()} across {active_weeks} {week_label.lower()}.</desc>
  <style>
    @keyframes beamTop {{
      0% {{ transform: translateX(-360px); opacity: 0; }}
      14% {{ opacity: 1; }}
      66% {{ transform: translateX(1360px); opacity: 1; }}
      76%, 100% {{ transform: translateX(1360px); opacity: 0; }}
    }}
    @keyframes scanSweep {{
      0% {{ transform: translateX(0px); opacity: 0; }}
      6% {{ opacity: 1; }}
      86% {{ transform: translateX(1332px); opacity: 1; }}
      94%, 100% {{ transform: translateX(1332px); opacity: 0; }}
    }}
    @keyframes led {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.36; }}
    }}
    @keyframes ledRing {{
      0%, 100% {{ opacity: 0.48; transform: scale(1); }}
      50% {{ opacity: 0.14; transform: scale(1.42); }}
    }}
    .beam-top {{ animation: beamTop 8.4s cubic-bezier(.4, 0, .2, 1) infinite; }}
    .scan-cursor {{ animation: scanSweep 7.6s linear infinite; }}
    .led {{ animation: led 2.8s ease-in-out infinite; }}
    .led-ring {{ transform-box: fill-box; transform-origin: center; animation: ledRing 2.8s ease-in-out infinite; }}
    @media (prefers-reduced-motion: reduce) {{ * {{ animation: none !important; }} }}
  </style>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg_start']}"/>
      <stop offset="55%" stop-color="{t['bg_mid']}"/>
      <stop offset="100%" stop-color="{t['bg_end']}"/>
    </linearGradient>
    <linearGradient id="beamGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['emerald_deep']}" stop-opacity="0"/>
      <stop offset="30%" stop-color="{t['emerald']}" stop-opacity="{t['beam_mid_op']}"/>
      <stop offset="65%" stop-color="{t['emerald_core']}" stop-opacity="{t['beam_core_op']}"/>
      <stop offset="85%" stop-color="{t['emerald_laser']}" stop-opacity="{t['beam_mid_op']}"/>
      <stop offset="100%" stop-color="{t['emerald_deep']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="barGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['emerald_laser']}" stop-opacity="0.98"/>
      <stop offset="52%" stop-color="{t['emerald']}" stop-opacity="0.88"/>
      <stop offset="100%" stop-color="{t['emerald_deep']}" stop-opacity="{t['bar_bot_op']}"/>
    </linearGradient>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['emerald_laser']}" stop-opacity="{t['area_top_op']}"/>
      <stop offset="62%" stop-color="{t['emerald']}" stop-opacity="{t['area_mid_op']}"/>
      <stop offset="100%" stop-color="{t['emerald_deep']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="crestGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['emerald_deep']}" stop-opacity="0.72"/>
      <stop offset="45%" stop-color="{t['emerald']}" stop-opacity="0.95"/>
      <stop offset="85%" stop-color="{t['emerald_laser']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{crest_end_color}" stop-opacity="1"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['emerald']}" stop-opacity="0"/>
      <stop offset="68%" stop-color="{t['emerald_laser']}" stop-opacity="{t['scan_tail_op']}"/>
      <stop offset="100%" stop-color="{t['emerald_laser']}" stop-opacity="{t['scan_line_op']}"/>
    </linearGradient>
    <linearGradient id="scanLineV" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['emerald_laser']}" stop-opacity="0"/>
      <stop offset="30%" stop-color="{t['emerald_laser']}" stop-opacity="{t['scan_line_op']}"/>
      <stop offset="100%" stop-color="{t['emerald_laser']}" stop-opacity="{t['scan_line_op']}"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="1298" height="90" rx="14"/>
    </clipPath>
    <clipPath id="plotClip">
      <rect x="24" y="30" width="1252" height="54"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <rect x="1" y="1" width="1298" height="90" rx="14" fill="url(#bg)"/>

    <!-- Top Telemetry Bar -->
    <rect x="1" y="1" width="1298" height="27" fill="{t['header_bg']}"/>
    <rect class="beam-top" x="0" y="0.6" width="320" height="2" rx="1" fill="url(#beamGrad)"/>
    <line x1="0" y1="28.5" x2="1300" y2="28.5" stroke="{t['border']}" stroke-width="1"/>

    <circle class="led-ring" cx="25" cy="14.5" r="4.5" fill="none" stroke="{t['emerald_laser']}" stroke-width="1"/>
    <circle class="led" cx="25" cy="14.5" r="2.6" fill="{t['emerald_laser']}"/>
    <text x="38" y="18" fill="{t['text_primary']}" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="1.25">SIGNAL TELEMETRY <tspan fill="{t['emerald_laser']}">·</tspan> <tspan fill="{t['text_secondary']}" font-weight="600">52-WEEK COMMIT PULSE</tspan></text>

    <text x="1274" y="18" text-anchor="end" fill="{t['text_muted']}" font-family="{FONT_MONO}" font-size="9.8" font-weight="600" letter-spacing="0.95"><tspan fill="{stat_accent}" font-weight="700">{total_commits:,}</tspan> {commit_label}  <tspan fill="{t['emerald']}">·</tspan>  <tspan fill="{t['text_primary']}" font-weight="700">{active_weeks}</tspan> {week_label}  <tspan fill="{t['emerald']}">·</tspan>  AUTO-SYNCED</text>

    <!-- Machined Bottom Corner Reticles -->
    <g fill="none" stroke="{t['border_strong']}" stroke-width="1" opacity="0.52">
      <path d="M 11 76 L 11 84 L 19 84"/>
      <path d="M 1289 76 L 1289 84 L 1281 84"/>
    </g>

    <!-- Oscilloscope Graticule -->
    <line x1="26" y1="38" x2="1274" y2="38" stroke="{t['grid_line']}" stroke-width="1"/>
    <line x1="26" y1="58.5" x2="1274" y2="58.5" stroke="{t['grid_line']}" stroke-width="1"/>
    <line x1="26" y1="{y_base:.1f}" x2="1274" y2="{y_base:.1f}" stroke="{t['baseline']}" stroke-width="1"/>
    {''.join(q_markers)}

    <!-- Area Fill Under Crest -->
    <path d="{area_path}" fill="url(#areaGrad)"/>

    <!-- 52 Calibrated Laser-Emerald Bars -->
    <g>
      {''.join(bar_elements)}
      {''.join(cap_elements)}
    </g>

    <!-- Glowing Emerald Polyline Crest -->
    <polyline points="{polyline_pts}" fill="none" stroke="{t['emerald_laser']}" stroke-width="3.2" stroke-opacity="{t['crest_halo_op']}" stroke-linejoin="round" stroke-linecap="round"/>
    <polyline points="{polyline_pts}" fill="none" stroke="url(#crestGrad)" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>

    <!-- Peak & Current-Week Telemetry Beacons -->
    {peak_marker}
    {terminal_beacon}

    <!-- Subtle Animated Scan-Cursor Pulse (parked outside plotClip when reduced-motion disables animation) -->
    <g clip-path="url(#plotClip)">
      <g class="scan-cursor">
        <rect x="-38" y="34" width="50" height="45" fill="url(#scanGrad)" opacity="0.65"/>
        <line x1="12" y1="32" x2="12" y2="79" stroke="url(#scanLineV)" stroke-width="1.2"/>
        <circle cx="12" cy="79" r="2.0" fill="{t['peak_cap']}" opacity="0.85"/>
      </g>
    </g>
  </g>

  <rect x="1" y="1" width="1298" height="90" rx="14" fill="none" stroke="{t['border']}" stroke-width="1"/>
</svg>
"""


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


def write_if_changed(path: Path, content: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or None
    repos = fetch_json(
        f"https://api.github.com/users/{OWNER}/repos?per_page=100&type=owner",
        token=token,
    )
    if not isinstance(repos, list):
        print("Unexpected GitHub repositories API response.", file=sys.stderr)
        return 1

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
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError, TimeoutError):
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

    weekly = fetch_weekly_activity(repos, token=token)
    if weekly is not None:
        dark_svg = render_activity_svg(weekly, "dark")
        light_svg = render_activity_svg(weekly, "light")
        changed_dark = write_if_changed(ACTIVITY_DARK_PATH, dark_svg)
        changed_light = write_if_changed(ACTIVITY_LIGHT_PATH, light_svg)
        total_commits = sum(weekly)
        active_weeks = sum(1 for v in weekly if v > 0)
        status = "updated" if (changed_dark or changed_light) else "already up to date"
        print(
            f"Activity SVGs {status} ({total_commits:,} commits across {active_weeks} active weeks)."
        )
    else:
        if ACTIVITY_DARK_PATH.exists() and ACTIVITY_LIGHT_PATH.exists():
            print("Preserved existing assets/activity-{dark,light}.svg.")
        else:
            print("Warning: activity SVGs could not be generated.", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
