# Codex V2 Pet Contract

<!-- Locally modified 2026-10-13: separate artifact packaging from requested installation; Apache-2.0 license retained. -->

This contract describes the local Codex package used by these scripts. It does not define ChatGPT Work's Library or Pets MCP lifecycle. Validate the exact delivered atlas; app compatibility remains unverified until the requested target build actually loads or previews it.

## Management And Runtime Boundary

This is a centrally maintained Git original with local adaptations, not a plugin-managed upstream entry. Its pre-adaptation source is recoverable from the repository's initial import commit; no verified upstream repository URL was supplied. Preserve [the existing Apache-2.0 license](../LICENSE.txt) and modification notices, and do not invent attribution. The Work Pets plugin is maintained separately through its plugin installation and owns ChatGPT Work's Library, stable pet IDs, uploads, and activation.

The standalone task here is to produce or repair a local Codex atlas/package. A content-production SOP's illustration or asset-upload node does not provide the nine state loops, cardinal anchors, sixteen-direction continuity, neutral frame, local manifest, or pet QA acceptance. Neither platform usage reporting nor generic image generation supplies that deliverable. Use those tools only for their actual tool I/O; do not turn another SOP into a pet subprocess.

The preparation script validates input files and chroma selection before creating or reusing a run; source inputs must be outside the output run. The atlas validator always returns a failure report for unreadable or wrong-size inputs, and refuses to write a report over the source image. Blind validation rejects empty answer keys and duplicate pair IDs. These checks protect recovery evidence; they do not replace visual acceptance. When a report fails, preserve approved rows and repair only the affected row or coherent look row.

## Sprite Atlas

- Version: `spriteVersionNumber: 2`.
- Format: PNG or WebP.
- Dimensions: `1536x2288`.
- Grid: 8 columns x 11 rows.
- Cell: `192x208`.
- Background: transparent.
- Rows `0-8`: standard animation states.
- Rows `9-10`: 16 clockwise look directions.
- Unused standard-row cells: fully transparent, except the bundled v2 assembler's reserved neutral frame at row `0`, column `6` (zero-based). The bundled v2 validator requires that neutral frame; idle playback still uses columns `0-5`, and column `7` stays transparent.

The 8x9 `1536x1872` atlas is an intermediate assembly artifact only. Never package it as a newly hatched pet.

## Look Directions

- Row `9`: `000`, `022.5`, `045`, `067.5`, `090`, `112.5`, `135`, `157.5` degrees.
- Row `10`: `180`, `202.5`, `225`, `247.5`, `270`, `292.5`, `315`, `337.5` degrees.
- `000` means up / 12 o'clock, not neutral/front.
- Neutral/front is the no-vector deadzone and falls back to idle.

## Local Custom Pet Package

Create a reviewable package under the current run's `package/<pet-name>/` first. Only when local installation is requested, copy it to the explicitly selected Codex profile:

```text
${CODEX_HOME:-$HOME/.codex}/pets/<pet-name>/
├── pet.json
└── spritesheet.webp
```

Required manifest shape:

```json
{
  "id": "pet-name",
  "displayName": "Pet Name",
  "description": "One short sentence.",
  "spriteVersionNumber": 2,
  "spritesheetPath": "spritesheet.webp"
}
```

The v2 layout marker is required for the 11-row asset. Resolve the installation path and its parents, check existing files and symlinks, and do not overwrite an installed pet or select an active pet without authorization for that action. Retain the source package and QA reports for recovery.
