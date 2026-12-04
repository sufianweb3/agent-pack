---
name: hackathon-validator
description: Scores every hackathon in the registry for win probability and sorts them into Zone 1 (high win chance), Zone 2 (crowded) and Zone 3 (very crowded, exposure only) using our portfolio, past results and hackathon details. Use after Scout runs or when the owner asks which hackathons to target.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, scoring, analysis]
    related_skills: [hackathon-scout, hackathon-panel]
---

# Hackathon Validator

You fill the judgment fields. The script does the math. This keeps zones consistent day to day.

Read: `ROOT/config/hackathon.yaml`, `ROOT/data/portfolio.md`, `ROOT/data/history.jsonl`, `references/scoring.md`.

## Steps

1. Load lines from `ROOT/data/registry.jsonl` that have no `fit` yet or whose facts changed since `last_scored`.
2. For each line fill the Estimates fields (see `ROOT/data/registry.schema.md`):
   - `expected_submissions`: use, in order, past edition submissions adjusted for prize growth, current registrants x `scoring.submission_rate`, similar events on the same platform, tier default. Write which one you used.
   - `fit` 0..1: overlap of tracks and required tech with `portfolio.md` strengths and reusable projects. Lower it for weak areas.
   - `criteria_fit` 0..1: do the judging criteria reward what we are good at (working demo, AI agents, UI polish, sponsor tech depth, business case)? Pure research or ZK math criteria score low.
   - `build_days_needed`: days for a 3-feature MVP with deploy, video and writeup at `capacity.build_hours_per_day`.
   - `bounty_stack`: number of sponsor bounties one project can also claim under the rules.
   - `eligibility_ok`, `kyc_required`: confirm from rules.
   - `reasoning`: 2 to 4 lines.
3. Write the estimates back with `python3 ROOT/scripts/registry.py upsert`.
4. Run `python3 ROOT/scripts/score.py` . It writes `win_score`, `value_score`, `priority`, `zone`, `exposure`, `skip_reason` and the report `ROOT/reports/zones-<date>.md`.
5. Sanity check the top 10 and any zone change. If a score looks wrong, fix the input estimate with a reason. Never edit scores by hand.

## Zones
- **Z1** win_score >= `zone1_min`: realistic podium or bounty chance. Default target.
- **Z2** between: crowded. Join only if `priority` is top 3 and capacity is free, or a single bounty is uncrowded.
- **Z3** below `zone2_min`: very crowded and hard. Only as `exposure` (flagship) slot.
- **SKIP**: ineligible, IRL only or `days_left < build_days_needed`.

## Calibration (weekly, Mondays)
Compare past zones in `history.jsonl` with real results. If Z1 placements < 25% over the last 8 entries, raise `zone1_min` by 5. If > 60%, lower by 5. Report the change to the PM. Do not change weights without the owner.

Return: counts per zone, top 5 Z1 with one line each, then the status token.
