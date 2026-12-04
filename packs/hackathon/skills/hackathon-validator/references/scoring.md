# Scoring model (implemented in scripts/score.py)

All factors are 0..1. Weights come from `config.scoring.weights`.

## Win score (drives the zone)

| Factor | Formula | Why |
|---|---|---|
| crowd | `1 - log10(subs / prize_count) / 2`, clamped | projects per paid slot. 1 per slot = 1.0, 100 per slot = 0 |
| fit | Validator estimate | portfolio and skill match |
| criteria_fit | Validator estimate | criteria reward our strengths |
| time | `0` if days_left < build_days, else `min(1, days_left / (build_days x 1.5))` | room to polish |
| track_record | `(placements + 1) / (entries + 3)` on same platform or ecosystem (no history = 0.33) | we win where we won before |
| bounty_stack | `min(1, bounty_stack / 3)` | more lottery tickets per project |

`win_score = 100 x sum(weight x factor)`

## Competition ceiling
`subs / prize_count` above `zones.zone1_max_subs_per_slot` (15) can never be Z1. Above `zone2_max_subs_per_slot` (40) it is Z3. Strong fit cannot buy back a crowd.

Hackathons already joined keep their zone when rescored.

## Value score (drives priority, not zone)

`value = 0.6 x prize_per_slot + 0.4 x exposure_bonus`
- `prize_per_slot = log10(pool / slots / 250) / log10(80)` clamped (250 USD per slot = 0, 20k = 1)
- `exposure_bonus = 1` if flagship host or pool >= `exposure.flagship_prize_usd`, else `0.3` for major, `0` otherwise

`priority = win_score x value_score / 100`

## Hard skips
- `eligibility_ok == false`
- `format == irl` and `focus.online_only`
- `days_left < build_days_needed`
- `prize_usd_total < focus.min_prize_usd` (an unknown pool is not skipped: `pool_unknown` is set and the Validator should find it)

## Notes on crowd
- Sponsor bounties with their own judging are often far less crowded than main tracks. When a bounty has known low competition, Validator raises `bounty_stack` rather than editing crowd.
- If `expected_submissions` is null the script falls back to registrants x submission_rate, then past edition submissions, then tier default.
