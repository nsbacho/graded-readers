"""Tests for the level check. Run: python -m unittest discover content/tests"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import level_check as lc  # noqa: E402

WL = lc.Wordlist(lc.WORDLISTS["A1"])
EXAMPLE = lc.CONTENT / "books" / "A1" / "L1-B00.yaml"


class BaseForms(unittest.TestCase):
    def test_inflections_reduce_to_list_words(self):
        cases = {
            "runs": "run", "ran": "run", "running": "run", "went": "go", "children": "child",
            "bigger": "big", "biggest": "big", "happier": "happy", "nicer": "nice", "boxes": "box",
            "babies": "baby", "stopped": "stop", "liked": "like", "sits": "sit", "watches": "watch",
        }
        for word, base in cases.items():
            self.assertEqual(lc.lookup(word, WL), base, word)

    def test_suffix_rules_respect_part_of_speech(self):
        # "hammer" must not pass as a comparative of "ham", nor "dinner" of "din".
        self.assertIsNone(lc.lookup("hammer", WL))


class Tokens(unittest.TestCase):
    def test_contractions_and_hyphens_are_one_word(self):
        self.assertEqual(lc.tokens("Don't touch Kim's T-shirt!"), ["Don't", "touch", "Kim's", "T-shirt"])

    def test_contractions_split_for_lookup(self):
        self.assertEqual(lc.parts("can't"), ["can", "not"])
        self.assertEqual(lc.parts("Kim's"), ["Kim", "'s"])
        self.assertEqual(lc.parts("dogs'"), ["dogs"])


class Book(unittest.TestCase):
    def check(self, edit):
        text = edit(EXAMPLE.read_text())
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "A1" / "L1-B00.yaml"
            path.parent.mkdir()
            path.write_text(text)
            return lc.check_book(path, write=False)

    def test_example_book_passes(self):
        passed, lines = lc.check_book(EXAMPLE, write=False)
        self.assertTrue(passed, "\n".join(lines))

    def test_off_list_word_fails(self):
        passed, lines = self.check(lambda t: t.replace("It is a coat.", "It is a giraffe and a wombat."))
        self.assertFalse(passed)
        self.assertTrue(any("wombat" in line for line in lines))
        self.assertFalse(any("giraffe" in line for line in lines))

    def test_allowed_word_passes_in_inflected_form(self):
        passed, lines = self.check(lambda t: t.replace("- Meow!", "- Meow! Meows!"))
        self.assertFalse(any("meows" in line for line in lines), "\n".join(lines))

    def test_long_sentence_fails(self):
        long = "The cat is in the big box, under the bed and the table!"
        passed, lines = self.check(lambda t: t.replace("The cat is in the box, under Mia!", long))
        self.assertFalse(passed)
        self.assertTrue(any("over 10 words" in line for line in lines))

    def test_target_word_used_too_few_times_fails(self):
        passed, lines = self.check(lambda t: t.replace("Is the cat behind the chair?", "Is the cat on the chair?"))
        self.assertTrue(any("'behind' used 2 time(s)" in line for line in lines), "\n".join(lines))
        self.assertTrue(any("tagged on page(s) [6]" in line for line in lines), "\n".join(lines))

    def test_disallowed_grammar_fails(self):
        passed, lines = self.check(lambda t: t.replace("Mia is sad.", "Mia was crying."))
        self.assertFalse(passed)
        self.assertTrue(any("[past-continuous] on page 7" in line for line in lines), "\n".join(lines))

    def test_british_spelling_fails(self):
        passed, lines = self.check(lambda t: t.replace("It is a coat.", "It is a grey coat."))
        self.assertFalse(passed)
        self.assertTrue(any("use 'gray'" in line for line in lines), "\n".join(lines))

    def test_have_got_fails_but_have_passes(self):
        passed, lines = self.check(lambda t: t.replace("This is her cat.", "She has got a cat."))
        self.assertTrue(any("'has got'" in line and "American English" in line for line in lines), "\n".join(lines))
        passed, lines = self.check(lambda t: t.replace("This is her cat.", "She has a cat."))
        self.assertFalse(any("American English" in line for line in lines), "\n".join(lines))

    def test_stale_stats_fail(self):
        passed, lines = self.check(lambda t: t.replace("word_count: 89", "word_count: 90"))
        self.assertFalse(passed)
        self.assertTrue(any("stats.word_count" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
