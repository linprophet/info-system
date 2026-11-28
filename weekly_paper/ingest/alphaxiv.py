r"""alphaxiv 7-day trending ingest.

API: https://api.alphaxiv.org/papers/v3/feed?pageNum=0&sort=Hot&pageSize=<N>&interval=7+Days

直接拉取 alphaxiv v3 公开 JSON feed（不再脆弱地从 HTML RSC stream 正则抠 JS 字面量）。
每篇 paper 包含 title / abstract / paper_summary.summary / universal_paper_id / authors /
organization_info / metrics (visits_count.last_7_days, public_total_votes) / topics /
github_url / publication_date。

URL 用 `https://www.alphaxiv.org/abs/<universal_paper_id>`，对 arxiv 论文（如 `2611.34923`）
和 alphaxiv slug 论文都通用。

date 处理沿用 hf_papers 思路：信任 alphaxiv 的 "7-day Hot" 编辑信号，把早于目标周一的
publication_date clamp 到周一，避免仍在 trending 的高热论文被窗口过滤丢掉。
"""

from __future__ import annotations

import json
import logging
import time
import urllib.parse
import urllib.request
from typing import Optional

from weekly_report.items import INLINE_TEXT_MAX_CHARS, Item, url_hash
from weekly_report.sources import Source
from weekly_report.storage import SourceState, utc_now_iso, week_bounds


log = logging.getLogger(__name__)


HTTP_TIMEOUT = 25.0
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
FEED_API_URL = "https://api.alphaxiv.org/papers/v3/feed"


def _fetch_json(url: str, *, retries: int = 2) -> dict:
    last_exc: Optional[Exception] = None
    for attempt in range(retries):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                body = resp.read().decode("utf-8", errors="ignore")
            return json.loads(body)
        except Exception as e:
            last_exc = e
            if attempt + 1 < retries:
                time.sleep(1.5)
    assert last_exc is not None
    raise last_exc


def _to_iso_aware(dt_str: str) -> str:
    """alphaxiv publication_date 像 `2026-11-25T18:58:53.000Z`，已是 ISO + tz。"""
    if not dt_str:
        return ""
    s = dt_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    return s


def _paper_url(p: dict) -> str:
    pid = p.get("universal_paper_id") or p.get("paper_group_id") or p.get("id")
    if not pid:
        return ""
    return f"https://www.alphaxiv.org/abs/{pid}"


def _paper_to_item(
    source: Source,
    p: dict,
    *,
    week_id: Optional[str] = None,
) -> Optional[Item]:
    title = (p.get("title") or "").strip()
    url = _paper_url(p)
    if not title or not url:
        return None

    abstract = (p.get("abstract") or "").strip()
    ps = p.get("paper_summary") or {}
    summary_blob = (ps.get("summary") or ps.get("feedDescription") or p.get("feed_description") or "").strip()
    summary_short = (summary_blob or abstract)[: INLINE_TEXT_MAX_CHARS // 4]
    raw = abstract if abstract and len(abstract) <= INLINE_TEXT_MAX_CHARS else ""

    pub_at = _to_iso_aware(p.get("publication_date") or p.get("first_publication_date") or "")
    # 若日期早于目标周一，clamp 到周一（保留时区/时间尾巴）—— 信任 alphaxiv 的 "7-day Hot" 信号
    if week_id and pub_at:
        try:
            ws, _ = week_bounds(week_id)
            ws_str = ws.date().isoformat()
            if pub_at[:10] < ws_str:
                tail = pub_at[10:] if len(pub_at) > 10 else "T00:00:00+00:00"
                pub_at = ws_str + tail
        except Exception:
            pass

    authors = [a for a in (p.get("authors") or []) if isinstance(a, str) and a]

    tags: list[str] = ["paper", "alphaxiv-trending"]
    for o in p.get("organization_info") or []:
        name = o.get("name") if isinstance(o, dict) else None
        if name:
            tags.append(f"alphaxiv-org:{name}")
    metrics = p.get("metrics") or {}
    visits = (metrics.get("visits_count") or {}).get("last_7_days")
    if isinstance(visits, int):
        tags.append(f"alphaxiv-v7d:{visits}")
    votes = metrics.get("public_total_votes")
    if isinstance(votes, int):
        tags.append(f"alphaxiv-votes:{votes}")
    for t in (p.get("topics") or [])[:8]:
        if isinstance(t, str):
            tags.append(f"topic:{t}")
    gh = p.get("github_url")
    if isinstance(gh, str) and gh:
        tags.append(f"github:{gh}")
        gh_stars = p.get("github_stars")
        if isinstance(gh_stars, int):
            tags.append(f"github-stars:{gh_stars}")

    return Item(
        id=url_hash(url),
        source_id=source.id,
        source_type=source.type,
        source_tier=source.tier,
        source_lang=source.lang,
        title=title,
        url=url,
        published_at=pub_at,
        fetched_at=utc_now_iso(),
        summary=summary_short,
        raw_text=raw,
        authors=authors,
        tags=tags,
        duration_sec=0,
    )


def _trending_score(p: dict) -> tuple[int, int]:
    """排序键：先 visits_count.last_7_days 降序，再 public_total_votes 降序。"""
    metrics = p.get("metrics") or {}
    visits = (metrics.get("visits_count") or {}).get("last_7_days") or 0
    votes = metrics.get("public_total_votes") or 0
    return (-int(visits), -int(votes))


def ingest_alphaxiv(
    source: Source,
    state: SourceState,
    *,
    week_id: Optional[str] = None,
    top_n: int = 30,
) -> tuple[list[Item], str]:
    """抓 alphaxiv v3 7-day Hot feed，按 last_7_days visits 降序取 top_n。

    Returns (items, status). status: 'ok' | 'fail'.
    """
    params = urllib.parse.urlencode(
        {
            "pageNum": 0,
            "sort": "Hot",
            "pageSize": max(top_n, 40),
            "interval": "7 Days",
        }
    )
    url = f"{FEED_API_URL}?{params}"
    try:
        payload = _fetch_json(url)
    except Exception as e:
        log.warning("alphaxiv fetch fail: %s", e)
        state.last_error = f"fetch: {type(e).__name__}: {e}"
        return [], "fail"

    papers = payload.get("papers") if isinstance(payload, dict) else None
    if not isinstance(papers, list) or not papers:
        state.last_error = "parse: empty papers list from v3 feed API"
        return [], "fail"

    papers.sort(key=_trending_score)
    items: list[Item] = []
    for p in papers[:top_n]:
        try:
            it = _paper_to_item(source, p, week_id=week_id)
            if it:
                items.append(it)
        except Exception as ex:
            log.warning("alphaxiv entry err: %s", ex)

    state.last_error = ""
    return items, "ok"
