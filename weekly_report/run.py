"""CLI entry for weekly_report.

Commands:
    ingest      fetch all sources -> items/<pub_week>.jsonl   (no LLM)
    queue       show watermark + pending unreported batches   (no LLM)
    preview     items -> reports/<week>-preview.md            (no LLM)
    filter      items -> filtered/<week>.jsonl                (LLM, cheap)
    synth       filtered/<week>.jsonl -> reports/<week>.md    (LLM, strong)
    report      incremental filter + synth (or explicit --week)
    status      show per-source pipeline state

Each stage's output is a checkpoint — re-running synth doesn't re-run filter,
re-running filter doesn't re-run ingest. Pipeline state under weekly_report/data/.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import logging
import sys
from datetime import datetime, timezone
from typing import Optional

from .compose import compose_preview_md, filter_in_week, write_preview
from .filter import filter_week, write_filtered
from .ingest.rss import ingest_source
from .ingest.web_scrape import ingest_scrape
from .items import Item
from .sources import Source, load_all_industry_topics, load_topic
from .storage import (
    FILTERED_DIR,
    ITEMS_DIR,
    REPORTS_DIR,
    STATE_DIR,
    ReportedIndex,
    SeenIndex,
    StateFile,
    WatermarkFile,
    append_items_by_week,
    ensure_data_dirs,
    iso_week_id,
    load_all_items,
    perf,
    plan_report_batches,
    read_jsonl,
    utc_now_iso,
    week_bounds,
)
from .synthesize import synthesize_week, write_report


log = logging.getLogger("weekly_report")


# ---------- helpers ----------


def _load_sources(topic: Optional[str]) -> list[Source]:
    if topic:
        _, sources = load_topic(topic)
    else:
        _, sources = load_all_industry_topics()
    return sources


def _load_groups(topic: Optional[str]):
    if topic:
        groups, _ = load_topic(topic)
    else:
        groups, _ = load_all_industry_topics()
    return groups


def _resolve_tracks(arg: str) -> list[str]:
    if arg == "both":
        return ["tech", "industry"]
    return [arg]


def _rebuild_site() -> None:
    try:
        from build_site import build_site

        html_p, _, n_weeks = build_site()
        print(f"[site] updated {html_p} ({n_weeks} weeks)", flush=True)
    except Exception as e:
        log.warning("site rebuild skipped: %s", e)


# ---------- ingest ----------


def cmd_ingest(args: argparse.Namespace) -> int:
    ensure_data_dirs()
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

    state = StateFile(STATE_DIR / "sources.json")
    seen = SeenIndex(STATE_DIR / "seen.jsonl")

    print(
        f"[ingest] week={week_id} sources={len(sources)} "
        f"items_dir={ITEMS_DIR.relative_to(ITEMS_DIR.parent.parent)} "
        f"workers={args.workers}",
        flush=True,
    )

    total_new = 0
    total_dup = 0
    total_errs = 0

    def work(s: Source) -> tuple[Source, list[Item], str, float]:
        st = state.get(s.id)
        st.last_run_at = utc_now_iso()
        t0 = perf()
        if s.type == "scrape":
            items, status = ingest_scrape(s, st)
        else:
            items, status = ingest_source(s, st)
        elapsed = perf() - t0
        st.last_run_status = status
        if status == "fail":
            st.consecutive_failures += 1
        elif status == "ok":
            st.consecutive_failures = 0
        return s, items, status, elapsed

    # fetches in parallel; writes serialized below
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(work, sources))

    new_items_buf: list[dict] = []
    for s, items, status, elapsed in results:
        st = state.get(s.id)
        new = 0
        dup = 0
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
            note = "(no rss yet — Step 2)"
        elif status == "fail":
            note = f"FAIL {st.last_error[:80]}"
        else:
            note = f"+{new} new / {dup} dup / {len(items)} fetched"
        print(
            f"  {emoji} {s.id:30s}  {note:55s}  ({elapsed * 1000:5.0f}ms)",
            flush=True,
        )

    if new_items_buf:
        by_week = append_items_by_week(ITEMS_DIR, new_items_buf, fallback_week=week_id)
        dist = ", ".join(f"{w}:{n}" for w, n in by_week.items())
        print(
            f"\n[ingest] wrote {sum(by_week.values())} new items by published week ({dist})",
            flush=True,
        )

    state.save()
    seen.close()

    print(
        f"\n[ingest] summary: +{total_new} new, {total_dup} dup-skip, "
        f"{total_errs} errors, {len(seen)} total seen URLs",
        flush=True,
    )
    return 0


# ---------- queue (inspect unreported backlog) ----------


def cmd_queue(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    tracks = _resolve_tracks(args.track)
    wm = WatermarkFile(STATE_DIR / "watermark.json", reports_dir=REPORTS_DIR)
    reported = ReportedIndex(STATE_DIR / "reported.jsonl")
    raw = load_all_items(ITEMS_DIR)
    batches, deferred = plan_report_batches(
        raw,
        reported,
        wm.data,
        tracks=tracks,
        reports_dir=REPORTS_DIR,
        grace_days=args.grace_days,
    )
    reported.close()

    print(
        f"[queue] last_report_id={wm.data.last_report_id or '—'} "
        f"last_report_at={wm.data.last_report_at or '—'} "
        f"tracks={','.join(tracks)} "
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


# ---------- preview ----------


def cmd_preview(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    week_id = args.week or iso_week_id()
    raw = load_all_items(ITEMS_DIR)
    if not raw:
        print(
            f"no items under {ITEMS_DIR}\n"
            f"hint: run `python -m weekly_report.run ingest` first",
            file=sys.stderr,
        )
        return 2

    sources = _load_sources(args.topic)
    groups = _load_groups(args.topic)

    in_window = filter_in_week(raw, week_id) if not args.all_items else raw

    print(
        f"[preview] week={week_id} total_items={len(raw)} in_window={len(in_window)}",
        flush=True,
    )

    md = compose_preview_md(week_id, in_window, sources, groups)
    out = write_preview(week_id, md)
    print(f"[preview] wrote {out}", flush=True)
    return 0


# ---------- filter (LLM stage 2) ----------


def cmd_filter(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    week_id = args.week or iso_week_id()
    raw = load_all_items(ITEMS_DIR)
    in_window = filter_in_week(raw, week_id)
    if not in_window:
        print(f"no items in week {week_id}", file=sys.stderr)
        return 2

    sources = _load_sources(args.topic)
    enriched, _ = filter_week(
        week_id,
        in_window,
        sources,
        keep_threshold=args.threshold,
    )
    out_path = write_filtered(week_id, enriched)
    n_kept = sum(1 for it in enriched if it.get("kept"))
    print(
        f"[filter] wrote {len(enriched)} items ({n_kept} kept) to {out_path}",
        flush=True,
    )
    return 0


# ---------- synth (LLM stage 3) ----------


def cmd_synth(args: argparse.Namespace) -> int:
    ensure_data_dirs()
    week_id = args.week or iso_week_id()
    filtered_path = FILTERED_DIR / f"{week_id}.jsonl"
    if not filtered_path.exists():
        print(
            f"no filtered file: {filtered_path}\n"
            f"hint: run `python -m weekly_report.run filter --week {week_id}` first",
            file=sys.stderr,
        )
        return 2

    sources = _load_sources(args.topic)
    items = list(read_jsonl(filtered_path))

    total_cost = 0.0
    for track in _resolve_tracks(args.track):
        try:
            md, t = synthesize_week(week_id, items, sources, track=track)
        except RuntimeError as e:
            print(f"[synth/{track}] skipped: {e}", flush=True)
            continue
        out = write_report(week_id, md, track=track)
        print(f"[synth/{track}] wrote {out} ({len(md)} chars)", flush=True)
        total_cost += t.total_cost
    print(f"[synth] grand total cost: ${total_cost:.4f}", flush=True)
    _rebuild_site()
    return 0


# ---------- report (filter + synth in one shot) ----------


def _run_one_batch(
    report_id: str,
    batch_items: list[dict],
    sources: list[Source],
    *,
    tracks: list[str],
    threshold: float,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> tuple[list[dict], list[str], float, int, int]:
    enriched, t1 = filter_week(
        report_id, batch_items, sources, keep_threshold=threshold
    )
    write_filtered(report_id, enriched)

    total_cost = t1.total_cost
    total_in = t1.total_input
    total_out = t1.total_output
    completed_tracks: list[str] = []

    for track in tracks:
        try:
            md, t2 = synthesize_week(
                report_id,
                enriched,
                sources,
                track=track,
                date_from=date_from,
                date_to=date_to,
            )
        except RuntimeError as e:
            print(f"[report/{track}] skipped: {e}", flush=True)
            completed_tracks.append(track)
            continue
        out = write_report(report_id, md, track=track)
        print(f"[report/{track}] wrote {out}", flush=True)
        completed_tracks.append(track)
        total_cost += t2.total_cost
        total_in += t2.total_input
        total_out += t2.total_output

    return enriched, completed_tracks, total_cost, total_in, total_out


def cmd_report(args: argparse.Namespace) -> int:
    """End-to-end filter + synth.

    - Without `--week`: smart incremental queue mode (Scheme A).
      Consumes unreported items; emits 1 report if elapsed <= 1 week, or
      splits per ISO week if elapsed > 1 week.
    - With `--week 2026-WXX`: explicit single-week mode (backfill / re-run).
    """
    ensure_data_dirs()
    sources = _load_sources(args.topic)
    tracks = _resolve_tracks(args.track)
    raw = load_all_items(ITEMS_DIR)
    if not raw:
        print(
            f"no items under {ITEMS_DIR}\nhint: run `ingest` first",
            file=sys.stderr,
        )
        return 2

    # --- Explicit --week mode (backfill / manual re-run) ---
    if args.week:
        week_id = args.week
        in_window = filter_in_week(raw, week_id)
        if not in_window:
            print(f"no items in week {week_id}", file=sys.stderr)
            return 2
        if args.dry_run:
            print(f"[report/dry-run] explicit week={week_id} items={len(in_window)}")
            return 0
        enriched, completed, cost, n_in, n_out = _run_one_batch(
            week_id, in_window, sources, tracks=tracks, threshold=args.threshold
        )
        with ReportedIndex(STATE_DIR / "reported.jsonl") as reported:
            reported.mark_items(enriched, report_id=week_id, tracks=completed)
        print(
            f"\n[report] grand total: in={n_in} out={n_out} tokens · ${cost:.4f}",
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
            tracks=tracks,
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
            enriched, completed, cost, n_in, n_out = _run_one_batch(
                b.report_id,
                b.items,
                sources,
                tracks=tracks,
                threshold=args.threshold,
                date_from=b.date_from,
                date_to=b.date_to,
            )
            grand_cost += cost
            grand_in += n_in
            grand_out += n_out

            reported.mark_items(enriched, report_id=b.report_id, tracks=completed)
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


# ---------- status ----------


def cmd_status(args: argparse.Namespace) -> int:
    state = StateFile(STATE_DIR / "sources.json")
    sources = {s.id: s for s in _load_sources(args.topic)}
    rows = []
    for st in state.all():
        s = sources.get(st.source_id)
        if not s:
            continue
        rows.append(
            (
                s.tier,
                s.name,
                st.last_run_status or "—",
                st.last_seen_at[:10] if st.last_seen_at else "—",
                st.items_ingested_total,
                st.consecutive_failures,
            )
        )
    rows.sort(key=lambda r: ({"S": 0, "A": 1, "B": 2}.get(r[0], 9), r[1]))

    print(
        f"{'TIER':4s}  {'SOURCE':35s}  {'STATUS':10s}  {'LAST SEEN':12s}  {'TOTAL':>6s}  {'FAILS':>6s}"
    )
    print("-" * 90)
    for tier, name, status, last_seen, total, fails in rows:
        print(
            f"{tier:4s}  {name[:35]:35s}  {status:10s}  {last_seen:12s}  {total:>6d}  {fails:>6d}"
        )
    return 0


# ---------- main ----------


def main(argv: Optional[list[str]] = None) -> int:
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    parser = argparse.ArgumentParser(
        description="weekly_report — fetch sources and compose weekly preview/report.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("ingest", help="fetch all sources into items/<pub_week>.jsonl")
    pi.add_argument("--week", help="fallback ISO week id (default: current)")
    pi.add_argument("--topic", help="only this topic (default: all)")
    pi.add_argument("--source", help="only this source id (for debugging)")
    pi.add_argument("--workers", type=int, default=8)
    pi.set_defaults(func=cmd_ingest)

    pq = sub.add_parser("queue", help="show unreported items and planned incremental batches")
    pq.add_argument("--track", choices=["tech", "industry", "both"], default="both")
    pq.add_argument("--grace-days", type=int, default=7)
    pq.set_defaults(func=cmd_queue)

    pp = sub.add_parser("preview", help="compose markdown preview for a week (no LLM)")
    pp.add_argument("--week", help="ISO week id (default: current)")
    pp.add_argument("--topic", help="only this topic (default: all)")
    pp.add_argument(
        "--all-items",
        action="store_true",
        help="don't filter to the week window (include all items in store)",
    )
    pp.set_defaults(func=cmd_preview)

    pf = sub.add_parser("filter", help="LLM-score items -> filtered/<week>.jsonl")
    pf.add_argument("--week", help="ISO week id (default: current)")
    pf.add_argument("--topic", help="only this topic (default: all)")
    pf.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="keep items with score >= threshold (default 0.5)",
    )
    pf.set_defaults(func=cmd_filter)

    pn = sub.add_parser("synth", help="synthesize final markdown from filtered/<week>.jsonl")
    pn.add_argument("--week", help="ISO week id (default: current)")
    pn.add_argument("--topic", help="only this topic (default: all)")
    pn.add_argument(
        "--track",
        choices=["tech", "industry", "both"],
        default="both",
        help="which report(s) to write (default: both)",
    )
    pn.set_defaults(func=cmd_synth)

    pr = sub.add_parser("report", help="filter + synth (incremental queue by default, or --week)")
    pr.add_argument("--week", help="explicit ISO week id for backfill/rerun (default: incremental)")
    pr.add_argument("--topic", help="only this topic (default: all)")
    pr.add_argument("--threshold", type=float, default=0.5)
    pr.add_argument(
        "--track",
        choices=["tech", "industry", "both"],
        default="both",
        help="which report(s) to write (default: both)",
    )
    pr.add_argument(
        "--grace-days",
        type=int,
        default=7,
        help="lookback grace days before last_report_at for late/recovered sources (default: 7)",
    )
    pr.add_argument(
        "--dry-run",
        action="store_true",
        help="only print planned batches without calling LLM",
    )
    pr.set_defaults(func=cmd_report)

    ps = sub.add_parser("status", help="show per-source pipeline state")
    ps.add_argument("--topic", help="only this topic (default: all)")
    ps.set_defaults(func=cmd_status)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
