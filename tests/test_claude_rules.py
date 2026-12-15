"""CLAUDE.md keeps a one-line stub for every section moved to .claude/rules/
(2026-12-15). Each stub must point at an existing rule file that carries the
full section under the same heading, and each rule file must be path-scoped."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUB = re.compile(r"^(#{2,3} .+)\n\n→ rule file `(\.claude/rules/[\w-]+\.md)`", re.M)


class ClaudeRulesTest(unittest.TestCase):
    def test_every_stub_resolves(self):
        text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        stubs = STUB.findall(text)
        self.assertGreater(len(stubs), 10)
        for heading, rel in stubs:
            rule = ROOT / rel
            self.assertTrue(rule.is_file(), rel)
            self.assertIn("\n" + heading + "\n", rule.read_text(encoding="utf-8"), f"{heading} not in {rel}")

    def test_rule_files_are_path_scoped(self):
        for rule in (ROOT / ".claude/rules").glob("*.md"):
            head = rule.read_text(encoding="utf-8").split("\n", 3)
            self.assertEqual(head[0], "---", rule.name)
            self.assertEqual(head[1], "paths:", rule.name)


if __name__ == "__main__":
    unittest.main()
