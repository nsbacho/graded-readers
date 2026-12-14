// Vite plugin: loads every book file from /content/books at build time.
// The app has no story text of its own; it imports `virtual:books` instead.
// Each book is checked against content/schema/book.schema.yaml, and a bad book stops the build.
import { readFileSync, readdirSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import Ajv2020 from "ajv/dist/2020.js";
import { parse } from "yaml";
import type { Plugin } from "vite";

const VIRTUAL_ID = "virtual:books";
const RESOLVED_ID = "\0" + VIRTUAL_ID;

export function booksPlugin(contentDir: string): Plugin {
  const booksDir = resolve(contentDir, "books");
  const schemaPath = resolve(contentDir, "schema", "book.schema.yaml");

  return {
    name: "graded-readers-books",
    resolveId(id) {
      return id === VIRTUAL_ID ? RESOLVED_ID : undefined;
    },
    load(id) {
      if (id !== RESOLVED_ID) return;

      this.addWatchFile(schemaPath);
      const ajv = new Ajv2020({ allErrors: true, strict: false });
      const validate = ajv.compile(parse(readFileSync(schemaPath, "utf8")));

      const books: unknown[] = [];
      const errors: string[] = [];
      for (const level of readdirSync(booksDir).sort()) {
        const levelDir = join(booksDir, level);
        for (const file of readdirSync(levelDir).filter((f) => f.endsWith(".yaml")).sort()) {
          const path = join(levelDir, file);
          this.addWatchFile(path);
          const book = parse(readFileSync(path, "utf8")) as { id: string; level: string };
          const where = `content/books/${level}/${file}`;
          if (!validate(book)) {
            errors.push(`${where}: ${ajv.errorsText(validate.errors)}`);
            continue;
          }
          if (book.id !== basename(file, ".yaml")) errors.push(`${where}: id ${book.id} does not match the file name`);
          if (book.level !== basename(dirname(path))) errors.push(`${where}: level ${book.level} does not match the folder`);
          books.push(book);
        }
      }
      if (errors.length) this.error(`Book files failed the schema check:\n${errors.join("\n")}`);

      return `export default ${JSON.stringify(books)};`;
    },
  };
}
