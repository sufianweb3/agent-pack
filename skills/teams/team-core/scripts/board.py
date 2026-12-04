#!/usr/bin/env python3
"""Shared opportunity board for all teams. Standard library only."""
import argparse
import contextlib
import hashlib
import json
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TEAMS = ("bugbounty", "bounty", "trading", "xscout")   # the hackathon team keeps its own registry

STAGES = {
    "bugbounty": ["found", "scoped", "selected", "auditing", "drafted", "ready", "submitted", "paid", "closed"],
    "bounty": ["found", "qualified", "claimed", "solving", "reviewed", "ready", "submitted",
               "merged", "paid", "closed"],
    "trading": ["idea", "specced", "built", "paper", "candidate", "handed_off", "killed"],
    "xscout": ["open", "collected", "verified", "delivered"],
}
TERMINAL = {"rejected", "skipped"}

# (team, target stage) -> text the evidence file must contain
GATES = {
    ("bounty", "reviewed"): "VERDICT: PASS",
    ("trading", "candidate"): "VERDICT: CANDIDATE",
}
HUMAN_ONLY = {"submitted", "handed_off"}


def home() -> Path:
    env = os.environ.get("TEAMS_DATA")
    if env:
        root = Path(env)
    elif Path("/teams-data").is_dir():
        root = Path("/teams-data")
    elif Path("/workspace").is_dir() and os.access("/workspace", os.W_OK):
        root = Path("/workspace/teams-data")
    else:
        root = Path.home() / "hermes-teams-data"
    root.mkdir(parents=True, exist_ok=True)
    return root


@contextlib.contextmanager
def locked():
    lock = home() / ".board.lock"
    with open(lock, "a+") as fh:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX)
        except ImportError:
            pass
        yield


def load() -> dict:
    path = home() / "board.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save(data: dict) -> None:
    path = home() / "board.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def norm_url(url: str) -> str:
    if not url:
        return ""
    p = urlsplit(url.strip())
    query = urlencode(sorted((k, v) for k, v in parse_qsl(p.query)
                             if not k.lower().startswith("utm_") and k.lower() not in ("ref", "s", "t")))
    host = p.netloc.lower().removeprefix("www.")
    return urlunsplit(("https", host, p.path.rstrip("/"), query, ""))


def make_id(team: str, key: str) -> str:
    return f"{team[:2]}-{hashlib.sha256(key.encode()).hexdigest()[:8]}"


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(2)


def parse_obj(raw: str) -> dict:
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError as exc:
        die(f"invalid JSON: {exc}")
    if not isinstance(obj, dict):
        die("JSON must be an object")
    return obj


def get(data: dict, item_id: str) -> dict:
    if item_id not in data:
        die(f"unknown id {item_id}")
    return data[item_id]


def cmd_add(args):
    fields = parse_obj(args.json)
    if not fields.get("title"):
        die("title is required")
    url = norm_url(fields.get("url", ""))
    key = url or fields["title"].strip().lower()
    item_id = make_id(args.team, f"{args.team}|{key}")
    with locked():
        data = load()
        if item_id in data:
            item = data[item_id]
            item["fields"].update(fields)
            item["updated"] = now()
            status = "updated"
        else:
            item = data[item_id] = {
                "id": item_id, "team": args.team, "stage": STAGES[args.team][0],
                "created": now(), "updated": now(), "fields": fields, "log": [],
            }
            status = "added"
        if url:
            item["fields"]["url"] = url
        save(data)
    (home() / args.team / "work" / item_id).mkdir(parents=True, exist_ok=True)
    print(json.dumps({"id": item_id, "status": status}))


def cmd_set(args):
    with locked():
        data = load()
        item = get(data, args.id)
        item["fields"].update(parse_obj(args.json))
        item["updated"] = now()
        save(data)
    print("ok")


def cmd_move(args):
    with locked():
        data = load()
        item = get(data, args.id)
        team, current, target = item["team"], item["stage"], args.stage
        order = STAGES[team]
        if target not in order and target not in TERMINAL:
            die(f"unknown stage {target}. Valid: {', '.join(order)}, rejected, skipped")
        if target in order:
            if current in TERMINAL:
                if target != order[0]:
                    die(f"item is {current}. Reopen it to {order[0]} first")
            else:
                step = order.index(target) - order.index(current)
                # Forward one step at a time (outcome stages excepted). Going back is a fix loop.
                outcome = target in ("killed", "closed")
                if step > 1 and not outcome:
                    die(f"cannot jump from {current} to {target}. Next is {order[order.index(current) + 1]}")
        marker = GATES.get((team, target))
        if marker:
            if not args.evidence or not Path(args.evidence).is_file():
                die(f"{target} needs --evidence <file> containing '{marker}'")
            lines = Path(args.evidence).read_text(encoding="utf-8", errors="replace").splitlines()
            if marker not in [ln.strip() for ln in lines]:
                die(f"evidence file has no line '{marker}'")
        if target in HUMAN_ONLY and args.by != "human":
            die(f"{target} is the user's action. Use --by human only after he confirms he did it")
        item["stage"] = target
        item["updated"] = now()
        item["log"].append({"at": now(), "from": current, "to": target, "by": args.by,
                            "evidence": args.evidence, "note": args.note})
        save(data)
    print(f"{args.id}: {current} -> {target}")


def rows(data, team=None, stage=None):
    out = [i for i in data.values()
           if (not team or i["team"] == team) and (not stage or i["stage"] == stage)]
    return sorted(out, key=lambda i: (str(i["fields"].get("deadline") or "9999"), i["id"]))


def line(i):
    f = i["fields"]
    extra = " ".join(f"{k}={f[k]}" for k in ("score", "reward_usd", "deadline") if k in f)
    return f"{i['id']} [{i['team']}/{i['stage']}] {f.get('title')} {extra} {f.get('url', '')}".strip()


def cmd_list(args):
    items = rows(load(), args.team, args.stage)
    if args.json:
        print(json.dumps(items, indent=2, ensure_ascii=False))
    else:
        print("\n".join(line(i) for i in items) or "(empty)")


def cmd_show(args):
    print(json.dumps(get(load(), args.id), indent=2, ensure_ascii=False))


def upcoming(data, days):
    found = []
    for i in rows(data):
        if i["stage"] in TERMINAL or i["stage"] in ("submitted", "won", "lost", "paid", "closed", "killed"):
            continue
        raw = str(i["fields"].get("deadline", ""))[:10]
        try:
            left = (date.fromisoformat(raw) - date.today()).days
        except ValueError:
            continue
        if 0 <= left <= days:
            found.append((left, i))
    return found


def cmd_due(args):
    found = upcoming(load(), args.days)
    print("\n".join(f"{left}d  {line(i)}" for left, i in found) or "(nothing due)")


def cmd_digest(_args):
    data = load()
    counts = {}
    for i in data.values():
        counts.setdefault(i["team"], {}).setdefault(i["stage"], 0)
        counts[i["team"]][i["stage"]] += 1
    for team, stages in sorted(counts.items()):
        print(f"{team}: " + ", ".join(f"{s}={n}" for s, n in sorted(stages.items())))
    print("--- due in 7 days ---")
    cmd_due(argparse.Namespace(days=7))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add"); p.add_argument("--team", choices=TEAMS, required=True)
    p.add_argument("--json", required=True); p.set_defaults(fn=cmd_add)
    p = sub.add_parser("set"); p.add_argument("id"); p.add_argument("--json", required=True)
    p.set_defaults(fn=cmd_set)
    p = sub.add_parser("move"); p.add_argument("id"); p.add_argument("stage")
    p.add_argument("--evidence"); p.add_argument("--by", default="agent", choices=("agent", "human"))
    p.add_argument("--note", default=""); p.set_defaults(fn=cmd_move)
    p = sub.add_parser("list"); p.add_argument("--team", choices=TEAMS); p.add_argument("--stage")
    p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("show"); p.add_argument("id"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("due"); p.add_argument("--days", type=int, default=7); p.set_defaults(fn=cmd_due)
    p = sub.add_parser("digest"); p.set_defaults(fn=cmd_digest)
    p = sub.add_parser("home"); p.set_defaults(fn=lambda _a: print(home()))
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
