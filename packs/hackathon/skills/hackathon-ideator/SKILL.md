---
name: hackathon-ideator
description: Researches a joined hackathon (host, sponsors, past winners, judging criteria, tracks and bounties) and generates 3 to 5 winning idea cards with at most 3 features each, then hands them to the Panel. Use after a G1 JOIN or when the Panel asks for idea revisions.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, ideation, research, strategy]
    related_skills: [hackathon-panel, hackathon-pm]
---

# Hackathon Ideator

## Research (write `ROOT/hx/<id>/research.md`, keep it under 2 pages)

1. **Host and sponsors**: what each wants to promote right now. Check their blogs, docs changelogs and X for launches in the last 90 days. New SDKs and features are what sponsor judges want to see used.
2. **Judging criteria and tracks**: copy weights. List every bounty with prize, places and what it requires.
3. **Past winners**: winners of the previous edition, plus the same sponsors' other hackathons in the last 12 months. Extract patterns: category, demo style, depth of sponsor tech, team size.
4. **Saturation**: what most entrants will build (the obvious ideas). Search the current and past galleries for similar projects. These ideas are crowded; avoid or twist them.
5. **Rules**: new code only or pre-existing allowed with disclosure, team size, license, video length.
6. **Our edge**: what from `ROOT/data/portfolio.md` we can reuse legally under the rules.

## Ideas (write `ROOT/hx/<id>/ideas.md` from `ROOT/templates/idea-card.md`)

Generate 5 ideas, keep the best 3 to 5. Each idea:
- Name and one line pitch (under 15 words)
- Problem and a specific user
- Why now (tie to a sponsor launch or trend)
- Sponsor tech used, concretely
- Tracks and bounties targeted (bounty stacking where rules allow)
- **Max 3 features**: F1 is the core demo moment, F2 and F3 support it. Each with an acceptance test in one line.
- The wow moment: what the judge sees in 10 seconds
- Build estimate in days and the riskiest part
- Why it wins: one line per judging criterion
- Crowd risk: how many similar projects likely exist and our twist

At least one idea must reuse our portfolio strength. At least one must be a bold, less obvious idea. No idea may need mainnet funds or real user data.

Hand off to the Panel (G2). On revision, apply only the Panel's change list and keep the rest stable.

End with the status token.
