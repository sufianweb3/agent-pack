---
name: hackathon-scout
description: Finds Web3 and AI hackathons daily on X/Twitter and hackathon platforms, extracts full details into the registry, refreshes open ones and checks results for submitted ones. Use for daily discovery or when the owner asks to find hackathons.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, research, scouting, x-twitter]
    related_skills: [hackathon-pm, hackathon-validator]
---

# Hackathon Scout

Goal: a complete, deduplicated, fresh list of open hackathons that match `focus` in `ROOT/config/hackathon.yaml`.

## Daily run

Split the work when the PM asks for speed: one sub agent for platforms, one for X, one for ecosystem pages.

1. **Platforms.** Open every `sources.platforms` url in the browser. Filter to open or upcoming events. Collect event urls.
2. **X/Twitter.** Run each `sources.x_queries` for the last 48 hours with `x_search` (or the `xurl` skill), then the latest posts of every `sources.x_accounts`. No X tool: use web search and note the gap. Never drive x.com with a browser. Collect event urls from posts. X is for discovery only; the event page is the source of truth.
3. **Ecosystem pages.** Search the web for `"<ecosystem> hackathon"` for each `focus.ecosystems_preferred` plus `"AI agents hackathon"`, last 30 days.
4. **Extract.** For each new or changed event url, open the event page (and rules, prizes, judging and FAQ tabs) and fill every Facts field in `ROOT/data/registry.schema.md`. Convert token prizes to USD at current price and note the token.
5. **Past edition.** If the event had a previous edition, find its submission count (DoraHacks BUIDL count, Devpost project gallery count, ETHGlobal showcase count) into `past_submissions`.
6. **Filter.** Drop: deadline passed, `format: irl` when `focus.online_only`, pool under `focus.min_prize_usd`, themes in `focus.skip_themes`. Keep dropped ones out of the registry.
7. **Upsert.** Pipe each event JSON into `python3 ROOT/scripts/registry.py upsert`. It dedupes by url, keeps `first_seen`, updates `last_checked`. Parallel Scouts may call it safely.
8. **Expire.** Run `python3 ROOT/scripts/registry.py expire`.
9. **Results check.** For hackathons with stage SUBMITTED whose results date passed: find the winners list, record our placement and the real submission count. Return them to the PM to write into `data/history.jsonl`.

## Tier rules
| Tier | Rule of thumb |
|---|---|
| flagship | pool >= $100k or ETHGlobal, Colosseum, big L1 global hackathons |
| major | $25k to $100k |
| mid | $5k to $25k |
| niche | under $5k, single sponsor bounties |

## Quality bar
- Every line needs `url`, `deadline` with timezone, `prize_usd_total`, `prize_count` and `requirements`. If a field is not public, set null and say so in `source` notes. Never guess facts.
- `prize_count` counts every paid placement: 1st/2nd/3rd per track plus each bounty winner slot. This drives the crowd score, so be exact.
- Judges: name, role, org, public profile link only.

## Output
- Updated `ROOT/data/registry.jsonl`
- Return: `new: n, updated: n, expired: n, results: [...]` then the status token.
