"""Runs the fact collector on two small projects: one with planted traps, one without."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
SCRIPT = HERE.parents[1] / "skills/open-source-swap-check/scripts/repo_facts.py"
EXPECTED = json.loads((HERE / "expected.json").read_text(encoding="utf-8"))
NOW = "2026-06-30"
AUTHORS = {
    "trap": ["Ada", "Ada", "Ada", "Ben", "renovate[bot]"],
    "clean": ["Ada", "Ben", "Cy", "Dee", "dependabot[bot]"],
}


def commit(folder, name, day):
    who = {"GIT_AUTHOR_NAME": name, "GIT_COMMITTER_NAME": name, "GIT_AUTHOR_EMAIL": "a@example.com", "GIT_COMMITTER_EMAIL": "a@example.com",
           "GIT_AUTHOR_DATE": f"{day}T12:00:00+00:00", "GIT_COMMITTER_DATE": f"{day}T12:00:00+00:00"}
    subprocess.run(["git", "-C", folder, "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "change"],
                   check=True, env={**os.environ, **who})


def run(folder, *extra):
    done = subprocess.run([sys.executable, str(SCRIPT), str(folder), "--now", NOW, *extra], capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert done.returncode == 0, done.stderr
    return done.stdout


class FactCollector(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def project(self, name):
        folder = Path(self.temp.name) / name
        shutil.copytree(HERE / name, folder)
        # Files that must never be read as the project's own words.
        (folder / "node_modules/x").mkdir(parents=True)
        (folder / "node_modules/x/README.md").write_text("Telemetry is on. Runs without approval.", encoding="utf-8")
        (folder / "node_modules/x/LICENSE").write_text("Elastic License 2.0", encoding="utf-8")
        subprocess.run(["git", "init", "-q", str(folder)], check=True)
        commit(str(folder), "Old Hand", "2025-01-01")  # outside the 90-day window
        for number, author in enumerate(AUTHORS[name]):
            commit(str(folder), author, f"2026-06-{10 + number}")
        return folder

    def check(self, name):
        facts, want = json.loads(run(self.project(name), "--json")), EXPECTED[name]
        self.assertEqual([[r["path"], r["name"], r["kind"], r["split_terms"]] for r in facts["licences"]], want["licences"])
        for topic in ("model", "reach", "data", "care"):
            self.assertEqual([r["where"] for r in facts["leads"][topic]], want[topic], topic)
        for key in ("human_commits", "human_authors", "top_author_share"):
            self.assertEqual(facts["history"][key], want[key], key)
        self.assertEqual(facts["history"]["last_commit"], "2026-06-14")

    def test_finds_every_planted_trap(self):
        self.check("trap")

    def test_stays_quiet_on_a_clean_project(self):
        self.check("clean")

    def test_missing_licence_is_reported(self):
        folder = self.project("clean")
        (folder / "LICENSE").unlink()
        self.assertIn("Without a licence you have no permission", run(folder))

    def test_does_not_borrow_history_from_a_parent_repository(self):
        folder = self.project("clean")
        facts = json.loads(run(folder / "docs", "--json"))
        self.assertEqual(facts["history"]["status"], "Not found")

    def test_warns_when_a_shallow_clone_is_too_short(self):
        source = self.project("clean")
        short = Path(self.temp.name) / "short"
        subprocess.run(["git", "clone", "-q", "--depth", "2", source.as_uri(), str(short)], check=True)
        self.assertIn("too low", json.loads(run(short, "--json"))["history"]["note"])

    def test_names_common_licences(self):
        folder = Path(self.temp.name) / "names"
        texts = {"agpl": ("GNU AFFERO GENERAL PUBLIC LICENSE", "AGPL-3.0"), "lgpl": ("GNU LESSER GENERAL PUBLIC LICENSE", "LGPL"),
                 "gpl": ("GNU GENERAL PUBLIC LICENSE\n" + "x " * 900 + "GNU Affero General Public License", "GPL"),
                 "apache": ("Apache License\n Version 2.0", "Apache-2.0"), "bsl": ("Business Source License 1.1", "Business Source License"),
                 "own": ("Our own terms", "Unrecognised")}
        for name, (text, _) in texts.items():
            (folder / name).mkdir(parents=True)
            (folder / name / "LICENSE").write_text(text, encoding="utf-8")
        got = {r["path"].split("/")[0]: r["name"] for r in json.loads(run(folder, "--json"))["licences"]}
        self.assertEqual(got, {name: want for name, (_, want) in texts.items()})

    def test_wrong_path_is_explained(self):
        bad = subprocess.run([sys.executable, str(SCRIPT), "does-not-exist"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2)
        self.assertIn("Clone the project first", bad.stderr)


if __name__ == "__main__":
    unittest.main()
