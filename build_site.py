#!/usr/bin/env python3
"""Build a self-contained editorial HTML reader (`docs/index.html` + `docs/data.js`)
for all weekly reports (`tech`, `industry`, `paper`).

Works both offline via `file://.../docs/index.html` (no CORS issues) and via
GitHub Pages (`docs/` directory).

Usage:
    .venv/bin/python build_site.py
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).parent
WR_REPORTS_DIR = REPO_ROOT / "weekly_report" / "data" / "reports"
WP_REPORTS_DIR = REPO_ROOT / "weekly_paper" / "data" / "reports"
DOCS_DIR = REPO_ROOT / "docs"

_FILENAME_RE = re.compile(r"^(\d{4}-W\d{2}(?:-[\w-]+)?)-(tech|industry|paper)\.md$")
_WINDOW_RE = re.compile(r"window\s+(\d{4}-\d{2}-\d{2}\s*(?:→|->|\.\.)\s*\d{4}-\d{2}-\d{2})")
_ITEMS_COUNT_RE = re.compile(r"(\d+)\s+items?\s+kept")
_SOURCES_COUNT_RE = re.compile(r"(\d+)\s+sources?")


def _parse_report_meta(md: str, report_id: str, track: str) -> dict[str, Any]:
    lines = md.splitlines()
    title = f"{report_id} · {track}"
    meta_line = ""
    for line in lines[:10]:
        s = line.strip()
        if s.startswith("# "):
            title = s[2:].strip()
        elif not meta_line and s.startswith("_") and s.endswith("_"):
            meta_line = s.strip("_ {}")

    window = ""
    m_win = _WINDOW_RE.search(meta_line or md[:600])
    if m_win:
        window = m_win.group(1).replace("->", "→").replace("..", " → ")

    n_items = 0
    m_it = _ITEMS_COUNT_RE.search(meta_line or md[:600])
    if m_it:
        n_items = int(m_it.group(1))
    else:
        n_items = sum(1 for l in lines if l.startswith("- "))

    n_sources = 0
    m_src = _SOURCES_COUNT_RE.search(meta_line or md[:600])
    if m_src:
        n_sources = int(m_src.group(1))

    # Extract first 2 TL;DR bullets as preview snippet
    tldr: list[str] = []
    in_tldr = False
    for line in lines:
        if line.startswith("## ") and "TL;DR" in line:
            in_tldr = True
            continue
        if in_tldr and line.startswith("## "):
            break
        if in_tldr and line.strip().startswith("- "):
            clean = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line.strip()[2:])
            clean = re.sub(r"[*_`]", "", clean)
            tldr.append(clean.strip())
            if len(tldr) >= 2:
                break

    # Reading time estimate (~450 CJK chars or ~220 EN words per min)
    cjk = len(re.findall(r"[\u4e00-\u9fff]", md))
    words = len(re.findall(r"[A-Za-z0-9]+", md))
    read_min = max(2, round(cjk / 450 + words / 220))

    return {
        "title": title,
        "meta_line": meta_line,
        "window": window,
        "n_items": n_items,
        "n_sources": n_sources,
        "read_min": read_min,
        "tldr_preview": tldr,
        "md": md,
    }


def collect_reports() -> dict[str, Any]:
    weeks: dict[str, dict[str, Any]] = {}

    sources = [
        (WR_REPORTS_DIR, {"tech", "industry"}),
        (WP_REPORTS_DIR, {"paper"}),
    ]
    for directory, allowed in sources:
        if not directory.exists():
            continue
        for p in sorted(directory.glob("*.md")):
            m = _FILENAME_RE.match(p.name)
            if not m:
                continue
            report_id, track = m.group(1), m.group(2)
            if track not in allowed:
                continue
            md = p.read_text(encoding="utf-8")
            entry = weeks.setdefault(
                report_id,
                {"id": report_id, "window": "", "tracks": {}},
            )
            parsed = _parse_report_meta(md, report_id, track)
            entry["tracks"][track] = parsed
            if parsed["window"] and not entry["window"]:
                entry["window"] = parsed["window"]

    # Sort newest first (e.g. 2026-W48-1128 > 2026-W48 > 2026-W40 > ... > 2026-W16)
    ordered = sorted(weeks.values(), key=lambda w: w["id"], reverse=True)
    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "week_count": len(ordered),
        "weeks": ordered,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>info_system · AI Weekly Intelligence</title>
  <style>
    :root {
      --bg: #faf9f6;
      --bg-subtle: #f2efe9;
      --surface: #ffffff;
      --surface-hover: #f7f5f0;
      --border: #e7e3da;
      --border-strong: #d5cfc3;
      --ink: #1b1a18;
      --ink-secondary: #535049;
      --ink-muted: #847f75;
      --accent: #b84a27;
      --accent-soft: #fdf2ee;
      --accent-border: #efc7b8;
      --tech: #2563eb;
      --tech-soft: #eff6ff;
      --industry: #b45309;
      --industry-soft: #fffbeb;
      --paper: #0f766e;
      --paper-soft: #f0fdfa;
      --score-hi-bg: #ecfdf5;
      --score-hi-fg: #047857;
      --score-mid-bg: #eff6ff;
      --score-mid-fg: #1d4ed8;
      --score-low-bg: #f3f2ee;
      --score-low-fg: #6b665c;
      --shadow-sm: 0 1px 2px rgba(27, 26, 24, 0.04);
      --shadow-md: 0 6px 24px rgba(27, 26, 24, 0.07);
      --radius: 12px;
      --font-sans: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", "Inter", sans-serif;
      --font-serif: "New York", "Songti SC", "Noto Serif SC", Georgia, serif;
      --font-mono: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
      --sidebar-w: 268px;
      --toc-w: 224px;
    }

    [data-theme="dark"] {
      --bg: #111214;
      --bg-subtle: #181a1e;
      --surface: #1b1d22;
      --surface-hover: #22252b;
      --border: #2a2d35;
      --border-strong: #393e49;
      --ink: #ecebe8;
      --ink-secondary: #b4b2aa;
      --ink-muted: #7c7a74;
      --accent: #e57a55;
      --accent-soft: rgba(229, 122, 85, 0.12);
      --accent-border: rgba(229, 122, 85, 0.32);
      --tech: #60a5fa;
      --tech-soft: rgba(96, 165, 250, 0.13);
      --industry: #fbbf24;
      --industry-soft: rgba(251, 191, 36, 0.12);
      --paper: #2dd4bf;
      --paper-soft: rgba(45, 212, 191, 0.12);
      --score-hi-bg: rgba(16, 185, 129, 0.14);
      --score-hi-fg: #34d399;
      --score-mid-bg: rgba(96, 165, 250, 0.14);
      --score-mid-fg: #93c5fd;
      --score-low-bg: #252830;
      --score-low-fg: #9c9a92;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.25);
      --shadow-md: 0 10px 30px rgba(0, 0, 0, 0.4);
    }

    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--font-sans);
      font-size: 15px;
      line-height: 1.72;
      -webkit-font-smoothing: antialiased;
      scroll-behavior: smooth;
    }

    a { color: inherit; text-decoration: none; }

    /* ---------- Layout Shell ---------- */
    .app {
      display: flex;
      min-height: 100vh;
    }

    /* ---------- Left Sidebar ---------- */
    .sidebar {
      width: var(--sidebar-w);
      flex-shrink: 0;
      background: var(--bg-subtle);
      border-right: 1px solid var(--border);
      position: fixed;
      top: 0;
      bottom: 0;
      left: 0;
      display: flex;
      flex-direction: column;
      z-index: 40;
      transition: transform 0.22s ease;
    }

    .brand {
      padding: 20px 18px 14px;
      border-bottom: 1px solid var(--border);
    }
    .brand-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }
    .brand-title {
      font-weight: 700;
      font-size: 15px;
      letter-spacing: -0.02em;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .brand-dot {
      width: 9px;
      height: 9px;
      border-radius: 50%;
      background: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }
    .brand-sub {
      font-size: 12px;
      color: var(--ink-muted);
      margin-top: 3px;
    }

    .search-box {
      padding: 12px 14px 10px;
    }
    .search-input-wrap {
      position: relative;
      display: flex;
      align-items: center;
    }
    .search-input {
      width: 100%;
      padding: 8px 30px 8px 32px;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font-size: 13px;
      font-family: inherit;
      outline: none;
      transition: border-color 0.15s, box-shadow 0.15s;
    }
    .search-input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }
    .search-icon {
      position: absolute;
      left: 10px;
      color: var(--ink-muted);
      font-size: 13px;
      pointer-events: none;
    }
    .search-clear {
      position: absolute;
      right: 8px;
      border: none;
      background: transparent;
      color: var(--ink-muted);
      cursor: pointer;
      font-size: 14px;
      display: none;
      padding: 2px 4px;
    }
    .search-clear.show { display: block; }

    .week-list-header {
      padding: 4px 18px 8px;
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--ink-muted);
      display: flex;
      justify-content: space-between;
    }
    .week-list {
      flex: 1;
      overflow-y: auto;
      padding: 0 10px 20px;
    }
    .week-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 9px 10px;
      margin-bottom: 2px;
      border-radius: 8px;
      cursor: pointer;
      transition: background 0.12s;
      border: 1px solid transparent;
    }
    .week-item:hover { background: var(--surface-hover); }
    .week-item.active {
      background: var(--surface);
      border-color: var(--border);
      box-shadow: var(--shadow-sm);
    }
    .week-item-left {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }
    .week-id {
      font-family: var(--font-mono);
      font-size: 13px;
      font-weight: 600;
      color: var(--ink);
    }
    .week-item.active .week-id { color: var(--accent); }
    .week-win {
      font-size: 11px;
      color: var(--ink-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .track-dots {
      display: flex;
      gap: 4px;
      flex-shrink: 0;
    }
    .dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
    }
    .dot.tech { background: var(--tech); }
    .dot.industry { background: var(--industry); }
    .dot.paper { background: var(--paper); }

    .sidebar-footer {
      padding: 10px 16px;
      border-top: 1px solid var(--border);
      font-size: 11px;
      color: var(--ink-muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    /* ---------- Main Area ---------- */
    .main-wrap {
      flex: 1;
      margin-left: var(--sidebar-w);
      display: flex;
      flex-direction: column;
      min-width: 0;
    }

    .topbar {
      position: sticky;
      top: 0;
      z-index: 30;
      background: color-mix(in srgb, var(--bg) 88%, transparent);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 12px 28px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      flex-wrap: wrap;
    }

    .topbar-left {
      display: flex;
      align-items: center;
      gap: 10px;
    }
    .menu-btn {
      display: none;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      border-radius: 8px;
      padding: 6px 10px;
      cursor: pointer;
      font-size: 14px;
    }

    .track-tabs {
      display: inline-flex;
      background: var(--bg-subtle);
      padding: 3px;
      border-radius: 10px;
      border: 1px solid var(--border);
      gap: 2px;
    }
    .track-tab {
      border: none;
      background: transparent;
      color: var(--ink-secondary);
      padding: 6px 13px;
      border-radius: 7px;
      font-size: 13px;
      font-weight: 500;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.14s;
      font-family: inherit;
    }
    .track-tab:hover:not(:disabled) { color: var(--ink); }
    .track-tab:disabled { opacity: 0.35; cursor: not-allowed; }
    .track-tab.active {
      background: var(--surface);
      color: var(--ink);
      box-shadow: var(--shadow-sm);
      font-weight: 600;
    }
    .track-tab.active[data-track="tech"] { color: var(--tech); }
    .track-tab.active[data-track="industry"] { color: var(--industry); }
    .track-tab.active[data-track="paper"] { color: var(--paper); }

    .tab-badge {
      font-family: var(--font-mono);
      font-size: 11px;
      padding: 1px 6px;
      border-radius: 99px;
      background: var(--bg-subtle);
      color: var(--ink-muted);
    }
    .track-tab.active .tab-badge {
      background: var(--bg-subtle);
      color: inherit;
    }

    .topbar-right {
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .icon-btn {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink-secondary);
      border-radius: 8px;
      padding: 6px 11px;
      font-size: 13px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-family: inherit;
      transition: all 0.12s;
    }
    .icon-btn:hover {
      border-color: var(--border-strong);
      color: var(--ink);
    }
    .icon-btn.active {
      border-color: var(--accent-border);
      background: var(--accent-soft);
      color: var(--accent);
    }

    /* ---------- Content + TOC ---------- */
    .content-grid {
      display: flex;
      justify-content: center;
      gap: 36px;
      padding: 32px 28px 80px;
      max-width: 1140px;
      width: 100%;
      margin: 0 auto;
    }

    .article {
      flex: 1;
      max-width: 780px;
      min-width: 0;
    }

    /* Hero */
    .hero {
      padding-bottom: 24px;
      margin-bottom: 28px;
      border-bottom: 1px solid var(--border);
    }
    .hero-eyebrow {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 10px;
    }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-size: 12px;
      font-weight: 500;
      padding: 3px 10px;
      border-radius: 99px;
      font-family: var(--font-mono);
    }
    .pill.tech { background: var(--tech-soft); color: var(--tech); }
    .pill.industry { background: var(--industry-soft); color: var(--industry); }
    .pill.paper { background: var(--paper-soft); color: var(--paper); }
    .pill.neutral { background: var(--bg-subtle); color: var(--ink-secondary); border: 1px solid var(--border); }

    .hero-title {
      font-family: var(--font-serif);
      font-size: 30px;
      line-height: 1.25;
      font-weight: 700;
      letter-spacing: -0.02em;
      margin: 0 0 10px;
    }
    .hero-meta {
      font-size: 13px;
      color: var(--ink-muted);
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
    }

    /* Rendered Markdown Sections */
    .section-h2 {
      font-size: 19px;
      font-weight: 700;
      letter-spacing: -0.015em;
      margin: 34px 0 14px;
      padding-bottom: 8px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      gap: 8px;
      scroll-margin-top: 76px;
    }

    .tldr-box {
      background: var(--surface);
      border: 1px solid var(--accent-border);
      border-left: 4px solid var(--accent);
      border-radius: var(--radius);
      padding: 20px 22px 16px;
      margin: 0 0 28px;
      box-shadow: var(--shadow-sm);
    }
    .tldr-box .section-h2 {
      margin: 0 0 12px;
      padding-bottom: 0;
      border: none;
      font-size: 16px;
      color: var(--accent);
    }
    .tldr-box ul {
      margin: 0;
      padding-left: 18px;
    }
    .tldr-box li {
      margin-bottom: 9px;
      color: var(--ink);
    }
    .tldr-box li:last-child { margin-bottom: 0; }
    .tldr-box a {
      color: var(--accent);
      text-decoration: underline;
      text-decoration-color: var(--accent-border);
      text-underline-offset: 3px;
    }

    .topic-block {
      margin-bottom: 30px;
    }
    .section-h3 {
      font-size: 16.5px;
      font-weight: 700;
      margin: 24px 0 10px;
      scroll-margin-top: 76px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .lead-note {
      background: var(--bg-subtle);
      border-radius: 9px;
      padding: 11px 15px;
      margin: 0 0 14px;
      font-size: 13.5px;
      color: var(--ink-secondary);
      border: 1px solid var(--border);
    }
    .lead-note strong {
      color: var(--ink);
      font-weight: 600;
    }

    /* Item Cards */
    .item-list {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .item-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
      transition: border-color 0.14s, box-shadow 0.14s, transform 0.12s;
      position: relative;
    }
    .item-card:hover {
      border-color: var(--border-strong);
      box-shadow: var(--shadow-sm);
    }
    .item-head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 6px;
    }
    .item-title-wrap {
      flex: 1;
      min-width: 0;
    }
    .item-link {
      font-weight: 600;
      font-size: 15px;
      line-height: 1.45;
      color: var(--ink);
      transition: color 0.12s;
    }
    .item-link:hover {
      color: var(--accent);
      text-decoration: underline;
      text-underline-offset: 3px;
    }
    .item-badges {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      margin-left: 6px;
      vertical-align: middle;
    }
    .src-badge {
      font-size: 11.5px;
      padding: 1px 8px;
      border-radius: 6px;
      background: var(--bg-subtle);
      color: var(--ink-secondary);
      border: 1px solid var(--border);
      font-weight: 500;
    }
    .score-badge {
      font-family: var(--font-mono);
      font-size: 11px;
      font-weight: 600;
      padding: 1px 7px;
      border-radius: 6px;
    }
    .score-hi { background: var(--score-hi-bg); color: var(--score-hi-fg); }
    .score-mid { background: var(--score-mid-bg); color: var(--score-mid-fg); }
    .score-low { background: var(--score-low-bg); color: var(--score-low-fg); }

    .star-btn {
      border: none;
      background: transparent;
      color: var(--ink-muted);
      cursor: pointer;
      font-size: 16px;
      line-height: 1;
      padding: 2px 4px;
      border-radius: 6px;
      flex-shrink: 0;
      transition: transform 0.12s, color 0.12s;
    }
    .star-btn:hover { color: var(--industry); transform: scale(1.12); }
    .star-btn.saved { color: var(--industry); }

    .item-desc {
      font-size: 14px;
      color: var(--ink-secondary);
      line-height: 1.66;
    }
    .item-desc a {
      color: var(--accent);
      text-decoration: underline;
      text-decoration-color: var(--accent-border);
      text-underline-offset: 2px;
    }

    .prose-p {
      margin: 0 0 14px;
      color: var(--ink-secondary);
    }
    .prose-p strong { color: var(--ink); }
    .prose-p a { color: var(--accent); text-decoration: underline; }
    .prose-quote {
      margin: 12px 0 16px;
      padding: 10px 16px;
      border-left: 3px solid var(--border-strong);
      background: var(--bg-subtle);
      border-radius: 0 8px 8px 0;
      color: var(--ink-secondary);
      font-size: 14px;
    }
    code {
      font-family: var(--font-mono);
      font-size: 0.88em;
      padding: 1px 5px;
      border-radius: 4px;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
    }

    .obs-box {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px 20px;
      margin-top: 12px;
    }
    .filter-note {
      font-size: 13px;
      color: var(--ink-muted);
      padding: 12px 16px;
      background: var(--bg-subtle);
      border-radius: 9px;
      border: 1px solid var(--border);
    }

    /* Bottom prev/next */
    .pager {
      margin-top: 44px;
      padding-top: 22px;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      gap: 12px;
    }
    .pager-btn {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      border-radius: 10px;
      padding: 10px 16px;
      cursor: pointer;
      font-family: inherit;
      font-size: 13px;
      display: flex;
      flex-direction: column;
      gap: 2px;
      transition: border-color 0.14s, background 0.14s;
      min-width: 150px;
    }
    .pager-btn:hover { border-color: var(--accent-border); background: var(--surface-hover); }
    .pager-btn.right { text-align: right; margin-left: auto; }
    .pager-label { font-size: 11px; color: var(--ink-muted); }
    .pager-val { font-family: var(--font-mono); font-weight: 600; }

    /* ---------- Right Floating TOC ---------- */
    .toc {
      width: var(--toc-w);
      flex-shrink: 0;
      position: sticky;
      top: 76px;
      align-self: flex-start;
      max-height: calc(100vh - 100px);
      overflow-y: auto;
      padding-left: 14px;
      border-left: 1px solid var(--border);
    }
    .toc-title {
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--ink-muted);
      margin-bottom: 10px;
    }
    .toc-link {
      display: block;
      font-size: 12.5px;
      color: var(--ink-muted);
      padding: 4px 0;
      line-height: 1.45;
      transition: color 0.12s;
    }
    .toc-link.lvl3 { padding-left: 10px; font-size: 12px; }
    .toc-link:hover, .toc-link.active { color: var(--accent); font-weight: 500; }

    /* ---------- Search & Saved Views ---------- */
    .panel-banner {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 20px;
      margin-bottom: 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .panel-title { font-weight: 700; font-size: 16px; }
    .panel-sub { font-size: 13px; color: var(--ink-muted); }
    mark {
      background: color-mix(in srgb, var(--industry) 28%, transparent);
      color: inherit;
      padding: 0 2px;
      border-radius: 3px;
    }
    .empty-state {
      text-align: center;
      padding: 56px 20px;
      color: var(--ink-muted);
      background: var(--surface);
      border: 1px dashed var(--border-strong);
      border-radius: var(--radius);
    }

    .backdrop {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.35);
      z-index: 35;
    }

    @media (max-width: 1180px) {
      .toc { display: none; }
    }
    @media (max-width: 860px) {
      .sidebar { transform: translateX(-100%); }
      .sidebar.open { transform: translateX(0); box-shadow: var(--shadow-md); }
      .backdrop.open { display: block; }
      .main-wrap { margin-left: 0; }
      .menu-btn { display: inline-flex; }
      .topbar { padding: 10px 14px; }
      .content-grid { padding: 20px 14px 64px; }
      .hero-title { font-size: 23px; }
    }
  </style>
</head>
<body>
<div class="app">
  <div class="backdrop" id="backdrop"></div>

  <aside class="sidebar" id="sidebar">
    <div class="brand">
      <div class="brand-row">
        <div class="brand-title"><span class="brand-dot"></span>info_system</div>
      </div>
      <div class="brand-sub">AI Weekly Intelligence · Tech / Industry / Paper</div>
    </div>

    <div class="search-box">
      <div class="search-input-wrap">
        <span class="search-icon">⌕</span>
        <input id="searchInput" class="search-input" type="text" placeholder="全文搜索所有周报 ( / )…" autocomplete="off" />
        <button id="searchClear" class="search-clear" title="清空">×</button>
      </div>
    </div>

    <div class="week-list-header">
      <span>周报归档</span>
      <span id="weekCountBadge"></span>
    </div>
    <div class="week-list" id="weekList"></div>

    <div class="sidebar-footer">
      <span id="genTime"></span>
      <span>1/2/3 切轨 · ←/→ 切周</span>
    </div>
  </aside>

  <div class="main-wrap">
    <header class="topbar">
      <div class="topbar-left">
        <button class="menu-btn" id="menuBtn" title="周报列表">☰</button>
        <div class="track-tabs" id="trackTabs">
          <button class="track-tab" data-track="tech">🧠 Tech <span class="tab-badge" id="badge-tech">-</span></button>
          <button class="track-tab" data-track="industry">💼 Industry <span class="tab-badge" id="badge-industry">-</span></button>
          <button class="track-tab" data-track="paper">📄 Paper <span class="tab-badge" id="badge-paper">-</span></button>
        </div>
      </div>
      <div class="topbar-right">
        <button class="icon-btn" id="savedBtn">☆ 稍后阅读 <span class="tab-badge" id="savedCount">0</span></button>
        <button class="icon-btn" id="themeBtn" title="切换深浅色">◐</button>
      </div>
    </header>

    <div class="content-grid">
      <main class="article" id="article"></main>
      <nav class="toc" id="toc"></nav>
    </div>
  </div>
</div>

<script src="data.js"></script>
<script>
(function () {
  const DATA = window.__INFO_SYSTEM_DATA__ || { weeks: [], generated_at: "", week_count: 0 };
  const WEEKS = DATA.weeks || [];
  const TRACKS = ["tech", "industry", "paper"];
  const TRACK_META = {
    tech: { label: "Tech", icon: "🧠" },
    industry: { label: "Industry", icon: "💼" },
    paper: { label: "Paper", icon: "📄" },
  };

  // State
  let currentWeekId = WEEKS[0] ? WEEKS[0].id : "";
  let currentTrack = "tech";
  let searchQuery = "";
  let showSaved = false;

  // Saved bookmarks in localStorage
  const SAVED_KEY = "info_system_saved_v1";
  function loadSaved() {
    try { return JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"); }
    catch { return []; }
  }
  let savedItems = loadSaved();
  function persistSaved() {
    localStorage.setItem(SAVED_KEY, JSON.stringify(savedItems));
    document.getElementById("savedCount").textContent = savedItems.length;
  }
  function isSaved(url) { return savedItems.some(x => x.url === url); }
  function toggleSaved(item) {
    const idx = savedItems.findIndex(x => x.url === item.url);
    if (idx >= 0) savedItems.splice(idx, 1);
    else savedItems.unshift({ ...item, savedAt: new Date().toISOString().slice(0, 10) });
    persistSaved();
  }

  // Theme
  const THEME_KEY = "info_system_theme_v1";
  const initTheme = localStorage.getItem(THEME_KEY) ||
    (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  document.documentElement.setAttribute("data-theme", initTheme);

  // Helpers
  function esc(s) {
    return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderInline(text) {
    let s = esc(text);
    // Inline code
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    // Links [text](url)
    s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    // Bold **...**
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    // Italic _..._ or *...*
    s = s.replace(/(^|[\s(—·])_([^_]+)_(?=$|[\s).,，。；：·])/g, "$1<em>$2</em>");
    return s;
  }

  function highlightQuery(html, q) {
    if (!q) return html;
    const escaped = q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const re = new RegExp(`(${escaped})`, "gi");
    // Highlight only text nodes outside HTML tags
    return html.replace(/(>[^<]+<)/g, seg => seg.replace(re, "<mark>$1</mark>"));
  }

  function scoreClass(val) {
    const n = parseFloat(val);
    if (n >= 0.85) return "score-hi";
    if (n >= 0.70) return "score-mid";
    return "score-low";
  }

  // Parse a structured bullet item (both weekly_report single-line & weekly_paper 2-line formats)
  function parseBulletItem(rawText, weekId, track) {
    // Pattern: optional ** [Title](URL) ** — _Source_ · score 0.90  \n description
    // Or: [Title](URL) — _Source_ · description
    const linkRe = /^\s*(?:\*\*)?\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)(?:\*\*)?/;
    const m = rawText.match(linkRe);
    if (!m) return null;

    const title = m[1].trim();
    const url = m[2].trim();
    let rest = rawText.slice(m[0].length);

    // Handle multi-link items (like Paul Christiano 4 clips): keep full first line if another ` / [` follows
    if (/^\s*\/\s*\[/.test(rest)) {
      return {
        rawMode: true,
        title,
        url,
        html: renderInline(rawText),
        weekId,
        track,
        source: "",
        score: "",
      };
    }

    let source = "";
    let score = "";
    const srcM = rest.match(/^\s*[—–-]\s*_([^_]+)_/);
    if (srcM) {
      source = srcM[1].trim();
      rest = rest.slice(srcM[0].length);
    }

    const scoreM = rest.match(/^\s*[·—–-]\s*score\s+([0-9.]+)/i);
    if (scoreM) {
      score = scoreM[1].trim();
      rest = rest.slice(scoreM[0].length);
    }

    // Strip leading separator `·` or `—` or newline
    rest = rest.replace(/^\s*[·—–-]\s*/, "").trim();

    return {
      rawMode: false,
      title,
      url,
      source,
      score,
      desc: rest,
      weekId,
      track,
    };
  }

  function renderItemCard(item) {
    const saved = isSaved(item.url);
    const dataAttr = esc(JSON.stringify({
      title: item.title,
      url: item.url,
      source: item.source,
      score: item.score,
      weekId: item.weekId,
      track: item.track,
    }));

    if (item.rawMode) {
      return `<li class="item-card">
        <div class="item-head">
          <div class="item-title-wrap">${item.html}</div>
          <button class="star-btn ${saved ? "saved" : ""}" data-save="${dataAttr}" title="稍后阅读">${saved ? "★" : "☆"}</button>
        </div>
      </li>`;
    }

    const badges = [];
    if (item.source) badges.push(`<span class="src-badge">${esc(item.source)}</span>`);
    if (item.score) badges.push(`<span class="score-badge ${scoreClass(item.score)}">★ ${esc(item.score)}</span>`);

    return `<li class="item-card">
      <div class="item-head">
        <div class="item-title-wrap">
          <a class="item-link" href="${esc(item.url)}" target="_blank" rel="noopener noreferrer">${esc(item.title)}</a>
          ${badges.length ? `<span class="item-badges">${badges.join("")}</span>` : ""}
        </div>
        <button class="star-btn ${saved ? "saved" : ""}" data-save="${dataAttr}" title="稍后阅读">${saved ? "★" : "☆"}</button>
      </div>
      ${item.desc ? `<div class="item-desc">${renderInline(item.desc)}</div>` : ""}
    </li>`;
  }

  // Render full report markdown into editorial HTML + TOC entries
  function renderReportMarkdown(md, weekId, track) {
    const lines = md.splitlines ? md.splitlines() : md.split(/\r?\n/);
    const toc = [];
    const out = [];
    let i = 0;
    let secIdx = 0;

    // Skip top H1 & italic meta line (already rendered in Hero)
    while (i < lines.length) {
      const t = lines[i].trim();
      if (!t || t.startsWith("# ") || (t.startsWith("_") && t.endsWith("_"))) {
        i++;
      } else {
        break;
      }
    }

    function slug(text) {
      secIdx += 1;
      return `sec-${secIdx}`;
    }

    let inTldr = false;
    let inFilter = false;
    let inObs = false;

    function closeBoxes() {
      if (inTldr) { out.push("</div>"); inTldr = false; }
      if (inObs) { out.push("</div>"); inObs = false; }
      if (inFilter) { out.push("</div>"); inFilter = false; }
    }

    while (i < lines.length) {
      const line = lines[i];
      const trimmed = line.trim();

      if (!trimmed || trimmed === "---") {
        i++;
        continue;
      }

      // H2
      if (trimmed.startsWith("## ")) {
        closeBoxes();
        const heading = trimmed.slice(3).trim();
        const id = slug(heading);
        toc.push({ id, text: heading, level: 2 });

        if (/TL;DR/i.test(heading)) {
          inTldr = true;
          out.push(`<section class="tldr-box" id="${id}"><h2 class="section-h2">${renderInline(heading)}</h2>`);
        } else if (/已过滤|已分流/.test(heading)) {
          out.push(`<h2 class="section-h2" id="${id}">${renderInline(heading)}</h2><div class="filter-note">`);
          inFilter = true;
        } else if (/本周观察|Editor/i.test(heading)) {
          out.push(`<h2 class="section-h2" id="${id}">${renderInline(heading)}</h2><div class="obs-box">`);
          inObs = true;
        } else {
          out.push(`<h2 class="section-h2" id="${id}">${renderInline(heading)}</h2>`);
        }
        i++;
        continue;
      }

      // H3
      if (trimmed.startsWith("### ")) {
        closeBoxes();
        const heading = trimmed.slice(4).trim();
        const id = slug(heading);
        toc.push({ id, text: heading, level: 3 });
        out.push(`<h3 class="section-h3" id="${id}">${renderInline(heading)}</h3>`);
        i++;
        continue;
      }

      // Bullet list block
      if (trimmed.startsWith("- ")) {
        const bullets = [];
        while (i < lines.length) {
          const cur = lines[i];
          if (cur.trim().startsWith("- ")) {
            bullets.push(cur.trim().slice(2));
            i++;
            // Continuation indented lines
            while (i < lines.length && (/^\s{2,}\S/.test(lines[i])) && !lines[i].trim().startsWith("- ")) {
              bullets[bullets.length - 1] += "\n" + lines[i].trim();
              i++;
            }
          } else if (!cur.trim()) {
            i++;
            if (i < lines.length && lines[i].trim().startsWith("- ")) continue;
            break;
          } else {
            break;
          }
        }

        if (inTldr) {
          out.push("<ul>" + bullets.map(b => `<li>${renderInline(b.replace(/\n/g, " "))}</li>`).join("") + "</ul>");
        } else {
          const cards = bullets.map(b => {
            const parsed = parseBulletItem(b, weekId, track);
            if (parsed) return renderItemCard(parsed);
            return `<li class="item-card"><div class="item-desc">${renderInline(b.replace(/\n/g, " "))}</div></li>`;
          });
          out.push(`<ul class="item-list">${cards.join("")}</ul>`);
        }
        continue;
      }

      // Blockquote
      if (trimmed.startsWith("> ")) {
        const qlines = [];
        while (i < lines.length && lines[i].trim().startsWith(">")) {
          qlines.push(lines[i].trim().replace(/^>\s?/, ""));
          i++;
        }
        out.push(`<blockquote class="prose-quote">${renderInline(qlines.join(" "))}</blockquote>`);
        continue;
      }

      // Lead note (**为什么本周值得看**: ... or **本周一句话**: ...)
      if (/^\*\*(为什么本周值得看|本周一句话)/.test(trimmed)) {
        out.push(`<div class="lead-note">${renderInline(trimmed)}</div>`);
        i++;
        continue;
      }

      // Normal paragraph
      const plines = [trimmed];
      i++;
      while (i < lines.length) {
        const nxt = lines[i].trim();
        if (!nxt || nxt.startsWith("#") || nxt.startsWith("- ") || nxt.startsWith("> ") || nxt === "---") break;
        plines.push(nxt);
        i++;
      }
      out.push(`<p class="prose-p">${renderInline(plines.join(" "))}</p>`);
    }

    closeBoxes();
    return { html: out.join("\n"), toc };
  }

  // Extract searchable items across all weeks
  function searchAll(q) {
    const ql = q.toLowerCase();
    const hits = [];
    for (const w of WEEKS) {
      for (const tr of TRACKS) {
        const rep = w.tracks[tr];
        if (!rep) continue;
        const lines = rep.md.split(/\r?\n/);
        for (let i = 0; i < lines.length; i++) {
          if (!lines[i].trim().startsWith("- ")) continue;
          let block = lines[i].trim().slice(2);
          while (i + 1 < lines.length && /^\s{2,}\S/.test(lines[i + 1]) && !lines[i + 1].trim().startsWith("- ")) {
            i++;
            block += "\n" + lines[i].trim();
          }
          if (block.toLowerCase().includes(ql)) {
            const parsed = parseBulletItem(block, w.id, tr);
            if (parsed) hits.push(parsed);
          }
        }
      }
    }
    return hits;
  }

  // Render Sidebar
  function renderSidebar() {
    document.getElementById("weekCountBadge").textContent = `${WEEKS.length} 期`;
    document.getElementById("genTime").textContent = DATA.generated_at ? `更新 ${DATA.generated_at}` : "";
    const listEl = document.getElementById("weekList");
    listEl.innerHTML = WEEKS.map(w => {
      const active = !showSaved && !searchQuery && w.id === currentWeekId;
      const dots = TRACKS.filter(t => w.tracks[t])
        .map(t => `<span class="dot ${t}" title="${TRACK_META[t].label}"></span>`).join("");
      return `<div class="week-item ${active ? "active" : ""}" data-week="${esc(w.id)}">
        <div class="week-item-left">
          <span class="week-id">${esc(w.id)}</span>
          <span class="week-win">${esc(w.window || "")}</span>
        </div>
        <div class="track-dots">${dots}</div>
      </div>`;
    }).join("");

    listEl.querySelectorAll(".week-item").forEach(el => {
      el.addEventListener("click", () => {
        showSaved = false;
        searchQuery = "";
        document.getElementById("searchInput").value = "";
        document.getElementById("searchClear").classList.remove("show");
        currentWeekId = el.getAttribute("data-week");
        ensureValidTrack();
        updateHash();
        renderAll();
        closeMobileSidebar();
        window.scrollTo({ top: 0, behavior: "instant" });
      });
    });
  }

  function getWeek(id) { return WEEKS.find(w => w.id === id) || WEEKS[0]; }

  function ensureValidTrack() {
    const w = getWeek(currentWeekId);
    if (!w) return;
    if (!w.tracks[currentTrack]) {
      currentTrack = TRACKS.find(t => w.tracks[t]) || "tech";
    }
  }

  function renderTopbar() {
    const w = getWeek(currentWeekId);
    document.querySelectorAll(".track-tab").forEach(btn => {
      const tr = btn.getAttribute("data-track");
      const rep = w && w.tracks[tr];
      btn.disabled = !rep;
      btn.classList.toggle("active", !showSaved && !searchQuery && tr === currentTrack);
      const badge = document.getElementById(`badge-${tr}`);
      if (badge) badge.textContent = rep ? rep.n_items : "—";
    });
    document.getElementById("savedBtn").classList.toggle("active", showSaved);
    document.getElementById("savedCount").textContent = savedItems.length;
  }

  function renderMain() {
    const article = document.getElementById("article");
    const tocEl = document.getElementById("toc");

    // Mode 1: Saved reading list
    if (showSaved) {
      tocEl.innerHTML = "";
      let html = `<div class="panel-banner">
        <div>
          <div class="panel-title">★ 稍后阅读清单</div>
          <div class="panel-sub">保存在浏览器本地 localStorage，共 ${savedItems.length} 条</div>
        </div>
        ${savedItems.length ? '<button class="icon-btn" id="clearSavedBtn">清空全部</button>' : ""}
      </div>`;
      if (!savedItems.length) {
        html += `<div class="empty-state">还没有收藏条目。点击任意文章右上角的 <strong>☆</strong> 即可加入稍后阅读清单。</div>`;
      } else {
        html += `<ul class="item-list">` + savedItems.map(it => {
          const dataAttr = esc(JSON.stringify(it));
          return `<li class="item-card">
            <div class="item-head">
              <div class="item-title-wrap">
                <a class="item-link" href="${esc(it.url)}" target="_blank" rel="noopener noreferrer">${esc(it.title)}</a>
                <span class="item-badges">
                  <span class="pill ${esc(it.track || "neutral")}">${esc(it.weekId || "")} · ${esc(it.track || "")}</span>
                  ${it.source ? `<span class="src-badge">${esc(it.source)}</span>` : ""}
                  ${it.score ? `<span class="score-badge ${scoreClass(it.score)}">★ ${esc(it.score)}</span>` : ""}
                </span>
              </div>
              <button class="star-btn saved" data-save="${dataAttr}" title="移出清单">★</button>
            </div>
          </li>`;
        }).join("") + `</ul>`;
      }
      article.innerHTML = html;
      bindStarButtons(article);
      const clr = document.getElementById("clearSavedBtn");
      if (clr) clr.addEventListener("click", () => {
        savedItems = [];
        persistSaved();
        renderAll();
      });
      return;
    }

    // Mode 2: Full-text search
    if (searchQuery) {
      tocEl.innerHTML = "";
      const hits = searchAll(searchQuery);
      let html = `<div class="panel-banner">
        <div>
          <div class="panel-title">搜索 “${esc(searchQuery)}”</div>
          <div class="panel-sub">跨全部 ${WEEKS.length} 期周报，匹配 ${hits.length} 条结果</div>
        </div>
      </div>`;
      if (!hits.length) {
        html += `<div class="empty-state">没有找到匹配内容，换个关键词试试。</div>`;
      } else {
        html += `<ul class="item-list">` + hits.slice(0, 120).map(it => {
          const card = renderItemCard(it).replace(
            `<span class="item-badges">`,
            `<span class="item-badges"><span class="pill ${esc(it.track)}">${esc(it.weekId)} · ${esc(it.track)}</span>`
          );
          return highlightQuery(card, searchQuery);
        }).join("") + `</ul>`;
      }
      article.innerHTML = html;
      bindStarButtons(article);
      return;
    }

    // Mode 3: Normal week + track view
    const w = getWeek(currentWeekId);
    if (!w || !w.tracks[currentTrack]) {
      article.innerHTML = `<div class="empty-state">暂无报告数据。请先运行 <code>python build_site.py</code>。</div>`;
      tocEl.innerHTML = "";
      return;
    }

    const rep = w.tracks[currentTrack];
    const tm = TRACK_META[currentTrack];
    const { html, toc } = renderReportMarkdown(rep.md, w.id, currentTrack);

    const wIdx = WEEKS.findIndex(x => x.id === w.id);
    const newer = wIdx > 0 ? WEEKS[wIdx - 1] : null;
    const older = wIdx < WEEKS.length - 1 ? WEEKS[wIdx + 1] : null;

    article.innerHTML = `
      <header class="hero">
        <div class="hero-eyebrow">
          <span class="pill ${currentTrack}">${tm.icon} ${tm.label}</span>
          <span class="pill neutral">${esc(w.id)}</span>
          ${rep.window ? `<span class="pill neutral">${esc(rep.window)}</span>` : ""}
        </div>
        <h1 class="hero-title">${esc(rep.title)}</h1>
        <div class="hero-meta">
          ${rep.n_items ? `<span>收录 <strong>${rep.n_items}</strong> 条</span>` : ""}
          ${rep.n_sources ? `<span>覆盖 <strong>${rep.n_sources}</strong> 个信源</span>` : ""}
          <span>预计阅读 <strong>${rep.read_min}</strong> 分钟</span>
        </div>
      </header>
      ${html}
      <nav class="pager">
        ${older ? `<button class="pager-btn" data-jump="${esc(older.id)}"><span class="pager-label">← 上一期</span><span class="pager-val">${esc(older.id)}</span></button>` : "<span></span>"}
        ${newer ? `<button class="pager-btn right" data-jump="${esc(newer.id)}"><span class="pager-label">下一期 →</span><span class="pager-val">${esc(newer.id)}</span></button>` : ""}
      </nav>
    `;

    bindStarButtons(article);
    article.querySelectorAll("[data-jump]").forEach(btn => {
      btn.addEventListener("click", () => {
        currentWeekId = btn.getAttribute("data-jump");
        ensureValidTrack();
        updateHash();
        renderAll();
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    });

    // Render TOC
    if (toc.length) {
      tocEl.innerHTML = `<div class="toc-title">本页目录</div>` + toc.map(t =>
        `<a class="toc-link lvl${t.level}" href="#${t.id}">${esc(t.text)}</a>`
      ).join("");
    } else {
      tocEl.innerHTML = "";
    }
  }

  function bindStarButtons(container) {
    container.querySelectorAll(".star-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const payload = JSON.parse(btn.getAttribute("data-save"));
        toggleSaved(payload);
        const nowSaved = isSaved(payload.url);
        btn.classList.toggle("saved", nowSaved);
        btn.textContent = nowSaved ? "★" : "☆";
        if (showSaved) renderMain();
      });
    });
  }

  function renderAll() {
    renderSidebar();
    renderTopbar();
    renderMain();
  }

  function updateHash() {
    if (currentWeekId && currentTrack) {
      history.replaceState(null, "", `#${currentWeekId}/${currentTrack}`);
    }
  }

  function applyHash() {
    const h = location.hash.replace(/^#/, "");
    if (!h) return;
    const [wid, tr] = h.split("/");
    if (wid && WEEKS.some(w => w.id === wid)) currentWeekId = wid;
    if (tr && TRACKS.includes(tr)) currentTrack = tr;
    ensureValidTrack();
  }

  // Mobile sidebar helpers
  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("backdrop");
  function closeMobileSidebar() {
    sidebar.classList.remove("open");
    backdrop.classList.remove("open");
  }
  document.getElementById("menuBtn").addEventListener("click", () => {
    sidebar.classList.toggle("open");
    backdrop.classList.toggle("open");
  });
  backdrop.addEventListener("click", closeMobileSidebar);

  // Track tabs
  document.querySelectorAll(".track-tab").forEach(btn => {
    btn.addEventListener("click", () => {
      if (btn.disabled) return;
      showSaved = false;
      searchQuery = "";
      document.getElementById("searchInput").value = "";
      document.getElementById("searchClear").classList.remove("show");
      currentTrack = btn.getAttribute("data-track");
      updateHash();
      renderAll();
      window.scrollTo({ top: 0, behavior: "instant" });
    });
  });

  // Saved toggle
  document.getElementById("savedBtn").addEventListener("click", () => {
    showSaved = !showSaved;
    renderAll();
    window.scrollTo({ top: 0, behavior: "instant" });
  });

  // Theme toggle
  document.getElementById("themeBtn").addEventListener("click", () => {
    const cur = document.documentElement.getAttribute("data-theme");
    const nxt = cur === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", nxt);
    localStorage.setItem(THEME_KEY, nxt);
  });

  // Search input
  const searchInput = document.getElementById("searchInput");
  const searchClear = document.getElementById("searchClear");
  let searchTimer = null;
  searchInput.addEventListener("input", () => {
    const val = searchInput.value.trim();
    searchClear.classList.toggle("show", val.length > 0);
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => {
      showSaved = false;
      searchQuery = val;
      renderAll();
    }, 150);
  });
  searchClear.addEventListener("click", () => {
    searchInput.value = "";
    searchClear.classList.remove("show");
    searchQuery = "";
    renderAll();
  });

  // Keyboard shortcuts
  document.addEventListener("keydown", e => {
    if (document.activeElement === searchInput) {
      if (e.key === "Escape") { searchClear.click(); searchInput.blur(); }
      return;
    }
    if (e.key === "/") {
      e.preventDefault();
      searchInput.focus();
      return;
    }
    if (e.key === "1" || e.key === "2" || e.key === "3") {
      const tr = TRACKS[Number(e.key) - 1];
      const w = getWeek(currentWeekId);
      if (w && w.tracks[tr]) {
        showSaved = false; searchQuery = "";
        currentTrack = tr; updateHash(); renderAll();
      }
      return;
    }
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      const idx = WEEKS.findIndex(w => w.id === currentWeekId);
      const nxt = e.key === "ArrowLeft" ? idx + 1 : idx - 1;
      if (nxt >= 0 && nxt < WEEKS.length) {
        showSaved = false; searchQuery = "";
        currentWeekId = WEEKS[nxt].id; ensureValidTrack(); updateHash(); renderAll();
        window.scrollTo({ top: 0, behavior: "instant" });
      }
    }
  });

  // Init
  applyHash();
  persistSaved();
  renderAll();
})();
</script>
</body>
</html>
"""


def build_site() -> tuple[Path, Path, int]:
    """Generate `docs/index.html` and `docs/data.js`. Returns (html_path, data_path, week_count)."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    data = collect_reports()

    data_js = "window.__INFO_SYSTEM_DATA__ = " + json.dumps(data, ensure_ascii=False) + ";\n"
    data_path = DOCS_DIR / "data.js"
    data_path.write_text(data_js, encoding="utf-8")

    html_path = DOCS_DIR / "index.html"
    html_path.write_text(HTML_TEMPLATE, encoding="utf-8")
    return html_path, data_path, data["week_count"]


if __name__ == "__main__":
    html_p, data_p, n_weeks = build_site()
    print(f"[build_site] wrote {html_p} & {data_p} ({n_weeks} weeks)")
