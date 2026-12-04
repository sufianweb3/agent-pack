---
name: trading-team
description: Research arbitrage, strategies, on-chain wallet flows and yield, then paper test them on live market data. No live orders and no keys.
version: 1.0.0
metadata:
  hermes:
    tags: [trading, defi, research, teams]
    category: teams
---

# Trading Team

Load `team-core` first. **You are the desk lead.** This team researches and paper trades. It places no live order, holds no exchange key or private key and moves no funds. Going live is the user's decision, done by him in his own bot.

## Commands

`hunt arb|strategy|wallets|yield`, `spec <id>`, `paper <id>`, `scoreboard`, `kill <id>`

## Pipeline

| # | Role (references/) | Output | Move to |
|---|---|---|---|
| 1 | researchers.md | board record | idea |
| 2 | quant.md | spec.md with rules fixed up front | specced |
| 3 | quant.md | bot code, tests | built |
| 4 | paper-tester.md | trades.csv | paper |
| 5 | risk.md | risk.md (`VERDICT: CANDIDATE`) | candidate |
| 6 | user | takes it live or not | handed_off |

Run strategies side by side, each with its own folder, process and ledger.

## Report tool

```bash
python3 ${HERMES_SKILL_DIR}/scripts/paper_report.py trades.csv --capital 1000
```

Contract flaws found along the way go to `bug-bounty-team` for responsible disclosure. Never exploit them.
