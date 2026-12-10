import assert from "node:assert/strict";
import { mkdir, mkdtemp, readFile, rm, symlink, writeFile } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import { normalizeSourcePath, restoreFromMap } from "./main.ts";

test("normalizes Vite source map paths into readable project paths", () => {
  const extractedRoot = path.join(os.tmpdir(), "app", "extracted");
  const mapPath = path.join(extractedRoot, ".vite", "main", "index.js.map");

  assert.equal(
    normalizeSourcePath(
      "../../src/main/agent/claude-agent.ts",
      mapPath,
      extractedRoot,
      undefined
    ),
    "src/main/agent/claude-agent.ts"
  );

  assert.equal(
    normalizeSourcePath(
      "../../../shared/src/lib/prompt-classification.ts",
      mapPath,
      extractedRoot,
      undefined
    ),
    "shared/src/lib/prompt-classification.ts"
  );

  assert.equal(
    normalizeSourcePath(
      "./src/renderer/app.tsx",
      mapPath,
      extractedRoot,
      "webpack://moss/"
    ),
    "moss/src/renderer/app.tsx"
  );
});

test("restores source map sources without hashing usable relative paths", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "electron-source-extract-"));
  try {
    const extractedRoot = path.join(root, "extracted");
    const restoredRoot = path.join(root, "restored");
    const mapDir = path.join(extractedRoot, ".vite", "main");
    const mapPath = path.join(mapDir, "index.js.map");
    await mkdir(mapDir, { recursive: true });
    await writeFile(
      mapPath,
      JSON.stringify({
        version: 3,
        file: "index.js",
        sources: [
          "../../src/main.ts",
          "../../src/common/ipcChannels.ts",
          "../../../shared/src/lib/prompt-classification.ts",
          "webpack://moss/./src/renderer/app.tsx",
          "../../../../node_modules/pkg/index.js",
          "..\\..\\node_modules\\windows-pkg\\index.js",
          "webpack/runtime/chunk loading",
        ],
        sourcesContent: [
          "export const main = true;\n",
          "export const ipc = true;\n",
          "export const shared = true;\n",
          "export const renderer = true;\n",
          "module.exports = {};\n",
          "module.exports = {};\n",
          "runtime();\n",
        ],
      }),
      "utf8"
    );

    const warnings: string[] = [];
    const restored = restoreFromMap(
      mapPath,
      extractedRoot,
      restoredRoot,
      warnings
    );

    assert.equal(restored, 4);
    assert.deepEqual(warnings, []);
    assert.equal(
      await readFile(path.join(restoredRoot, "src", "main.ts"), "utf8"),
      "export const main = true;\n"
    );
    assert.equal(
      await readFile(
        path.join(restoredRoot, "src", "common", "ipcChannels.ts"),
        "utf8"
      ),
      "export const ipc = true;\n"
    );
    assert.equal(
      await readFile(
        path.join(
          restoredRoot,
          "shared",
          "src",
          "lib",
          "prompt-classification.ts"
        ),
        "utf8"
      ),
      "export const shared = true;\n"
    );
    assert.equal(
      await readFile(
        path.join(restoredRoot, "moss", "src", "renderer", "app.tsx"),
        "utf8"
      ),
      "export const renderer = true;\n"
    );
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});


test("rejects output directories reached through a symlink", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "electron-extract-safety-"));
  try {
    const target = path.join(root, "target");
    const alias = path.join(root, "Demo-electron-extract");
    await mkdir(target);
    await symlink(target, alias, "dir");
    const asar = path.join(root, "app.asar");
    await writeFile(asar, "synthetic discovery-only fixture");
    const result = spawnSync(process.execPath, [
      fileURLToPath(new URL("./main.ts", import.meta.url)),
      "Demo", "--asar", asar, "--output", alias,
      "--dry-run", "--json",
    ], { encoding: "utf8" });
    assert.equal(result.status, 1);
    assert.match(JSON.parse(result.stdout).error, /symlink/);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

test("source restoration refuses symlink destinations and preserves external files", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "electron-extract-safety-"));
  try {
    const extracted = path.join(root, "extracted");
    const restored = path.join(root, "restored");
    const external = path.join(root, "external");
    await mkdir(extracted);
    await mkdir(restored);
    await mkdir(external);
    await writeFile(path.join(external, "app.ts"), "keep me");
    await symlink(external, path.join(restored, "src"), "dir");
    const map = path.join(extracted, "app.js.map");
    await writeFile(map, JSON.stringify({sources: ["src/app.ts"], sourcesContent: ["overwrite"]}));
    const warnings: string[] = [];
    assert.equal(restoreFromMap(map, extracted, restored, warnings), 0);
    assert.equal(await readFile(path.join(external, "app.ts"), "utf8"), "keep me");
    assert.match(warnings.join("\n"), /symlink/);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});

test("malformed source map objects produce a warning instead of aborting", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "electron-extract-map-"));
  try {
    const map = path.join(root, "app.js.map");
    await writeFile(map, "null");
    const warnings: string[] = [];
    assert.equal(restoreFromMap(map, root, path.join(root, "restored"), warnings), 0);
    assert.match(warnings.join("\n"), /object/);
  } finally {
    await rm(root, { recursive: true, force: true });
  }
});
