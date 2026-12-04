#!/usr/bin/env python3
"""Aggregate independent Panel seats into a verdict. Needs PyYAML.

Usage: panel_tally.py <hackathon-id> <g1|g2|g3>
Reads hx/<id>/panel/<mode>/*.json, writes hx/<id>/<mode>-verdict.md.

Seat files:
  g1  {"seat": "CTO", "vote": "JOIN|WATCH|SKIP", "reason": "..."}
  g2  {"seat": "CTO", "ideas": {"1": {"<criterion>": 1-10, ...}}, "notes": "..."}
  g3  {"seat": "CTO", "must": ["..."], "should": ["..."]}
"""
import glob
import json
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registry as reg  # noqa: E402

MIN_SEATS = 3


def load_seats(folder):
    seats = []
    for path in sorted(glob.glob(os.path.join(folder, "*.json"))):
        with open(path, encoding="utf-8") as f:
            seats.append(json.load(f))
    if len(seats) < MIN_SEATS:
        sys.exit(f"need at least {MIN_SEATS} independent seats in {folder}, found {len(seats)}")
    return seats


def g1(seats, row, cfg):
    votes = [str(s.get("vote", "")).upper() for s in seats]
    if any(v not in ("JOIN", "WATCH", "SKIP") for v in votes):
        sys.exit("every seat needs vote JOIN, WATCH or SKIP")
    join, skip, half = votes.count("JOIN"), votes.count("SKIP"), len(votes) / 2
    zone = row.get("zone")
    if skip > half or zone == "SKIP":
        verdict = "SKIP"
    elif zone == "Z1" and join > half:
        verdict = "JOIN"
    elif zone == "Z2" and join == len(votes):
        verdict = "JOIN"
    elif zone == "Z3" and row.get("exposure") and join > half:
        verdict = "JOIN_EXPOSURE"
    else:
        verdict = "WATCH"
    body = [f"- {s.get('seat')}: {s.get('vote')} ({s.get('reason', '')})" for s in seats]
    return verdict, body


def g2(seats, row, cfg):
    p = cfg["panel"]
    weights = row.get("judging_criteria") or p["default_criteria"]
    total = sum(weights.values())
    ids = sorted({i for s in seats for i in s.get("ideas", {})})
    results = []
    for i in ids:
        per_seat = []
        for s in seats:
            scores = s.get("ideas", {}).get(i)
            missing = [c for c in weights if not scores or c not in scores]
            if missing:
                sys.exit(f"seat {s.get('seat')} idea {i} is missing: {', '.join(missing)}")
            per_seat.append(sum(scores[c] * w for c, w in weights.items()) / total)
        avg, low = sum(per_seat) / len(per_seat), min(per_seat)
        results.append((i, avg, low, avg >= p["approve_min_avg"] and low >= p["approve_min_single"]))
    results.sort(key=lambda r: (not r[3], -r[1]))
    if not results:
        sys.exit("no ideas scored")
    best = results[0]
    verdict = f"APPROVE idea {best[0]}" if best[3] else "REVISE"
    body = ["| Idea | Average | Lowest seat | Passes |", "|---|---|---|---|"]
    body += [f"| {i} | {a:.2f} | {lo:.2f} | {'yes' if ok else 'no'} |" for i, a, lo, ok in results]
    body += [""] + [f"- {s.get('seat')}: {s.get('notes', '')}" for s in seats]
    return verdict, body


def g3(seats, row, cfg):
    def collect(key):
        return list(dict.fromkeys(f"{x} ({s.get('seat')})" for s in seats for x in s.get(key) or []))
    must, should = collect("must"), collect("should")
    body = ["## MUST"] + [f"- {x}" for x in must] + ["", "## SHOULD"] + [f"- {x}" for x in should]
    return ("FIX" if must else "SHIP"), body


def main(argv):
    if len(argv) != 2 or argv[1] not in ("g1", "g2", "g3"):
        sys.exit(__doc__)
    hid, mode = argv
    row = next((r for r in reg.load() if r.get("id") == hid), None)
    if not row:
        sys.exit(f"unknown hackathon {hid}")
    folder = os.path.join(reg.ROOT, "hx", hid)
    with open(os.path.join(reg.ROOT, "config", "hackathon.yaml"), encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    verdict, body = {"g1": g1, "g2": g2, "g3": g3}[mode](load_seats(os.path.join(folder, "panel", mode)), row, cfg)
    out = os.path.join(folder, f"{mode}-verdict.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join([f"VERDICT: {verdict}", "", *body]) + "\n")
    print(json.dumps({"verdict": verdict, "file": out}))


if __name__ == "__main__":
    main(sys.argv[1:])
