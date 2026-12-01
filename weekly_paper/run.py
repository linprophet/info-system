"""weekly_paper · CLI 入口。

子命令:
    ingest  抓 sources.json + 7 topics 的 verified blog → items/<pub_week>.jsonl
            (hf-papers 自动回刷上次水位线到本周，避免周尾/跨周漏抓)
    queue   查看未报队列和下一次 report 的分片计划 (无 LLM)
    filter  items -> filtered (LLM topic classifier)
    synth   filtered -> reports/<week>-paper.md
    report  增量 filter + synth (不足一周出 1 份，超过一周按周切多份；或显式 --week)
    status  每个源的运行健康度
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import logging
import sys
from datetime import datetime, timezone
from typing import Optional

from weekly_report.compose import filter_in_week
from weekly_report.ingest.rss import ingest_source
from weekly_report.ingest.web_scrape import ingest_scrape
from weekly_report.items import Item
from weekly_report.sources import Source
from weekly_report.storage import (
    ReportedIndex,
    SeenIndex,
    SourceState,
    StateFile,
    WatermarkFile,
    append_items_by_week,
    iso_week_id,
    load_all_items,
    perf,
    plan_report_batches,
    read_jsonl,
    utc_now_iso,
    week_bounds,
    weeks_between,
)

from .filter import filter_week, write_filtered
from .ingest.alphaxiv import ingest_alphaxiv
from .ingest.hf_papers import ingest_hf_papers
from .paths import (
    FILTERED_DIR,
    ITEMS_DIR,
    REPORTS_DIR,
    STATE_DIR,
    ensure_data_dirs,
)
from .sources_loader import load_all_paper_sources
from .synthesize import synthesize_week, write_report


log = logging.getLogger("weekly_paper")


def _load_sources(only_topic: Optional[str]) -> list[Source]:
    return load_all_paper_sources(only_topic).sources


def _rebuild_site() -> None:
    try:
        from build_site import build_site

        html_p, _, n_weeks = build_site()
        print(f"[site] updated {html_p} ({n_weeks} weeks)", flush=True)
    except Exception as e:
        log.warning("site rebuild skipped: %s", e)


def _ingest_hf_range(
    s: Source,
    st: SourceState,
    target_weeks: list[str],
) -> tuple[list[Item], str, bool]:
    """Fetch hf-papers across `target_weeks` (inclusive), deduped by item.id.

    Returns (items, status, latest_week_ok).
    """
    by_id: dict[str, Item] = {}
    any_ok = False
    latest_ok = False
    last_err = ""
    for w in target_weeks:
        w_items, w_status = ingest_hf_papers(s, st, week_id=w)
        if w_status == "ok":
            any_ok = True
            if w == target_weeks[-1]:
                latest_ok = True
            for it in w_items:
                if it.id not in by_id:
                    by_id[it.id] = it
        else:
            last_err = st.last_error or f"{w}: fail"
    if not any_ok:
        st.last_error = last_err
        return [], "fail", False
    st.last_error = ""
    return list(by_id.values()), "ok", latest_ok


def _ingest_one(
    s: Source,
    st: SourceState,
    week_id: str,
    hf_weeks: list[str],
) -> tuple[list[Item], str, bool]:
    """根据 source.type 路由到对应 ingest 适配器。Returns (items, status, hf_latest_ok)."""
    if s.type == "hf-papers":
        return _ingest_hf_range(s, st, hf_weeks)
    if s.type == "alphaxiv":
        items, status = ingest_alphaxiv(s, st, week_id=week_id)
        return items, status, False
    if s.type == "scrape":
        items, status = ingest_scrape(s, st)
        return items, status, False
    # 默认 RSS / Atom / YouTube
    items, status = ingest_source(s, st)
    return items, status, False


def cmd_ingest(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    explicit_week = bool(args.week)
    week_id = args.week or iso_week_id()
    sources = _load_sources(args.topic)
    if args.source:
        sources = [s for s in sources if s.id == args.source]
        if not sources:
            print(f"source not found: {args.source}", file=sys.stderr)
            return 2

    n_disabled = sum(1 for s in sources if s.disabled)
    sources = [s for s in sources if not s.disabled]
    if n_disabled and not args.source:
        print(f"[ingest] skipping {n_disabled} disabled source(s)", flush=True)

    wm = WatermarkFile(STATE_DIR / "watermark.json", reports_dir=REPORTS_DIR)
    if explicit_week:
        hf_weeks = [week_id]
    else:
        start_hf = wm.data.last_hf_week or week_id
        hf_weeks = weeks_between(start_hf, week_id, max_weeks=8)

    state = StateFile(STATE_DIR / "sources.json")
    seen = SeenIndex(STATE_DIR / "seen.jsonl")

    hf_note = f" hf_weeks={hf_weeks[0]}..{hf_weeks[-1]}({len(hf_weeks)})" if len(hf_weeks) > 1 else f" hf_weeks={hf_weeks[0]}"
    print(
        f"[ingest] week={week_id}{hf_note} sources={len(sources)} workers={args.workers}",
        flush=True,
    )

    total_new = total_dup = total_errs = 0

    def work(s: Source) -> tuple[Source, list[Item], str, float, bool]:
        st = state.get(s.id)
        st.last_run_at = utc_now_iso()
        t0 = perf()
        items, status, hf_latest_ok = _ingest_one(s, st, week_id, hf_weeks)
        elapsed = perf() - t0
        st.last_run_status = status
        if status == "fail":
            st.consecutive_failures += 1
        elif status == "ok":
            st.consecutive_failures = 0
        return s, items, status, elapsed, hf_latest_ok

    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(work, sources))

    new_items_buf: list[dict] = []
    hf_updated = False
    for s, items, status, elapsed, hf_latest_ok in results:
        st = state.get(s.id)
        if s.type == "hf-papers" and hf_latest_ok and not explicit_week:
            hf_updated = True
        new = dup = 0
        for it in items:
            if it.id in seen:
                dup += 1
                continue
            seen.add(it.id, s.id)
            new_items_buf.append(it.to_dict())
            new += 1
            if it.published_at and it.published_at > st.last_seen_at:
                st.last_seen_at = it.published_at
                st.last_seen_url = it.url
        st.items_ingested_total += new
        total_new += new
        total_dup += dup
        if status not in ("ok", "skip:no-feed-url"):
            total_errs += 1
        emoji = {"ok": "✓", "fail": "✗"}.get(status, "·")
        if status == "skip:no-feed-url":
            note = "(no rss yet)"
        elif status == "fail":
            note = f"FAIL {st.last_error[:80]}"
        else:
            note = f"+{new} new / {dup} dup / {len(items)} fetched"
        print(f"  {emoji} {s.id:40s}  {note:55s}  ({elapsed * 1000:5.0f}ms)", flush=True)

    if new_items_buf:
        by_week = append_items_by_week(ITEMS_DIR, new_items_buf, fallback_week=week_id)
        dist = ", ".join(f"{w}:{n}" for w, n in by_week.items())
        print(
            f"\n[ingest] wrote {sum(by_week.values())} new items by published week ({dist})",
            flush=True,
        )

    if hf_updated:
        wm.data.last_hf_week = week_id
        wm.save()

    state.save()
    seen.close()

    print(
        f"\n[ingest] summary: +{total_new} new, {total_dup} dup-skip, "
        f"{total_errs} errors, {len(seen)} total seen URLs",
        flush=True,
    )
    return 0


def cmd_queue(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    wm = WatermarkFile(STATE_DIR / "watermark.json", reports_dir=REPORTS_DIR)
    reported = ReportedIndex(STATE_DIR / "reported.jsonl")
    raw = load_all_items(ITEMS_DIR)
    batches, deferred = plan_report_batches(
        raw,
        reported,
        wm.data,
        tracks=["paper"],
        reports_dir=REPORTS_DIR,
        grace_days=args.grace_days,
    )
    reported.close()

    print(
        f"[queue] last_report_id={wm.data.last_report_id or '—'} "
        f"last_report_at={wm.data.last_report_at or '—'} "
        f"last_hf_week={wm.data.last_hf_week or '—'} "
        f"reported_urls={len(reported)}"
    )
    if not batches and not deferred:
        print("[queue] 0 unreported items waiting.")
        return 0

    for i, b in enumerate(batches, 1):
        mode = "multi-week slice" if b.is_multi_week_slice else "single incremental"
        print(
            f"  {i}. {b.report_id:16s}  window={b.date_from}..{b.date_to}  "
            f"items={len(b.items):4d}  ({mode})"
        )
    if deferred:
        print(
            f"  (deferred {len(deferred)} tiny current-week tail item(s) for next run)"
        )
    return 0


def cmd_filter(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    week_id = args.week or iso_week_id()
    raw = load_all_items(ITEMS_DIR)
    in_window = filter_in_week(raw, week_id)
    if not in_window:
        print(f"no items in week {week_id}", file=sys.stderr)
        return 2

    sources = _load_sources(args.topic)
    enriched, _ = filter_week(week_id, in_window, sources, keep_threshold=args.threshold)
    out_path = write_filtered(week_id, enriched)
    n_kept = sum(1 for it in enriched if it.get("kept"))
    print(f"[filter] wrote {len(enriched)} items ({n_kept} kept) to {out_path}", flush=True)
    return 0


def cmd_synth(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    week_id = args.week or iso_week_id()
    filtered_path = FILTERED_DIR / f"{week_id}.jsonl"
    if not filtered_path.exists():
        print(
            f"no filtered file: {filtered_path}\nhint: run `filter --week {week_id}` first",
            file=sys.stderr,
        )
        return 2

    sources = _load_sources(args.topic)
    items = list(read_jsonl(filtered_path))
    md, t = synthesize_week(week_id, items, sources)
    out = write_report(week_id, md)
    print(f"[synth] wrote {out} ({len(md)} chars) · cost ${t.total_cost:.4f}", flush=True)
    _rebuild_site()
    return 0


def _run_one_batch(
    report_id: str,
    batch_items: list[dict],
    sources: list[Source],
    *,
    threshold: float,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> tuple[list[dict], float, int, int]:
    enriched, t1 = filter_week(report_id, batch_items, sources, keep_threshold=threshold)
    write_filtered(report_id, enriched)

    try:
        md, t2 = synthesize_week(
            report_id,
            enriched,
            sources,
            date_from=date_from,
            date_to=date_to,
        )
    except RuntimeError as e:
        print(f"[report] skipped synth for {report_id}: {e}", flush=True)
        return enriched, t1.total_cost, t1.total_input, t1.total_output

    out = write_report(report_id, md)
    print(f"[report] wrote {out}", flush=True)
    return (
        enriched,
        t1.total_cost + t2.total_cost,
        t1.total_input + t2.total_input,
        t1.total_output + t2.total_output,
    )


def cmd_report(args: argparse.Namespace) -> int:
    """End-to-end filter + synth.

    - Without `--week`: smart incremental queue mode (Scheme A).
      Emits 1 report if elapsed <= 1 week, or splits per ISO week if > 1 week.
    - With `--week 2026-WXX`: explicit single-week mode (backfill / re-run).
    """
    ensure_data_dirs()
    sources = _load_sources(args.topic)
    raw = load_all_items(ITEMS_DIR)
    if not raw:
        print(f"no items under {ITEMS_DIR}\nhint: run `ingest` first", file=sys.stderr)
        return 2

    # --- Explicit --week mode ---
    if args.week:
        week_id = args.week
        in_window = filter_in_week(raw, week_id)
        if not in_window:
            print(f"no items in week {week_id}", file=sys.stderr)
            return 2
        if args.dry_run:
            print(f"[report/dry-run] explicit week={week_id} items={len(in_window)}")
            return 0
        enriched, cost, n_in, n_out = _run_one_batch(
            week_id, in_window, sources, threshold=args.threshold
        )
        with ReportedIndex(STATE_DIR / "reported.jsonl") as reported:
            reported.mark_items(enriched, report_id=week_id, tracks=["paper"])
        print(
            f"[report] grand total: in={n_in} out={n_out} tokens · ${cost:.4f}",
            flush=True,
        )
        _rebuild_site()
        return 0

    # --- Smart incremental queue mode ---
    now_dt = datetime.now(timezone.utc)
    wm = WatermarkFile(STATE_DIR / "watermark.json", reports_dir=REPORTS_DIR)
    reported = ReportedIndex(STATE_DIR / "reported.jsonl")
    try:
        batches, deferred = plan_report_batches(
            raw,
            reported,
            wm.data,
            tracks=["paper"],
            reports_dir=REPORTS_DIR,
            now=now_dt,
            grace_days=args.grace_days,
        )
        if not batches:
            print(
                f"[report] no unreported items to process "
                f"(last_report_id={wm.data.last_report_id or '—'}, "
                f"deferred={len(deferred)})",
                flush=True,
            )
            return 0

        print(
            f"[report] incremental plan: {len(batches)} report batch(es), "
            f"{len(deferred)} deferred tail item(s)",
            flush=True,
        )
        for i, b in enumerate(batches, 1):
            print(
                f"  batch {i}/{len(batches)}: {b.report_id} "
                f"({b.date_from}..{b.date_to}, {len(b.items)} items)",
                flush=True,
            )
        if args.dry_run:
            return 0

        grand_cost = 0.0
        grand_in = 0
        grand_out = 0
        for idx, b in enumerate(batches):
            enriched, cost, n_in, n_out = _run_one_batch(
                b.report_id,
                b.items,
                sources,
                threshold=args.threshold,
                date_from=b.date_from,
                date_to=b.date_to,
            )
            grand_cost += cost
            grand_in += n_in
            grand_out += n_out

            reported.mark_items(enriched, report_id=b.report_id, tracks=["paper"])
            wm.data.last_report_id = b.report_id
            is_last = idx == len(batches) - 1
            if is_last and not deferred:
                wm.data.last_report_at = utc_now_iso()
            else:
                _, w_end = week_bounds(b.base_week)
                wm.data.last_report_at = min(now_dt, w_end).isoformat()
            wm.save()

        print(
            f"\n[report] grand total ({len(batches)} batch(es)): "
            f"in={grand_in} out={grand_out} tokens · ${grand_cost:.4f}",
            flush=True,
        )
        _rebuild_site()
        return 0
    finally:
        reported.close()


def cmd_status(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    sources = _load_sources(args.topic)
    state = StateFile(STATE_DIR / "sources.json")
    print(f"{'source':45s}  {'tier':4s} {'topic':18s} {'last_run':24s} {'status':8s} {'fails':5s} {'last_seen':20s}")
    print("-" * 130)
    for s in sources:
        st = state.get(s.id)
        flag = " (disabled)" if s.disabled else ""
        print(
            f"{s.id+flag:45s}  {s.tier:4s} {(s.topic or 'cross'):18s} "
            f"{st.last_run_at[:19] if st.last_run_at else '-':24s} "
            f"{(st.last_run_status or '-'):8s} "
            f"{st.consecutive_failures:5d} "
            f"{st.last_seen_at[:19] if st.last_seen_at else '-':20s}"
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="weekly_paper")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("ingest", help="抓所有 paper-relevant 源 → items/<pub_week>.jsonl")
    pi.add_argument("--week", help="显式指定 ISO week id（默认增量回刷 hf-papers）")
    pi.add_argument(
        "--topic",
        help="只加载某个 topic 的源 (research-agi / agent-harness / ...)",
    )
    pi.add_argument("--source", help="只抓单个 source id (debug)")
    pi.add_argument("--workers", type=int, default=10)
    pi.set_defaults(func=cmd_ingest)

    pq = sub.add_parser("queue", help="查看未报队列和下一次 report 分片计划")
    pq.add_argument("--grace-days", type=int, default=7)
    pq.set_defaults(func=cmd_queue)

    pf = sub.add_parser("filter", help="items -> filtered (LLM topic classifier)")
    pf.add_argument("--week")
    pf.add_argument("--topic")
    pf.add_argument("--threshold", type=float, default=0.5)
    pf.set_defaults(func=cmd_filter)

    pn = sub.add_parser("synth", help="filtered -> reports/<week>-paper.md")
    pn.add_argument("--week")
    pn.add_argument("--topic")
    pn.set_defaults(func=cmd_synth)

    pr = sub.add_parser("report", help="filter + synth（默认增量队列，或显式 --week）")
    pr.add_argument("--week", help="显式 ISO week id（补跑/重跑单周）")
    pr.add_argument("--topic")
    pr.add_argument("--threshold", type=float, default=0.5)
    pr.add_argument(
        "--grace-days",
        type=int,
        default=7,
        help="回溯容错天数（兜住延迟发布/故障恢复源，默认 7）",
    )
    pr.add_argument(
        "--dry-run",
        action="store_true",
        help="只打印分片计划，不调用 LLM",
    )
    pr.set_defaults(func=cmd_report)

    ps = sub.add_parser("status", help="show per-source pipeline state")
    ps.add_argument("--topic")
    ps.set_defaults(func=cmd_status)

    args = p.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
