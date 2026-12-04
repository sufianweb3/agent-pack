#!/usr/bin/env bash
# Install the agent pack into Hermes. Safe to re-run: your data and config stay.
#   bash install.sh [team ...] [--no-cron]
#   teams: hackathon security bugbounty bounty trading xscout   (default: all)
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
DATA="${TEAMS_DATA:-$HOME/hermes-teams-data}"
TZ_NAME="${TEAMS_TZ:-Asia/Dhaka}"
DELIVER="${TEAMS_DELIVER:-telegram}"
PY="${PYTHON:-python3}"
ALL="hackathon security bugbounty bounty trading xscout"

TEAMS=""
CRON_FLAG=""
for arg in "$@"; do
  case "$arg" in
    --no-cron) CRON_FLAG="--no-cron" ;;
    hackathon|security|bugbounty|bounty|trading|xscout) TEAMS="$TEAMS $arg" ;;
    *) echo "Unknown team: $arg. Choose from: $ALL" >&2; exit 2 ;;
  esac
done
TEAMS="${TEAMS:-$ALL}"
want() { case " $TEAMS " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }

[ -d "$HERMES_HOME" ] || { echo "Hermes home not found at $HERMES_HOME. Run 'hermes setup' first." >&2; exit 1; }

DEST="$HERMES_HOME/skills/teams"
BACKUP="$HERMES_HOME/backups/teams-$(date +%Y%m%d-%H%M%S)-$$"
retire() { # move an installed skill out of the way
  [ -d "$DEST/$1" ] || return 0
  mkdir -p "$BACKUP"
  rm -rf "${BACKUP:?}/$1"
  mv "$DEST/$1" "$BACKUP/$1"
}

# 1. Shared board teams
BOARD_TEAMS=""
for t in bugbounty bounty trading xscout; do want "$t" && BOARD_TEAMS="$BOARD_TEAMS $t"; done
skill_of() {
  case "$1" in
    bugbounty) echo bug-bounty-team ;; bounty) echo bounty-hunter-team ;;
    trading) echo trading-team ;; xscout) echo x-scout-team ;;
  esac
}
if [ -n "$BOARD_TEAMS" ]; then
  mkdir -p "$DEST"
  # Skills are copied: the Docker sandbox does not receive symlinked skills
  for name in team-core $(for t in $BOARD_TEAMS; do skill_of "$t"; done); do
    retire "$name"
    cp -R "$SRC/skills/teams/$name" "$DEST/$name"
  done
  for t in $BOARD_TEAMS; do mkdir -p "$DATA/$t/work"; done
  (cd "$SRC/seed" && find . -type f) | while read -r f; do
    [ -e "$DATA/$f" ] || { mkdir -p "$DATA/$(dirname "$f")"; cp "$SRC/seed/$f" "$DATA/$f"; }
  done
  "$PY" "$SRC/scripts/add_volume.py" "$HERMES_HOME/config.yaml" "$DATA:/teams-data" ||
    echo "Add this to config.yaml under terminal.docker_volumes: $DATA:/teams-data"
  echo "Board teams:$BOARD_TEAMS (data: $DATA)"
fi

if [ -z "$CRON_FLAG" ] && [ -n "$BOARD_TEAMS" ]; then
  if command -v hermes >/dev/null; then
    EXISTING="$(hermes cron list --all 2>/dev/null || hermes cron list)"
    add_job() { # name schedule skill prompt
      if printf '%s' "$EXISTING" | grep -qF "$1"; then echo "Schedule exists: $1"; return; fi
      hermes cron create "$2" "$4" --name "$1" --skill team-core --skill "$3" --timezone "$TZ_NAME" --deliver "$DELIVER"
    }
    want bounty && add_job teams-bounty-daily "13 14 * * *" bounty-hunter-team \
      "Run scout and rank. Report at most 5 TAKE bounties. If none reply [SILENT]."
    want bugbounty && add_job teams-bugbounty-weekly "21 15 * * 1" bug-bounty-team \
      "Scout new or expanded programs and report the best 5 with their AI report rules. Do no testing. If none reply [SILENT]."
    want trading && add_job teams-trading-daily "43 20 * * *" trading-team \
      "Report the paper trading scoreboard and new ideas worth a spec. If nothing changed reply [SILENT]."
    want xscout && add_job teams-xscout-daily "11 7 * * *" x-scout-team \
      "Process open requests, then run the watchlist. Deliver grade A and B finds. If none reply [SILENT]."
  else
    echo "hermes not on PATH, skipping schedules" >&2
  fi
fi

# 2. Hackathon team
if want hackathon; then
  if [ -d "$DEST/hackathon-team" ]; then
    retire hackathon-team
    echo "Retired the old hackathon-team skill. Remove the teams-hackathon-daily schedule if you have it."
  fi
  HERMES_HOME="$HERMES_HOME" TEAMS_TZ="$TZ_NAME" TEAMS_DELIVER="$DELIVER" \
    bash "$SRC/packs/hackathon/install.sh" $CRON_FLAG
fi

# 3. Sentinel security teams, locked down in their own profile
if want security; then
  BASE="$HERMES_HOME"
  [ "$(basename "$(dirname "$BASE")")" = "profiles" ] && BASE="$(dirname "$(dirname "$BASE")")"
  PROFILE="$BASE/profiles/sentinel"
  SEC="$SRC/packs/security"
  if ! "$PY" -c 'import yaml, jsonschema' 2>/dev/null; then
    "$PY" -m pip install --user -r "$SEC/requirements.txt" ||
      { echo "Install the requirements, then re-run: $PY -m pip install --user --break-system-packages -r $SEC/requirements.txt" >&2; exit 1; }
  fi
  if [ ! -d "$PROFILE" ]; then
    command -v hermes >/dev/null || { echo "hermes not on PATH. Run 'hermes profile create sentinel' first." >&2; exit 1; }
    hermes profile create sentinel
  fi
  "$PY" "$SEC/scripts/install_hermes.py" --hermes-home "$PROFILE"
  echo "Keep this folder: the sentinel profile runs from $SEC"
fi

[ -d "$BACKUP" ] && echo "Replaced skills are backed up in $BACKUP"
echo "Done. Restart Hermes."
