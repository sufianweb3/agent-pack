#!/usr/bin/env python3
"""Rank bounties by expected USD per hour. Rejects common scam patterns."""
import argparse
import json
import sys
from pathlib import Path

MIN_USD_PER_HOUR = 10.0


def evaluate(b):
    for flag, why in (("upfront_payment_required", "asks for payment first"),
                      ("needs_running_unknown_binary", "asks to run an unknown binary"),
                      ("ai_work_banned", "project bans AI-assisted work")):
        if b.get(flag):
            return {"verdict": "REJECT", "reason": why}
    for key in ("reward_usd", "est_hours", "competing_open_prs"):
        if b.get(key) is None:
            return {"verdict": "NEEDS_DATA", "reason": f"missing {key}"}
    merged = b.get("repo_merged_90d")
    closed = b.get("repo_closed_unmerged_90d")
    merge_rate = 0.4
    if merged is not None and closed is not None:
        merge_rate = (merged + 1) / (merged + closed + 3)
    competitors = b["competing_open_prs"] + 0.3 * (b.get("claimants") or 0)
    p = merge_rate / (1 + competitors)
    paid = b.get("payer_paid_before")
    p *= 1.0 if paid else 0.4 if paid is False else 0.7
    if (b.get("maintainer_last_active_days") or 0) > 30:
        p *= 0.2
    hours = max(float(b["est_hours"]), 0.5)
    rate = p * float(b["reward_usd"]) / hours
    verdict = "TAKE" if rate >= MIN_USD_PER_HOUR and competitors < 4 else "SKIP"
    return {"verdict": verdict, "p_paid": round(p, 3), "expected_usd_per_hour": round(rate, 1)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True)
    args = ap.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    out = [{"title": b.get("title"), "url": b.get("url"), **evaluate(b)}
           for b in (data if isinstance(data, list) else [data])]
    out.sort(key=lambda r: -r.get("expected_usd_per_hour", -1))
    json.dump(out, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
