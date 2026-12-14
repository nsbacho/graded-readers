#!/usr/bin/env python3
"""Validate book files against the book schema.

Usage:
    python content/scripts/validate.py                  # every book in content/books
    python content/scripts/validate.py path/to/book.yaml ...

Checks the JSON Schema, plus a few structural rules a schema can't express
(file name, folder, page numbering, cross-references). Language checks
(wordlist, sentence length, coverage, repetition) belong to the level check.
Exits 1 if any file fails.
"""
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

CONTENT = Path(__file__).resolve().parent.parent
SCHEMA = yaml.safe_load((CONTENT / "schema" / "book.schema.yaml").read_text())
VALIDATOR = Draft202012Validator(SCHEMA)


def structural_errors(path: Path, book: dict) -> list[str]:
    errors = []
    if path.stem != book["id"]:
        errors.append(f"file name {path.name} does not match id {book['id']}")
    if path.parent.name != book["level"]:
        errors.append(f"file is in folder {path.parent.name}/ but level is {book['level']}")

    numbers = [p["page"] for p in book["pages"]]
    if numbers != list(range(1, len(numbers) + 1)):
        errors.append(f"pages must be numbered 1..{len(numbers)} in order, got {numbers}")
    if book["stats"]["pages"] != len(numbers):
        errors.append(f"stats.pages is {book['stats']['pages']} but the book has {len(numbers)} pages")

    targets = {t["word"] for t in book["target_words"]}
    for p in book["pages"]:
        expected_id = f"{book['id']}-p{p['page']:02d}"
        if p["image"]["id"] != expected_id:
            errors.append(f"page {p['page']}: image id should be {expected_id}")
        for word in p["vocab"]:
            if word not in targets:
                errors.append(f"page {p['page']}: vocab tag '{word}' is not a target word")

    for t in book["target_words"]:
        tagged = sorted(p["page"] for p in book["pages"] if t["word"] in p["vocab"])
        if sorted(t["pages"]) != tagged:
            errors.append(f"target word '{t['word']}': pages {t['pages']} don't match pages tagged with it {tagged}")
    glossed = [g["word"] for g in book["glossed_words"]]
    for word in sorted(set(glossed) & targets):
        errors.append(f"'{word}' is both a target word and a glossed word; use one list")
    for word in sorted({w for w in glossed if glossed.count(w) > 1}):
        errors.append(f"glossed word '{word}' is listed more than once")
    return errors


def validate(path: Path) -> list[str]:
    try:
        book = yaml.safe_load(path.read_text())
    except yaml.YAMLError as e:
        return [f"not valid YAML: {e}"]
    schema_errors = sorted(VALIDATOR.iter_errors(book), key=lambda e: list(e.path))
    if schema_errors:
        return [f"{'/'.join(map(str, e.path)) or '(root)'}: {e.message}" for e in schema_errors]
    return structural_errors(path, book)


def main(argv: list[str]) -> int:
    paths = [Path(a) for a in argv] or sorted((CONTENT / "books").glob("*/*.yaml"))
    if not paths:
        print("no book files found")
        return 1
    failed = 0
    for path in paths:
        errors = validate(path)
        if errors:
            failed += 1
            print(f"FAIL {path}")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"ok   {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
