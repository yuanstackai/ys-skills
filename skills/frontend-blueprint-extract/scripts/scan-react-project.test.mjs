import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import test from "node:test";

const scanner = fileURLToPath(new URL("./scan-react-project.mjs", import.meta.url));

function fixture() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "frontend-blueprint-test-"));
  fs.mkdirSync(path.join(root, "src"));
  fs.writeFileSync(path.join(root, "package.json"), JSON.stringify({ dependencies: { react: "18.3.1" } }));
  fs.writeFileSync(path.join(root, "src", "PublicView.tsx"), "export function PublicView() { return <main>public</main>; }\n");
  return root;
}

function scan(root, out = "docs/frontend-blueprint") {
  const result = spawnSync(process.execPath, [scanner, root, "--out", out], { encoding: "utf8", timeout: 10000 });
  assert.equal(result.status, 0, result.stderr);
  const output = path.resolve(root, out);
  return {
    facts: JSON.parse(fs.readFileSync(path.join(output, "facts.json"), "utf8")),
    evidence: fs.readFileSync(path.join(output, "evidence.md"), "utf8"),
  };
}

test("extracts public components without consuming private or temporary source", () => {
  const root = fixture();
  try {
    for (const name of [".private", ".temp", ".raw_data"]) {
      fs.mkdirSync(path.join(root, name));
      fs.writeFileSync(path.join(root, name, "HiddenView.tsx"), "export function HiddenView() { return <main>FAKE_PRIVATE_MARKER</main>; }\n");
    }
    const result = scan(root);
    assert.match(JSON.stringify(result.facts), /PublicView/);
    assert.doesNotMatch(JSON.stringify(result.facts.evidence) + result.evidence, /HiddenView|FAKE_PRIVATE_MARKER|\.private\/|\.temp\/|\.raw_data\//);
    assert.equal(result.facts.scanner.limits.scannedSourceFiles, 1);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

for (const out of ["docs/frontend-blueprint", "reports/architecture"]) {
  test(`repeated extraction excludes its own output at ${out}`, () => {
    const root = fixture();
    try {
      const first = scan(root, out);
      const second = scan(root, out);
      assert.equal(second.facts.scanner.limits.scannedFiles, first.facts.scanner.limits.scannedFiles);
      assert.deepEqual(second.facts.detected, first.facts.detected);
      assert.deepEqual(second.facts.evidence, first.facts.evidence);
    } finally {
      fs.rmSync(root, { recursive: true, force: true });
    }
  });
}

test("invalid file limits stop before output instead of disabling the scan budget", () => {
  const root = fixture();
  try {
    for (const value of ["bad", "0", "-1", "1.5", "12junk"]) {
      const result = spawnSync(process.execPath, [scanner, root, "--max-files", value], { encoding: "utf8", timeout: 10000 });
      assert.notEqual(result.status, 0, `accepted invalid limit ${value}`);
      assert.match(result.stderr, /positive integer/);
      assert.equal(fs.existsSync(path.join(root, "docs")), false);
    }
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});
