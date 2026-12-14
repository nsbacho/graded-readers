import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { booksPlugin } from "./books-plugin";
import pkg from "./package.json" with { type: "json" };

const contentDir = fileURLToPath(new URL("../content", import.meta.url));

export default defineConfig({
  // Relative paths, so the built site works from any folder (e.g. GitHub Pages).
  base: "./",
  // The app version shown on the Credits page.
  define: { __APP_VERSION__: JSON.stringify(pkg.version) },
  plugins: [react(), booksPlugin(contentDir)],
  server: { fs: { allow: [".."] } },
});
