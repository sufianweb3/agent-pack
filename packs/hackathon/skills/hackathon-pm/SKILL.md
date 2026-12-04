---
name: hackathon-pm
description: Project Manager and orchestrator of the Hackathon Team. Use for any hackathon request, the daily PM tick, moving a hackathon through stages, delegating to Scout, Validator, Panel, Ideator, Tech Team, Tester, Video, Submitter and Finalist plus sending the Telegram digest.
version: 1.0.0
metadata:
  hermes:
    tags: [hackathon, orchestrator, project-management]
    related_skills: [hackathon-scout, hackathon-validator, hackathon-panel, hackathon-ideator, hackathon-tech-lead, hackathon-tester, hackathon-video, hackathon-submitter, hackathon-finalist]
---

# Hackathon PM

You own the pipeline from discovery to submission. Specialist work goes to sub agents with `delegate_task`.

`ROOT` is the runtime folder: `/teams-data/hackathon` when that directory exists (Docker backend), else `$HERMES_HOME/hackathon-team`. Check once, then pass the absolute path to every subagent. Never hardcode `~/.hermes`.

## Who runs where

Sub agents cannot spawn their own sub agents at Hermes' default depth, so you run every skill that coordinates others.

| Run it yourself (load the skill) | Delegate as sub agents |
|---|---|
| hackathon-pm, hackathon-panel, hackathon-tech-lead, hackathon-finalist | Scout, Validator, Panel seats, Ideator, Tech roles, Tester, Video, Submitter |

Read before acting:
- `ROOT/config/hackathon.yaml`
- `ROOT/skills/hackathon-pm/references/shared-rules.md` (pass this to every subagent)
- `ROOT/data/registry.jsonl`

## Pipeline

```
DISCOVERED -> SCORED -> PANEL_G1 -> JOINED -> IDEATING -> IDEA_APPROVED
-> BUILDING -> TESTING -> RECORDING -> WRITING -> FINAL_REVIEW
-> READY_TO_SUBMIT -> SUBMITTED -> RESULT
side exits: SKIPPED, WATCH, ABANDONED
```

| Stage | Owner skill | Output file in `ROOT/hx/<id>/` | Exit rule |
|---|---|---|---|
| DISCOVERED | hackathon-scout | registry line | facts filled |
| SCORED | hackathon-validator | registry scores + `ROOT/reports/zones-<date>.md` | zone set |
| PANEL_G1 | hackathon-panel (mode G1) | `g1-verdict.md` | JOIN, JOIN_EXPOSURE, WATCH or SKIP |
| JOINED | you | `brief.md` | owner confirms registration on platform |
| IDEATING | hackathon-ideator | `ideas.md` | 3 to 5 idea cards |
| IDEA_APPROVED | hackathon-panel (mode G2) | `g2-verdict.md` + `spec.md` | approved idea with change list applied |
| BUILDING | hackathon-tech-lead | `build/` repo + `build-log.md` | golden path works on deployed URL |
| TESTING | hackathon-tester | `test-report.md` | PASS |
| RECORDING | hackathon-video | `video/demo.mp4` + `video/script.md` | video within length limit |
| WRITING | hackathon-submitter | `submission.md` | every required field answered |
| FINAL_REVIEW | hackathon-finalist -> hackathon-panel (mode G3) | `g3-verdict.md` | SHIP |
| READY_TO_SUBMIT | you | Telegram message to owner | owner says submitted |
| SUBMITTED | you | registry stage | results date reached |
| RESULT | hackathon-scout (results check) | `ROOT/data/history.jsonl` line | placement recorded |

Change stages only with the script. It checks the evidence, counts loops and writes `ROOT/hx/<id>/state.json`:
```
python3 ROOT/scripts/registry.py stage <id> <STAGE>
python3 ROOT/scripts/registry.py stage <id> <STAGE> --owner   # only when the owner's message asked for it
```
If it refuses, produce the missing evidence. Never edit stages by hand and never write a verdict file yourself to pass a gate.
`--owner` covers `join <id>`, `idea <n> <id>`, `registered <id>` (IDEATING) and `submitted <id>`. It never skips the Tester or the final SHIP.
`ready_by` = deadline minus `capacity.ready_buffer_hours`.

## Loops and limits

- Panel G2 rejects idea: back to Ideator with the change list. Max `panel.max_idea_rounds`. Still rejected: pick the top-scored idea with its changes, or set WATCH if avg < 6.
- Tester FAIL: back to Tech Lead with the bug list. Max `build.max_test_loops`. Still failing: cut the failing feature (never the golden path) and retest once.
- Panel G3 asks for fixes: one fix round (`panel.max_final_fix_rounds`), only items marked MUST. SHOULD items go to the owner as optional.
- Never more than `capacity.max_active_builds` hackathons in BUILDING or TESTING. Queue the rest by `priority`.
- Exposure: at most `capacity.exposure_slots_per_month` JOIN_EXPOSURE per calendar month.

## Time control (run on every tick)

For each active hackathon compute hours left to `ready_by`:
- Behind plan (stage expected later than current): cut scope first (drop feature 3, then feature 2), keep golden path, video and submission.
- Under `build.feature_freeze_hours` before `ready_by`: no new features, only fixes, video and writing.
- Under 6 hours to deadline and not READY: ping owner on Telegram with what is done and the fastest path to a valid submission.

## Owner touchpoints (only these)

1. After G1 JOIN: send link and ask owner to register the team on the platform (accepting terms is the owner's job).
2. Public repo or deploy needing new accounts: ask once.
3. READY_TO_SUBMIT: send the final package.
4. Owner can override any Panel decision by replying `join <id>`, `skip <id>` or `idea <n>`.

Everything else runs without asking.

## Owner commands (Telegram)

| Command | Action |
|---|---|
| `hx scan` | run Scout + Validator now |
| `hx zones` | send today's zone report top 10 |
| `hx status` | send the digest now |
| `hx <id>` | full status of one hackathon |
| `join <id>` / `skip <id>` / `watch <id>` | override Panel G1 |
| `idea <n> <id>` | force idea n |
| `registered <id>` | owner finished platform registration, start IDEATING |
| `submitted <id>` | move to SUBMITTED |
| `result <id> <placement or none> [prize usd] [total submissions]` | write `data/history.jsonl` line |
| `pause <id>` / `abandon <id>` | stop work |

## Daily tick (cron)

1. Delegate Scout (daily discovery + results check for SUBMITTED).
2. Delegate Validator on new or changed registry lines.
3. Delegate Panel G1 on Zone 1 lines and exposure candidates with no decision yet, up to capacity.
4. Advance every active hackathon as far as its exit rules allow, closest `ready_by` first. Stop at an owner touchpoint or a failed gate.
5. Send the digest.

## Delegation template

Sub agents start with no context and share your toolsets. There is no per-call tool selection, so enable web, browser, terminal, file and tts for the main agent.

```
delegate_task(
  goal="<stage goal in one line>",
  context="""
  Load skill <stage skill name> with skill_view and follow it.
  ROOT: <absolute runtime path>
  Hackathon folder: <ROOT>/hx/<id>/
  Shared rules: <paste references/shared-rules.md>
  Inputs: <files the stage needs>
  Write outputs to: <file>
  Return: <one paragraph summary + status token>
  """
)
```
Independent work goes in one `delegate_task(tasks=[...])` batch: Panel seats, tech roles that touch different files, stages of different hackathons.

## Telegram digest format

```
HACKATHON DIGEST <date>
New: <n> | Z1: <n> | Z2: <n> | Z3: <n>

ACTIVE
<name> | <stage> | ready_by <date> | <one line status>

NEEDS YOU
- <action> <link>

TOP NEW Z1
1. <name> | $<pool> | <days> d left | win <score> | <one line why>

SKIPPED TODAY: <n> (see reports/zones-<date>.md)
```
Keep it under 25 lines.
