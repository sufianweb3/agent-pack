"""Behaviour tests for the pack scripts. Run: python3 -m pytest tests"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def home(tmp_path):
    """A runtime copy of the pack, the way it is installed."""
    d = tmp_path / "ht"
    for part in ("scripts", "config", "templates"):
        shutil.copytree(ROOT / part, d / part)
    (d / "data").mkdir()
    (d / "data" / "registry.jsonl").write_text("")
    (d / "data" / "history.jsonl").write_text("")
    return d


def sh(home, script, *args, stdin=None, ok=True):
    env = {k: v for k, v in os.environ.items() if k not in ("HACKATHON_ROOT", "HERMES_HOME")}
    p = subprocess.run([sys.executable, str(home / "scripts" / script), *args], input=stdin,
                       capture_output=True, text=True, env=env)
    if ok:
        assert p.returncode == 0, p.stderr + p.stdout
    return p


def rows(home):
    return {r["id"]: r for r in (json.loads(l) for l in (home / "data" / "registry.jsonl").read_text().splitlines() if l)}


def item(**kw):
    base = {"name": "Alpha", "platform": "DoraHacks", "url": "https://x.io/alpha",
            "deadline": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
            "prize_usd_total": 20000, "prize_count": 5, "format": "online", "eligibility_ok": True,
            "fit": 0.9, "criteria_fit": 0.9, "build_days_needed": 5, "expected_submissions": 25}
    base.update(kw)
    return base


def add(home, *items):
    sh(home, "registry.py", "upsert", stdin=json.dumps(list(items)))


# ---------------------------------------------------------------- registry
def test_root_is_found_from_the_script_location(home):
    add(home, item())
    assert "dorahacks-alpha" in rows(home)


def test_parallel_upserts_lose_nothing(home):
    env = {k: v for k, v in os.environ.items() if k != "HACKATHON_ROOT"}
    procs = []
    for i in range(24):
        p = subprocess.Popen([sys.executable, str(home / "scripts" / "registry.py"), "upsert"],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, env=env)
        p.stdin.write(json.dumps(item(name=f"H{i}", url=f"https://x.io/{i}")))
        procs.append(p)
    for p in procs:
        p.stdin.close()
    for p in procs:
        assert p.wait(60) == 0, p.stderr.read()
    assert len(rows(home)) == 24


def test_date_only_deadline_lasts_the_whole_day(home):
    add(home, item(deadline=datetime.now(timezone.utc).date().isoformat()))
    sh(home, "registry.py", "expire")
    assert "dorahacks-alpha" in rows(home)


def test_new_edition_is_a_new_entry(home):
    add(home, item(url="https://x.io/2025"))
    add(home, item(url="https://x.io/2026"))
    assert len(rows(home)) == 2


def test_list_copes_with_missing_scores(home):
    add(home, item(deadline=None))
    r = rows(home)["dorahacks-alpha"]
    r.update(win_score=None, priority=None, zone=None)
    (home / "data" / "registry.jsonl").write_text(json.dumps(r) + "\n")
    sh(home, "registry.py", "list")


# ---------------------------------------------------------------- scoring
def score(home, **kw):
    add(home, item(**kw))
    sh(home, "score.py")
    return rows(home)["dorahacks-alpha"]


def test_winnable_event_is_zone_1(home):
    assert score(home)["zone"] == "Z1"


@pytest.mark.parametrize("subs,best", [(100, "Z2"), (2000, "Z3")])
def test_crowding_caps_the_zone_even_with_perfect_fit(home, subs, best):
    assert score(home, expected_submissions=subs, fit=1, criteria_fit=1, bounty_stack=3)["zone"] == best


def test_unknown_prize_pool_is_not_skipped(home):
    r = score(home, prize_usd_total=None)
    assert r["zone"] != "SKIP" and r["pool_unknown"] is True


def test_known_small_pool_is_skipped(home):
    assert score(home, prize_usd_total=200)["zone"] == "SKIP"


@pytest.mark.parametrize("host,sponsors,exposure", [
    ("Lawson Labs", [], False), ("Tiny DAO", ["Solana", "AWS"], False), ("ETHGlobal", [], True)])
def test_exposure_comes_from_the_host_only(home, host, sponsors, exposure):
    assert score(home, host=host, sponsors=sponsors)["exposure"] is exposure


def test_active_build_is_never_rezoned_to_skip(home):
    soon = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    add(home, item(deadline=soon, stage="BUILDING", zone="Z1"))
    sh(home, "score.py")
    assert rows(home)["dorahacks-alpha"]["zone"] == "Z1"


# ---------------------------------------------------------------- stage gates
def move(home, stage, *flags, ok=True):
    return sh(home, "registry.py", "stage", "dorahacks-alpha", stage, *flags, ok=ok)


def at(home, stage):
    add(home, item(stage=stage))
    d = home / "hx" / "dorahacks-alpha"
    d.mkdir(parents=True)
    return d


def test_stages_cannot_be_skipped(home):
    at(home, "BUILDING")
    assert move(home, "WRITING", ok=False).returncode != 0


@pytest.mark.parametrize("stage,target,name,good,bad", [
    ("TESTING", "RECORDING", "test-report.md", "**VERDICT: PASS**", "**VERDICT: PASS / FAIL**"),
    ("FINAL_REVIEW", "READY_TO_SUBMIT", "g3-verdict.md", "VERDICT: SHIP", "VERDICT: FIX"),
    ("PANEL_G1", "JOINED", "g1-verdict.md", "VERDICT: JOIN_EXPOSURE", "VERDICT: WATCH"),
])
def test_gate_needs_the_verdict(home, stage, target, name, good, bad):
    d = at(home, stage)
    assert move(home, target, ok=False).returncode != 0
    (d / name).write_text(bad)
    assert move(home, target, ok=False).returncode != 0
    (d / name).write_text(good)
    move(home, target)
    assert rows(home)["dorahacks-alpha"]["stage"] == target
    assert json.loads((d / "state.json").read_text())["stage"] == target


def test_owner_can_override_the_panel_but_not_the_tester(home):
    at(home, "SCORED")
    move(home, "JOINED", "--owner")
    r = rows(home)["dorahacks-alpha"]
    assert r["stage"] == "JOINED"
    d = home / "hx" / "dorahacks-alpha"
    r["stage"] = "TESTING"
    (home / "data" / "registry.jsonl").write_text(json.dumps(r) + "\n")
    (d / "test-report.md").write_text("VERDICT: FAIL")
    assert move(home, "RECORDING", "--owner", ok=False).returncode != 0


def test_only_the_owner_marks_submitted(home):
    at(home, "READY_TO_SUBMIT")
    assert move(home, "SUBMITTED", ok=False).returncode != 0
    move(home, "SUBMITTED", "--owner")


def test_loops_back_are_counted(home):
    d = at(home, "TESTING")
    move(home, "BUILDING")
    assert json.loads((d / "state.json").read_text())["loops"]["test"] == 1


# ---------------------------------------------------------------- panel tally
def seats(home, mode, *data):
    d = at(home, "IDEATING") / "panel" / mode
    d.mkdir(parents=True)
    for i, s in enumerate(data):
        (d / f"seat{i}.json").write_text(json.dumps({"seat": f"s{i}", **s}))
    return home / "hx" / "dorahacks-alpha"


CRIT = ["technical_execution", "innovation", "impact_usefulness", "sponsor_tech_usage", "presentation_demo"]


def ideas(a, b):
    return {"ideas": {"1": {c: a for c in CRIT}, "2": {c: b for c in CRIT}}}


def test_g2_picks_the_best_idea(home):
    d = seats(home, "g2", ideas(6, 9), ideas(7, 8), ideas(6, 8))
    sh(home, "panel_tally.py", "dorahacks-alpha", "g2")
    assert "VERDICT: APPROVE idea 2" in (d / "g2-verdict.md").read_text()


def test_g2_one_very_low_score_blocks(home):
    d = seats(home, "g2", ideas(5, 10), ideas(5, 10), ideas(5, 3))
    sh(home, "panel_tally.py", "dorahacks-alpha", "g2")
    assert "VERDICT: REVISE" in (d / "g2-verdict.md").read_text()


def test_panel_needs_three_seats(home):
    seats(home, "g2", ideas(9, 9))
    assert sh(home, "panel_tally.py", "dorahacks-alpha", "g2", ok=False).returncode != 0


def test_g3_any_must_item_means_fix(home):
    d = seats(home, "g3", {"must": [], "should": ["polish"]}, {"must": ["video too long"]}, {"must": []})
    sh(home, "panel_tally.py", "dorahacks-alpha", "g3")
    text = (d / "g3-verdict.md").read_text()
    assert "VERDICT: FIX" in text and "video too long" in text


@pytest.mark.parametrize("votes,zone,verdict", [
    (["JOIN", "JOIN", "SKIP"], "Z1", "JOIN"), (["JOIN", "JOIN", "WATCH"], "Z2", "WATCH"),
    (["JOIN", "JOIN", "JOIN"], "Z2", "JOIN"), (["SKIP", "SKIP", "JOIN"], "Z1", "SKIP")])
def test_g1_voting_rules(home, votes, zone, verdict):
    d = seats(home, "g1", *[{"vote": v} for v in votes])
    r = rows(home)["dorahacks-alpha"]
    r["zone"] = zone
    (home / "data" / "registry.jsonl").write_text(json.dumps(r) + "\n")
    sh(home, "panel_tally.py", "dorahacks-alpha", "g1")
    assert (d / "g1-verdict.md").read_text().splitlines()[0] == f"VERDICT: {verdict}"


# ---------------------------------------------------------------- video
def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                          "default=nw=1:nk=1", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg missing")
@pytest.mark.parametrize("video_s,audio_s", [(2, 5), (5, 2)])
def test_render_cuts_neither_narration_nor_video(home, tmp_path, video_s, audio_s):
    v, a, out = tmp_path / "v.webm", tmp_path / "a.mp3", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=blue:s=320x240:d={video_s}",
                    "-c:v", "libvpx", str(v)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"sine=d={audio_s}", str(a)], check=True)
    sh(home, "record_demo.py", "--render", "--video", str(v), "--audio", str(a), "--out", str(out))
    assert abs(duration(out) - max(video_s, audio_s)) < 0.6


# ---------------------------------------------------------------- install
def install(tmp_path, config="terminal:\n  backend: docker\n"):
    hh = tmp_path / ".hermes"
    hh.mkdir(exist_ok=True)
    if not (hh / "config.yaml").exists():
        (hh / "config.yaml").write_text(config)
    env = {**os.environ, "HERMES_HOME": str(hh)}
    p = subprocess.run(["bash", str(ROOT / "install.sh"), "--no-cron"], capture_output=True, text=True, env=env)
    assert p.returncode == 0, p.stderr + p.stdout
    return hh


def test_install_copies_real_files(tmp_path):
    hh = install(tmp_path)
    skills = hh / "skills" / "hackathon"
    assert len(list(skills.glob("*/SKILL.md"))) == 10
    assert not any(p.is_symlink() for p in skills.rglob("*"))
    assert (hh / "hackathon-team" / "scripts" / "score.py").exists()
    cfg = yaml.safe_load((hh / "config.yaml").read_text())
    assert cfg["terminal"]["docker_volumes"] == [f"{hh / 'hackathon-team'}:/teams-data/hackathon"]


def test_reinstall_keeps_your_data_and_settings(tmp_path):
    hh = install(tmp_path)
    rt = hh / "hackathon-team"
    (rt / "data" / "registry.jsonl").write_text('{"id":"mine"}\n')
    (rt / "data" / "portfolio.md").write_text("mine")
    (rt / "config" / "hackathon.yaml").write_text("mine: true\n")
    install(tmp_path)
    assert (rt / "data" / "registry.jsonl").read_text() == '{"id":"mine"}\n'
    assert (rt / "data" / "portfolio.md").read_text() == "mine"
    assert (rt / "config" / "hackathon.yaml").read_text() == "mine: true\n"
    assert (rt / "config" / "hackathon.yaml.new").exists()
    assert len(yaml.safe_load((hh / "config.yaml").read_text())["terminal"]["docker_volumes"]) == 1


def test_skills_only_use_supported_delegation(tmp_path):
    text = "".join(p.read_text() for p in (ROOT / "skills").rglob("*.md"))
    assert "toolsets=" not in text
    assert "logged-in X" not in text
