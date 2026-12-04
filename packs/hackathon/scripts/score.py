#!/usr/bin/env python3
"""Score registry lines into zones. Reads config/hackathon.yaml, data/registry.jsonl,
data/history.jsonl. Writes scores back and reports/zones-<date>.md.

Usage: score.py [--dry]
"""
import json
import math
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registry as reg  # noqa: E402

try:
    import yaml
except ImportError:
    sys.exit("PyYAML missing: pip install pyyaml")


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def load_cfg():
    with open(os.path.join(reg.ROOT, "config", "hackathon.yaml"), encoding="utf-8") as f:
        return yaml.safe_load(f)


def expected_subs(r, cfg):
    s = cfg["scoring"]
    if r.get("expected_submissions"):
        return float(r["expected_submissions"]), "validator"
    if r.get("registrants"):
        return max(1.0, r["registrants"] * s["submission_rate"]), "registrants"
    if r.get("past_submissions"):
        return float(r["past_submissions"]), "past edition"
    tier = r.get("tier") or "mid"
    return float(s["default_submissions_by_tier"].get(tier, 60)), f"tier default ({tier})"


def track_record(r, history):
    eco = set(r.get("ecosystem") or [])
    plat = (r.get("platform") or "").lower()
    rel = [h for h in history if h.get("submitted") and (
        (h.get("platform") or "").lower() == plat or eco & set(h.get("ecosystem") or []))]
    wins = sum(1 for h in rel if h.get("placement") or (h.get("prize_usd_won") or 0) > 0)
    return (wins + 1) / (len(rel) + 3)


def is_exposure(r, cfg):
    ex = cfg["scoring"]["exposure"]
    host_blob = f"{r.get('host') or ''} {r.get('platform') or ''}".lower()     # sponsors do not make it flagship
    return (r.get("prize_usd_total") or 0) >= ex["flagship_prize_usd"] or r.get("tier") == "flagship" \
        or any(re.search(rf"\b{re.escape(h)}\b", host_blob) for h in ex["flagship_hosts"])


def score_row(r, cfg, history, now):
    w = cfg["scoring"]["weights"]
    focus = cfg["focus"]
    pool_unknown = r.get("prize_usd_total") is None
    pool = r.get("prize_usd_total") or 0
    slots = max(1, r.get("prize_count") or 1)
    dl = reg.parse_dt(r.get("deadline"))
    days_left = (dl - now).total_seconds() / 86400 if dl else None
    build = r.get("build_days_needed") or 7

    skip = None
    if r.get("eligibility_ok") is False:
        skip = "not eligible"
    elif focus.get("online_only") and r.get("format") == "irl":
        skip = "IRL only"
    elif not pool_unknown and pool < focus.get("min_prize_usd", 0):
        skip = f"pool under ${focus.get('min_prize_usd')}"
    elif days_left is not None and days_left < build:
        skip = f"{days_left:.1f} days left < {build} build days"

    subs, subs_src = expected_subs(r, cfg)
    per_slot = subs / slots
    f = {
        "crowd": clamp(1 - math.log10(max(per_slot, 1)) / 2),
        "fit": clamp(r.get("fit") if r.get("fit") is not None else 0.5),
        "criteria_fit": clamp(r.get("criteria_fit") if r.get("criteria_fit") is not None else 0.5),
        "time": 0.0 if days_left is None or days_left < build else clamp(days_left / (build * 1.5)),
        "track_record": track_record(r, history),
        "bounty_stack": clamp((r.get("bounty_stack") or 0) / 3),
    }
    win = round(100 * sum(w[k] * f[k] for k in w), 1)

    exposure = is_exposure(r, cfg)
    pps = clamp(math.log10(max(pool / slots, 1) / 250) / math.log10(80)) if pool else 0
    bonus = 1.0 if exposure else (0.3 if r.get("tier") == "major" else 0.0)
    value = round(100 * (0.6 * pps + 0.4 * bonus), 1)

    z = cfg["scoring"]["zones"]
    zone = "Z1" if win >= z["zone1_min"] else "Z2" if win >= z["zone2_min"] else "Z3"
    # Competition sets a ceiling: great fit cannot make a very crowded event winnable.
    crowd_cap = "Z3" if per_slot > z.get("zone2_max_subs_per_slot", 40) else \
        "Z2" if per_slot > z.get("zone1_max_subs_per_slot", 15) else "Z1"
    zone = "SKIP" if skip else max(zone, crowd_cap)
    return {
        "win_score": win, "value_score": value, "priority": round(win * value / 100, 1),
        "zone": zone, "exposure": exposure, "skip_reason": skip, "pool_unknown": pool_unknown,
        "subs_per_slot": round(per_slot, 1),
        "days_left": round(days_left, 1) if days_left is not None else None,
        "subs_used": round(subs), "subs_source": subs_src,
        "factors": {k: round(v, 2) for k, v in f.items()},
    }


def report(rows, path, today):
    lines = [f"# Zones {today}", ""]
    for zone, title in (("Z1", "Zone 1: high win chance"), ("Z2", "Zone 2: crowded"),
                        ("Z3", "Zone 3: very crowded")):
        zr = sorted([r for r in rows if r.get("zone") == zone], key=lambda r: -r["priority"])
        lines += [f"## {title} ({len(zr)})", ""]
        if zr:
            lines += ["| Name | Platform | Pool | Slots | Subs est | Days | Win | Value | Exposure | Url |",
                      "|---|---|---|---|---|---|---|---|---|---|"]
            for r in zr:
                lines.append(
                    f"| {r.get('name')} | {r.get('platform')} | "
                    f"{'unknown' if r.get('prize_usd_total') is None else '$' + format(r['prize_usd_total'], ',.0f')} | "
                    f"{r.get('prize_count')} | {r['subs_used']} ({r['subs_source']}) | {r.get('days_left')} | "
                    f"{r['win_score']} | {r['value_score']} | {'yes' if r['exposure'] else ''} | {r.get('url')} |")
        lines.append("")
    sk = [r for r in rows if r.get("zone") == "SKIP"]
    lines += [f"## Skipped ({len(sk)})", ""] + [f"- {r.get('name')}: {r['skip_reason']}" for r in sk]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    with reg.locked():
        run()


def run():
    cfg = load_cfg()
    w = cfg["scoring"]["weights"]
    if abs(sum(w.values()) - 1.0) > 1e-6:
        sys.exit(f"scoring.weights must sum to 1.0, got {sum(w.values())}")
    rows = reg.load()
    history = reg.load(os.path.join(reg.ROOT, "data", "history.jsonl"))
    now = datetime.now(timezone.utc)
    today = now.date().isoformat()
    for r in rows:
        scored = score_row(r, cfg, history, now)
        if r.get("stage") in reg.ACTIVE_STAGES and r.get("zone"):
            # already committed: refresh numbers, keep the zone we joined with
            scored.update(zone=r["zone"], skip_reason=None)
        r.update(scored)
        r["last_scored"] = today
        r.pop("facts_changed", None)
        if r.get("stage") in (None, "DISCOVERED"):
            r["stage"] = "SCORED"
    path = os.path.join(reg.ROOT, "reports", f"zones-{today}.md")
    if "--dry" not in sys.argv:
        reg.save(rows)
        report(rows, path, today)
    counts = {z: sum(1 for r in rows if r.get("zone") == z) for z in ("Z1", "Z2", "Z3", "SKIP")}
    top = sorted([r for r in rows if r.get("zone") == "Z1"], key=lambda r: -r["priority"])[:5]
    print(json.dumps({"counts": counts, "report": path,
                      "top_z1": [{"id": r["id"], "win": r["win_score"], "priority": r["priority"]} for r in top]},
                     indent=2))


if __name__ == "__main__":
    main()
