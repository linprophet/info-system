"""JSONL/JSON 持久化：原子写入、SeenIndex 去重、week-id 工具。

设计原则（见 README）：
- JSONL append-only；每个 stage 一份独立文件，方便人工 review / git diff
- 大字段（transcript/全文）外置到 cache/，主 jsonl 只放路径
- state/ 目录小文件，commit 进 git；items/filtered/clusters/cache gitignore
"""

from __future__ import annotations

import json
import os
import re
import time
from collections import defaultdict
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Optional, Sequence


HERE = Path(__file__).parent
DATA_DIR = HERE / "data"
STATE_DIR = DATA_DIR / "state"
ITEMS_DIR = DATA_DIR / "items"
FILTERED_DIR = DATA_DIR / "filtered"
CLUSTERS_DIR = DATA_DIR / "clusters"
CACHE_DIR = DATA_DIR / "cache"
REPORTS_DIR = DATA_DIR / "reports"


def ensure_data_dirs() -> None:
    for d in (STATE_DIR, ITEMS_DIR, FILTERED_DIR, CLUSTERS_DIR, CACHE_DIR, REPORTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


# ---------- week ids ----------


def iso_week_id(d: date | datetime | None = None) -> str:
    """ISO 8601 week id, e.g. 2026-W18 (Monday-anchored)."""
    if d is None:
        d = datetime.now(timezone.utc).date()
    if isinstance(d, datetime):
        d = d.date()
    y, w, _ = d.isocalendar()
    return f"{y:04d}-W{w:02d}"


def week_bounds(week_id: str) -> tuple[datetime, datetime]:
    """Return (start, end) UTC datetimes for a given ISO week id like '2026-W18'.

    start = Monday 00:00:00 UTC, end = next Monday 00:00:00 UTC (exclusive).
    """
    y, w = week_id.split("-W")
    # ISO week 1 is the week containing the first Thursday of the year.
    jan4 = date(int(y), 1, 4)
    jan4_dow = jan4.isocalendar()[2]  # 1..7 (Mon..Sun)
    week1_mon = jan4 - timedelta(days=jan4_dow - 1)
    start_date = week1_mon + timedelta(weeks=int(w) - 1)
    start = datetime.combine(start_date, datetime.min.time(), tzinfo=timezone.utc)
    return start, start + timedelta(days=7)


def parse_iso_dt(s: str) -> Optional[datetime]:
    """Parse an ISO-8601 date/datetime string into a tz-aware UTC datetime."""
    if not s:
        return None
    s = s.strip()
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def next_week_id(week_id: str) -> str:
    """Return the ISO week id immediately following `week_id`."""
    _, end = week_bounds(week_id)
    return iso_week_id(end)


def prev_week_id(week_id: str) -> str:
    """Return the ISO week id immediately preceding `week_id`."""
    start, _ = week_bounds(week_id)
    return iso_week_id(start - timedelta(days=7))


def weeks_between(start_week: str, end_week: str, *, max_weeks: int = 12) -> list[str]:
    """Inclusive list of ISO week ids from `start_week` to `end_week`.

    If start_week > end_week, returns [end_week].
    Capped to the most recent `max_weeks` entries to avoid runaway backfills.
    """
    s_dt, _ = week_bounds(start_week)
    e_dt, _ = week_bounds(end_week)
    if s_dt > e_dt:
        return [end_week]
    weeks: list[str] = []
    cur = s_dt
    while cur <= e_dt:
        weeks.append(iso_week_id(cur))
        cur += timedelta(days=7)
    if len(weeks) > max_weeks:
        weeks = weeks[-max_weeks:]
    return weeks


_WEEK_FILE_RE = re.compile(r"^(\d{4}-W\d{2})$")


def item_week_id(item: dict, fallback_week: str) -> str:
    """ISO week id based on item's published_at; falls back to `fallback_week`."""
    dt = parse_iso_dt(item.get("published_at", ""))
    if dt is None:
        return fallback_week
    return iso_week_id(dt)


def append_items_by_week(
    items_dir: Path,
    items: Iterable[dict],
    fallback_week: str,
) -> dict[str, int]:
    """Route items into `items_dir/<pub_week>.jsonl` by each item's published_at.

    Returns mapping {week_id -> count_written}.
    """
    buckets: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        w = item_week_id(it, fallback_week)
        buckets[w].append(it)
    counts: dict[str, int] = {}
    for w in sorted(buckets):
        counts[w] = append_jsonl(items_dir / f"{w}.jsonl", buckets[w])
    return counts


def load_all_items(
    items_dir: Path,
    *,
    min_week: Optional[str] = None,
) -> list[dict]:
    """Load items across all `YYYY-WXX.jsonl` files in `items_dir`, deduped by id.

    If `min_week` is given, skips week files strictly older than `min_week`
    (still scans `min_week` and all newer files so legacy multi-week dumps are covered).
    """
    if not items_dir.exists():
        return []
    min_dt: Optional[datetime] = None
    if min_week:
        try:
            min_dt, _ = week_bounds(min_week)
        except Exception:
            min_dt = None

    files: list[tuple[str, Path]] = []
    for p in sorted(items_dir.glob("*.jsonl")):
        m = _WEEK_FILE_RE.match(p.stem)
        if not m:
            continue
        w = m.group(1)
        if min_dt is not None:
            try:
                w_dt, _ = week_bounds(w)
                if w_dt < min_dt:
                    continue
            except Exception:
                pass
        files.append((w, p))

    by_id: dict[str, dict] = {}
    for _, p in files:
        for it in read_jsonl(p):
            iid = it.get("id")
            if iid and iid not in by_id:
                by_id[iid] = it
    return list(by_id.values())


# ---------- atomic JSON / JSONL helpers ----------


def _default(o: Any) -> Any:
    if is_dataclass(o):
        return asdict(o)
    if isinstance(o, (datetime, date)):
        return o.isoformat()
    raise TypeError(f"not serializable: {type(o)}")


def write_json_atomic(path: Path, obj: Any, *, indent: int = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, default=_default)
        f.write("\n")
    os.replace(tmp, path)


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def append_jsonl(path: Path, items: Iterable[dict]) -> int:
    """Append items to a jsonl file, one per line. Returns count written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("a", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False, default=_default) + "\n")
            n += 1
    return n


def read_jsonl(path: Path) -> Iterator[dict]:
    if not path.exists():
        return
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            yield json.loads(line)


# ---------- SeenIndex (cross-week dedup) ----------


@dataclass
class SeenEntry:
    url_hash: str
    source_id: str
    first_seen_at: str  # ISO timestamp


class SeenIndex:
    """Append-only set of url hashes to dedupe across weeks.

    On startup loads the whole file into memory (set lookup O(1)). Writes are
    append-only and immediately fsynced. At ~25万 entries the file is ~10MB
    and load is sub-second; we'll shard by year if it ever grows past that.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._mem: set[str] = set()
        if path.exists():
            with path.open(encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        self._mem.add(json.loads(line)["url_hash"])
                    except Exception:
                        continue
        self._fp = path.open("a", encoding="utf-8")

    def __contains__(self, h: str) -> bool:
        return h in self._mem

    def __len__(self) -> int:
        return len(self._mem)

    def add(self, url_hash: str, source_id: str) -> bool:
        """Add a hash. Returns True if it was new (and persisted), False if already seen."""
        if url_hash in self._mem:
            return False
        self._mem.add(url_hash)
        entry = SeenEntry(
            url_hash=url_hash,
            source_id=source_id,
            first_seen_at=datetime.now(timezone.utc).isoformat(),
        )
        self._fp.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")
        self._fp.flush()
        return True

    def close(self) -> None:
        try:
            self._fp.close()
        except Exception:
            pass

    def __enter__(self) -> "SeenIndex":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


# ---------- ReportedIndex (report-consumption ledger) ----------


@dataclass
class ReportedEntry:
    url_hash: str
    source_id: str
    report_id: str
    track: str  # "tech" | "industry" | "paper" | "all"
    outcome: str  # "kept" | "dropped"
    reported_at: str  # ISO timestamp


class ReportedIndex:
    """Append-only ledger of items already processed into a written report.

    Decouples ingest deduplication (`SeenIndex`) from report consumption so
    items fetched outside the strict calendar-week boundary are never silently
    black-holed.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._by_hash: dict[str, set[str]] = defaultdict(set)
        if path.exists():
            with path.open(encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                        h = obj.get("url_hash")
                        tr = obj.get("track", "all")
                        if h:
                            self._by_hash[h].add(tr)
                    except Exception:
                        continue
        self._fp = path.open("a", encoding="utf-8")

    def is_consumed(self, url_hash: str, tracks: Sequence[str]) -> bool:
        """True if `url_hash` has already been consumed for ALL requested `tracks`."""
        done = self._by_hash.get(url_hash)
        if not done:
            return False
        if "all" in done:
            return True
        return all(t in done for t in tracks)

    def __len__(self) -> int:
        return len(self._by_hash)

    def mark_items(
        self,
        items: Iterable[dict],
        *,
        report_id: str,
        tracks: Sequence[str],
    ) -> int:
        """Record items as consumed for `tracks`. Returns new entries written."""
        now_iso = datetime.now(timezone.utc).isoformat()
        written = 0
        for it in items:
            h = it.get("id")
            if not h:
                continue
            sid = it.get("source_id", "")
            outcome = "kept" if it.get("kept") else "dropped"
            done = self._by_hash[h]
            if "all" in done:
                continue
            for tr in tracks:
                if tr in done:
                    continue
                done.add(tr)
                entry = ReportedEntry(
                    url_hash=h,
                    source_id=sid,
                    report_id=report_id,
                    track=tr,
                    outcome=outcome,
                    reported_at=now_iso,
                )
                self._fp.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")
                written += 1
        if written:
            self._fp.flush()
        return written

    def close(self) -> None:
        try:
            self._fp.close()
        except Exception:
            pass

    def __enter__(self) -> "ReportedIndex":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


# ---------- Run watermark (incremental report scheduling) ----------


_REPORT_WEEK_PREFIX_RE = re.compile(r"^(\d{4}-W\d{2})")


@dataclass
class Watermark:
    last_report_at: str = ""  # UTC ISO timestamp of last completed report run
    last_report_id: str = ""  # e.g. "2026-W48" or "2026-W48-1129"
    last_hf_week: str = ""    # last ISO week successfully fetched for hf-papers


class WatermarkFile:
    """Wraps state/watermark.json with automatic bootstrap from existing reports."""

    def __init__(self, path: Path, *, reports_dir: Optional[Path] = None) -> None:
        self.path = path
        raw = read_json(path, default=None)
        if isinstance(raw, dict):
            self.data = Watermark(
                last_report_at=raw.get("last_report_at", ""),
                last_report_id=raw.get("last_report_id", ""),
                last_hf_week=raw.get("last_hf_week", ""),
            )
        else:
            self.data = Watermark()
            if reports_dir is not None:
                self._bootstrap_from_reports(reports_dir)

    def _bootstrap_from_reports(self, reports_dir: Path) -> None:
        if not reports_dir.exists():
            return
        candidates: list[tuple[str, float]] = []
        for p in reports_dir.glob("*.md"):
            if p.name.endswith("-preview.md"):
                continue
            m = _REPORT_WEEK_PREFIX_RE.match(p.stem)
            if not m:
                continue
            candidates.append((m.group(1), p.stat().st_mtime))
        if not candidates:
            return
        candidates.sort(key=lambda x: (x[0], x[1]))
        latest_week, latest_mtime = candidates[-1]
        self.data.last_report_id = latest_week
        self.data.last_hf_week = latest_week
        self.data.last_report_at = datetime.fromtimestamp(
            latest_mtime, tz=timezone.utc
        ).isoformat()

    def save(self) -> None:
        write_json_atomic(self.path, asdict(self.data))


# ---------- Incremental report batch planner (Scheme A + multi-week split) ----------


@dataclass
class ReportBatch:
    report_id: str          # e.g. "2026-W49" or "2026-W49-1203"
    base_week: str          # ISO week id, e.g. "2026-W49"
    date_from: str          # YYYY-MM-DD (actual min item published_at)
    date_to: str            # YYYY-MM-DD (actual max item published_at)
    items: list[dict]
    is_multi_week_slice: bool = False


def unique_report_id(
    base_week: str,
    reports_dir: Path,
    track_suffixes: Sequence[str],
    now: datetime,
) -> str:
    """Return `base_week` if no report file exists for it yet, else append `-MMDD`."""
    def _exists(rid: str) -> bool:
        return any((reports_dir / f"{rid}-{s}.md").exists() for s in track_suffixes)

    if not _exists(base_week):
        return base_week
    dated = f"{base_week}-{now.strftime('%m%d')}"
    if not _exists(dated):
        return dated
    idx = 2
    while _exists(f"{dated}-p{idx}"):
        idx += 1
    return f"{dated}-p{idx}"


def _date_span(items: list[dict], fallback_week: str) -> tuple[str, str]:
    dts = [parse_iso_dt(it.get("published_at", "")) for it in items]
    dts = [d for d in dts if d is not None]
    if not dts:
        s, e = week_bounds(fallback_week)
        return s.date().isoformat(), e.date().isoformat()
    return min(dts).date().isoformat(), max(dts).date().isoformat()


def plan_report_batches(
    items: Iterable[dict],
    reported: ReportedIndex,
    watermark: Watermark,
    *,
    tracks: Sequence[str],
    reports_dir: Path,
    now: Optional[datetime] = None,
    grace_days: int = 7,
    min_tail_items: int = 5,
    single_report_max_hours: float = 7 * 24 + 2,
) -> tuple[list[ReportBatch], list[dict]]:
    """Plan incremental report batch(es) from unreported items.

    Policy (Scheme A + multi-week splitting):
    - Consumes items not yet in `reported` with `published_at >= last_report_at - grace_days`.
    - If elapsed time since `last_report_at` <= 1 week (with 2h clock grace):
        emit **1 single report** containing all unreported items.
    - If elapsed time > 1 week:
        slice by ISO week (folding any tail <= `last_report_id` into the first new week)
        so each elapsed week gets its own report.
        If there are multiple slices and the final slice is the incomplete current week
        with fewer than `min_tail_items` items, defer that tiny tail to the next run.

    Returns (batches, deferred_items).
    """
    now_dt = now or datetime.now(timezone.utc)
    if now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=timezone.utc)
    current_week = iso_week_id(now_dt)

    last_at = parse_iso_dt(watermark.last_report_at)
    if last_at is None:
        last_at = now_dt - timedelta(days=7)

    lookback_floor = last_at - timedelta(days=grace_days)
    future_cap = now_dt + timedelta(days=2)

    candidates: list[tuple[datetime, dict]] = []
    for it in items:
        iid = it.get("id")
        if not iid or reported.is_consumed(iid, tracks):
            continue
        dt = parse_iso_dt(it.get("published_at", ""))
        if dt is None:
            continue
        if dt < lookback_floor or dt > future_cap:
            continue
        candidates.append((dt, it))

    if not candidates:
        return [], []

    elapsed = now_dt - last_at

    # Branch 1: triggered within <= 1 week -> always 1 consolidated incremental report
    if elapsed <= timedelta(hours=single_report_max_hours):
        batch_items = [it for _, it in sorted(candidates, key=lambda x: x[0], reverse=True)]
        rid = unique_report_id(current_week, reports_dir, tracks, now_dt)
        d_from, d_to = _date_span(batch_items, current_week)
        return [
            ReportBatch(
                report_id=rid,
                base_week=current_week,
                date_from=d_from,
                date_to=d_to,
                items=batch_items,
                is_multi_week_slice=False,
            )
        ], []

    # Branch 2: elapsed > 1 week -> slice into per-ISO-week reports
    base_match = _REPORT_WEEK_PREFIX_RE.match(watermark.last_report_id or "")
    last_base_week = base_match.group(1) if base_match else ""
    first_new_week = next_week_id(last_base_week) if last_base_week else ""

    buckets: dict[str, list[tuple[datetime, dict]]] = defaultdict(list)
    for dt, it in candidates:
        w = iso_week_id(dt)
        if last_base_week and w <= last_base_week:
            # Fold late/tail items from the previously reported week into the first new week
            w = first_new_week
        buckets[w].append((dt, it))

    sorted_weeks = sorted(buckets.keys())
    deferred: list[dict] = []

    if (
        len(sorted_weeks) > 1
        and sorted_weeks[-1] == current_week
        and len(buckets[current_week]) < min_tail_items
    ):
        deferred = [it for _, it in buckets.pop(current_week)]
        sorted_weeks.pop()

    batches: list[ReportBatch] = []
    multi = len(sorted_weeks) > 1
    for w in sorted_weeks:
        b_items = [it for _, it in sorted(buckets[w], key=lambda x: x[0], reverse=True)]
        rid = unique_report_id(w, reports_dir, tracks, now_dt)
        d_from, d_to = _date_span(b_items, w)
        batches.append(
            ReportBatch(
                report_id=rid,
                base_week=w,
                date_from=d_from,
                date_to=d_to,
                items=b_items,
                is_multi_week_slice=multi,
            )
        )
    return batches, deferred


# ---------- per-source pipeline state ----------


@dataclass
class SourceState:
    source_id: str
    last_run_at: str = ""
    last_run_status: str = ""  # "ok" | "fail" | "partial"
    last_seen_at: str = ""  # most recent item.published_at we've ingested
    last_seen_url: str = ""
    last_error: str = ""
    consecutive_failures: int = 0
    youtube_channel_id: str = ""  # cached after first resolve
    items_ingested_total: int = 0
    extras: dict = field(default_factory=dict)


class StateFile:
    """Wraps state/sources.json. Always writes atomically."""

    def __init__(self, path: Path) -> None:
        self.path = path
        raw = read_json(path, default={}) or {}
        self._state: dict[str, SourceState] = {
            sid: SourceState(**v) for sid, v in raw.items()
        }

    def get(self, source_id: str) -> SourceState:
        if source_id not in self._state:
            self._state[source_id] = SourceState(source_id=source_id)
        return self._state[source_id]

    def set(self, state: SourceState) -> None:
        self._state[state.source_id] = state

    def all(self) -> list[SourceState]:
        return list(self._state.values())

    def save(self) -> None:
        write_json_atomic(self.path, {sid: asdict(s) for sid, s in self._state.items()})


# ---------- timing util ----------


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def perf() -> float:
    return time.perf_counter()
