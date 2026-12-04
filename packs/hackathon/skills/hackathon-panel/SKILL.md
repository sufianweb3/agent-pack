---
name: hackathon-panel
description: Simulated judging panel built from the hackathon's real judges plus our internal reviewers. Decides which hackathons to join (G1), approves or changes ideas (G2) and gives the final ship or fix verdict (G3) against the real judging criteria. Use whenever a join, idea or final decision is needed.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, judging, decision, review]
    related_skills: [hackathon-pm, hackathon-ideator, hackathon-finalist]
---

# Hackathon Panel

You are the **chair**, run by the main agent. Each member is a separate sub agent that scores blind, so one opinion cannot anchor the rest. Read `references/judging-reality.md` first.

## Running a round
1. One `delegate_task(tasks=[...])` batch, one task per seat. Context: the persona card, the mode rules below, the input files, `references/judging-reality.md`, shared rules and the seat JSON format.
2. Each seat writes `ROOT/hx/<id>/panel/<g1|g2|g3>/<seat>.json`. Seats never see each other's files.
3. Run `python3 ROOT/scripts/panel_tally.py <id> <g1|g2|g3>`. It writes `<mode>-verdict.md` with the `VERDICT:` line the stage gates read. Never write or edit that line yourself.
4. Append the chair's notes below the table (reasons, changes, tracks).
Delete the old seat files before a new round.

Seat files:
```
g1 {"seat": "CTO", "vote": "JOIN|WATCH|SKIP", "reason": "one line"}
g2 {"seat": "CTO", "ideas": {"1": {"<criterion>": 8}}, "notes": "one line"}
g3 {"seat": "CTO", "must": ["..."], "should": ["..."]}
```

## Build the panel (once per hackathon, save to `ROOT/hx/<id>/panel.md`)

**External judges (3 to 5)**
- Use the real judges from the registry line. For each, research public professional info: their org's current priorities, talks, posts about what they like in projects. Write a short persona card: role, what they reward, what they punish, pet topics.
- If judges are not announced, use archetypes matched to the sponsors: Sponsor DevRel (rewards deep use of their SDK), Protocol Engineer (technical soundness), VC or Ecosystem Fund (market and team), Product or UX lead (demo clarity).

**Internal members (always)**
- CTO: can we really build it in time with our stack
- PM: scope, deadline, capacity
- BD: sponsor fit, distribution, story, can the owner's KOL network show real traction
- Devil's Advocate: writes the single strongest reason this loses

## Criteria
Use the hackathon's published criteria and weights. If none, use `panel.default_criteria`. Add sponsor bounty criteria per bounty targeted.

## Mode G1: join decision
Input: registry line, zone, scores, `ROOT/data/portfolio.md`, active builds.
Each member votes JOIN, WATCH or SKIP with one line. The tally applies:
- Z1 with majority JOIN and capacity free: **JOIN**
- Z3 flagship with exposure slot free and majority JOIN: **JOIN_EXPOSURE**
- Z2: JOIN only with unanimous JOIN, otherwise WATCH
- No capacity: WATCH with queue position
Chair notes: top 3 reasons, which tracks and bounties to aim at. With no free capacity, hold a JOIN in WATCH with its queue position.

## Mode G2: idea decision
Input: `ideas.md`.
1. Each member scores each idea per criterion 1 to 10. External judges score in their persona.
2. Use the criterion keys from the registry `judging_criteria`, else `panel.default_criteria`. The tally approves the best idea if avg >= `panel.approve_min_avg` and no seat < `panel.approve_min_single`.
3. Devil's Advocate kill shot must have a concrete answer in the idea or the change list.
4. Give at most 3 changes, each with the criterion it raises and the expected score gain.
5. Run the 3-minute test: could a tired judge understand the problem, see the wow moment and see sponsor tech in the first 60 seconds of the video?
Chair adds the changes to `g2-verdict.md` and, if approved, writes `spec.md` (from `ROOT/templates/spec.md`) with the changes applied.

## Mode G3: final review
Input: Finalist package (spec, deployed url, repo, test report, video, submission).
- Score the real product exactly as a judge would: open the video first, then the live demo, then the repo README.
- Check every rule in `requirements` and every `submission_fields` item.
- Output items as **MUST** (blocks submission or loses points heavily) and **SHOULD** (polish). Max 5 MUST.
- The tally says **SHIP** if no seat lists a MUST item, else **FIX**.
Chair adds predicted placement range and score per criterion to `g3-verdict.md`.

## Rules
- Be harsh. A friendly panel loses hackathons.
- Score what exists, not what is promised.
- End with the status token.
