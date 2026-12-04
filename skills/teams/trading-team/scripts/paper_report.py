#!/usr/bin/env python3
"""Metrics and promotion gates for one strategy's paper ledger."""
import argparse
import csv
import json
import sys
from datetime import datetime, timezone

GATES = {"min_trades": 50, "min_days": 7, "min_profit_factor": 1.3, "max_drawdown_pct": 15.0,
         "max_top_trade_share": 0.4}
KILL_AFTER = 20


def stamp(s):
    t = datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def report(rows, capital):
    trades = []
    for r in rows:
        net = float(r["pnl_gross"]) - float(r["fees"]) - float(r["slippage"]) + float(r.get("funding") or 0)
        trades.append((stamp(r["closed_at"]), net))
    if not trades:
        return {"trades": 0, "verdict": "KEEP TESTING"}
    trades.sort()
    pnl = [n for _, n in trades]
    wins = sum(n for n in pnl if n > 0)
    losses = -sum(n for n in pnl if n < 0)
    equity = peak = capital
    max_dd = 0.0
    for n in pnl:
        equity += n
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak * 100)
    total = sum(pnl)
    pf = wins / losses if losses else None
    days = (trades[-1][0] - trades[0][0]).total_seconds() / 86400
    top_share = max(pnl) / total if total > 0 else None
    checks = {
        "enough_trades": len(pnl) >= GATES["min_trades"],
        "enough_days": days >= GATES["min_days"],
        "net_positive": total > 0,
        "profit_factor": total > 0 and (pf is None or pf >= GATES["min_profit_factor"]),
        "drawdown": max_dd <= GATES["max_drawdown_pct"],
        "not_one_lucky_trade": top_share is not None and top_share <= GATES["max_top_trade_share"],
    }
    if max_dd > GATES["max_drawdown_pct"] or (len(pnl) >= KILL_AFTER and total <= 0):
        verdict = "KILL"
    elif all(checks.values()):
        verdict = "CANDIDATE"
    else:
        verdict = "KEEP TESTING"
    return {
        "trades": len(pnl), "days": round(days, 2), "net_pnl": round(total, 2),
        "return_pct": round(total / capital * 100, 2),
        "win_rate": round(sum(1 for n in pnl if n > 0) / len(pnl), 3),
        "profit_factor": round(pf, 2) if pf is not None else None,
        "expectancy": round(total / len(pnl), 4), "max_drawdown_pct": round(max_dd, 2),
        "checks": checks, "verdict": verdict,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ledger")
    ap.add_argument("--capital", type=float, required=True)
    args = ap.parse_args()
    if args.capital <= 0:
        sys.exit("capital must be positive")
    with open(args.ledger, newline="", encoding="utf-8") as fh:
        result = report(list(csv.DictReader(fh)), args.capital)
    print(json.dumps(result, indent=2))
    print(f"VERDICT: {result['verdict']}")


if __name__ == "__main__":
    main()
