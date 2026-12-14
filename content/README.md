# Content

The single source of truth for all reader content. The app only reads from here.

```
content/
  books/<level>/<id>.yaml   one file per book, e.g. books/A1/L1-B03.yaml
  schema/                   book.schema.yaml (JSON Schema, written in YAML)
  wordlists/                A1.csv vocabulary list and its sources (see wordlists/README.md)
  scripts/                  validate.py, build_wordlist.py (and the level check, coming next)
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

## Book status

`draft` → `level-checked` → `reviewed` → `published`. Only Nick sets `reviewed` or `published`.

## Changing the schema

Any change to `schema/book.schema.yaml` bumps `schema_version` and must be checked
against both `/content` and `/app` in the same PR.

`L1-B00` is a hand-made example of the format, not one of the pilot books.
