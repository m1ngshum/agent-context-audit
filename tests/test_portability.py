import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "agent-context-audit"


class PortableInstallTest(unittest.TestCase):
    def test_installed_folder_contains_its_license_references_and_runnable_helpers(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory)
            installed = project / ".agents" / "skills" / SKILL.name
            shutil.copytree(SKILL, installed, ignore=shutil.ignore_patterns("__pycache__"))
            self.assertEqual((ROOT / "LICENSE").read_bytes(), (installed / "LICENSE").read_bytes())
            entry = (installed / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"name: {installed.name}", entry.split("---", 2)[1].splitlines())
            for doc in installed.rglob("*.md"):
                for match in re.finditer(r"\]\(([^\s)]+)\)", doc.read_text(encoding="utf-8")):
                    target = match[1].split("#", 1)[0]
                    if target and "://" not in target:
                        resource = (doc.parent / target).resolve()
                        self.assertIn(installed.resolve(), resource.parents)
                        self.assertTrue(resource.exists(), f"{doc.name} links to {target}")
            env = os.environ.copy()
            env.pop("PYTHONDONTWRITEBYTECODE", None)
            env.pop("PYTHONPYCACHEPREFIX", None)
            for helper in ("discover.py", "audit.py"):
                subprocess.run([sys.executable, str(installed / "scripts" / helper), "--help"],
                               cwd=project, env=env, check=True, stdout=subprocess.DEVNULL)
            self.assertEqual(list(installed.rglob("__pycache__")), [])
