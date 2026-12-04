#!/usr/bin/env bash
# Install or update the Hackathon Team in Hermes. Safe to re-run: your data and config stay.
#   bash install.sh [--no-cron]
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
RUNTIME="$HERMES_HOME/hackathon-team"
SKILLS="$HERMES_HOME/skills/hackathon"
TZ_NAME="${TEAMS_TZ:-Asia/Dhaka}"
DELIVER="${TEAMS_DELIVER:-telegram}"
WITH_CRON=1
[ "${1:-}" = "--no-cron" ] && WITH_CRON=0

[ -d "$HERMES_HOME" ] || { echo "Hermes home not found at $HERMES_HOME. Run 'hermes setup' first." >&2; exit 1; }
mkdir -p "$RUNTIME"/{config,data,hx,reports} "$SKILLS"

# Code and templates are replaced on every run
for part in scripts templates skills; do
  rm -rf "${RUNTIME:?}/$part"
  cp -R "$SRC/$part" "$RUNTIME/$part"
done

# Settings and data are yours: only created when missing
for f in "$SRC"/config/* "$SRC"/data/*; do
  rel="${f#"$SRC"/}"
  if [ ! -e "$RUNTIME/$rel" ]; then
    cp "$f" "$RUNTIME/$rel"
  elif [ "${rel%%/*}" = "config" ] && ! cmp -s "$f" "$RUNTIME/$rel"; then
    cp "$f" "$RUNTIME/$rel.new"
    echo "Kept your $rel. The new version is $rel.new"
  fi
done
touch "$RUNTIME/data/registry.jsonl"

# Skills are copied: the Docker sandbox does not receive symlinked skills
for s in "$SRC"/skills/*/; do
  name="$(basename "$s")"
  rm -rf "${SKILLS:?}/$name"
  cp -R "${s%/}" "$SKILLS/$name"
done
echo "Skills: $SKILLS"
echo "Runtime: $RUNTIME"

# Docker backend: mount the runtime folder so scripts and data exist inside the sandbox
python3 - "$HERMES_HOME/config.yaml" "$RUNTIME:/teams-data/hackathon" <<'PY' || echo "Add this to config.yaml under terminal.docker_volumes: $RUNTIME:/teams-data/hackathon"
import shutil, sys
import yaml
path, volume = sys.argv[1], sys.argv[2]
try:
    cfg = yaml.safe_load(open(path)) or {}
except FileNotFoundError:
    sys.exit(0)
term = cfg.get("terminal") or {}
if term.get("backend") != "docker":
    sys.exit(0)
volumes = term.get("docker_volumes") or []
if volume not in volumes:
    shutil.copy2(path, path + ".before-hackathon")
    term["docker_volumes"] = [*volumes, volume]
    cfg["terminal"] = term
    yaml.safe_dump(cfg, open(path, "w"), sort_keys=False)
    print("Added the Docker volume to config.yaml (backup: config.yaml.before-hackathon). Restart Hermes.")
PY

if [ "$WITH_CRON" -eq 1 ]; then
  if ! command -v hermes >/dev/null; then echo "hermes not on PATH, skipping schedules" >&2; exit 0; fi
  EXISTING="$(hermes cron list --all 2>/dev/null || hermes cron list)"
  add_job() { # name schedule prompt skills...
    local name="$1" when="$2" prompt="$3"; shift 3
    if printf '%s' "$EXISTING" | grep -qF "$name"; then echo "Schedule exists: $name"; return; fi
    local args=(); for k in "$@"; do args+=(--skill "$k"); done
    hermes cron create "$when" "$prompt" --name "$name" "${args[@]}" --timezone "$TZ_NAME" --deliver "$DELIVER"
  }
  add_job hackathon-scan "0 6 * * *" "Run the Hackathon PM daily tick steps 1 to 3." \
    hackathon-pm hackathon-scout hackathon-validator hackathon-panel
  add_job hackathon-tick "7 9,21 * * *" "Run the Hackathon PM daily tick steps 4 and 5." hackathon-pm
  add_job hackathon-calibrate "17 7 * * 1" "Run the Validator weekly calibration and report changes." hackathon-validator
fi
echo "Done. Start a new Hermes session and send: hx scan"
