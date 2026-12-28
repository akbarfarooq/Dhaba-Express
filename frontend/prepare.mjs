import { cp, mkdir, readFile, writeFile } from "node:fs/promises";

const from = new URL("../app/static/", import.meta.url);
const output = new URL("public/", import.meta.url);
await mkdir(output, { recursive: true });
for (const file of ["styles.css", "app.js"]) await cp(new URL(file, from), new URL(file, output));
const html = await readFile(new URL("index.html", from), "utf8");
const body = html.match(/<body>([\s\S]*?)<\/body>/)?.[1];
if (!body) throw new Error("The shared browser page must include a body");
await writeFile(new URL("app/shell.json", import.meta.url), JSON.stringify(body));
