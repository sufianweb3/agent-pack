import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills" / "teams"

FAKE_HERMES = """#!/bin/sh
echo "$*" >> "$FAKE_LOG"
case "$1 $2" in
  "cron list") grep '^cron create' "$FAKE_LOG" || true ;;
esac
"""


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.home = self.dir / "hermes"
        self.home.mkdir()
        self.data = self.dir / "data"
        bin_dir = self.dir / "bin"
        bin_dir.mkdir()
        (bin_dir / "hermes").write_text(FAKE_HERMES)
        (bin_dir / "hermes").chmod(0o755)
        self.log = self.dir / "hermes.log"
        self.log.touch()
        path = os.pathsep.join([str(bin_dir), str(Path(sys.executable).parent), os.environ["PATH"]])
        self.env = {**os.environ, "PATH": path, "HERMES_HOME": str(self.home), "TEAMS_DATA": str(self.data),
                    "PYTHON": sys.executable, "FAKE_LOG": str(self.log)}

    def tearDown(self):
        self.tmp.cleanup()

    def install(self, *args, ok=True):
        out = subprocess.run(["bash", str(ROOT / "install.sh"), *args], capture_output=True,
                             text=True, env=self.env, cwd=self.dir)
        if ok:
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        return out

    def teams(self):
        d = self.home / "skills" / "teams"
        return sorted(p.name for p in d.iterdir()) if d.is_dir() else []

    def calls(self, prefix):
        return [ln for ln in self.log.read_text().splitlines() if ln.startswith(prefix)]


class Install(Sandbox):
    def test_installs_every_team(self):
        self.install()
        self.assertEqual(self.teams(), ["bounty-hunter-team", "bug-bounty-team", "team-core",
                                        "trading-team", "x-scout-team"])
        self.assertTrue((self.home / "skills/hackathon/hackathon-pm/SKILL.md").is_file())
        self.assertTrue((self.home / "hackathon-team/scripts/registry.py").is_file())
        sentinel = self.home / "profiles/sentinel"
        for desk in ("sentinel-audit-desk", "sentinel-bounty-desk", "sentinel-hermes"):
            self.assertTrue((sentinel / "skills/sentinel" / desk / "SKILL.md").is_file(), desk)
        self.assertEqual([p for p in self.home.rglob("*") if p.is_symlink()], [])
        self.assertTrue((self.data / "xscout/watchlist.md").is_file())
        self.assertEqual(len(self.calls("profile create sentinel")), 1)

    def test_lockdown_stays_in_its_own_profile(self):
        (self.home / "config.yaml").write_text("model: x\n")
        self.install("--no-cron")
        self.assertNotIn("hermes_guard", (self.home / "config.yaml").read_text())
        self.assertIn("hermes_guard", (self.home / "profiles/sentinel/config.yaml").read_text())

    def test_sentinel_profile_is_a_sibling_when_run_from_a_profile(self):
        self.home = self.home / "profiles" / "work"
        self.home.mkdir(parents=True)
        self.env["HERMES_HOME"] = str(self.home)
        self.install("security", "--no-cron")
        self.assertTrue((self.home.parent / "sentinel/skills/sentinel").is_dir())
        self.assertFalse((self.home / "profiles").exists())

    def test_pick_teams_one_at_a_time(self):
        self.install("trading")
        self.assertEqual(self.teams(), ["team-core", "trading-team"])
        self.assertFalse((self.home / "hackathon-team").exists())
        self.assertFalse((self.home / "profiles").exists())
        self.assertEqual(len(self.calls("cron create")), 1)
        self.install("bounty")
        self.assertEqual(self.teams(), ["bounty-hunter-team", "team-core", "trading-team"])

    def test_unknown_team_is_refused(self):
        out = self.install("tradng", ok=False)
        self.assertEqual(out.returncode, 2)
        self.assertEqual(self.teams(), [])

    def test_schedules_are_created_once(self):
        self.install()
        self.install()
        self.assertEqual(len(self.calls("cron create")), 7)

    def test_no_cron(self):
        self.install("--no-cron")
        self.assertEqual(self.calls("cron create"), [])

    def test_docker_volumes_are_added_once(self):
        cfg = self.home / "config.yaml"
        cfg.write_text("terminal:\n  backend: docker\n")
        self.install("--no-cron")
        self.install("--no-cron")
        volumes = yaml.safe_load(cfg.read_text())["terminal"]["docker_volumes"]
        self.assertEqual(sorted(volumes), sorted([f"{self.data}:/teams-data",
                                                  f"{self.home}/hackathon-team:/teams-data/hackathon"]))

    def test_existing_data_volume_is_respected(self):
        cfg = self.home / "config.yaml"
        cfg.write_text("terminal:\n  backend: docker\n  docker_volumes:\n    - /mine:/teams-data\n")
        self.install("trading", "--no-cron")
        self.assertEqual(yaml.safe_load(cfg.read_text())["terminal"]["docker_volumes"], ["/mine:/teams-data"])

    def test_replaced_skills_are_backed_up_and_old_hackathon_team_retired(self):
        old = self.home / "skills/teams/hackathon-team"
        old.mkdir(parents=True)
        (old / "SKILL.md").write_text("old")
        self.install("hackathon", "--no-cron")
        self.assertFalse(old.exists())
        self.assertTrue(list((self.home / "backups").rglob("hackathon-team/SKILL.md")))

    def test_your_data_survives_reinstall(self):
        self.install("--no-cron")
        mine = self.data / "xscout/watchlist.md"
        mine.write_text("mine")
        portfolio = self.home / "hackathon-team/data/portfolio.md"
        portfolio.write_text("mine")
        self.install("--no-cron")
        self.assertEqual((mine.read_text(), portfolio.read_text()), ("mine", "mine"))


class Skills(unittest.TestCase):
    def files(self):
        return [*SKILLS.rglob("*.md"), *(ROOT / "packs/hackathon/skills").rglob("*.md")]

    def names(self):
        found = []
        for base in (SKILLS, ROOT / "packs/hackathon/skills"):
            for md in base.glob("*/SKILL.md"):
                found.append(re.search(r"^name:\s*(\S+)", md.read_text(), re.M).group(1))
        return found

    def test_names_are_unique(self):
        self.assertEqual(len(self.names()), len(set(self.names())))

    def test_every_referenced_team_exists(self):
        known = set(self.names()) | {"sentinel-bounty-desk"}
        for md in SKILLS.rglob("*.md"):
            for ref in re.findall(r"(?<![/\w-])(?:hackathon|bug-bounty|bounty-hunter|trading|x-scout)-(?:team|pm|scout)\b",
                                  md.read_text()):
                self.assertIn(ref, known, md)

    def test_no_unsupported_delegation(self):
        for md in self.files():
            self.assertNotIn("toolsets=", md.read_text(), md)

    def test_pipeline_stages_exist_on_the_board(self):
        sys.path.insert(0, str(SKILLS / "team-core/scripts"))
        import board
        teams = {"bug-bounty-team": "bugbounty", "bounty-hunter-team": "bounty",
                 "trading-team": "trading", "x-scout-team": "xscout"}
        for skill, team in teams.items():
            rows = [ln for ln in (SKILLS / skill / "SKILL.md").read_text().splitlines()
                    if re.match(r"\|\s*\d", ln)]
            self.assertTrue(rows, skill)
            for row in rows:
                for stage in row.strip("|").split("|")[-1].split(","):
                    self.assertIn(stage.strip(), board.STAGES[team], f"{skill}: {row}")

    def test_hackathon_requests_are_delivered_to_its_registry(self):
        self.assertIn("registry.py upsert", (SKILLS / "x-scout-team/SKILL.md").read_text())


class Scripts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, script, *args):
        return subprocess.run([sys.executable, str(SKILLS / script), *args], capture_output=True,
                              text=True, env={**os.environ, "TEAMS_DATA": str(self.dir)})

    def board(self, *args):
        return self.run_script("team-core/scripts/board.py", *args)

    def add(self, url, team="bounty"):
        out = self.board("add", "--team", team, "--json", json.dumps({"title": "T", "url": url}))
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_dedup_ignores_tracking(self):
        a = self.add("https://www.example.com/h/1/?utm_source=x")
        b = self.add("http://example.com/h/1")
        self.assertEqual((a["id"], b["status"]), (b["id"], "updated"))

    def test_stage_order_gate_and_human_submit(self):
        i = self.add("https://example.com/h/2")["id"]
        self.assertNotEqual(self.board("move", i, "solving").returncode, 0)
        for stage in ("qualified", "claimed", "solving"):
            self.assertEqual(self.board("move", i, stage).returncode, 0, stage)
        self.assertNotEqual(self.board("move", i, "reviewed").returncode, 0)
        evidence = self.dir / "review.md"
        evidence.write_text("notes\nVERDICT: PASS\n")
        self.assertEqual(self.board("move", i, "reviewed", "--evidence", str(evidence)).returncode, 0)
        self.board("move", i, "ready")
        self.assertNotEqual(self.board("move", i, "submitted").returncode, 0)
        self.assertEqual(self.board("move", i, "submitted", "--by", "human").returncode, 0)

    def test_hackathons_are_not_on_the_board(self):
        out = self.board("add", "--team", "hackathon", "--json", '{"title":"x"}')
        self.assertNotEqual(out.returncode, 0)

    def test_due_and_digest(self):
        soon = (date.today() + timedelta(days=3)).isoformat()
        self.board("add", "--team", "bounty", "--json", json.dumps({"title": "Soon", "deadline": soon}))
        self.assertIn("Soon", self.board("due").stdout)
        self.assertEqual(self.board("digest").returncode, 0)

    def test_bounty_verdicts(self):
        good = {"title": "g", "reward_usd": 800, "est_hours": 8, "competing_open_prs": 0,
                "repo_merged_90d": 30, "repo_closed_unmerged_90d": 5, "payer_paid_before": True}
        batch = [good, {**good, "title": "c", "competing_open_prs": 40},
                 {**good, "title": "s", "upfront_payment_required": True}]
        path = self.dir / "b.json"
        path.write_text(json.dumps(batch))
        out = self.run_script("bounty-hunter-team/scripts/bounty_score.py", "--input", str(path)).stdout
        self.assertEqual({r["title"]: r["verdict"] for r in json.loads(out)},
                         {"g": "TAKE", "c": "SKIP", "s": "REJECT"})

    def test_paper_verdicts(self):
        def verdict(pnls):
            rows = ["closed_at,symbol,side,notional,pnl_gross,fees,slippage,funding"]
            for i, p in enumerate(pnls):
                day = date(2026, 1, 1) + timedelta(days=i // 5)
                rows.append(f"{day}T{i % 5:02d}:00:00Z,BTC,long,100,{p},0.1,0.1,0")
            path = self.dir / "t.csv"
            path.write_text("\n".join(rows))
            out = self.run_script("trading-team/scripts/paper_report.py", str(path), "--capital", "1000")
            return out.stdout.strip().splitlines()[-1]
        self.assertEqual(verdict([3, -1] * 40), "VERDICT: CANDIDATE")
        self.assertEqual(verdict([3, -1] * 5), "VERDICT: KEEP TESTING")
        self.assertEqual(verdict([-1] * 30), "VERDICT: KILL")


class Sync(unittest.TestCase):
    def sync(self, files):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        pack = Path(d.name) / "pack"
        (pack / "scripts").mkdir(parents=True)
        (pack / "packs/hackathon/data").mkdir(parents=True)
        (pack / "packs/hackathon/data/portfolio.md").write_text("blank")
        (pack / "scripts/sync.sh").write_text((ROOT / "scripts/sync.sh").read_text())
        src = Path(d.name) / "src"
        for name, text in files.items():
            (src / name).parent.mkdir(parents=True, exist_ok=True)
            (src / name).write_text(text)
        git = ["git", "-C", str(src), "-c", "user.email=t@example.com", "-c", "user.name=t"]
        subprocess.run(["git", "init", "-q", "-b", "main", str(src)], check=True)
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "commit", "-qm", "x"], check=True)
        env = {**os.environ, "HACKATHON_REPO": str(src), "SECURITY_REPO": str(src)}
        out = subprocess.run(["bash", str(pack / "scripts/sync.sh")], capture_output=True, text=True, env=env)
        return out, pack

    def test_sync_keeps_the_blank_portfolio(self):
        out, pack = self.sync({"data/portfolio.md": "private details", "install.sh": "",
                               "scripts/install_hermes.py": ""})
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual((pack / "packs/hackathon/data/portfolio.md").read_text(), "blank")
        self.assertIn("hackathon", (pack / "packs/SOURCES").read_text())

    def test_sync_refuses_a_ref_without_the_installers(self):
        out, pack = self.sync({"data/portfolio.md": "old"})
        self.assertNotEqual(out.returncode, 0)
        self.assertEqual(sorted(p.name for p in (pack / "packs/hackathon/data").iterdir()), ["portfolio.md"])
        self.assertFalse((pack / "packs/security").exists())


if __name__ == "__main__":
    unittest.main()
