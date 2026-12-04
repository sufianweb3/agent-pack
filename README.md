# Agent Pack

Every agent team for Hermes in one repo. One main agent manages the teams and spawns the sub agents.

## Teams

| Team | Name for install | What it does | Standalone repo |
|---|---|---|---|
| **Hackathon** | `hackathon` | Scout, Validator, Panel, Ideator, Tech, Tester, Video, Submitter, Finalist and PM | [Hackathon](https://github.com/sufianweb3/Hackathon) |
| **Security** | `security` | Sentinel read-only auditor with the Audit Desk and Bounty Desk, in its own locked profile | [security-team](https://github.com/sufianweb3/security-team) |
| **Bug Bounty scouting** | `bugbounty` | Finds programs, reads their rules and hands off to Sentinel | this repo |
| **Bounty Hunter** | `bounty` | Finds, ranks and solves paid tasks | this repo |
| **Trading** | `trading` | Research and paper tests. No live orders | this repo |
| **X Scout** | `xscout` | X research for you and the other teams | this repo |

## Install

```bash
git clone https://github.com/sufianweb3/agent-pack && cd agent-pack
bash install.sh                      # everything
bash install.sh hackathon xscout     # only the teams you name
bash install.sh --no-cron            # without schedules
```

Restart Hermes after installing. Keep the cloned folder: the Sentinel profile runs from it.

| Setting | Default |
|---|---|
| `HERMES_HOME` | `~/.hermes` |
| `TEAMS_DATA` | `~/hermes-teams-data` |
| `TEAMS_TZ` | `Asia/Dhaka` |
| `TEAMS_DELIVER` | `telegram` |

Merge `config.snippet.yaml` into your config for a small VM. After install, fill in `$HERMES_HOME/hackathon-team/data/portfolio.md`.

## Talk to it

| Chat | Say | Result |
|---|---|---|
| Main | `hx scan` / `hx status` | Find hackathons, show the pipeline |
| Main | `join <id>` / `idea <n> <id>` | Start and approve a build |
| Main | `bounty rank` / `take <id>` | Paid tasks |
| Main | `bugbounty scout` / `handoff <id>` | Pick a program |
| Main | `trading hunt arb` / `scoreboard` | Research and paper tests |
| Main | `xscout: find <anything>` | X research |
| `hermes -p sentinel chat` | `Use sentinel-audit-desk on <repo URL> at commit <SHA>` | Audit report |
| `hermes -p sentinel chat` | `Use sentinel-bounty-desk for <program>` | Bounty drafts |

Approve the Sentinel policy hook in its first chat. Gateway, cron and Telegram use of that profile need the approval first, else Hermes skips the hook. Check with `hermes -p sentinel hooks doctor`.

## Layout

```text
install.sh               one installer for all teams
skills/teams/            board teams: team-core, bug bounty, bounty hunter, trading, X scout
packs/hackathon/         copy of the Hackathon repo
packs/security/          copy of the security-team repo
packs/SOURCES            commits the copies came from
scripts/sync.sh          refresh the copies
seed/                    starter data files
tests/                   installer and script tests
```

## Update the copies

The standalone repos stay the source of truth. Change them there, then:

```bash
bash scripts/sync.sh          # from main
bash scripts/sync.sh <ref>    # from a branch or tag that exists in both

# until claude/hermes-ready is merged in both repos
bash scripts/sync.sh claude/hermes-ready
```

The pack keeps its own blank `packs/hackathon/data/portfolio.md`.

## Add a team

1. Add `skills/teams/<name>-team/SKILL.md` with its `references/<role>.md` files.
2. Add its stages to `skills/teams/team-core/scripts/board.py`.
3. Add its name to `install.sh`.

## Tests

```bash
pip install pytest pyyaml jsonschema
python3 -m pytest tests
python3 -m pytest packs/hackathon/tests
(cd packs/security && python3 -m pytest)
```
