# Hackathon Team for Hermes Agent

Find, ideate, build and win Web3 and AI hackathons with one PM agent and nine specialist sub agents. Install with `SETUP.md` or `bash install.sh`.

## Flow

```mermaid
flowchart LR
  S[Scout<br/>daily X + platforms] --> V[Validator<br/>Z1 Z2 Z3]
  V --> G1{Panel G1<br/>join?}
  G1 -- SKIP/WATCH --> V
  G1 -- JOIN --> O1([You register])
  O1 --> I[Ideator<br/>3-5 ideas, 3 features max]
  I --> G2{Panel G2<br/>winning idea?}
  G2 -- changes --> I
  G2 -- approved spec --> T[Tech Team<br/>arch, contracts, backend,<br/>AI, frontend, UI/UX,<br/>security, devops]
  T --> Q{Tester}
  Q -- FAIL --> T
  Q -- PASS --> R[Video Rec]
  R --> W[Submitter]
  W --> F[Finalist]
  F --> G3{Panel G3<br/>ship?}
  G3 -- MUST fixes --> T
  G3 -- SHIP --> O2([You submit])
  O2 --> RES[Result -> history.jsonl<br/>calibrates Validator]
  PM[[Project Manager<br/>state, deadlines, digest]] -.-> S & V & G1 & I & T & R & W & F
```

## Roster

| Agent | Skill | Does |
|---|---|---|
| Project Manager | `hackathon-pm` | orchestrates stages, deadlines, capacity, Telegram digest |
| Scout | `hackathon-scout` | X + 13 platforms daily, full details into registry, results check |
| Validator | `hackathon-validator` | estimates fit and crowd, runs `score.py`, zones Z1/Z2/Z3/SKIP |
| Panel | `hackathon-panel` | real judges as personas + CTO, PM, BD, Devil's Advocate. G1 join, G2 idea, G3 final |
| Ideator | `hackathon-ideator` | host, sponsor, past winner research, idea cards with max 3 features |
| Tech Team | `hackathon-tech-lead` | Architect, Smart Contract, Backend, AI Agent, Frontend, UI/UX, Security, DevOps |
| Tester | `hackathon-tester` | judge path, golden path E2E x3, requirements, security smoke |
| Video Rec | `hackathon-video` | script, Playwright recording, TTS, ffmpeg render |
| Submitter | `hackathon-submitter` | form answers, README, bounty write ups |
| Finalist | `hackathon-finalist` | package, pre-check, Panel G3, your submit checklist |

## Zones

`win_score` 0 to 100 from crowd (projects per paid slot) 35%, portfolio fit 25%, criteria fit 15%, time 10%, track record 10%, bounty stacking 5%.

| Zone | Rule | Strategy |
|---|---|---|
| Z1 | win >= 60 | main target, up to 2 builds at once |
| Z2 | 35 to 59 | only top priority with unanimous Panel or uncrowded bounty |
| Z3 | under 35 | 1 exposure slot per month for flagship events |
| SKIP | ineligible, IRL, too little time | ignored |

Competition caps the zone: more than 15 projects per paid slot is never Z1, more than 40 is Z3.

Thresholds self-calibrate weekly from real results in `data/history.jsonl`. All knobs live in `config/hackathon.yaml`.

## Where you step in
1. Register on the platform after a JOIN
2. Approve a public repo if asked
3. Upload video, paste the form, submit
4. Send `result <id> ...` when winners are out

## Layout
```
config/hackathon.yaml   all settings
data/                   registry.jsonl, history.jsonl, portfolio.md
skills/                 10 Hermes skills
templates/              brief, idea card, spec, test report, submission
scripts/                registry.py, score.py, panel_tally.py, record_demo.py
tests/                  python3 -m pytest tests
hx/<id>/                per hackathon workspace (created at runtime)
reports/                daily zone reports
```
