# registry.jsonl schema

One JSON object per line. Key = `id` (slug of platform + name). Scout fills the facts, Validator fills the estimates, `scripts/score.py` fills the scores.

## Facts (Scout)

| Field | Type | Notes |
|---|---|---|
| id | string | `dorahacks-bnb-build-the-era` style slug |
| name | string | |
| platform | string | DoraHacks, Devfolio, ETHGlobal, Devpost... |
| url | string | canonical event page |
| host | string | org running it |
| sponsors | string[] | partner companies |
| ecosystem | string[] | chains or AI vendors involved |
| themes | string[] | tracks/themes |
| format | string | `online`, `irl`, `hybrid` |
| start_date | string | ISO date |
| deadline | string | ISO datetime with timezone of submission close |
| prize_usd_total | number | incl. bounties, convert tokens at current price |
| prize_count | number | number of paid placements across all tracks and bounties |
| tracks | object[] | `{name, prize_usd, places, sponsor}` |
| registrants | number/null | shown on page |
| past_submissions | number/null | submissions of previous edition |
| judging_criteria | object | `{criterion: weight}` as published, else `{}` |
| judges | object[] | `{name, role, org, public_profile}` professional info only |
| requirements | string[] | video length, repo public, deployed demo, KYC, new code only... |
| submission_fields | string[] | form fields if visible |
| eligibility_ok | bool | region, age, team size rules allow us |
| kyc_required | bool | |
| tier | string | `flagship`, `major`, `mid`, `niche` |
| source | string | where Scout found it (X post url, platform list) |
| first_seen | string | ISO date |
| last_checked | string | ISO date |

## Estimates (Validator)

| Field | Type | Notes |
|---|---|---|
| expected_submissions | number/null | best estimate with reason |
| fit | 0..1 | match to our portfolio, stack and skills |
| criteria_fit | 0..1 | how much the criteria reward our strengths |
| build_days_needed | number | realistic days for a 3-feature MVP |
| bounty_stack | number | sponsor bounties one project can also claim |
| reasoning | string | 2 to 4 lines |

## Scores (score.py)

| Field | Type |
|---|---|
| win_score | 0..100 |
| value_score | 0..100 |
| priority | number (win x value / 100) |
| zone | `Z1`, `Z2`, `Z3`, `SKIP` |
| exposure | bool |
| skip_reason | string/null |
| subs_per_slot | number, projects per paid slot (caps the zone) |
| pool_unknown | bool |

## State (PM)

| Field | Type |
|---|---|
| stage | see `skills/hackathon-pm/SKILL.md` |
| decision | `JOIN`, `JOIN_EXPOSURE`, `WATCH`, `SKIP`, null |
