"""Grammar check: flag structures a level doesn't allow.

The rules are in content/grammar/<level>.yaml. Each `not_allowed` item with
`check: auto` has a detector here with the same id. A detector looks at one
sentence parsed by spaCy and returns the words that show the structure.

    from grammar import GrammarCheck
    gc = GrammarCheck("A1")
    gc.issues("Ben has eaten the sandwich.")  # -> [("present-perfect", "has eaten")]

Run this file directly to check sentences from the command line:

    python content/scripts/grammar.py "It will rain." "Dot is wet."

spaCy and its model are pinned in content/requirements.txt so results are the
same everywhere. A parser makes mistakes: if it flags a sentence that is fine,
reword the sentence or fix the detector, and say which in the PR.
"""
import sys
from pathlib import Path

import yaml

CONTENT = Path(__file__).resolve().parent.parent
GRAMMAR_LISTS = {"A1": CONTENT / "grammar" / "A1.yaml"}
SPACY_MODEL = "en_core_web_sm"

_nlp = None


def nlp():
    global _nlp
    if _nlp is None:
        import spacy

        _nlp = spacy.load(SPACY_MODEL, disable=["ner"])
    return _nlp


def _text(tokens) -> str:
    """The words as written: the whole stretch if it is short, else just these tokens."""
    toks = sorted(tokens, key=lambda t: t.i)
    if toks[-1].i - toks[0].i < 6:
        return toks[0].doc[toks[0].i : toks[-1].i + 1].text
    return " ".join(t.text for t in toks)


def _span(tok) -> str:
    """The token and its auxiliaries/negation, e.g. 'has not eaten'."""
    toks = [tok] + [c for c in tok.children if c.dep_ in ("aux", "auxpass", "neg")]
    return _text(toks)


def _has_quotes(doc) -> bool:
    return any(t.text in ('"', "“", "”") or t.tag_ in ("``", "''") for t in doc)


def _aux(tok, lemma: str):
    return [c for c in tok.children if c.dep_ in ("aux", "auxpass") and c.lemma_.lower() == lemma]


# ---------------------------------------------------------------------------
# Detectors: one per `check: auto` id in the grammar list.
# Each takes a parsed sentence and yields matched text.
# ---------------------------------------------------------------------------
def past_negative_question(doc):
    for t in doc:
        if t.lower_ in ("did", "didn't") and t.dep_ == "aux":
            yield _span(t.head)


def present_perfect(doc):
    for t in doc:
        for a in _aux(t, "have"):
            if a.tag_ != "VBD" and (t.tag_ == "VBN" or _aux(t, "be")):
                yield _span(t)


def past_perfect(doc):
    for t in doc:
        for a in _aux(t, "have"):
            if a.tag_ == "VBD" and t.tag_ in ("VBN", "VBG"):
                yield _span(t)


def past_continuous(doc):
    for t in doc:
        if t.tag_ == "VBG" and any(a.tag_ == "VBD" for a in _aux(t, "be")):
            yield _span(t)


def future(doc):
    for t in doc:
        if t.tag_ == "MD" and t.lower_ in ("will", "'ll", "wo", "won't", "ll"):
            yield _span(t.head) if t.head is not t else t.text
        if t.lower_ == "going" and any(c.dep_ == "xcomp" and any(a.lower_ == "to" for a in c.children) for c in t.children):
            yield _text([t] + [c for c in t.children if c.dep_ == "xcomp"])
        if t.lower_ == "gonna":
            yield t.text


def _state_adjective(verb, state_adjectives: set[str]) -> bool:
    """'The door is closed.': be + a participle on the list, with no 'by' agent and no other auxiliary."""
    auxes = [c for c in verb.children if c.dep_ in ("aux", "auxpass")]
    return (
        verb.lower_ in state_adjectives
        and len(auxes) == 1
        and auxes[0].lemma_.lower() == "be"
        and not any(c.dep_ == "agent" for c in verb.children)
    )


def passive(doc, state_adjectives=frozenset()):
    seen = set()
    for t in doc:
        if t.dep_ in ("auxpass", "nsubjpass", "csubjpass") and t.head.i not in seen:
            seen.add(t.head.i)
            if not _state_adjective(t.head, state_adjectives):
                yield _span(t.head)


def state_participles(doc, state_adjectives=frozenset()):
    """Allowed, but noted for the reviewer: check the sentence describes a state."""
    seen = set()
    for t in doc:
        if t.dep_ in ("auxpass", "nsubjpass", "csubjpass") and t.head.i not in seen:
            seen.add(t.head.i)
            if _state_adjective(t.head, state_adjectives):
                yield _span(t.head)


OTHER_MODALS = {"could", "should", "must", "may", "might", "would", "shall", "ought", "'d", "couldn't",
                "shouldn't", "mustn't", "wouldn't", "shan't", "mightn't"}


def other_modals(doc):
    for t in doc:
        if t.tag_ == "MD" and t.lower_ in OTHER_MODALS:
            yield _span(t.head) if t.head is not t else t.text
        # have to / has to / had to / need to + verb
        if t.lemma_.lower() in ("have", "need") and t.pos_ in ("VERB", "AUX"):
            for c in t.children:
                if c.dep_ == "xcomp" and c.tag_ == "VB" and any(a.lower_ == "to" for a in c.children):
                    yield _text([t, c])


def conditionals(doc):
    for t in doc:
        if t.lower_ in ("if", "unless"):
            yield t.text


def relative_clauses(doc):
    for t in doc:
        if t.dep_ == "relcl":
            yield _text(t.subtree)


def noun_participles(doc):
    for t in doc:
        if t.dep_ == "acl" and t.tag_ in ("VBG", "VBN"):
            yield _text(t.subtree)
        # "Running home, Kim fell."  A participle clause with no subject and no conjunction.
        if t.dep_ == "advcl" and t.tag_ in ("VBG", "VBN") and not any(
            c.dep_ in ("nsubj", "nsubjpass", "mark", "aux", "auxpass") or c.tag_ in ("WRB", "IN") for c in t.children
        ):
            yield _text(t.subtree)


SAY_VERBS = {"say", "tell", "explain", "report", "answer", "reply", "shout", "ask"}


def that_clause(doc):
    for t in doc:
        if t.lower_ == "that" and t.dep_ == "mark" and t.head.dep_ == "ccomp":
            yield _text([t.head.head, t, t.head])
    if not _has_quotes(doc):
        # Reported speech without 'that': "Kim says Dot is hungry."
        for t in doc:
            if t.dep_ == "ccomp" and t.head.lemma_.lower() in SAY_VERBS and not any(
                c.lower_ == "that" and c.dep_ == "mark" for c in t.children
            ) and any(
                c.dep_ in ("nsubj", "nsubjpass", "expl") for c in t.children
            ):
                yield _text([t.head, t])


def indirect_question(doc):
    for t in doc:
        if t.tag_ in ("WRB", "WP", "WDT", "WP$") or (t.lower_ in ("if", "whether") and t.dep_ == "mark"):
            clause = t.head
            if clause.dep_ in ("ccomp", "xcomp") and clause.head.pos_ in ("VERB", "AUX") and not _has_quotes(doc):
                yield _text([clause.head, t, clause])
            elif clause.dep_ == "xcomp" and any(a.lower_ == "to" for a in clause.children):
                yield _text([t, clause])  # "what to do"


def more_most(doc):
    for t in doc:
        if t.lower_ in ("more", "most") and t.dep_ == "advmod" and t.head.tag_ in ("JJ", "RB", "JJR", "JJS", "RBR", "RBS"):
            yield _text([t, t.head])
        if t.lower_ == "as" and t.dep_ == "advmod" and t.head.tag_ in ("JJ", "RB"):
            yield _text([t, t.head])


def make_let(doc):
    for t in doc:
        lemma = t.lemma_.lower()
        if lemma in ("make", "let", "have", "help") and t.pos_ == "VERB":
            for c in t.children:
                if c.dep_ in ("ccomp", "xcomp") and c.tag_ == "VB":
                    subj = [s for s in c.children if s.dep_ == "nsubj"]
                    if lemma == "let" and subj and subj[0].lower_ in ("'s", "us"):
                        continue  # Let's / Let us
                    if lemma == "help" and not subj:
                        continue  # help + verb with no object
                    if subj or any(o.dep_ == "dobj" for o in t.children):
                        yield _text([t] + subj + [c])
        if lemma in ("tell", "ask", "order") and t.pos_ == "VERB":
            for c in t.children:
                if c.dep_ in ("xcomp", "ccomp") and any(a.lower_ == "to" and a.dep_ == "aux" for a in c.children):
                    yield _text([t, c])


REFLEXIVES = {"myself", "yourself", "himself", "herself", "itself", "ourselves", "yourselves", "themselves", "oneself"}


def reflexive(doc):
    for t in doc:
        if t.lower_ in REFLEXIVES:
            yield t.text
        if t.lower_ == "each" and t.i + 1 < len(doc) and doc[t.i + 1].lower_ == "other":
            yield "each other"


def used_to(doc):
    for t in doc:
        nxt = doc[t.i + 1] if t.i + 1 < len(doc) else None
        if t.lower_ == "used" and nxt is not None and nxt.lower_ == "to" and t.dep_ != "acomp":
            yield _text([t, nxt])
        if t.lower_ == "able" and nxt is not None and nxt.lower_ == "to":
            yield "able to"


DETECTORS = {
    "past-negative-question": past_negative_question,
    "present-perfect": present_perfect,
    "past-continuous": past_continuous,
    "past-perfect": past_perfect,
    "future": future,
    "passive": passive,
    "other-modals": other_modals,
    "conditionals": conditionals,
    "relative-clauses": relative_clauses,
    "noun-participles": noun_participles,
    "that-clause": that_clause,
    "indirect-question": indirect_question,
    "more-most": more_most,
    "make-let": make_let,
    "reflexive": reflexive,
    "used-to": used_to,
}


class GrammarCheck:
    def __init__(self, level: str):
        data = yaml.safe_load(GRAMMAR_LISTS[level].read_text(encoding="utf-8"))
        self.items = {item["id"]: item for item in data["not_allowed"] if item.get("check") == "auto"}
        passive_item = next((i for i in data["not_allowed"] if i["id"] == "passive"), {})
        self.state_adjectives = frozenset(w.lower() for w in passive_item.get("state_adjectives", []))
        missing = set(self.items) - set(DETECTORS)
        if missing:
            raise SystemExit(f"grammar list {level}: no detector for {sorted(missing)} in grammar.py")

    def name(self, rule_id: str) -> str:
        return self.items[rule_id]["name"]

    def _doc(self, sentence: str):
        return nlp()(sentence.replace("’", "'").replace("‘", "'"))

    def notes(self, sentence: str) -> list[str]:
        """Allowed structures a reviewer should still look at (they don't fail the book)."""
        doc = self._doc(sentence)
        return [
            f"'{m}' is allowed as a state (like an adjective); check it isn't an action done by someone"
            for m in state_participles(doc, self.state_adjectives)
        ]

    def issues(self, sentence: str) -> list[tuple[str, str]]:
        """(rule id, matched words) for each disallowed structure in one sentence."""
        doc = self._doc(sentence)
        found: list[tuple[str, str]] = []
        for rule_id in self.items:
            detector = DETECTORS[rule_id]
            matches = detector(doc, self.state_adjectives) if detector is passive else detector(doc)
            for match in matches:
                if (rule_id, match) not in found:
                    found.append((rule_id, match))
        return found


def main(argv: list[str]) -> int:
    gc = GrammarCheck("A1")
    bad = 0
    for sentence in argv:
        issues = gc.issues(sentence)
        bad += bool(issues)
        print(("FAIL " if issues else "ok   ") + sentence)
        for rule_id, match in issues:
            print(f"     {rule_id}: '{match}' ({gc.name(rule_id)})")
        for note in gc.notes(sentence):
            print(f"     note: {note}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
