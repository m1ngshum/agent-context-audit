import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "agent-context-audit" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from discover import candidate_reason


class DiscoveryTests(unittest.TestCase):
    def test_discovers_hidden_and_legacy_rules_without_classifying_them_as_redundant(self):
        for path in (".cursorrules", ".cursor/rules/api.mdc", ".github/instructions/api.yml",
                     ".codex/rules/command.rules", "nested/AGENTS.md", "design/v1.adoc",
                     "tests/fixtures/skills/reader/example.bin", "docs/LICENSE"):
            with self.subTest(path=path):
                self.assertIsNotNone(candidate_reason(path))
        self.assertIsNone(candidate_reason("src/core.py"))
