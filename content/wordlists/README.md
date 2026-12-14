# Wordlists

`A1.csv` is the A1 vocabulary list the level check uses. It is built only from
sources whose terms allow free commercial use, so books and the app can be sold
without asking anyone for permission. It replaces the Cambridge YLE Movers list,
which is © UCLES and not licensed for reuse.

Do not copy words from Cambridge YLE lists (or any other list not named below)
into these files.

## Files

| File | What it is |
|---|---|
| `A1.csv` | The list. Generated, do not edit by hand. |
| `sources/cefrj-vocabulary-profile-1.5.csv` | CEFR-J Wordlist 1.5, unchanged copy. The A1 rows are used. |
| `us-english.csv` | British words and spellings the level check rejects (or warns about) because the series uses American English, with the American word to use. Our own list; edit by hand. |
| `sources/project-additions.csv` | Our own child-friendly topic words (animals, toys, school things, story words) that CEFR-J puts above A1 or leaves out. Edit this file to add or remove words. |

Rebuild after changing a source:

```
python content/scripts/build_wordlist.py          # rewrite A1.csv
python content/scripts/build_wordlist.py --check  # exit 1 if A1.csv is out of date
```

## Columns of A1.csv

| Column | Meaning |
|---|---|
| `word` | A spelling the level check accepts, e.g. `colour` |
| `pos` | Part of speech, using CEFR-J's labels (`noun`, `verb`, `be-verb`, ...) |
| `base_form` | The headword the spelling belongs to. US/UK variants share one, e.g. `colour` → `color` |
| `source` | `cefrj-1.5` or `project` |
| `note` | For `project` words: where CEFR-J places the word, if at all |

The list holds headwords only. Inflected forms (`went`, `children`, `bigger`) are
handled by the level check, which reduces each word to its base form before lookup.

## Sources and licences

### CEFR-J Wordlist 1.5 (used)

- Copyright: Tono Laboratory, Tokyo University of Foreign Studies (TUFS).
- Terms, as published with the dataset by Open Language Profiles
  (<https://github.com/openlanguageprofiles/olp-en-cefrj>, README "Terms of use"):
  > CEFR-J vocabulary and grammar profile datasets can be used for research and
  > commercial purposes with no charge, provided that you cite the dataset properly.
  > The copyright belongs to Tono Laboratory at TUFS (Tokyo University of Foreign
  > Studies). Neither CEFR-J nor Open Language Profiles is responsible or liable for
  > any inaccuracies in the dataset or any damage resulting from using the dataset.
- Our copy is the file from that repository, commit `d4e45b7` (2020-03-25).
- **Attribution (required).** Wherever the app or books credit their sources
  (e.g. an About or Credits page), include:
  > Vocabulary levels based on the CEFR-J Wordlist Version 1.5, compiled by
  > Yukio Tono, Tokyo University of Foreign Studies. http://www.cefr-j.org/

Not used: the Octanove C1/C2 profile in the same repository. It is CC BY-SA 4.0
(share-alike) and covers levels we don't need.

### Project additions (used)

Written for this project and owned by the project. No outside terms.

### Dolch sight words (not used)

Dropped. The list was first published in 1936 (*The Elementary School Journal*)
and in a 1948 book. Whether US copyright was renewed is unclear, so it can't be
called public domain with confidence. It also adds nothing: its words are common
function words that CEFR-J A1 already covers.

## Using the list

- Branding: describe books as "CEFR A1" or "aligned to CEFR A1". Don't say
  "Cambridge", "YLE" or "Movers" on the product.
- CEFR-J was built for Japanese school learners of all ages, so a few A1 words are
  adult-oriented (`credit card`, `CD player`). That's fine for a ceiling list: the
  level check only asks whether a word is allowed, not whether a book should use it.
