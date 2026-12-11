import assert from "node:assert/strict";
import test from "node:test";
import vm from "node:vm";
import { readFileSync } from "node:fs";

const html = readFileSync(new URL("../assets/preview.html", import.meta.url), "utf8");
const code = html.match(/<script>([\s\S]+?)<\/script>/)[1];
const context = vm.createContext({ window: {}, document: { createElement(tag) {
  return { tag, children: [], append(...nodes) { this.children.push(...nodes); } };
} } });
vm.runInContext(code, context);
test("only relative SVG files are accepted", () => {
  assert.equal(context.localSvg("sample/小船.svg"), "sample/小船.svg");
  for (const path of ["../a.svg", "//example.invalid/a.svg", "a.svg?x", "/a.svg", "%2e%2e/a.svg", "x.png"])
    assert.throws(() => context.localSvg(path));
});
test("uses text nodes and both color schemes at three sizes", () => {
  const card = context.sample({ name: "<boat>", light: "boat.svg", dark: "night.svg" });
  assert.equal(card.children[0].textContent, "<boat>");
  for (const [row, path] of [[card.children[2], "boat.svg"], [card.children[3], "night.svg"]]) {
    assert.deepEqual(Array.from(row.children, item => item.width), [16, 32, 64]);
    assert.ok(row.children.every(item => item.src === path));
  }
});
