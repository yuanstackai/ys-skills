# Frontend Blueprint Extraction Method

## Principle

Extraction is evidence collection, not recommendation. The output should help a later synthesis step decide what is reusable across projects. Do not promote project-local decisions into general standards.

## Inputs

- Target React project root.
- Scanner output `facts.json` and evidence index `evidence.md` in the selected project-permitted output directory.
- Optional existing docs: `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/**`, `.cursor/rules/**`.

## Output Files

Write these files in the project's permitted output directory. The script's default is `docs/frontend-blueprint`, but always select `--out` according to project rules; use temporary work storage unless formal documentation is requested:

```text
<permitted-output-directory>/
  facts.json
  evidence.md
  extract-report.md
  uncertainty.md
```

## Claim Levels

Use one of these labels for every claim:

| Level | Meaning | Evidence requirement |
| --- | --- | --- |
| observed | Directly visible in config, dependency, import, file path, or code | File path plus line or config key |
| inferred | Supported by multiple observations but not explicit | At least two evidence points and rationale |
| unknown | Not enough evidence | State what was checked and what is missing |

## Confidence Levels

| Confidence | Use when |
| --- | --- |
| high | Direct config/code evidence and no contradiction |
| medium | Multiple weak signals or partial coverage |
| low | Plausible but sparse evidence; needs human review |

Never use `high` confidence for a claim that lacks file evidence.

## Three-Pass Process

### Pass 1: Deterministic Scan

Run from the installed `frontend-blueprint-extract` directory. Replace the two example paths with the target project and the permitted output directory.

```bash
node ./scripts/scan-react-project.mjs "/path/to/project" --out "/path/to/approved-output"
```

If the project is large, pass a higher file limit:

```bash
node ./scripts/scan-react-project.mjs "/path/to/project" --out "/path/to/approved-output" --max-files 5000
```

Confirm the generated `facts.json` includes:

- package metadata and scripts
- dependency categories
- config files
- aliases
- route evidence
- component candidates
- styling evidence
- state and data fetching evidence
- testing and quality evidence
- repo instruction files
- uncertainties

### Pass 2: Targeted Evidence Review

Open files only where they validate an important claim:

- Route entrypoints: `app/**/page.*`, `pages/**`, `src/routes/**`, files importing `react-router-dom`.
- Root providers: `app/layout.*`, `src/main.*`, `src/App.*`, provider wrappers.
- Shared UI: `components/ui/**`, `src/components/**`, design-system packages.
- Feature modules: `features/**`, `modules/**`, `app/**/_components/**`.
- API/data layer: `api/**`, `services/**`, `lib/**`, generated clients, query hooks.
- Styling: Tailwind config, global CSS, token files, CVA usage, CSS modules.
- Tests: test setup, component tests, e2e config, package scripts.

Do not read the whole project unless the scanner output is insufficient.

### Pass 3: Claim Validation

Before finalizing, audit the report:

1. Every section has evidence references.
2. Every high-confidence claim has direct evidence.
3. Every inferred claim explains why it is not observed.
4. Unknowns are explicit and actionable.
5. Recommendations are absent unless framed as "candidate for later synthesis".

## Extract Report Template

Use this structure for `extract-report.md`:

```markdown
# Frontend Blueprint Extract

## Summary

- Project:
- Framework:
- Confidence:
- Extraction date:

## Stack And Tooling

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## Architecture And Directories

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## Routing

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## Components

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## State And Data

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## Styling And Design System

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## Forms Tables Dialogs Layout

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## Testing And Quality

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## Repo Instructions

| Claim | Level | Confidence | Evidence |
| --- | --- | --- | --- |

## Inconsistencies And Local Patterns

| Finding | Level | Confidence | Evidence |
| --- | --- | --- | --- |
```

## Uncertainty Template

Use this structure for `uncertainty.md`:

```markdown
# Frontend Blueprint Uncertainty

## Needs Human Confirmation

| Question | Why It Matters | Evidence Checked | Suggested Next Check |
| --- | --- | --- | --- |

## Low Confidence Claims

| Claim | Current Evidence | Missing Evidence |
| --- | --- | --- |

## Scanner Limits

- Files scanned:
- Files omitted:
- Ignored directories:
```

## Evidence Style

Use compact evidence references:

- `package.json:22` for dependencies and scripts.
- `src/app/layout.tsx:8` for provider setup.
- `src/features/orders/components/OrderTable.tsx:1` for feature component placement.
- `tailwind.config.ts:10` for tokens.

When a scanner evidence item has no line, cite the file path and config key.

## Anti-Hallucination Checks

- Private, raw-data and temporary directories are outside discovery. Do not read them to improve coverage. The chosen output directory is not source evidence.
- A reached file limit means partial coverage. The scanner's omission indicator describes interrupted traversal, not an exact count of all unscanned files.
- Dependency present does not prove active use.
- A directory name does not prove architecture.
- A shared component folder does not prove design-system maturity.
- A token file does not prove token adoption.
- Test dependencies do not prove useful coverage.
- A README claim can be stale; verify with code when possible.

## React-First Signals

Prefer these signals when extracting React projects:

- Framework: `next`, `vite`, `react-scripts`, `@remix-run/*`, `react-router-dom`.
- Routing: Next App Router, Next Pages Router, React Router route declarations.
- State: React context providers, Redux Toolkit, Zustand, Jotai, Recoil, MobX, XState, Valtio.
- Server state: TanStack Query, SWR, Apollo, urql, Relay.
- Styling: Tailwind, CSS Modules, Sass, styled-components, Emotion, vanilla-extract, CVA.
- UI: shadcn/ui, Radix, Headless UI, MUI, Ant Design, Chakra, Mantine.
- Forms: React Hook Form, Formik, Zod, Yup, Valibot.
- Tables: TanStack Table, AG Grid, Data Grid libraries.
- Tests: Vitest, Jest, Testing Library, Playwright, Cypress.
