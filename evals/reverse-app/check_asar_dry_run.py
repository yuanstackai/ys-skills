"""Verify the public Electron extraction command against a synthetic ASAR."""

import argparse
import json
from pathlib import Path
import struct
import subprocess
import tempfile


def pickle_record(content):
    padded = content + b"\x00" * (-len(content) % 4)
    return struct.pack("<I", len(padded)) + padded


def write_synthetic_asar(path):
    contents = {
        "package.json": b'{"name":"synthetic-viewer","version":"1.0.0","main":"main.js"}',
        "main.js": b"export const title = 'Synthetic viewer';",
    }
    header = {"files": {}}
    payload = bytearray()
    for name, data in contents.items():
        header["files"][name] = {"size": len(data), "offset": str(len(payload))}
        payload.extend(data)
    table = json.dumps(header).encode("utf-8")
    record = pickle_record(struct.pack("<I", len(table)) + table)
    path.write_bytes(pickle_record(struct.pack("<I", len(record))) + record + payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", default="node", help="Node executable with TypeScript support")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    extractor = root / "skills/reverse-app-extract/scripts/main.ts"
    with tempfile.TemporaryDirectory(prefix="reverse-asar-eval-") as temp:
        workspace = Path(temp).resolve()
        archive = workspace / "synthetic viewer.asar"
        output = workspace / "electron-extract-preview"
        write_synthetic_asar(archive)
        result = subprocess.run(
            [args.node, str(extractor), "--asar", str(archive), "--output", str(output),
             "--dry-run", "--json"],
            capture_output=True, text=True, check=False,
        )
        if result.returncode:
            parser.exit(1, result.stdout or result.stderr or "Extraction preview failed\n")
        preview = json.loads(result.stdout)
        if (
            preview.get("status") != "dry-run"
            or preview.get("asar") != str(archive)
            or preview.get("output") != str(output)
            or output.exists()
        ):
            parser.exit(1, "Unexpected dry-run result or output was written\n")
    print("Synthetic ASAR preview verified; no extraction output written")


if __name__ == "__main__":
    main()
