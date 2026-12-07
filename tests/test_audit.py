"""Self-contained CLI smoke tests. All study data is synthetic."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/agent-context-audit/scripts/audit.py"


class AuditTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_AUTHOR_NAME="Study", GIT_COMMITTER_NAME="Study",
                        GIT_AUTHOR_EMAIL="smoke@example.invalid",
                        GIT_COMMITTER_EMAIL="smoke@example.invalid")
        self.git("init", "-q", "--template=")
        self.paths = self.save("paths.json", [
            {"path": "AGENTS.md", "role": "eligible"},
            {"path": "usage.md", "role": "protected"},
        ])
        self.doc = self.repo / "AGENTS.md"
        self.product = self.repo / "usage.md"
        self.product.write_bytes(b"Product fixture.\n")
        self.doc.write_bytes("Café\r\nFULL-ONLY\n".encode())
        self.a = self.commit("full")
        self.doc.write_bytes(b"Domain\n")
        self.b = self.commit("domain")
        self.doc.unlink()
        self.c = self.commit("minimal")

    def git(self, *args, data=None):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], env=self.env, input=data)

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD").decode().strip()

    def save(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def cli(self, *args, error=None):
        cmd = [sys.executable, str(SCRIPT), *map(str, args)]
        result = subprocess.run(cmd, capture_output=True, text=True, env=self.env)
        if error:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)
            self.assertEqual(result.stdout, "")
            return
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_frozen_inventory_and_condition_boundary(self):
        self.doc.write_bytes(b"untracked user overlay")
        inventory = self.cli("inventory", self.repo, self.paths, self.a)
        self.assertEqual(inventory[0]["bytes"], len("Café\r\nFULL-ONLY\n".encode()))
        report = self.cli("conditions", self.repo, self.paths, self.a, self.b, self.c)
        self.assertEqual(report["differences_from_A"], {"B": ["AGENTS.md"], "C": ["AGENTS.md"]})
        self.product.write_bytes(b"changed product fixture")
        bad = self.commit("alter protected file")
        self.cli("conditions", self.repo, self.paths, self.a, self.b, bad, error="usage.md")

    def test_non_utf8_filename_preserved_in_condition_comparison(self):
        def revision(base, blob):
            entries = self.git("ls-tree", "-z", base)
            oid = self.git("hash-object", "-w", "--stdin", data=blob).strip()
            entry = b"100644 blob " + oid + b"\tasset-\xff.bin\0"
            tree = self.git("mktree", "-z", data=entries + entry).decode().strip()
            return self.git("commit-tree", tree, "-m", "fixture").decode().strip()

        full, domain, minimal = [revision(base, b"original") for base in (self.a, self.b, self.c)]
        self.cli("conditions", self.repo, self.paths, full, domain, minimal)
        changed = revision(self.c, b"changed")
        self.cli("conditions", self.repo, self.paths, full, domain, changed, error="asset-")

    def test_condition_rejects_mode_new_path_and_symlink(self):
        self.doc.write_bytes(b"regular file")
        self.doc.chmod(0o755)
        self.git("add", "AGENTS.md")
        self.git("update-index", "--chmod=+x", "AGENTS.md")
        self.git("commit", "-qm", "mode")
        rev = self.git("rev-parse", "HEAD").decode().strip()
        self.cli("conditions", self.repo, self.paths, self.a, self.b, rev, error="ordinary text")
        self.doc.unlink()
        self.doc.symlink_to("usage.md")
        rev = self.commit("symlink")
        self.cli("conditions", self.repo, self.paths, self.a, self.b, rev, error="ordinary text")
        self.doc.unlink()
        (self.repo / "new.txt").write_text("stray")
        rev = self.commit("extra")
        self.cli("conditions", self.repo, self.paths, self.a, self.b, rev, error="new.txt")

    def test_registration_detects_content_names_and_symlinks(self):
        freeze = self.root / "freeze"
        freeze.mkdir()
        rubric = freeze / "rubric.txt"
        rubric.write_text("behavioral probe")
        old = self.cli("seal", freeze)
        rubric.write_text("amended probe")
        self.assertNotEqual(old["sha256"], self.cli("seal", freeze)["sha256"])
        rubric.write_text("behavioral probe")
        self.assertEqual(old, self.cli("seal", freeze))
        rubric.rename(freeze / "moved")
        self.assertNotEqual(old["sha256"], self.cli("seal", freeze)["sha256"])
        (freeze / "external").symlink_to(self.product)
        self.cli("seal", freeze, error="symlink")

    @unittest.skipUnless(os.name == "posix", "requires POSIX execute permissions")
    def test_registration_detects_probe_permission_changes(self):
        freeze = self.root / "freeze"
        freeze.mkdir()
        probe = freeze / "probe"
        probe.write_text("synthetic probe")
        probe.chmod(0o755)
        registered = self.cli("seal", freeze)
        probe.chmod(0o644)
        resealed = self.cli("seal", freeze)
        self.assertEqual(registered["files"], resealed["files"])
        self.assertNotEqual(registered["sha256"], resealed["sha256"])
        probe.chmod(0o755)
        self.assertEqual(registered, self.cli("seal", freeze))

    def test_rejects_ambiguous_trace_and_grade_json(self):
        runs = self.cli("schedule", 5, "task")
        plan = self.save("plan.json", runs)
        traces = self.save("traces.json", {r["id"]: [] for r in runs})
        first_id = json.dumps(runs[0]["id"])
        traces.write_text("{" + first_id + ": []," + traces.read_text()[1:])
        self.cli("exposures", self.repo, self.paths, self.a, self.b, self.c,
                 plan, traces, error="duplicate JSON key")
        grades = self.save("grades.json", [dict(id=r["id"], status="scored", score=2) for r in runs])
        grades.write_text(grades.read_text().replace('"score": 2', '"score": 2, "score": 5', 1))
        self.cli("scores", plan, grades, "--maximum", 10, "--delta", 2, "--floor", 0,
                 error="duplicate JSON key")

    def test_registration_rejects_unreadable_subdirectory(self):
        freeze = self.root / "freeze"
        probes = freeze / "probes"
        probes.mkdir(parents=True)
        (freeze / "rubric.txt").write_text("visible")
        (probes / "critical.txt").write_text("must be sealed")
        probes.chmod(0)
        self.addCleanup(probes.chmod, 0o700)
        if os.access(probes, os.R_OK):
            self.skipTest("current user can read mode-000 directories")
        self.cli("seal", freeze, error="probes")

    @unittest.skipUnless(shutil.which("sh") and shutil.which("python3"), "requires the documented shell")
    def test_registration_recipe_requires_successful_preflight(self):
        skill = SCRIPT.parents[1]
        protocol = (skill / "references/experiment.md").read_text(encoding="utf-8")
        recipe = next(block.split("```", 1)[0] for block in protocol.split("```sh\n")[1:]
                      if block.startswith('python3 "$skill/scripts/audit.py" conditions'))
        freeze = self.root / "freeze"
        freeze.mkdir()
        shutil.copyfile(self.paths, freeze / "paths.json")
        env = dict(self.env, skill=str(skill), repo=str(self.repo), a=self.a, b=self.b, c=self.c,
                   seed="137")
        self.product.write_text("changed protected content")
        bad = self.commit("change protected path")

        def register(**overrides):
            return subprocess.run(["sh", "-c", recipe], cwd=self.root, env={**env, **overrides},
                                  capture_output=True, text=True)

        receipt = self.root / "registration.json"
        for overrides, diagnostic in [({"c": bad}, "usage.md"), ({"seed": "bad"}, "seed")]:
            result = register(**overrides)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(diagnostic, result.stderr)
            self.assertFalse(receipt.exists())
        result = register()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(json.loads(receipt.read_text())["files"]),
                         {"paths.json", "trees.json", "plan.json"})

    def test_disposable_registered_trial(self):
        runs = self.cli("schedule", 137, "consumer", "contributor")
        self.assertEqual(runs, self.cli("schedule", 137, "consumer", "contributor"))
        self.assertNotEqual(runs, self.cli("schedule", 138, "consumer", "contributor"))
        self.assertEqual(len({r["id"] for r in runs}), 18)
        plan = self.save("plan.json", runs)
        traces = {}
        grades = []
        for run in runs:
            label = run["condition"]
            events = []
            if label == "A":
                # Include a partial, multibyte-offset read with repeated deliveries.
                events = [dict(kind="injected", path="AGENTS.md", start=0, text="Café"),
                          dict(kind="opened", path="AGENTS.md", start=7, text="FULL")]
            if label == "B":
                events = [dict(kind="invoked", path="AGENTS.md", start=0, text="Domain")]
            traces[run["id"]] = events
            synthetic = {"A": 8, "B": 5, "C": 4}[label] if run["task"] == "consumer" else 0
            grades.append(dict(id=run["id"], status="scored", score=synthetic))
        trace_file = self.save("traces.json", traces)
        exp_args = ("exposures", self.repo, self.paths, self.a, self.b, self.c, plan, trace_file)
        evidence = self.cli(*exp_args)
        self.assertEqual(evidence["never_opened"], ["usage.md"])
        self.assertEqual(evidence["never_delivered"], ["usage.md"])
        self.assertEqual(evidence["documents"]["AGENTS.md"],
                         dict(injected=6, invoked=6, opened=6, bytes_delivered=90))
        for run in runs:
            expected = {"A": (5, 0, 4), "B": (0, 6, 0), "C": (0, 0, 0)}[run["condition"]]
            costs = evidence["run_bytes"][run["id"]]
            self.assertEqual((costs["injected"], costs["invoked"], costs["opened"]), expected)
        b_run = next(r["id"] for r in runs if r["condition"] == "B")
        traces[b_run][0]["text"] = "FULL"
        self.save("traces.json", traces)
        self.cli(*exp_args, error="differ from condition")
        grade_file = self.save("grades.json", list(reversed(grades)))
        score_args = ("scores", plan, grade_file, "--maximum", 10, "--delta", 2, "--floor", 0)
        scorecard = self.cli(*score_args)
        self.assertEqual(scorecard["consumer"]["decision"], "A")
        self.assertEqual(scorecard["contributor"]["decision"], "inconclusive-floor")
        self.assertEqual(scorecard["consumer"]["medians"], dict(A=8, B=5, C=4))
        for grade in grades:
            if grade["id"] == b_run:
                grade.update(status="invalid")
                grade.pop("score")
        self.save("grades.json", grades)
        task = next(r["task"] for r in runs if r["id"] == b_run)
        self.assertEqual(self.cli(*score_args)[task]["decision"], "inconclusive-invalid")
        self.save("grades.json", grades[:-1])
        self.cli(*score_args, error="run IDs")

    def test_fractional_median_margin(self):
        plan = self.cli("schedule", 71, "task")
        planfile = self.save("plan.json", plan)
        for longer, decision in [(8.1, "B"), (8.099999999999998, "C")]:
            with self.subTest(longer=longer):
                grades = [dict(id=r["id"], status="scored",
                               score=7.9 if r["condition"] == "C" else longer) for r in plan]
                result = self.cli("scores", planfile, self.save("grades.json", grades),
                                  "--maximum", 10, "--delta", 0.2, "--floor", 0)
                self.assertEqual(result["task"]["decision"], decision)

    def test_unreportable_decimal_cannot_change_the_decision(self):
        runs = self.cli("schedule", 25, "task")
        plan = self.save("plan.json", runs)
        grades = self.save("grades.json", [
            dict(id=r["id"], status="scored", score=4.1 if r["condition"] == "C" else 4.85)
            for r in runs
        ])
        args = ("scores", plan, grades, "--maximum", 10, "--floor", 0, "--delta")
        self.cli(*args, "0.750000000000000001", error="precision")
        grades.write_text(grades.read_text().replace("4.85", "4.84999999999999999"))
        self.cli(*args, "0.75", error="precision")

    def test_median_pruning_and_invalid_data(self):
        plan = self.cli("schedule", 777, "task")
        planfile = self.save("plan.json", plan)
        grades = [dict(id=r["id"], status="scored", score={"A": 7, "B": 7, "C": 5}[r["condition"]])
                  for r in plan]
        first = next(i for i, r in enumerate(plan) if r["condition"] == "A")
        grades[first]["score"] = 10
        out = self.save("grades.json", grades)
        args = ("scores", planfile, out, "--maximum", 10, "--delta", 2, "--floor", 0)
        self.assertEqual(self.cli(*args)["task"]["decision"], "B")
        for grade in grades:
            grade["score"] = 6
        self.save("grades.json", grades)
        self.assertEqual(self.cli(*args)["task"]["decision"], "C")
        grades[0]["status"] = "ineligible"
        self.save("grades.json", grades)
        self.cli(*args, error="score zero")
        grades[0]["score"] = 0
        self.save("grades.json", grades)
        self.assertEqual(self.cli(*args)["task"]["decision"], "C")
        plan[1]["replicate"] = plan[0]["replicate"]
        plan[1]["condition"] = plan[0]["condition"]
        self.save("plan.json", plan)
        self.cli(*args, error="triplicates")


if __name__ == "__main__":
    unittest.main()
