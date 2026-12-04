#!/usr/bin/env python3
"""Hackathon registry upkeep. Stdlib only.

Usage:
  echo '<json or jsonl>' | registry.py upsert
  registry.py expire
  registry.py list [--zone Z1] [--active]
  registry.py get <id>
  registry.py stage <id> <STAGE> [--owner]     (--owner: the owner asked for this move)
"""
import contextlib
import json
import os
import re
import sys
from datetime import datetime, timezone

# The runtime folder is wherever these scripts were installed, so the same files work on the
# host and inside the Docker sandbox (mounted at /teams-data/hackathon).
ROOT = os.environ.get("HACKATHON_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REG = os.path.join(ROOT, "data", "registry.jsonl")
ARCHIVE = os.path.join(ROOT, "data", "archive.jsonl")
ACTIVE_STAGES = {"JOINED", "IDEATING", "IDEA_APPROVED", "BUILDING", "TESTING",
                 "RECORDING", "WRITING", "FINAL_REVIEW", "READY_TO_SUBMIT", "SUBMITTED"}
FACT_KEYS = ("deadline", "prize_usd_total", "prize_count", "registrants",
             "judging_criteria", "requirements", "tracks", "eligibility_ok")


def now():
    return datetime.now(timezone.utc)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")


def norm_url(u):
    u = (u or "").strip().lower()
    u = re.sub(r"^https?://(www\.)?", "", u)
    return u.split("?")[0].split("#")[0].rstrip("/")


def parse_dt(s):
    if not s:
        return None
    s = str(s).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):     # a bare date lasts the whole day
        s += "T23:59:59"
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def load(path=REG):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def save(rows, path=REG):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


@contextlib.contextmanager
def locked():
    """One writer at a time: parallel sub-agents share this file."""
    os.makedirs(os.path.dirname(REG), exist_ok=True)
    with open(os.path.join(os.path.dirname(REG), ".lock"), "a+") as fh:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX)
        except ImportError:  # Windows: no advisory lock
            pass
        yield


def name_key(r):
    return slug(f"{r.get('platform') or ''}-{r.get('name') or ''}")


def find(rows, item):
    u = norm_url(item.get("url"))
    key = item.get("id")
    for i, r in enumerate(rows):
        if key and r.get("id") == key:
            return i
        if u and norm_url(r.get("url")) == u:
            return i
    for i, r in enumerate(rows):   # by name only when a url is missing: new editions get new urls
        if name_key(item) and name_key(r) == name_key(item) and not (u and r.get("url")):
            return i
    return -1


def upsert(items):
    rows = load()
    today = now().date().isoformat()
    new = upd = 0
    for it in items:
        i = find(rows, it)
        if i < 0:
            if not it.get("id"):
                base, n = name_key(it), 2
                it["id"] = base
                while base and any(r.get("id") == it["id"] for r in rows):
                    it["id"], n = f"{base}-{n}", n + 1
            if not it["id"] or not it.get("url"):
                print(f"skipped item without name/platform/url: {it}", file=sys.stderr)
                continue
            it.setdefault("first_seen", today)
            it["last_checked"] = today
            it.setdefault("stage", "DISCOVERED")
            rows.append(it)
            new += 1
        else:
            old = rows[i]
            facts_changed = any(k in it and it[k] != old.get(k) for k in FACT_KEYS)
            locked = {"id", "first_seen"} | ({"url"} if old.get("url") else set())
            merged = {**old, **{k: v for k, v in it.items() if v is not None and k not in locked}}
            merged["first_seen"] = old.get("first_seen", today)
            merged["last_checked"] = today
            if facts_changed:
                merged["facts_changed"] = True
            rows[i] = merged
            upd += 1
    save(rows)
    print(json.dumps({"new": new, "updated": upd, "total": len(rows)}))


def expire():
    rows = load()
    keep, gone = [], []
    t = now()
    for r in rows:
        d = parse_dt(r.get("deadline"))
        if d and d < t and r.get("stage") not in ACTIVE_STAGES:
            gone.append(r)
        else:
            keep.append(r)
    if gone:
        arch = load(ARCHIVE) + gone
        save(arch, ARCHIVE)
    save(keep)
    print(json.dumps({"expired": len(gone), "remaining": len(keep)}))


PIPELINE = ["DISCOVERED", "SCORED", "PANEL_G1", "JOINED", "IDEATING", "IDEA_APPROVED", "BUILDING",
            "TESTING", "RECORDING", "WRITING", "FINAL_REVIEW", "READY_TO_SUBMIT", "SUBMITTED", "RESULT"]
SIDE_EXITS = {"SKIPPED", "WATCH", "ABANDONED"}
LOOPS = {("TESTING", "BUILDING"): "test", ("IDEA_APPROVED", "IDEATING"): "idea",
         ("PANEL_G1", "SCORED"): None, ("FINAL_REVIEW", "BUILDING"): "final",
         ("FINAL_REVIEW", "WRITING"): "final", ("FINAL_REVIEW", "RECORDING"): "final"}
# target stage -> (evidence file in hx/<id>/, regex it must match)
GATES = {
    "JOINED": ("g1-verdict.md", r"VERDICT:\s*(JOIN|JOIN_EXPOSURE)\b(?!\s*/)"),
    "IDEA_APPROVED": ("g2-verdict.md", r"VERDICT:\s*APPROVE\b(?!\s*/)"),
    "RECORDING": ("test-report.md", r"VERDICT:\s*PASS\b(?!\s*/)"),
    "WRITING": ("video/demo.mp4", None),
    "FINAL_REVIEW": ("submission.md", None),
    "READY_TO_SUBMIT": ("g3-verdict.md", r"VERDICT:\s*SHIP\b(?!\s*/)"),
}
OWNER_ONLY = {"IDEATING": "the owner confirms registration", "SUBMITTED": "the owner submits"}
OWNER_OVERRIDES = {"JOINED", "IDEA_APPROVED"}          # the owner may overrule the Panel, never the Tester


def gate_error(folder, current, target, owner):
    if target in SIDE_EXITS:
        return None
    if target not in PIPELINE:
        return f"unknown stage {target}"
    if target in OWNER_ONLY and not owner:
        return f"{target} needs --owner: {OWNER_ONLY[target]}"
    overriding = owner and target in OWNER_OVERRIDES
    if (current, target) in LOOPS or (current in SIDE_EXITS and owner):
        return None
    step = PIPELINE.index(target) - PIPELINE.index(current if current in PIPELINE else "DISCOVERED")
    if step != 1 and not (overriding and step > 0):
        return f"cannot move {current} -> {target}"
    if target in GATES and not overriding:
        name, rx = GATES[target]
        path = os.path.join(folder, name)
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            return f"{target} needs {name}"
        if rx:
            with open(path, encoding="utf-8", errors="replace") as f:
                if not re.search(rx, f.read()):
                    return f"{target} needs a passing verdict in {name}"
    return None


def set_stage(hid, target, owner):
    rows = load()
    row = next((r for r in rows if r.get("id") == hid), None)
    if not row or not re.fullmatch(r"[a-z0-9-]+", hid):
        sys.exit(f"unknown hackathon {hid}")
    folder = os.path.join(ROOT, "hx", hid)
    current = row.get("stage") or "DISCOVERED"
    why = gate_error(folder, current, target, owner)
    if why:
        sys.exit(f"refused: {why}")
    os.makedirs(folder, exist_ok=True)
    state_path = os.path.join(folder, "state.json")
    state = {"id": hid, "loops": {"idea": 0, "test": 0, "final": 0}, "notes": []}
    if os.path.exists(state_path):
        with open(state_path, encoding="utf-8") as f:
            state.update(json.load(f))
    loop = LOOPS.get((current, target))
    if loop:
        state["loops"][loop] = state["loops"].get(loop, 0) + 1
        # a loop invalidates the verdict that triggered it
        for stale in {"test": ["test-report.md"], "final": ["g3-verdict.md"], "idea": ["g2-verdict.md"]}[loop]:
            old = os.path.join(folder, stale)
            if os.path.exists(old):
                os.replace(old, f"{old}.loop{state['loops'][loop]}")
    row["stage"] = target
    state.update(stage=target, updated=now().isoformat(timespec="seconds"), deadline=row.get("deadline"))
    save(rows)
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
    print(json.dumps({"id": hid, "stage": target, "loops": state["loops"]}))


def read_stdin_items():
    raw = sys.stdin.read().strip()
    if not raw:
        return []
    try:
        data = json.loads(raw)
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        return [json.loads(l) for l in raw.splitlines() if l.strip()]


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd = argv[0]
    if cmd == "upsert":
        items = read_stdin_items()
        with locked():
            upsert(items)
    elif cmd == "expire":
        with locked():
            expire()
    elif cmd == "stage" and len(argv) >= 3:
        with locked():
            set_stage(argv[1], argv[2].upper(), "--owner" in argv)
    elif cmd == "list":
        rows = load()
        if "--zone" in argv:
            z = argv[argv.index("--zone") + 1]
            rows = [r for r in rows if r.get("zone") == z]
        if "--active" in argv:
            rows = [r for r in rows if r.get("stage") in ACTIVE_STAGES]
        rows.sort(key=lambda r: -(r.get("priority") or 0))
        for r in rows:
            v = {k: "-" if r.get(k) is None else str(r[k]) for k in ("zone", "win_score", "priority", "stage", "deadline")}
            print(f"{v['zone']:4} {v['win_score']:>5} {v['priority']:>6}  {v['stage']:15} {r['id']}  {v['deadline']}")
    elif cmd == "get":
        rows = load()
        hit = [r for r in rows if r.get("id") == argv[1]]
        print(json.dumps(hit[0] if hit else None, indent=2, ensure_ascii=False))
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
