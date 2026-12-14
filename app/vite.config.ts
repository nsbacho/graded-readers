import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { booksPlugin } from "./books-plugin";

const contentDir = fileURLToPath(new URL("../content", import.meta.url));

export default defineConfig({
  // Relative paths, so the built site works from any folder (e.g. GitHub Pages).
  base: "./",
  plugins: [react(), booksPlugin(contentDir)],
  server: { fs: { allow: [".."] } },
});
