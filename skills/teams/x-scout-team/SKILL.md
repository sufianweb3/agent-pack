---
name: x-scout-team
description: Shared X (Twitter) research service for the other teams. Takes data requests, collects through official API tools, verifies and delivers.
version: 1.0.0
metadata:
  hermes:
    tags: [x, twitter, research, teams]
    category: teams
---

# X Scout Team

Load `team-core` first. **You are the dispatcher.** Other teams ask, this team delivers verified leads.

## Access order

1. `x_search` tool (needs xAI key or SuperGrok login).
2. `xurl` skill (official X API, pay per use) for exact posts and timelines.
3. `web_search` for publicly indexed posts and for confirming claims off X.

**No browser automation or scraping of x.com.** X rules ban non-API automation and the account can be permanently suspended. Read-only: no posting, liking, following or DMs.

If neither tool 1 nor 2 is configured, say so and deliver what tool 3 finds, marked as partial.

## Requests

```bash
python3 <team-core>/scripts/board.py add --team xscout --json '{"title":"Zero-competition Solana AI hackathons","from":"hackathon","need":"...","deadline":"YYYY-MM-DD"}'
```

| # | Role (references/) | Move to |
|---|---|---|
| 1 | collectors.md | collected |
| 2 | verifier.md | verified |
| 3 | analyst.md | delivered |

Delivery means: save `result.md` in the request's work folder, then hand real finds to the requester:

| Requester | How |
|---|---|
| Hackathon | `echo '<event json>' \| python3 <hackathon ROOT>/scripts/registry.py upsert` (`/teams-data/hackathon` in Docker, else `$HERMES_HOME/hackathon-team`) |
| Bounty, bug bounty, trading | `board.py add --team <team>` |
