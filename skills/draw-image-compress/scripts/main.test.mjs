import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync, readFileSync, existsSync, readdirSync, rmSync, symlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { deflateSync } from "node:zlib";
import { fileURLToPath } from "node:url";

const cli = fileURLToPath(new URL("main.ts", import.meta.url));
function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  return (crc ^ 0xffffffff) >>> 0;
}
function chunk(type, data) {
  const body = Buffer.concat([Buffer.from(type), data]);
  const size = Buffer.alloc(4), checksum = Buffer.alloc(4);
  size.writeUInt32BE(data.length); checksum.writeUInt32BE(crc32(body));
  return Buffer.concat([size, body, checksum]);
}
const header = Buffer.alloc(13);
header.writeUInt32BE(2, 0); header.writeUInt32BE(2, 4); header[8] = 8; header[9] = 2;
const png = Buffer.concat([Buffer.from("89504e470d0a1a0a", "hex"), chunk("IHDR", header),
  chunk("IDAT", deflateSync(Buffer.from([0,255,0,0,0,255,0,0,0,0,255,255,255,255]))), chunk("IEND", Buffer.alloc(0))]);
function fixture(t) {
  const dir = mkdtempSync(join(tmpdir(), "compress-image-test-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const input = join(dir, "image.png"); writeFileSync(input, png);
  return { dir, input, run: (...args) => spawnSync(process.execPath, [cli, ...args], { encoding: "utf8" }) };
}

test("keeps original and produces a real WebP", t => {
  const { input, dir, run } = fixture(t);
  const result = run(input, "--json");
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(readFileSync(input), png);
  const output = readFileSync(join(dir, "image.webp"));
  assert.equal(output.toString("ascii", 8, 12), "WEBP");
  assert.equal(JSON.parse(result.stdout).outputSize, output.length);
});
test("uses cwebp when the PATH does not contain which", t => {
  const { input, dir } = fixture(t);
  const cwebp = spawnSync("which", ["cwebp"], { encoding: "utf8" });
  assert.equal(cwebp.status, 0, cwebp.stderr);
  symlinkSync(cwebp.stdout.trim(), join(dir, "cwebp"));

  const result = spawnSync(process.execPath, [cli, input, "--keep", "--json"], {
    encoding: "utf8",
    env: { ...process.env, PATH: dir },
  });

  assert.equal(result.status, 0, result.stderr);
  assert.equal(JSON.parse(result.stdout).compressor, "cwebp");
  assert.deepEqual(readFileSync(input), png);
});

test("refuses to overwrite an existing output", t => {
  const { input, dir, run } = fixture(t);
  const output = join(dir, "image.webp"); writeFileSync(output, "existing output");
  assert.notEqual(run(input, "--keep").status, 0);
  assert.equal(readFileSync(output, "utf8"), "existing output");
  assert.deepEqual(readFileSync(input), png);
});
test("refuses to overwrite an existing original backup", t => {
  const { input, dir, run } = fixture(t);
  const backup = join(dir, "image_original.png"); writeFileSync(backup, "original backup");
  assert.notEqual(run(input, "--backup-original").status, 0);
  assert.equal(readFileSync(backup, "utf8"), "original backup");
  assert.deepEqual(readFileSync(input), png);
});
test("same-format conversion requires keeping source", t => {
  const { input, run } = fixture(t);
  assert.notEqual(run(input, "-f", "png", "--backup-original").status, 0);
  assert.deepEqual(readFileSync(input), png);
});
test("reports batch failures in JSON and exit code", t => {
  const { dir, run } = fixture(t); writeFileSync(join(dir, "broken.png"), "not an image");
  const result = run(dir, "--keep", "--json");
  assert.notEqual(result.status, 0);
  const data = JSON.parse(result.stdout);
  assert.equal(data.summary.failedFiles, 1);
  assert.equal(data.files.length, 1);
  assert.equal(data.errors.length, 1);
  assert.equal(data.summary.ratio > 0, true);
});
test("does not leave temporary files on compressor failure", t => {
  const { input, dir, run } = fixture(t); writeFileSync(input, "broken image");
  assert.notEqual(run(input, "--keep").status, 0);
  assert.deepEqual(readdirSync(dir), ["image.png"]);
});
for (const args of [["--keeep"], ["--quality", "80oops"], ["--output"], ["another.png"]]) {
  test(`rejects malformed options ${args.join(" ")}`, t => {
    const { input, run } = fixture(t);
    assert.notEqual(run(input, ...args).status, 0);
    assert.deepEqual(readFileSync(input), png);
  });
}
test("rejects directory output instead of silently ignoring it", t => {
  const { dir, run } = fixture(t);
  assert.notEqual(run(dir, "--keep", "-o", join(dir, "custom.webp")).status, 0);
  assert.equal(existsSync(join(dir, "image.webp")), false);
});
test("explicit backup mode moves original after conversion", t => {
  const { input, dir, run } = fixture(t);
  assert.equal(run(input, "--backup-original").status, 0);
  assert.equal(existsSync(input), false);
  assert.deepEqual(readFileSync(join(dir, "image_original.png")), png);
});
if (process.platform === "darwin") {
  for (const format of ["png", "jpeg"]) test(`sips produces ${format} while preserving source`, t => {
    const { input, run } = fixture(t);
    const result = run(input, "--keep", "--format", format, "--json");
    assert.equal(result.status, 0, result.stderr);
    const data = JSON.parse(result.stdout);
    assert.equal(data.compressor, "sips");
    assert.deepEqual(readFileSync(input), png);
    assert.equal(data.outputSize > 0, true);
  });
}
