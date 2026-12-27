#!/usr/bin/env python3
"""Coalesce repeated no-change probe entries in a BreachVerify watch log.

Rule: consecutive "no change" probes (newest-first entries[]) collapse into ONE
range entry — "Nothing new found from <from> to <to>" — with:
  from_utc / from_ist   earliest probe in the run
  utc / ist             latest probe in the run
  range_utc / range_ist human-readable range for the page table
  checks                number of probes represented (adds up on re-runs)
  status                "no change"
  note                  "Nothing new found from X to Y (N checks). Last probe: ..."

Real findings ("update") and "baseline" entries are never touched and break a run.
Idempotent: run it after every watcher write (or any time the log looks noisy).

Usage:
  python3 coalesce_watch.py /home/workspace/Projects/breachverify/data/<slug>-watch.json
  python3 coalesce_watch.py <file> --dry-run
"""
import argparse
import json
import re
import sys
from pathlib import Path

NO_CHANGE_PREFIX = re.compile(r"^\s*(no\s+change\s*[:.\-—–]\s*|nothing new found\b[^.]*\.\s*(last probe:\s*)?)", re.I)


def is_no_change(entry: dict) -> bool:
    return "no change" in (entry.get("status") or "").lower()


def detail_of(entry: dict) -> str:
    note = (entry.get("note") or "").strip()
    if entry.get("from_utc"):
        m = re.search(r"last probe:\s*(.*)$", note, re.I | re.S)
        if m:
            return m.group(1).strip()
    cleaned = NO_CHANGE_PREFIX.sub("", note).strip()
    return cleaned or (note or "no material change")


def ist_from_utc(utc: str) -> str:
    m = re.match(r"^(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2})", utc or "")
    if not m:
        return utc or ""
    from datetime import datetime, timedelta
    try:
        dt = datetime.strptime(f"{m.group(1)} {m.group(2)}:{m.group(3)}", "%Y-%m-%d %H:%M") + timedelta(hours=5, minutes=30)
    except ValueError:
        return utc
    return dt.strftime("%Y-%m-%d %H:%M IST")


def ist_of(entry: dict) -> str:
    return entry.get("ist") or ist_from_utc(entry.get("utc") or "")


def count_of(entry: dict) -> int:
    try:
        return max(1, int(entry.get("checks") or 1))
    except (TypeError, ValueError):
        return 1


def merge_run(run: list) -> dict:
    newest, oldest = run[0], run[-1]
    checks = sum(count_of(e) for e in run)
    from_utc = oldest.get("from_utc") or oldest.get("utc") or ""
    from_ist = oldest.get("from_ist") or ist_of(oldest)
    to_utc = newest.get("utc") or ""
    to_ist = ist_of(newest)
    detail = detail_of(newest)
    merged = {
        "utc": to_utc,
        "ist": to_ist,
        "from_utc": from_utc,
        "from_ist": from_ist,
        "range_utc": f"{from_utc} – {to_utc}" if from_utc and to_utc else to_utc,
        "range_ist": f"{from_ist} – {to_ist}" if from_ist and to_ist else to_ist,
        "checks": checks,
        "status": "no change",
        "note": (
            f"Nothing new found from {from_ist} to {to_ist} "
            f"({checks} probe{'s' if checks != 1 else ''}). Last probe: {detail}"
        ),
    }
    return merged


def coalesce(doc: dict) -> tuple[dict, int, int]:
    entries = doc.get("entries")
    if not isinstance(entries, list):
        raise SystemExit("watch JSON has no entries[] list")
    out, i = [], 0
    before = len(entries)
    while i < len(entries):
        if is_no_change(entries[i]):
            j = i
            while j < len(entries) and is_no_change(entries[j]):
                j += 1
            run = entries[i:j]
            if len(run) == 1 and not run[0].get("from_utc"):
                out.append(run[0])
            else:
                # A single already-merged range entry stays merged (recompute counts/note).
                out.append(merge_run(run))
            i = j
        else:
            out.append(entries[i])
            i += 1
    doc["entries"] = out
    return doc, before, len(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("watch_json", help="path to data/<slug>-watch.json")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    p = Path(args.watch_json)
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc, before, after = coalesce(doc)
    out = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
    if not args.dry_run:
        p.write_text(out, encoding="utf-8")
    print(f"{p}: {before} -> {after} entries" + (" (dry run)" if args.dry_run else ""))


if __name__ == "__main__":
    sys.exit(main())
