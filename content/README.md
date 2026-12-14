# Content

The single source of truth for all reader content. The app only reads from here.

```
content/
  books/<level>/<id>.yaml   one file per book, e.g. books/A1/L1-B03.yaml
  schema/                   book.schema.yaml (JSON Schema, written in YAML)
  wordlists/                A1.csv vocabulary list and its sources (see wordlists/README.md)
  grammar/                  A1.yaml grammar list and its source (see grammar/README.md)
  scripts/                  validate.py, level_check.py, grammar.py, build_wordlist.py
  tests/                    tests for the scripts
```

## Validate books

```
pip install -r content/requirements.txt
python content/scripts/validate.py            # all books
python content/scripts/validate.py <file>...  # specific files
```

This checks each file against the schema, plus file name = `id`, folder = `level`,
pages numbered 1..n, `stats.pages`, image IDs (`<id>-pNN`), and that each target
word's `pages` match the pages whose `vocab` tags it. It exits 1 on any failure.
Language checks (wordlist, sentence length, coverage, 3+ uses of each target word)
are the level check's job.

## Level check

```
python content/scripts/level_check.py                 # all books
python content/scripts/level_check.py <file>...       # specific files
python content/scripts/level_check.py --write <file>  # also fill in stats and status
```

It runs `validate.py` first, then for each book:

- **Off-list words.** Every word is reduced to its base form (`runs` → `run`,
  `went` → `go`, `bigger` → `big`, `don't` → `do` + `not`) and looked up in
  `wordlists/<level>.csv`. Words that aren't there and aren't in the book's
  `allowed_off_list` fail. Allowed entries also cover their inflections (`meow` covers `meows`).
- **Sentence length.** Fails if any sentence is longer than the limit. Reports the
  longest sentence and how many sentences there are of each length.
- **Coverage.** % of running words that are on the list. Allowed words count as
  off-list, except names: allowed entries written with a capital letter (`Kim`) are
  left out of the count, so a book isn't penalised for its characters. Glossed words
  are left out too (see below).
- **Glossed words.** A book may need a few words above its level (`sand` and `dig` in a
  beach story). List them in `glossed_words`, each with a simple definition. They pass the
  off-list check, are left out of coverage like names, and the app shows them in their own
  color with a pop-up. A book may have at most 3. The check fails if a glossed word is
  really on the list (with the same part of speech), or if its `pages` don't match the text,
  and it reports how often each one is used so the reviewer can see them. Don't add a word to
  `wordlists/sources/project-additions.csv` just to raise one book's coverage: gloss it instead.
- **Target words.** Each must be used at least 3 times (any form counts), and each
  page's `vocab` tags must match the pages where target words really appear.
- **Grammar.** Each sentence is parsed with spaCy and checked against the
  `not_allowed` items in `grammar/<level>.yaml` (passives, present perfect, will,
  if-clauses, relative clauses, ...). Each flagged sentence fails, naming the rule and
  the words that matched. Detectors are in `scripts/grammar.py`, one per rule id. To
  try a sentence: `python content/scripts/grammar.py "It will rain."`. A parser can be
  wrong: if it flags a sentence that is fine, reword it or fix the detector, and say
  which in the PR. Idioms, word order and the like are on the PR template checklist.
  Exception: be + a state word listed under the passive rule's `state_adjectives`
  (`The door is closed.`) passes, but prints a `review:` note so the reviewer can
  confirm it describes a state.
- **American English.** The series uses American English. Words and spellings in
  `wordlists/us-english.csv` (`colour`, `grey`, `mum`, ...) fail in sentences and
  target-word definitions, with the American word to use instead. Rows marked `warn`
  (`holiday`, `shop`, ...) only warn, because they are fine in some meanings.
  `has got` / `have got` fails: write `has` / `have` (`Ben has a hat.`).
- **Stats.** `word_count`, `longest_sentence` and `coverage` in the file must match
  the text. `--write` fills them in and moves `status` from `draft` to
  `level-checked` when the book passes (or back to `draft` when it fails). It never
  sets `reviewed` or `published`.

A contraction (`don't`) or hyphenated word (`T-shirt`) counts as one word. Numbers
written as digits count as on-list.

Thresholds for A1 (in `THRESHOLDS` at the top of `level_check.py`):

| Check | A1 limit |
|---|---|
| Longest sentence | 10 words |
| Coverage | at least 98% |
| Uses of each target word | at least 3 |
| Different glossed words | at most 3 |

Base forms come from a small built-in rule set plus a table of irregular forms, so
vocabulary results are the same on every machine. The grammar check needs spaCy
and its `en_core_web_sm` model, both pinned in `requirements.txt`. Suffix rules respect part
of speech: `bigger` → `big` works because `big` is an adjective, but `hammer` is
not read as `ham` + `-er`. The list's own parts of speech matter: CEFR-J A1 has
`try` only as a noun, so `tried` is flagged.

## CI

`.github/workflows/content-check.yml` runs on every PR that touches `content/`:
wordlist up to date, script tests, `validate.py`, then `level_check.py` (which includes the grammar check). Any failure
fails the PR.

## Book status

`draft` → `level-checked` → `reviewed` → `published`. Only Nick sets `reviewed` or `published`.

## Changing the schema

Any change to `schema/book.schema.yaml` bumps `schema_version` and must be checked
against both `/content` and `/app` in the same PR.

`L1-B00` is a hand-made example of the format, not one of the pilot books.
