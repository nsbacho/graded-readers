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
    def check(self, edit, write=False):
        text = edit(EXAMPLE.read_text())
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "A1" / "L1-B00.yaml"
            path.parent.mkdir()
            path.write_text(text)
            if write:
                lc.check_book(path, write=True)
            return lc.check_book(path, write=False)

    @staticmethod
    def gloss(*entries):
        """Edit that puts the given (word, pos, pages) entries in glossed_words."""
        items = "".join(
            f"  - word: {w}\n    pos: {pos}\n    definition: A test word.\n    pages: {pages}\n" for w, pos, pages in entries
        )
        return lambda t: t.replace("glossed_words: []\n", "glossed_words:\n" + items)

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


    def test_glossed_word_passes_and_is_left_out_of_coverage(self):
        add = self.gloss(("wombat", "noun", "[2]"))
        passed, lines = self.check(lambda t: add(t.replace("No! It is a ball.", "No! It is a wombat.")), write=True)
        self.assertTrue(passed, "\n".join(lines))
        self.assertTrue(any("glossed words (1 of max 3" in line and "wombat x1" in line for line in lines), "\n".join(lines))
        self.assertTrue(any("coverage 98.8%" in line for line in lines), "\n".join(lines))

    def test_glossed_word_pages_must_match_text(self):
        add = self.gloss(("wombat", "noun", "[3]"))
        passed, lines = self.check(lambda t: add(t.replace("No! It is a ball.", "No! It is a wombat.")), write=True)
        self.assertFalse(passed)
        self.assertTrue(any("'wombat': pages [3] don't match where it appears [2]" in line for line in lines), "\n".join(lines))

    def test_too_many_glossed_words_fail(self):
        add = self.gloss(("wombat", "noun", "[2]"), ("koala", "noun", "[2]"), ("emu", "noun", "[2]"), ("dingo", "noun", "[2]"))
        passed, lines = self.check(
            lambda t: add(t.replace("No! It is a ball.", "No! It is a wombat, koala, emu and dingo.")), write=True
        )
        self.assertFalse(passed)
        self.assertTrue(any("4 glossed words, the limit is 3" in line for line in lines), "\n".join(lines))

    def test_glossed_word_on_the_list_fails(self):
        passed, lines = self.check(self.gloss(("ball", "noun", "[2]")), write=True)
        self.assertFalse(passed)
        self.assertTrue(any("glossed word 'ball' (noun) is on the A1 list" in line for line in lines), "\n".join(lines))

    def test_word_cannot_be_target_and_glossed(self):
        passed, lines = self.check(self.gloss(("box", "noun", "[4, 7, 8]")))
        self.assertFalse(passed)
        self.assertTrue(any("'box' is both a target word and a glossed word" in line for line in lines), "\n".join(lines))


if __name__ == "__main__":
    unittest.main()
