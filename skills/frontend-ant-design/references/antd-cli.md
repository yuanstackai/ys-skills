# Ant Design CLI

Use this reference when the task involves Ant Design component APIs, demos, docs, migration, project analysis, or debugging and the local `@ant-design/cli` can answer it offline.

## Rules
- Check the project-selected or locally installed `antd` CLI first. For offline or restricted queries, set `NO_UPDATE_CHECK=1` when the installed release supports it. If it is missing and actually needed, report the tool, purpose and scope for project AI onboarding to obtain the user's installation choice; do not automatically install globally.
- An update notice is not permission to upgrade. Reuse compatible installed versions; only upgrade when required for the selected operation and authorized, using the project's package manager and approved domestic mirror.
- Always use `--format json`.
- Match the project version with `--version <x.y.z>` when needed.
- Query before writing antd code. Do not guess props from memory.
- After changing antd code, run the project-required checks and `antd lint` on the changed path when available and relevant. CLI migrate commands can mutate project files; preview and confirm the migration scope before executing.

The installed CLI is sufficient for these workflows. For a standalone `$antd` invocation install the
[official project-level Skill](https://github.com/ant-design/antd-skill/tree/e65d2d3da9a2a129885131f5aeffe2c9037f83cb/skills/antd)
through the upstream provisioning path. Project rules govern dependency installation and external feedback.

## Core workflows

### Writing component code
1. `NO_UPDATE_CHECK=1 antd info Button --version 5.12.0 --format json` (use the actual project version).
2. `antd demo Button basic --format json`
3. Optionally inspect styling hooks:
   - `antd semantic Button --format json`
   - `antd token Button --format json`

### Full docs
- `antd doc Table --format json`
- `antd doc Table --lang zh --format json`

### Debugging
1. `antd doctor --format json`
2. `antd info Select --version 5.12.0 --format json`
3. `antd lint ./src/components/MyForm.tsx --format json`

### Migration
1. `antd migrate 4 5 --format json`
2. `antd migrate 4 5 --component Select --format json`
3. `antd changelog 4.24.0 5.0.0 --format json`
4. `antd changelog 4.24.0 5.0.0 Select --format json`

### Project analysis
- `antd usage ./src --format json`
- `antd usage ./src --filter Form --format json`
- `antd lint ./src --format json`
- `antd lint ./src --only deprecated --format json`
- `antd lint ./src --only a11y --format json`
- `antd lint ./src --only performance --format json`

### Changelog and versions
- `antd changelog 5.22.0 --format json`
- `antd changelog 5.21.0..5.24.0 --format json`

### Component discovery
- `antd list --format json`
- `antd list --version 5.0.0 --format json`

## Bug reporting

### antd component bugs
Preview first, then ask the user before submitting.

```bash
antd bug --title "DatePicker crashes when selecting date" \
  --reproduction "<authorized-reproduction-url>" \
  --steps "1. Open DatePicker 2. Click a date" \
  --expected "Date is selected" \
  --actual "Component crashes with error" \
  --format json
```

Submit only after confirmation:

```bash
antd bug --title "DatePicker crashes when selecting date" \
  --reproduction "<authorized-reproduction-url>" \
  --steps "1. Open DatePicker 2. Click a date" \
  --expected "Date is selected" \
  --actual "Component crashes with error" \
  --submit
```

### CLI bugs
If an `antd` command crashes or returns inconsistent data, record the command, project version and observed gap. If the user requests a report, prepare an offline preview. External submission requires explicit authorization.

```bash
antd bug-cli --title "antd info Button returns wrong props for v5.12.0" \
  --description "When querying Button props for version 5.12.0, the output includes props that don't exist in that version" \
  --steps "1. Run: antd info Button --version 5.12.0 --format json" \
  --expected "Props matching antd 5.12.0 Button API" \
  --actual "Props include 'classNames' which was added in 5.16.0" \
  --format json
```

Submit only after user confirmation:

```bash
antd bug-cli --title "antd info Button returns wrong props for v5.12.0" \
  --description "When querying Button props for version 5.12.0, the output includes props that don't exist in that version" \
  --steps "1. Run: antd info Button --version 5.12.0 --format json" \
  --expected "Props matching antd 5.12.0 Button API" \
  --actual "Props include 'classNames' which was added in 5.16.0" \
  --submit
```

## MCP mode
If the environment supports MCP, the CLI can run as:

```json
{
  "mcpServers": {
    "antd": {
      "command": "antd",
      "args": ["mcp", "--version", "5.20.0"]
    }
  }
}
```

This exposes structured Ant Design knowledge tools through MCP without network access.
