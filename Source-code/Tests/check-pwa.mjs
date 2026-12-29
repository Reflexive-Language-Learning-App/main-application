// Check the deployed output, including assets generated outside the Vue graph.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
const read = file => readFileSync(new URL("../Frontend/dist/" + file, import.meta.url));
const manifest = JSON.parse(read("manifest.webmanifest"));
assert.equal(manifest.start_url, "/app");
assert.deepEqual(manifest.shortcuts.map(s => [s.name, s.url]), [
  ["Resume lesson", "/app/study?resume=1"],
  ["Review", "/app/study?view=review"],
  ["Topic library", "/app/study?library=1"],
  ["Reflex Arena", "/app/arena"],
]);
const icons = new Set();
for (const shortcut of manifest.shortcuts) {
  const icon = shortcut.icons[0];
  const png = read(icon.src.slice(1));
  assert.equal(png.toString("ascii", 1, 4), "PNG");
  assert.equal(png.readUInt32BE(16) + "x" + png.readUInt32BE(20), icon.sizes);
  icons.add(icon.src);
}
assert.equal(icons.size, 4);
assert.match(read("sw.js").toString(), /offline\.html/);
assert.match(read("index.html").toString(), /manifest\.webmanifest/);
