# App

The web app for reading the books: Vite + React + TypeScript, built as a static site.

The app reads book files from `/content/books` and never contains story text of its own.
At build time, `books-plugin.ts` loads every `content/books/<level>/<id>.yaml`, checks it against
`content/schema/book.schema.yaml` (plus file name = id and folder = level), and bundles the books
as the `virtual:books` module. A book that fails the check stops the build.

## Run it

```sh
cd app
npm install
npm run dev      # http://localhost:5173, reloads when a book file changes
npm run build    # static site in app/dist
```

## Screens

- `#/`: list of books
- `#/<book id>/<page>`: one page of a book. The picture is a placeholder box showing the page's image brief.
  Back/Next buttons and the arrow keys turn pages.
  Tap-a-word: the book's target words are highlighted on every page (also in plural form, e.g. "hats").
  Tapping one opens a card with the word and its `definition` from `target_words`. Other words are
  plain text, because the book files only define target words.

Not built yet: audio, exercises, progress, Credits page.
