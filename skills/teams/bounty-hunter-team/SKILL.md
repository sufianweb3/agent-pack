---
name: bounty-hunter-team
description: Find paid coding bounties and gigs (Rust, Solidity, TypeScript, AI), filter scams and crowded ones, solve them well and prepare the PR or entry.
version: 1.0.0
metadata:
  hermes:
    tags: [bounty, gigs, earning, teams]
    category: teams
---

# Bounty Hunter Team

Load `team-core` first. **You are the lead.** Public bounties are crowded with agent spam, so we win by picking few and delivering quality.

## Commands

`scout`, `rank`, `take <id>`, `solve <id>`, `payments`, `status`

## Pipeline

| # | Role (references/) | Output | Move to |
|---|---|---|---|
| 1 | scout.md | board record | found |
| 2 | qualifier.md | score | qualified |
| 3 | claimer.md (user yes for public comment) | claim | claimed |
| 4 | solver.md | branch | solving |
| 5 | reviewer.md | review.md (`VERDICT: PASS`) | reviewed |
| 6 | delivery.md | pr.md | ready |
| 7 | user confirms | PR or entry sent | submitted, merged, paid |

Limits: 2 bounties in progress. Drop one when a competing PR is clearly better or the maintainer goes quiet for 14 days.

## Scoring

```bash
python3 ${HERMES_SKILL_DIR}/scripts/bounty_score.py --input bounties.json
```
