"""Tests for the grammar check. Run: python -m unittest discover content/tests

The examples in content/grammar/A1.yaml are the test cases: every `allowed`
example must pass, and every `not_allowed` example must be flagged by its own rule.
"""
import re
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import grammar  # noqa: E402

GC = grammar.GrammarCheck("A1")
LIST = yaml.safe_load(grammar.GRAMMAR_LISTS["A1"].read_text(encoding="utf-8"))


def sentences(example: str) -> list[str]:
    return [s.strip() for s in re.findall(r"[^.!?]+[.!?]+", example)]


class ListExamples(unittest.TestCase):
    def test_allowed_examples_pass(self):
        for item in LIST["allowed"]:
            for s in sentences(item["example"]):
                with self.subTest(item=item["id"], sentence=s):
                    self.assertEqual(GC.issues(s), [])

    def test_not_allowed_examples_are_flagged_by_their_rule(self):
        for item in LIST["not_allowed"]:
            for s in sentences(item["example"]):
                with self.subTest(item=item["id"], sentence=s):
                    self.assertIn(item["id"], {rule for rule, _ in GC.issues(s)})

    def test_every_auto_rule_has_a_detector(self):
        auto = {i["id"] for i in LIST["not_allowed"] if i.get("check") == "auto"}
        self.assertEqual(auto - set(grammar.DETECTORS), set())


class StateAdjectives(unittest.TestCase):
    def test_state_is_allowed_with_a_note(self):
        self.assertEqual(GC.issues("The door is closed."), [])
        self.assertEqual(len(GC.notes("The door is closed.")), 1)

    def test_passive_with_by_still_fails(self):
        self.assertIn("passive", {r for r, _ in GC.issues("The door is closed by Ben.")})

    def test_other_participles_still_fail(self):
        self.assertIn("passive", {r for r, _ in GC.issues("The hat was taken.")})


class CommonA1Sentences(unittest.TestCase):
    """Everyday A1 sentences the parser must not flag."""

    OK = [
        "I think it is in the garden.", "When Ben is hungry, he eats.", "Kim wants Ben to come.",
        "Let's go to the park!", "Who is that?", "Kim and Ben are sitting under the tree.",
        "Ben has a red hat.", "Dot is the smallest dog.", "Kim is happy because it is sunny.",
        "He was hungry.", "She looked in the box.", "What is Dot doing?", "Ben puts on his coat.",
        "I don't know.", "Ben gets wet.", '"Where is my hat?" says Ben.', "Kim and Ben go to school.",
    ]

    def test_not_flagged(self):
        for s in self.OK:
            with self.subTest(sentence=s):
                self.assertEqual(GC.issues(s), [])


if __name__ == "__main__":
    unittest.main()
