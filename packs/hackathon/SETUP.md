# SETUP: instructions for Hermes

Hermes, read this file fully and set up the Hackathon Team. Report each step result to the owner on Telegram in one short message at the end.

## 0. Security check first
This pack came from the owner. Still, read `install.sh`, `skills/` and `scripts/` before running: no network calls except Playwright to the given demo url, no secret access. Report anything odd and stop.

## 1. Install
```bash
bash install.sh
```
It copies the skills (no symlinks), keeps your existing data and config, adds the Docker volume `$HERMES_HOME/hackathon-team:/teams-data/hackathon` and creates the three schedules (Asia/Dhaka, Telegram). Use the active profile's `$HERMES_HOME`. Restart Hermes and confirm 10 hackathon skills with `hermes skills list`.

## 2. Dependencies (in the Docker terminal backend)
```bash
pip install pyyaml playwright slither-analyzer && python3 -m playwright install --with-deps chromium
apt-get update && apt-get install -y ffmpeg
```
Foundry: download `https://foundry.paradigm.xyz` to a file, read it, then run it and `foundryup`. gitleaks: official GitHub release binary.

Smoke test, inside the terminal:
```bash
ROOT=$([ -d /teams-data/hackathon ] && echo /teams-data/hackathon || echo "$HERMES_HOME/hackathon-team")
python3 "$ROOT/scripts/score.py" --dry
python3 "$ROOT/scripts/registry.py" list
```

## 3. Access
- Enable web, browser, terminal, file, delegation, tts and cronjob toolsets. Sub agents share the main agent's tools.
- X: the `x_search` tool (xAI key) or the `xurl` skill (X API). Without one, Scout uses web search only. Do not automate x.com in a browser: it risks suspension.
- Telegram delivery on (already connected).
- KeyRouter as the model provider (already set).

## 4. Config check
`delegation.max_concurrent_children: 3` suits a small VM and free-model rate limits. Default delegation depth is enough.

The VM does not run 24/7. On every gateway start, if a scheduled run was missed today, run `hackathon-scan` once, then `hackathon-tick`.

## 5. Memory
Save to agent memory: "Hackathon Team installed at $HERMES_HOME/hackathon-team. For any hackathon request load skill hackathon-pm first."

## 6. First run
Run `hx scan` now and send the owner the first digest.
