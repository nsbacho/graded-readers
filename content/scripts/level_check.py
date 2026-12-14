#!/usr/bin/env python3
"""Level check: does a book's language fit its level?

Usage:
    python content/scripts/level_check.py                  # every book in content/books
    python content/scripts/level_check.py path/to/book.yaml ...
    python content/scripts/level_check.py --write ...      # also fill in stats and status

For each book it reports:
  - words not on the level wordlist (after reducing each word to its base form,
    e.g. runs -> run, went -> go, bigger -> big) that aren't in allowed_off_list
  - sentence lengths and the longest sentence
  - coverage: % of running words that are on the wordlist (names and glossed words left out)
  - glossed words (above-level words with a definition): at most MAX_GLOSSED_WORDS per book
  - target words used fewer than MIN_TARGET_USES times
  - page vocab tags that don't match where target words really appear
  - stats in the file that don't match the text
  - grammar the level doesn't allow (content/grammar/<level>.yaml, see grammar.py)

Exits 1 if any book fails. The book must already pass validate.py (it is run first).

--write updates stats (word_count, longest_sentence, coverage) in place, keeping
comments and layout, and moves status draft -> level-checked when the book passes
(or level-checked -> draft when it fails). It never touches reviewed or published.
"""
import argparse
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import validate  # noqa: E402
from grammar import GrammarCheck  # noqa: E402

CONTENT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Thresholds. Change them here; the PR that changes them should say why.
# ---------------------------------------------------------------------------
THRESHOLDS = {
    "A1": {
        "max_sentence_words": 10,  # fail if any sentence is longer
        "min_coverage": 98.0,      # fail if coverage % is lower
        "min_target_uses": 3,      # fail if a target word is used fewer times
        "max_glossed_words": 3,    # fail if a book glosses more different above-level words
    },
}
WORDLISTS = {"A1": CONTENT / "wordlists" / "A1.csv"}
US_ENGLISH = CONTENT / "wordlists" / "us-english.csv"  # British -> American words and spellings
HAVE_GOT_RE = re.compile(r"\b(have|has|had|haven't|hasn't|'ve|'s)\s+(not\s+)?got\b", re.I)


def load_us_english() -> dict[str, dict]:
    with US_ENGLISH.open(newline="", encoding="utf-8") as f:
        return {row["british"].lower(): row for row in csv.DictReader(f)}


def british_words(text: str, uk: dict[str, dict]) -> list[dict]:
    """Rows of us-english.csv for British words in the text (any inflection: colours -> colour)."""
    found = []
    for tok in tokens(text):
        for piece in parts(tok):
            low = piece.lower()
            for base in [low] + [b for b, _ in base_candidates(low)]:
                if base in uk and uk[base] not in found:
                    found.append(uk[base])
                    break
    return found

# ---------------------------------------------------------------------------
# Wordlist
# ---------------------------------------------------------------------------
VERB_POS = {"verb", "be-verb", "do-verb", "have-verb", "modal auxiliary"}
ADJ_POS = {"adjective", "adverb"}


class Wordlist:
    def __init__(self, path: Path):
        self.pos = defaultdict(set)   # lowercase spelling -> set of POS
        self.phrases = set()          # lowercase multi-word entries, e.g. "each other"
        with path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                word = row["word"].strip().lower()
                if " " in word:
                    self.phrases.add(word)
                self.pos[word].add(row["pos"])

    def has(self, word: str, wanted: set[str] | None = None) -> bool:
        tags = self.pos.get(word)
        return bool(tags) and (wanted is None or bool(tags & wanted))


# ---------------------------------------------------------------------------
# Base forms. A small rule-based lemmatizer: no downloads, same result everywhere.
# Suffix rules only accept a base that the wordlist has with a matching part of
# speech (e.g. "bigger" -> "big" only because "big" is an adjective).
# ---------------------------------------------------------------------------
IRREGULAR = {
    # verbs: past / past participle -> base
    "was": "be", "were": "be", "been": "be", "being": "be", "is": "be", "are": "be", "am": "be",
    "had": "have", "has": "have", "did": "do", "done": "do", "does": "do",
    "ate": "eat", "eaten": "eat", "began": "begin", "begun": "begin", "bought": "buy",
    "brought": "bring", "built": "build", "came": "come", "caught": "catch", "chose": "choose",
    "chosen": "choose", "drew": "draw", "drawn": "draw", "drank": "drink", "drunk": "drink",
    "drove": "drive", "driven": "drive", "fell": "fall", "fallen": "fall", "felt": "feel",
    "found": "find", "flew": "fly", "flown": "fly", "forgot": "forget", "forgotten": "forget",
    "gave": "give", "given": "give", "went": "go", "gone": "go", "got": "get", "gotten": "get",
    "grew": "grow", "grown": "grow", "heard": "hear", "held": "hold", "hid": "hide",
    "hidden": "hide", "kept": "keep", "knew": "know", "known": "know", "left": "leave",
    "lent": "lend", "lost": "lose", "made": "make", "meant": "mean", "met": "meet",
    "paid": "pay", "ran": "run", "rang": "ring", "rode": "ride", "ridden": "ride", "rose": "rise",
    "said": "say", "sat": "sit", "saw": "see", "seen": "see", "sold": "sell", "sent": "send",
    "sang": "sing", "sung": "sing", "slept": "sleep", "spoke": "speak", "spoken": "speak",
    "spent": "spend", "stood": "stand", "stole": "steal", "swam": "swim", "swum": "swim",
    "took": "take", "taken": "take", "taught": "teach", "told": "tell", "thought": "think",
    "threw": "throw", "thrown": "throw", "understood": "understand", "woke": "wake",
    "woken": "wake", "wore": "wear", "worn": "wear", "won": "win", "wrote": "write",
    "written": "write", "broke": "break", "broken": "break", "blew": "blow", "blown": "blow",
    "dug": "dig", "fed": "feed", "fought": "fight", "hung": "hang", "led": "lead", "lay": "lie",
    "shook": "shake", "shaken": "shake", "shone": "shine", "shot": "shoot", "slid": "slide",
    "stuck": "stick", "swung": "swing", "tore": "tear", "torn": "tear",
    # nouns: irregular plurals -> singular
    "children": "child", "men": "man", "women": "woman", "people": "person", "feet": "foot",
    "teeth": "tooth", "mice": "mouse", "geese": "goose", "sheep": "sheep", "fish": "fish",
    # adjectives/adverbs: irregular comparatives
    "better": "good", "best": "good", "worse": "bad", "worst": "bad",
    "further": "far", "farther": "far", "furthest": "far", "farthest": "far",
    "less": "little", "least": "little",
}

CONTRACTIONS = {"n't": "not", "'ll": "will", "'ve": "have", "'d": "would", "'re": "are", "'m": "am", "'s": "'s"}
SPECIAL_NEGATIVES = {"can't": ["can", "not"], "won't": ["will", "not"], "shan't": ["shall", "not"], "ain't": ["be", "not"]}

VOWELS = set("aeiou")


def _undouble(stem: str) -> list[str]:
    """big+g+er, run+n+ing: try with the doubled last letter removed."""
    if len(stem) >= 3 and stem[-1] == stem[-2] and stem[-1] not in VOWELS:
        return [stem[:-1]]
    return []


def base_candidates(w: str) -> list[tuple[str, set[str] | None]]:
    """Possible (base, allowed POS) pairs for a lowercase word, most likely first."""
    out: list[tuple[str, set[str] | None]] = [(w, None)]
    if w in IRREGULAR:
        out.append((IRREGULAR[w], None))
    noun_verb = {"noun"} | VERB_POS

    if w.endswith("ies") and len(w) > 4:
        out.append((w[:-3] + "y", noun_verb))
    if w.endswith("ves") and len(w) > 4:
        out += [(w[:-3] + "f", {"noun"}), (w[:-3] + "fe", {"noun"})]
    if w.endswith("es") and len(w) > 3:
        out.append((w[:-2], noun_verb))
    if w.endswith("s") and not w.endswith("ss") and len(w) > 2:
        out.append((w[:-1], noun_verb))

    if w.endswith("ied") and len(w) > 4:
        out.append((w[:-3] + "y", VERB_POS))
    if w.endswith("ed") and len(w) > 3:
        stem = w[:-2]
        out += [(stem, VERB_POS), (stem + "e", VERB_POS)] + [(s, VERB_POS) for s in _undouble(stem)]
        out.append((w[:-1], VERB_POS))  # liked -> like

    if w.endswith("ying") and len(w) > 5:
        out.append((w[:-4] + "ie", VERB_POS))  # lying -> lie
    if w.endswith("ing") and len(w) > 4:
        stem = w[:-3]
        out += [(stem, VERB_POS), (stem + "e", VERB_POS)] + [(s, VERB_POS) for s in _undouble(stem)]

    for suffix in ("est", "er"):
        if w.endswith(suffix) and len(w) > len(suffix) + 2:
            stem = w[: -len(suffix)]
            out += [(stem, ADJ_POS), (stem + "e", ADJ_POS)] + [(s, ADJ_POS) for s in _undouble(stem)]
            if stem.endswith("i"):
                out.append((stem[:-1] + "y", ADJ_POS))  # happier -> happy
    return out


def lookup(word: str, wl: Wordlist) -> str | None:
    """The wordlist base form for a single lowercase word, or None if it isn't on the list."""
    for base, pos in base_candidates(word):
        if wl.has(base, pos):
            return base
    return None


# ---------------------------------------------------------------------------
# Tokenising
# ---------------------------------------------------------------------------
TOKEN_RE = re.compile(r"[A-Za-z]+(?:[-'][A-Za-z]+)*(?:(?<=s)')?|[0-9]+(?:[.,][0-9]+)*")


def tokens(sentence: str) -> list[str]:
    """Running words as written. A contraction (don't) or hyphenated word (T-shirt) is one word."""
    s = sentence.replace("’", "'").replace("‘", "'")
    return TOKEN_RE.findall(s)


def parts(token: str) -> list[str]:
    """Split a written word into the pieces looked up on the list: don't -> do + not."""
    low = token.lower()
    if low in SPECIAL_NEGATIVES:
        return SPECIAL_NEGATIVES[low]
    if low.endswith("n't"):
        return [token[:-3], "not"]
    for c, full in CONTRACTIONS.items():
        if low.endswith(c) and len(low) > len(c):
            return [token[: -len(c)], full]
    if low.endswith("s'"):
        return [token[:-1]]  # plural possessive: dogs' -> dogs
    return [token]


# ---------------------------------------------------------------------------
# Checking a book
# ---------------------------------------------------------------------------
class Allowed:
    """allowed_off_list plus glossed_words, matched case-insensitively and by base form (meow covers meows)."""

    def __init__(self, entries: list[dict], glossed: list[dict] = ()):
        self.words = {e["word"].lower(): e["word"] for e in [*entries, *glossed]}
        # Entries written with a capital letter (Kim, Dot) are names, and glossed words have their own
        # definition in the book: both are left out of coverage.
        self.glossed = {g["word"].lower() for g in glossed}
        self.names = {e["word"].lower() for e in entries if e["word"][:1].isupper()} | self.glossed
        self.used = set()

    def match(self, word: str) -> str | None:
        low = word.lower()
        for base, _ in base_candidates(low):
            if base in self.words:
                self.used.add(base)
                return base
        return None


def word_status(piece: str, wl: Wordlist, allowed: Allowed) -> tuple[str, str]:
    """('on', base) | ('allowed', entry) | ('number', piece) | ('off', piece) for one piece of a word."""
    if piece.replace(",", "").replace(".", "").isdigit():
        return "number", piece
    low = piece.lower()
    # A glossed word wins over the list, so "dig" (verb, glossed) isn't counted as A1 "dig" (noun).
    entry = allowed.match(piece)
    if entry and entry in allowed.glossed:
        return "allowed", entry
    base = lookup(low, wl)
    if base:
        return "on", base
    entry = allowed.match(piece)
    if entry:
        return "allowed", entry
    if "-" in low:  # hyphenated word not on the list as a whole: check each half
        results = [word_status(p, wl, allowed) for p in low.split("-")]
        if all(r[0] != "off" for r in results):
            return ("allowed" if any(r[0] == "allowed" for r in results) else "on"), low
    return "off", piece


def check_book(path: Path, write: bool) -> tuple[bool, list[str]]:
    errors = validate(path)
    if errors:
        return False, ["fails validate.py, fix that first:"] + [f"  {e}" for e in errors]
    book = yaml.safe_load(path.read_text(encoding="utf-8"))
    level = book["level"]
    th = THRESHOLDS[level]
    wl = Wordlist(WORDLISTS[level])
    allowed = Allowed(book["allowed_off_list"], book["glossed_words"])
    targets = {t["word"].lower(): t for t in book["target_words"]}
    glossed = {g["word"].lower(): g for g in book["glossed_words"]}

    lines: list[str] = []
    fail: list[str] = []
    warn: list[str] = []

    off_list: dict[str, set[int]] = defaultdict(set)
    target_pages: dict[str, set[int]] = defaultdict(set)
    target_uses: Counter = Counter()
    glossed_pages: dict[str, set[int]] = defaultdict(set)
    glossed_uses: Counter = Counter()
    sentence_lengths: list[tuple[int, int, str]] = []  # (words, page, sentence)
    running = covered = names = 0

    uk = load_us_english()
    us_fails: list[str] = []
    us_warns: list[str] = []

    def us_check(text: str, where: str) -> None:
        for row in british_words(text, uk):
            msg = f"American English: '{row['british']}' {where}, use '{row['american']}' ({row['note']}): {text}"
            (us_fails if row["level"] == "fail" else us_warns).append(msg)
        for m in HAVE_GOT_RE.finditer(text):
            us_fails.append(f"American English: '{m.group(0)}' {where}, use 'has' / 'have' (e.g. 'Ben has a hat'): {text}")

    for t in [*book["target_words"], *book["glossed_words"]]:
        us_check(t["definition"], f"in the definition of '{t['word']}'")

    grammar = GrammarCheck(level)
    grammar_fails: list[str] = []
    grammar_notes: list[str] = []

    for page in book["pages"]:
        n = page["page"]
        for sentence in page["sentences"]:
            for rule_id, match in grammar.issues(sentence):
                grammar_fails.append(f"grammar: {grammar.name(rule_id)} [{rule_id}] on page {n}: '{match}' in: {sentence}")
            us_check(sentence, f"on page {n}")
            for note in grammar.notes(sentence):
                grammar_notes.append(f"page {n}: {note}. Sentence: {sentence}")
            toks = tokens(sentence)
            sentence_lengths.append((len(toks), n, sentence))
            lowered = [t.lower() for t in toks]
            # Target words written as phrases (e.g. "each other").
            for tw in targets:
                if " " in tw:
                    k = len(tw.split())
                    for i in range(len(lowered) - k + 1):
                        if " ".join(lowered[i : i + k]) == tw:
                            target_uses[tw] += 1
                            target_pages[tw].add(n)
            for tok in toks:
                running += 1
                results = [word_status(p, wl, allowed) for p in parts(tok)]
                kinds = {r[0] for r in results}
                if "off" in kinds:
                    off_list[tok.lower()].add(n)
                elif "allowed" in kinds:
                    if any(r[1] in allowed.names for r in results if r[0] == "allowed"):
                        names += 1
                else:
                    covered += 1
                first = parts(tok)[0].lower()
                for base, _ in base_candidates(first):
                    if base in targets:
                        target_uses[base] += 1
                        target_pages[base].add(n)
                        break
                    if base in glossed:
                        glossed_uses[base] += 1
                        glossed_pages[base].add(n)
                        break

    counted = running - names
    coverage = round(100 * covered / counted, 1) if counted else 100.0
    longest = max(sentence_lengths)[0] if sentence_lengths else 0

    # --- off-list words
    if off_list:
        fail.append(f"{len(off_list)} word(s) not on the {level} list and not in allowed_off_list:")
        for w, pages in sorted(off_list.items()):
            fail.append(f"    {w}  (page {', '.join(map(str, sorted(pages)))})")

    # --- sentence length
    too_long = [s for s in sentence_lengths if s[0] > th["max_sentence_words"]]
    for words, n, s in too_long:
        fail.append(f"sentence over {th['max_sentence_words']} words ({words}) on page {n}: {s}")

    # --- grammar and American English
    fail += grammar_fails + us_fails
    warn += us_warns

    # --- coverage
    if coverage < th["min_coverage"]:
        fail.append(f"coverage {coverage}% is below {th['min_coverage']}%")

    # --- target words
    for tw, t in targets.items():
        uses = target_uses[tw]
        if uses < th["min_target_uses"]:
            fail.append(f"target word '{t['word']}' used {uses} time(s), needs {th['min_target_uses']}")
        tagged = {p["page"] for p in book["pages"] if t["word"] in p["vocab"]}
        found = target_pages[tw]
        if tagged - found:
            fail.append(f"target word '{t['word']}' is tagged on page(s) {sorted(tagged - found)} but isn't in the text there")
        if found - tagged:
            fail.append(f"target word '{t['word']}' appears on page(s) {sorted(found - tagged)} without a vocab tag")

    # --- glossed words
    if len(glossed) > th["max_glossed_words"]:
        fail.append(f"{len(glossed)} glossed words, the limit is {th['max_glossed_words']}")
    for gw, g in glossed.items():
        found = glossed_pages[gw]
        if not found:
            fail.append(f"glossed word '{g['word']}' is not used in the book")
        elif set(g["pages"]) != found:
            fail.append(f"glossed word '{g['word']}': pages {sorted(g['pages'])} don't match where it appears {sorted(found)}")
        if wl.has(gw, {g["pos"]}):  # same spelling with another part of speech is fine (A1 has "dig" only as a noun)
            fail.append(f"glossed word '{g['word']}' ({g['pos']}) is on the {level} list; make it a target word or leave it plain")

    # --- allowed list hygiene (warnings only)
    for low, word in allowed.words.items():
        if low in allowed.glossed:
            continue
        if low not in allowed.used:
            warn.append(f"allowed_off_list '{word}' is not used in the book")
        elif lookup(low, wl):
            warn.append(f"allowed_off_list '{word}' is on the {level} list already; the entry isn't needed")

    # --- stats
    stats = {"word_count": running, "longest_sentence": longest, "coverage": coverage}
    passed = not fail
    stale = {k: v for k, v in stats.items() if book["stats"][k] != v}
    new_status = book["status"]
    if book["status"] == "draft" and passed:
        new_status = "level-checked"
    elif book["status"] == "level-checked" and not passed:
        new_status = "draft"
    if write:
        if stale or new_status != book["status"]:
            write_back(path, stats, new_status)
            lines.append(f"wrote stats {stats}" + (f", status {book['status']} -> {new_status}" if new_status != book["status"] else ""))
    else:
        for k, v in stale.items():
            fail.append(f"stats.{k} is {book['stats'][k]} but the text gives {v} (run with --write)")
        if not passed and book["status"] == "level-checked":
            fail.append("status is level-checked but the book fails the level check")
        passed = not fail

    # --- report
    lines.append(
        f"words {running}, pages {len(book['pages'])}, longest sentence {longest} words "
        f"(limit {th['max_sentence_words']}), coverage {coverage}% (min {th['min_coverage']}%)"
    )
    words, n, s = max(sentence_lengths)
    lines.append(f"longest: page {n}: {s}")
    dist = Counter(min(w, 12) for w, _, _ in sentence_lengths)
    lines.append("sentence lengths: " + ", ".join(f"{k if k < 12 else '12+'}w x{v}" for k, v in sorted(dist.items())))
    if targets:
        lines.append("target words: " + ", ".join(f"{t['word']} x{target_uses[tw]}" for tw, t in targets.items()))
    if glossed:
        total = sum(glossed_uses.values())
        lines.append(
            f"glossed words ({len(glossed)} of max {th['max_glossed_words']}, left out of coverage): "
            + ", ".join(f"{g['word']} x{glossed_uses[gw]}" for gw, g in glossed.items())
            + f" = {total} of {running} words"
        )
    lines.append(f"grammar: {len(grammar_fails)} problem(s)" if grammar_fails else "grammar: ok")
    lines += [f"FAIL: {f}" if not f.startswith("    ") else f for f in fail]
    lines += [f"warn: {w}" for w in warn]
    lines += [f"review: {r}" for r in grammar_notes]
    return passed, lines


# ---------------------------------------------------------------------------
# Writing stats back without losing comments or layout
# ---------------------------------------------------------------------------
def write_back(path: Path, stats: dict, status: str) -> None:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^stats:[^\n]*\n((?:[ \t]+[^\n]*\n|[ \t]*\n)*)", text, re.M)
    if not m:
        raise SystemExit(f"{path}: can't find the stats block to update")
    block = m.group(1)
    for key, value in stats.items():
        block, count = re.subn(rf"^([ \t]+{key}:)[^\n]*$", rf"\g<1> {value}", block, count=1, flags=re.M)
        if not count:
            raise SystemExit(f"{path}: can't find stats.{key} to update")
    text = text[: m.start(1)] + block + text[m.end(1) :]
    text = re.sub(r"^status:[^\n]*$", f"status: {status}", text, count=1, flags=re.M)
    path.write_text(text, encoding="utf-8")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("books", nargs="*", type=Path)
    ap.add_argument("--write", action="store_true", help="fill in stats and update draft/level-checked status")
    args = ap.parse_args(argv)
    paths = args.books or sorted((CONTENT / "books").glob("*/*.yaml"))
    if not paths:
        print("no book files found")
        return 1
    failed = 0
    for path in paths:
        passed, lines = check_book(path, args.write)
        failed += not passed
        print(f"{'ok  ' if passed else 'FAIL'} {path}")
        for line in lines:
            print(f"  {line}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
