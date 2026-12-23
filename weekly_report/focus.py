"""Lightweight loader & prompt renderer for `topics/focus.yaml`.

Zero external dependencies (works without PyYAML; uses PyYAML automatically if
installed, otherwise falls back to a strict parser covering focus.yaml's schema).

Design:
- `inject_into_synth` (default True): injects reader focus themes + recent
  weekly_signals into Synth user prompts so report emphasis tracks the reader's
  evolving priorities without editing core prompts/*.md every week.
- `inject_into_filter` (default False): off by default so filter scoring stays
  stable week-to-week; can be toggled on or periodically distilled into filter.md.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import Any, Optional

from .sources import TOPICS_DIR


FOCUS_PATH = TOPICS_DIR / "focus.yaml"


# ---------- zero-dep YAML subset loader ----------


def _strip_inline_comment(s: str) -> str:
    in_single = False
    in_double = False
    for i, ch in enumerate(s):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if i == 0 or s[i - 1].isspace():
                return s[:i].rstrip()
    return s.rstrip()


def _parse_scalar(val: str) -> Any:
    v = val.strip()
    if not v or v in ("null", "~", "None"):
        return None
    if v == "true":
        return True
    if v == "false":
        return False
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        if not inner:
            return []
        try:
            return ast.literal_eval(v)
        except Exception:
            return [_parse_scalar(part) for part in inner.split(",") if part.strip()]
    if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
        try:
            return ast.literal_eval(v)
        except Exception:
            return v[1:-1]
    if re.fullmatch(r"-?\d+", v):
        return int(v)
    if re.fullmatch(r"-?\d+\.\d+", v):
        return float(v)
    return v


def _fallback_parse_yaml(text: str) -> dict[str, Any]:
    """Parse structured focus.yaml (maps, lists of scalars, lists of dicts)."""
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        cleaned = _strip_inline_comment(raw)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        lines.append((indent, cleaned.strip()))

    def parse_block(idx: int, min_indent: int) -> tuple[Any, int]:
        if idx >= len(lines):
            return {}, idx
        first_indent, first_content = lines[idx]
        if first_content.startswith("- "):
            arr: list[Any] = []
            while idx < len(lines):
                ind, content = lines[idx]
                if ind < min_indent or ind != first_indent or not content.startswith("- "):
                    break
                rest = content[2:].strip()
                # List of dicts: "- key: val"
                if ":" in rest and not (rest.startswith('"') or rest.startswith("'")):
                    k, v = rest.split(":", 1)
                    obj: dict[str, Any] = {}
                    k = k.strip()
                    v = v.strip()
                    idx += 1
                    if v:
                        obj[k] = _parse_scalar(v)
                    else:
                        if idx < len(lines) and lines[idx][0] > ind:
                            obj[k], idx = parse_block(idx, lines[idx][0])
                        else:
                            obj[k] = []
                    # Consume sibling keys of this dict item
                    while idx < len(lines) and lines[idx][0] > ind:
                        c_ind, c_content = lines[idx]
                        if c_content.startswith("- "):
                            break
                        if ":" in c_content:
                            ck, cv = c_content.split(":", 1)
                            ck, cv = ck.strip(), cv.strip()
                            idx += 1
                            if cv:
                                obj[ck] = _parse_scalar(cv)
                            elif idx < len(lines) and lines[idx][0] > c_ind:
                                obj[ck], idx = parse_block(idx, lines[idx][0])
                            else:
                                obj[ck] = []
                        else:
                            idx += 1
                    arr.append(obj)
                else:
                    arr.append(_parse_scalar(rest))
                    idx += 1
            return arr, idx

        # Mapping block
        mapping: dict[str, Any] = {}
        while idx < len(lines):
            ind, content = lines[idx]
            if ind < min_indent or ind != first_indent or content.startswith("- "):
                break
            if ":" not in content:
                idx += 1
                continue
            k, v = content.split(":", 1)
            k, v = k.strip(), v.strip()
            idx += 1
            if v:
                mapping[k] = _parse_scalar(v)
            elif idx < len(lines) and lines[idx][0] > ind:
                mapping[k], idx = parse_block(idx, lines[idx][0])
            else:
                mapping[k] = None
        return mapping, idx

    data, _ = parse_block(0, 0)
    return data if isinstance(data, dict) else {}


def load_focus(path: Path = FOCUS_PATH) -> Optional[dict[str, Any]]:
    """Load topics/focus.yaml; returns None if missing or empty."""
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        return None
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(text)
        return data if isinstance(data, dict) else None
    except ImportError:
        return _fallback_parse_yaml(text)


# ---------- prompt rendering ----------


def _matching_focus(focus_data: dict[str, Any], tracks: set[str]) -> list[dict[str, Any]]:
    out = []
    for item in focus_data.get("active_focus") or []:
        if not isinstance(item, dict):
            continue
        item_tracks = set(item.get("tracks") or ["tech", "industry", "paper"])
        if item_tracks & tracks:
            out.append(item)
    return out


def render_focus_for_synth(track: str, path: Path = FOCUS_PATH) -> str:
    """Return a concise prompt block for Synth, or '' if disabled/empty."""
    data = load_focus(path)
    if not data:
        return ""
    settings = data.get("settings") or {}
    if not settings.get("inject_into_synth", True):
        return ""

    focuses = _matching_focus(data, {track})
    depri = [str(x) for x in (data.get("deprioritize") or []) if x]
    max_weeks = int(settings.get("recent_signals_weeks", 4) or 4)
    signals = [
        s for s in (data.get("weekly_signals") or []) if isinstance(s, dict)
    ][:max_weeks]

    if not focuses and not depri and not signals:
        return ""

    lines: list[str] = [
        "## Reader Focus Profile (from topics/focus.yaml)",
        "Use this to calibrate emphasis, TL;DR prioritization, and depth of explanation",
        "(still follow the report schema and never invent facts not present in the items):",
    ]
    if focuses:
        lines.append("\n### Current Focus Areas")
        for f in focuses:
            prio = str(f.get("priority", "high")).upper()
            name = f.get("name", f.get("id", ""))
            why = f.get("why", "")
            kws = ", ".join(str(k) for k in (f.get("keywords") or []))
            bullet = f"- [{prio}] **{name}**: {why}"
            if kws:
                bullet += f" (keywords: {kws})"
            lines.append(bullet)

    if depri:
        lines.append("\n### Deprioritize")
        for d in depri:
            lines.append(f"- {d}")

    if signals:
        lines.append("\n### Recent Reader-Valued Signals (taste calibration)")
        for s in signals:
            wk = s.get("week", "")
            vals = s.get("valuable") or []
            if vals:
                lines.append(f"- {wk}: " + "; ".join(str(v) for v in vals))

    return "\n".join(lines) + "\n"


def render_focus_for_filter(pipeline: str, path: Path = FOCUS_PATH) -> str:
    """Return optional filter calibration appendix (disabled by default)."""
    data = load_focus(path)
    if not data:
        return ""
    settings = data.get("settings") or {}
    if not settings.get("inject_into_filter", False):
        return ""

    tracks = {"paper"} if pipeline == "paper" else {"tech", "industry"}
    focuses = _matching_focus(data, tracks)
    depri = [str(x) for x in (data.get("deprioritize") or []) if x]
    if not focuses and not depri:
        return ""

    lines: list[str] = [
        "\n# Reader Focus Calibration (from topics/focus.yaml)",
        "Items directly addressing these focus areas with concrete substance deserve a slight boost (+0.05 to +0.10, capped at 1.0):",
    ]
    for f in focuses:
        lines.append(f"- **{f.get('name', '')}**: {f.get('why', '')}")
    if depri:
        lines.append("\nBe stricter on these low-value patterns:")
        for d in depri:
            lines.append(f"- {d}")
    return "\n".join(lines) + "\n"
