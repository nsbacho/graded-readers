# Grammar lists

`A1.yaml` says which grammar an A1 book may use:

- `allowed`: structures books may use.
- `not_allowed`: structures the grammar check flags (`check: auto`) in CI.
- `review`: things a parser can't judge (idioms, word order). They are in the
  review checklist of the PR template.

Each item cites the CEFR-J Grammar Profile item IDs and levels it is based on. Where
we depart from the profile, the item's `note` says why.

## Source and licence

- CEFR-J Grammar Profile, version 20180315. Copyright: Tono Laboratory, Tokyo
  University of Foreign Studies (TUFS).
- Terms, as published with the dataset by Open Language Profiles
  (<https://github.com/openlanguageprofiles/olp-en-cefrj>, README "Terms of use"):
  > CEFR-J vocabulary and grammar profile datasets can be used for research and
  > commercial purposes with no charge, provided that you cite the dataset properly.
  > The copyright belongs to Tono Laboratory at TUFS (Tokyo University of Foreign
  > Studies). Neither CEFR-J nor Open Language Profiles is responsible or liable for
  > any inaccuracies in the dataset or any damage resulting from using the dataset.
- We used the file from that repository, commit `d4e45b7` (2020-03-25). We used only
  its "CEFR-J Level" column. The same file also has an EGP column (Cambridge English
  Grammar Profile), which we don't use.
- **Attribution (required).** Wherever the app or books credit their sources, include:
  > Grammar levels based on the CEFR-J Grammar Profile, compiled by Yukio Tono,
  > Tokyo University of Foreign Studies. http://www.cefr-j.org/

## Note: adult A1 lists allow more (for reference only, not rules)

Our list is stricter than A1 syllabuses written for adult learners, because our
readers are young children reading alone. For comparison, TrackTest's adult A1
grammar list (<https://tracktest.eu/english-grammar-cef-level-requirements/>, checked
2026-12-14) also includes these items, which `A1.yaml` leaves out:

| Adult A1 item | Our A1 list |
|---|---|
| Future with `will` and `going to` | not allowed |
| Zero conditional (`If you heat ice, it melts.`) | not allowed |
| `could`, `must`/`mustn't`, `need`/`needn't`, `shall` | not allowed (only `can`) |
| Present perfect with `ever`/`never`, `already`/`yet`, `since`/`for` | not allowed |
| Past simple questions and negatives (`Did...?`, `didn't`) | not allowed |
| Question tags (`It's sunny, isn't it?`) | not listed, so not allowed |
| Comparatives and superlatives with `more`/`most` | not allowed (only `-er`/`-est`) |

If we ever make readers for older learners or adults, this is where to start.
Nick decided on 2026-12-14 to keep the children's list as drafted.
