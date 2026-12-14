#!/usr/bin/env python3
"""Build content/wordlists/A1.csv from its sources.

Usage:
    python content/scripts/build_wordlist.py          # rewrite A1.csv
    python content/scripts/build_wordlist.py --check  # exit 1 if A1.csv is out of date

Sources (see content/wordlists/README.md for licences):
    sources/cefrj-vocabulary-profile-1.5.csv  CEFR-J Wordlist 1.5, rows with CEFR = A1
    sources/project-additions.csv             our own child-friendly topic words

Output columns:
    word       a spelling the level check should accept (e.g. "colour")
    pos        part of speech, as CEFR-J labels it
    base_form  the headword it belongs to; spelling variants share one (e.g. "color")
    source     cefrj-1.5 or project
    note       for project words, where CEFR-J places the word (if at all)

The list holds headwords only. Inflected forms (went, children, bigger) are the
level check's job: it should reduce each word to its base form before lookup.
"""
import csv
import io
import sys
from pathlib import Path

WORDLISTS = Path(__file__).resolve().parent.parent / "wordlists"
CEFRJ = WORDLISTS / "sources" / "cefrj-vocabulary-profile-1.5.csv"
ADDITIONS = WORDLISTS / "sources" / "project-additions.csv"
OUTPUT = WORDLISTS / "A1.csv"
FIELDS = ["word", "pos", "base_form", "source", "note"]


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def build() -> list[dict]:
    rows: dict[tuple[str, str], dict] = {}

    for entry in read_csv(CEFRJ):
        if entry["CEFR"] != "A1":
            continue
        # CEFR-J joins spelling variants with "/", e.g. "color/colour", "doctor/Dr./Dr".
        spellings = [s.strip() for s in entry["headword"].split("/") if s.strip()]
        base = spellings[0]
        for word in spellings:
            rows.setdefault((word, entry["pos"]), {
                "word": word, "pos": entry["pos"], "base_form": base,
                "source": "cefrj-1.5", "note": "",
            })

    for entry in read_csv(ADDITIONS):
        key = (entry["word"].strip(), entry["pos"].strip())
        if key in rows:
            sys.exit(f"project-additions.csv: {key} is already in CEFR-J A1, remove it")
        rows[key] = {
            "word": key[0], "pos": key[1], "base_form": key[0],
            "source": "project", "note": entry["note"].strip(),
        }

    return sorted(rows.values(), key=lambda r: (r["base_form"].lower(), r["word"].lower(), r["pos"]))


def render(rows: list[dict]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def main() -> int:
    text = render(build())
    if "--check" in sys.argv[1:]:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != text:
            print(f"{OUTPUT.name} is out of date: run content/scripts/build_wordlist.py")
            return 1
        print(f"{OUTPUT.name} is up to date")
        return 0
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(WORDLISTS.parent.parent)}: {text.count(chr(10)) - 1} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
