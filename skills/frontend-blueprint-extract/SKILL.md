---
name: frontend-blueprint-extract
description: Use when extracting React frontend architecture, component conventions, routing, state, styling, testing, API-layer practices, design-system evidence, or reusable project norms from an existing frontend codebase.
---

# React 前端规范提取

## Overview

Extract React project conventions with evidence first. Treat scanner output as facts, human-readable reports as claims, and every claim as invalid until it points back to files, lines, or config entries.

## Required Workflow

1. Identify the project root and its rules. Prefer the directory containing `package.json`; otherwise state that the root is inferred. Choose a permitted output directory before scanning; use the project's temporary work area when formal documentation is not requested. Do not refactor the project during extraction.
2. Run the deterministic scanner:

Run from the installed `frontend-blueprint-extract` directory. Replace the two example paths with the target project and the permitted output directory.

```bash
node ./scripts/scan-react-project.mjs "/path/to/project" --out "/path/to/approved-output"
```

3. Read `facts.json` and `evidence.md` in the selected output directory. The scanner excludes `.private`, `.temp`, `.raw_data` and its own output from source discovery; do not inspect private files to fill gaps.
4. Read `references/extraction-sop.md` for the claim rules and report template.
5. Inspect only the files needed to validate uncertain or high-impact findings.
6. Write `extract-report.md` and `uncertainty.md` alongside the selected scan outputs, following project storage rules. Missing evidence stays unknown; do not promote findings into shared rules or Skills without the required separate authorization.

## Accuracy Rules

- Separate `observed`, `inferred`, and `unknown`.
- Attach evidence to every architecture, component, styling, routing, state, API, and testing claim.
- Use confidence labels: `high`, `medium`, `low`.
- Downgrade claims without direct evidence. Do not turn naming conventions, dependencies, or directory names into facts without code/config support.
- Prefer `unknown` over guessing.
- Preserve project-specific oddities. Do not normalize them into best practices during extraction.

## Scanner Output

The scanner writes:

- `facts.json`: structured mechanical observations.
- `evidence.md`: line-linked evidence excerpts and config findings.

The scanner does not decide the architecture. It only collects evidence for Codex to validate and synthesize.

## Report Scope

Extract these areas for React-first projects:

- stack and dependency choices
- directory structure and module boundaries
- route model and navigation conventions
- component layers, shared UI, feature components, and composition patterns
- state management and server-state strategy
- API, services, clients, and data fetching
- styling system, tokens, Tailwind, CSS modules, shadcn/ui, and UI libraries
- forms, tables, dialogs, layout primitives, and common interaction patterns
- tests, lint, formatting, build, and quality gates
- repo instructions such as `AGENTS.md`, `CLAUDE.md`, `README`, `docs`, `.cursor/rules`
- inconsistencies, local-only patterns, and anti-pattern candidates

## Common Mistakes

| Mistake | Correction |
| --- | --- |
| "This project uses feature-sliced architecture" from folder names only | Mark as inferred until imports, ownership, and entrypoints support it |
| "Tailwind design system" from `tailwind.config` only | Require class usage, token config, or UI primitives |
| "React Query is the data layer" from dependency only | Require imports or provider setup |
| "All components follow shadcn" from `components/ui` only | Check `components.json`, `cn`, CVA, Radix, and actual imports |
| Writing a best-practice recommendation in the extract report | Save recommendations for a later synthesize/audit skill |

## Resources

- Extraction method: `references/extraction-sop.md`
- Deterministic scanner: `scripts/scan-react-project.mjs`
