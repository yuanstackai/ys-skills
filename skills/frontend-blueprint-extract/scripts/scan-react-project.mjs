#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";

const SCRIPT_VERSION = "0.1.1";
const DEFAULT_MAX_FILES = 2500;
const TEXT_EXTENSIONS = new Set([
  ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".css", ".scss", ".sass",
  ".less", ".md", ".mdx", ".json", ".jsonc", ".yml", ".yaml"
]);
const SOURCE_EXTENSIONS = new Set([".js", ".jsx", ".ts", ".tsx", ".mdx"]);
const IGNORED_DIRS = new Set([
  ".git", "node_modules", ".next", ".nuxt", ".turbo", ".vercel", "dist",
  "build", "coverage", ".cache", ".output", "storybook-static",
  ".private", ".temp", ".raw_data"
]);

const args = parseArgs(process.argv.slice(2));
const root = path.resolve(args.positionals[0] || process.cwd());
const outDir = path.resolve(root, args.out || "docs/frontend-blueprint");
const maxFiles = Number.parseInt(args["max-files"] || `${DEFAULT_MAX_FILES}`, 10);

if (!/^\d+$/.test(String(args["max-files"] ?? DEFAULT_MAX_FILES)) || !Number.isSafeInteger(maxFiles) || maxFiles < 1) {
  fail("--max-files must be a positive integer");
}

if (!fs.existsSync(root) || !fs.statSync(root).isDirectory()) {
  fail(`Project root does not exist or is not a directory: ${root}`);
}

const evidence = [];
const warnings = [];
const packageJson = readJsonFile("package.json");
const deps = collectDependencies(packageJson.value || {});
const allFiles = walk(root, { maxFiles });
const sourceFiles = allFiles.filter((file) => SOURCE_EXTENSIONS.has(path.extname(file)));
const textFiles = allFiles.filter((file) => TEXT_EXTENSIONS.has(path.extname(file)));
const packageManager = detectPackageManager();
const configFiles = detectConfigFiles();
const aliases = extractAliases();
const directories = summarizeDirectories();
const dependencySignals = detectDependencySignals();
const routeSignals = detectRoutes();
const componentSignals = detectComponents();
const stylingSignals = detectStyling();
const stateSignals = detectState();
const dataSignals = detectDataFetching();
const formTableDialogSignals = detectFormsTablesDialogs();
const testingSignals = detectTesting();
const qualitySignals = detectQuality();
const instructionFiles = detectInstructionFiles();
const uncertainties = buildUncertainties();

const facts = {
  schemaVersion: 1,
  scanner: {
    name: "frontend-blueprint-extract",
    version: SCRIPT_VERSION,
    generatedAt: new Date().toISOString(),
    root,
    limits: {
      maxFiles,
      scannedFiles: allFiles.length,
      scannedSourceFiles: sourceFiles.length,
      omittedBecauseOfLimit: allFiles.omitted || 0,
      ignoredDirectories: Array.from(IGNORED_DIRS).sort()
    }
  },
  package: {
    path: packageJson.exists ? "package.json" : null,
    name: packageJson.value?.name || null,
    type: packageJson.value?.type || null,
    packageManager,
    scripts: packageJson.value?.scripts || {},
    dependencies: deps
  },
  detected: {
    dependencySignals,
    configFiles,
    aliases,
    directories,
    routes: routeSignals,
    components: componentSignals,
    styling: stylingSignals,
    state: stateSignals,
    dataFetching: dataSignals,
    formsTablesDialogs: formTableDialogSignals,
    testing: testingSignals,
    quality: qualitySignals,
    instructionFiles
  },
  uncertainties,
  evidence
};

fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(path.join(outDir, "facts.json"), `${JSON.stringify(facts, null, 2)}\n`);
fs.writeFileSync(path.join(outDir, "evidence.md"), renderEvidenceMarkdown(facts));

console.log(`Wrote ${path.relative(process.cwd(), path.join(outDir, "facts.json"))}`);
console.log(`Wrote ${path.relative(process.cwd(), path.join(outDir, "evidence.md"))}`);
if (warnings.length) {
  console.warn(`Warnings: ${warnings.length}`);
  for (const warning of warnings.slice(0, 10)) console.warn(`- ${warning}`);
}

function parseArgs(raw) {
  const parsed = { positionals: [] };
  for (let i = 0; i < raw.length; i += 1) {
    const arg = raw[i];
    if (arg.startsWith("--")) {
      const key = arg.slice(2);
      const next = raw[i + 1];
      if (next && !next.startsWith("--")) {
        parsed[key] = next;
        i += 1;
      } else {
        parsed[key] = true;
      }
    } else {
      parsed.positionals.push(arg);
    }
  }
  return parsed;
}

function fail(message) {
  console.error(message);
  process.exit(1);
}

function rel(absPath) {
  return normalize(path.relative(root, absPath));
}

function normalize(value) {
  return value.split(path.sep).join("/");
}

function walk(dir, options, state = { files: [], omitted: 0 }) {
  if (state.files.length >= options.maxFiles) {
    state.omitted += 1;
    return state.files;
  }

  let entries = [];
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch (error) {
    warnings.push(`Cannot read directory ${rel(dir)}: ${error.message}`);
    return state.files;
  }

  entries.sort((a, b) => a.name.localeCompare(b.name));
  for (const entry of entries) {
    const abs = path.join(dir, entry.name);
    // Generated evidence is not project source, including an explicit root output.
    if (abs === outDir || (dir === outDir && ["facts.json", "evidence.md"].includes(entry.name))) continue;
    if (entry.isDirectory()) {
      if (!IGNORED_DIRS.has(entry.name)) walk(abs, options, state);
    } else if (entry.isFile()) {
      state.files.push(abs);
      if (state.files.length >= options.maxFiles) {
        state.omitted += 1;
        break;
      }
    }
  }
  state.files.omitted = state.omitted;
  return state.files;
}

function readText(relPath) {
  const abs = path.join(root, relPath);
  if (!fs.existsSync(abs)) return null;
  try {
    return fs.readFileSync(abs, "utf8");
  } catch (error) {
    warnings.push(`Cannot read file ${relPath}: ${error.message}`);
    return null;
  }
}

function readJsonFile(relPath) {
  const text = readText(relPath);
  if (text == null) return { exists: false, value: null };
  try {
    return { exists: true, value: JSON.parse(stripTrailingCommas(stripJsonComments(text))) };
  } catch (error) {
    warnings.push(`Cannot parse ${relPath}: ${error.message}`);
    return { exists: true, value: null };
  }
}

function stripJsonComments(input) {
  let output = "";
  let inString = false;
  let escaped = false;
  for (let i = 0; i < input.length; i += 1) {
    const char = input[i];
    const next = input[i + 1];
    if (inString) {
      output += char;
      if (escaped) escaped = false;
      else if (char === "\\") escaped = true;
      else if (char === "\"") inString = false;
      continue;
    }
    if (char === "\"") {
      inString = true;
      output += char;
      continue;
    }
    if (char === "/" && next === "/") {
      while (i < input.length && input[i] !== "\n") i += 1;
      output += "\n";
      continue;
    }
    if (char === "/" && next === "*") {
      i += 2;
      while (i < input.length && !(input[i] === "*" && input[i + 1] === "/")) i += 1;
      i += 1;
      continue;
    }
    output += char;
  }
  return output;
}

function stripTrailingCommas(input) {
  let output = "";
  let inString = false;
  let escaped = false;
  for (let i = 0; i < input.length; i += 1) {
    const char = input[i];
    if (inString) {
      output += char;
      if (escaped) escaped = false;
      else if (char === "\\") escaped = true;
      else if (char === "\"") inString = false;
      continue;
    }
    if (char === "\"") {
      inString = true;
      output += char;
      continue;
    }
    if (char === ",") {
      let j = i + 1;
      while (j < input.length && /\s/.test(input[j])) j += 1;
      if (input[j] === "}" || input[j] === "]") continue;
    }
    output += char;
  }
  return output;
}

function collectDependencies(pkg) {
  const sections = ["dependencies", "devDependencies", "peerDependencies", "optionalDependencies"];
  const result = {};
  for (const section of sections) result[section] = pkg[section] || {};
  result.all = Object.fromEntries(
    sections.flatMap((section) => Object.entries(result[section]).map(([name, version]) => [name, { version, section }]))
  );
  return result;
}

function hasDep(name) {
  return Boolean(deps.all?.[name]);
}

function depsMatching(names) {
  return names.filter((name) => hasDep(name)).map((name) => ({
    name,
    version: deps.all[name].version,
    section: deps.all[name].section,
    evidence: addPackageEvidence(name, "dependency", `Dependency ${name} is declared`)
  }));
}

function addPackageEvidence(depName, category, claim) {
  const text = readText("package.json");
  const line = text ? findLine(text, new RegExp(`"${escapeRegExp(depName)}"\\s*:`)) : null;
  return addEvidence({ category, claim, file: "package.json", line, excerpt: line ? getLine(text, line) : depName });
}

function addEvidence({ category, claim, file, line = null, excerpt = "" }) {
  const item = {
    id: `E${String(evidence.length + 1).padStart(4, "0")}`,
    category,
    claim,
    file,
    line,
    excerpt: cleanExcerpt(excerpt)
  };
  evidence.push(item);
  return item.id;
}

function cleanExcerpt(value) {
  return String(value || "").trim().replace(/\s+/g, " ").slice(0, 240);
}

function findLine(text, pattern) {
  const lines = text.split(/\r?\n/);
  for (let i = 0; i < lines.length; i += 1) {
    if (pattern.test(lines[i])) return i + 1;
  }
  return null;
}

function getLine(text, line) {
  return text.split(/\r?\n/)[line - 1] || "";
}

function escapeRegExp(value) {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function detectPackageManager() {
  const locks = [
    ["pnpm-lock.yaml", "pnpm"],
    ["yarn.lock", "yarn"],
    ["package-lock.json", "npm"],
    ["bun.lockb", "bun"],
    ["bun.lock", "bun"]
  ];
  return locks.filter(([file]) => fs.existsSync(path.join(root, file))).map(([file, manager]) => ({ file, manager }));
}

function detectConfigFiles() {
  const candidates = [
    "next.config.js", "next.config.mjs", "next.config.ts",
    "vite.config.js", "vite.config.ts", "vite.config.mjs",
    "tsconfig.json", "jsconfig.json",
    "tailwind.config.js", "tailwind.config.ts", "tailwind.config.cjs", "tailwind.config.mjs",
    "postcss.config.js", "postcss.config.cjs", "components.json",
    "eslint.config.js", ".eslintrc", ".eslintrc.js", ".eslintrc.json", ".eslintrc.cjs",
    ".prettierrc", ".prettierrc.json", "prettier.config.js",
    "vitest.config.ts", "vitest.config.js", "jest.config.js", "jest.config.ts",
    "playwright.config.ts", "playwright.config.js", "cypress.config.ts", "cypress.config.js",
    "storybook.config.ts", ".storybook/main.ts", ".storybook/main.js"
  ];
  return candidates.filter((file) => fs.existsSync(path.join(root, file))).map((file) => ({
    file,
    evidence: addEvidence({ category: "config", claim: `Config file exists: ${file}`, file, excerpt: file })
  }));
}

function extractAliases() {
  const aliases = [];
  for (const file of ["tsconfig.json", "jsconfig.json"]) {
    const parsed = readJsonFile(file);
    const paths = parsed.value?.compilerOptions?.paths;
    if (!paths) continue;
    for (const [alias, targets] of Object.entries(paths)) {
      aliases.push({
        alias,
        targets,
        evidence: addEvidence({ category: "aliases", claim: `Path alias ${alias} is configured`, file, excerpt: `${alias}: ${JSON.stringify(targets)}` })
      });
    }
  }
  return aliases;
}

function summarizeDirectories() {
  const dirs = new Map();
  for (const file of sourceFiles) {
    const parts = rel(file).split("/");
    const key = parts.length > 1 ? parts[0] : ".";
    dirs.set(key, (dirs.get(key) || 0) + 1);
  }
  const notable = ["src", "app", "pages", "components", "features", "modules", "lib", "hooks", "stores", "services", "api", "styles", "test", "tests", "__tests__"];
  return Array.from(dirs.entries())
    .sort((a, b) => b[1] - a[1])
    .map(([dir, sourceFileCount]) => ({
      dir,
      sourceFileCount,
      notable: notable.includes(dir),
      evidence: addEvidence({ category: "directories", claim: `Directory ${dir} contains ${sourceFileCount} source files`, file: dir, excerpt: `${dir}/` })
    }));
}

function detectDependencySignals() {
  return {
    frameworks: depsMatching(["next", "vite", "react-scripts", "@remix-run/react", "react-router-dom", "react", "react-dom"]),
    ui: depsMatching(["@radix-ui/react-dialog", "@radix-ui/react-slot", "@headlessui/react", "@mui/material", "antd", "@chakra-ui/react", "@mantine/core", "lucide-react", "class-variance-authority"]),
    state: depsMatching(["@reduxjs/toolkit", "react-redux", "zustand", "jotai", "recoil", "mobx", "xstate", "valtio"]),
    data: depsMatching(["@tanstack/react-query", "react-query", "swr", "axios", "graphql", "@apollo/client", "urql", "relay-runtime"]),
    styling: depsMatching(["tailwindcss", "styled-components", "@emotion/react", "@emotion/styled", "sass", "less", "@vanilla-extract/css", "tailwind-merge", "clsx"]),
    forms: depsMatching(["react-hook-form", "formik", "zod", "yup", "valibot"]),
    tables: depsMatching(["@tanstack/react-table", "react-table", "ag-grid-react", "@mui/x-data-grid"]),
    tests: depsMatching(["vitest", "jest", "@testing-library/react", "@playwright/test", "cypress", "storybook"])
  };
}

function detectRoutes() {
  const routes = [];
  for (const file of sourceFiles) {
    const r = rel(file);
    if (/(^|\/)app\/.*\/?(page|layout|route|loading|error|not-found|template)\.(tsx|jsx|ts|js|mdx)$/.test(r)) {
      routes.push({ type: "next-app-router", file: r, evidence: addEvidence({ category: "routing", claim: "Next App Router convention file", file: r, excerpt: r }) });
    }
    if (/(^|\/)pages\/.*\.(tsx|jsx|ts|js|mdx)$/.test(r)) {
      routes.push({ type: "next-pages-router", file: r, evidence: addEvidence({ category: "routing", claim: "Next Pages Router convention file", file: r, excerpt: r }) });
    }
  }
  for (const match of searchSource(/\breact-router-dom\b|createBrowserRouter|<Routes\b|<Route\b/g, "routing", "React Router usage")) {
    routes.push({ type: "react-router", file: match.file, line: match.line, evidence: match.evidence });
  }
  return routes.slice(0, 250);
}

function detectComponents() {
  const components = [];
  const componentDirPattern = /(^|\/)(components|ui|widgets|features|modules)(\/|$)/;
  for (const file of sourceFiles) {
    const r = rel(file);
    const base = path.basename(r).replace(/\.(tsx|jsx|ts|js|mdx)$/, "");
    const text = readText(r);
    if (!text) continue;
    const names = new Set();
    if (/^[A-Z][A-Za-z0-9]+$/.test(base)) names.add(base);
    for (const pattern of [
      /export\s+default\s+function\s+([A-Z][A-Za-z0-9_]*)/g,
      /export\s+function\s+([A-Z][A-Za-z0-9_]*)/g,
      /function\s+([A-Z][A-Za-z0-9_]*)\s*\(/g,
      /export\s+const\s+([A-Z][A-Za-z0-9_]*)\s*=/g,
      /const\s+([A-Z][A-Za-z0-9_]*)\s*=/g
    ]) {
      for (const match of text.matchAll(pattern)) names.add(match[1]);
    }
    if (!names.size) continue;
    const hasJsx = /<[A-Za-z][A-Za-z0-9.:]*(\s|>|\/>)/.test(text);
    const inComponentDir = componentDirPattern.test(r);
    if (!hasJsx && !inComponentDir) continue;
    const firstName = Array.from(names)[0];
    const line = findLine(text, new RegExp(`\\b${escapeRegExp(firstName)}\\b`));
    components.push({
      file: r,
      names: Array.from(names).sort(),
      inComponentDir,
      hasJsx,
      evidence: addEvidence({ category: "components", claim: `Component candidate ${firstName}`, file: r, line, excerpt: line ? getLine(text, line) : r })
    });
  }
  return components.slice(0, 300);
}

function detectStyling() {
  const cssModules = textFiles.filter((file) => /\.module\.(css|scss|sass|less)$/.test(file)).map((file) => rel(file));
  const globalStyles = textFiles.filter((file) => /(globals|global|index|app)\.(css|scss|sass|less)$/.test(path.basename(file))).map((file) => rel(file));
  const tailwindUsage = searchSource(/\bclassName\s*=\s*["'`{][^"'`}]*(bg-|text-|flex|grid|p-|m-|rounded|shadow|border)/g, "styling", "Tailwind-like utility classes");
  const cvaUsage = searchSource(/\bcva\s*\(|class-variance-authority|tailwind-merge|twMerge\b/g, "styling", "Variant or class composition utility");
  const styledUsage = searchSource(/\bstyled\.[a-z]+|styled\(|@emotion\/styled|styled-components/g, "styling", "CSS-in-JS usage");
  return {
    tailwindConfig: configFiles.filter((item) => item.file.startsWith("tailwind.config")),
    componentsJson: configFiles.filter((item) => item.file === "components.json"),
    cssModules: cssModules.slice(0, 100).map((file) => ({ file, evidence: addEvidence({ category: "styling", claim: "CSS module file", file, excerpt: file }) })),
    globalStyles: globalStyles.slice(0, 50).map((file) => ({ file, evidence: addEvidence({ category: "styling", claim: "Global style file", file, excerpt: file }) })),
    tailwindUsage: tailwindUsage.slice(0, 80),
    cvaUsage: cvaUsage.slice(0, 80),
    styledUsage: styledUsage.slice(0, 80),
    shadcnLike: detectShadcnLike()
  };
}

function detectShadcnLike() {
  const files = sourceFiles.map((file) => rel(file));
  const uiFiles = files.filter((file) => /(^|\/)(components|src\/components)\/ui\//.test(file));
  const cnUsage = searchSource(/\bfunction\s+cn\b|\bconst\s+cn\s*=|\bcn\(/g, "styling", "cn utility usage");
  return {
    uiFiles: uiFiles.slice(0, 100).map((file) => ({ file, evidence: addEvidence({ category: "components", claim: "Shared UI file under components/ui", file, excerpt: file }) })),
    cnUsage: cnUsage.slice(0, 80)
  };
}

function detectState() {
  const imports = searchSource(/\b(createSlice|configureStore|useSelector|useDispatch|zustand|create\(|atom\(|useAtom|RecoilRoot|createContext|useReducer)\b/g, "state", "State management signal");
  const providers = searchSource(/\b(Provider|QueryClientProvider|RecoilRoot|JotaiProvider)\b/g, "state", "Provider setup signal");
  return {
    dependencySignals: dependencySignals.state,
    imports: imports.slice(0, 120),
    providers: providers.slice(0, 120)
  };
}

function detectDataFetching() {
  const imports = searchSource(/\b(useQuery|useMutation|QueryClient|SWRConfig|useSWR|axios|fetch\(|graphql|ApolloProvider|createClient)\b/g, "data-fetching", "Data fetching signal");
  const apiFiles = sourceFiles.map((file) => rel(file)).filter((file) => /(^|\/)(api|apis|services|service|client|clients|queries|request|requests)\//.test(file));
  return {
    dependencySignals: dependencySignals.data,
    imports: imports.slice(0, 160),
    apiFiles: apiFiles.slice(0, 160).map((file) => ({ file, evidence: addEvidence({ category: "data-fetching", claim: "API or service layer path", file, excerpt: file }) }))
  };
}

function detectFormsTablesDialogs() {
  return {
    forms: {
      dependencySignals: dependencySignals.forms,
      codeSignals: searchSource(/\b(useForm|Controller|Formik|zodResolver|yupResolver|z\.object)\b/g, "forms", "Form validation signal").slice(0, 100)
    },
    tables: {
      dependencySignals: dependencySignals.tables,
      codeSignals: searchSource(/\b(useReactTable|createColumnHelper|DataGrid|AgGridReact|ColumnDef)\b/g, "tables", "Table component signal").slice(0, 100)
    },
    dialogs: {
      dependencySignals: depsMatching(["@radix-ui/react-dialog", "@headlessui/react"]),
      codeSignals: searchSource(/\b(Dialog|Modal|Drawer|Sheet|AlertDialog)\b/g, "dialogs", "Dialog or modal signal").slice(0, 100)
    }
  };
}

function detectTesting() {
  const testFiles = allFiles.map((file) => rel(file)).filter((file) => /(\.test\.|\.spec\.|__tests__|\/tests?\/|\/e2e\/)/.test(file));
  const scripts = packageJson.value?.scripts || {};
  const testScripts = Object.fromEntries(Object.entries(scripts).filter(([name]) => /test|e2e|storybook|coverage/.test(name)));
  return {
    dependencySignals: dependencySignals.tests,
    testScripts,
    testFiles: testFiles.slice(0, 200).map((file) => ({ file, evidence: addEvidence({ category: "testing", claim: "Test-related file", file, excerpt: file }) }))
  };
}

function detectQuality() {
  const scripts = packageJson.value?.scripts || {};
  const qualityScripts = Object.fromEntries(Object.entries(scripts).filter(([name]) => /lint|format|type|check|build/.test(name)));
  return {
    scripts: qualityScripts,
    configs: configFiles.filter((item) => /eslint|prettier|tsconfig|vite|next|vitest|jest|playwright|cypress/.test(item.file))
  };
}

function detectInstructionFiles() {
  const instructionPatterns = [
    /^AGENTS\.md$/,
    /^CLAUDE\.md$/,
    /^GEMINI\.md$/,
    /^README(\.[a-z]+)?$/i,
    /^docs\//,
    /^\.cursor\/rules\//,
    /^\.cursorrules$/
  ];
  return allFiles.map((file) => rel(file))
    .filter((file) => instructionPatterns.some((pattern) => pattern.test(file)))
    .slice(0, 200)
    .map((file) => ({ file, evidence: addEvidence({ category: "instructions", claim: "Repo instruction or documentation file", file, excerpt: file }) }));
}

function buildUncertainties() {
  const items = [];
  if (!packageJson.exists) items.push("No package.json found; project root may be wrong or project may not be Node-based.");
  if (!sourceFiles.length) items.push("No React source files were found within the scan limit.");
  if (!routeSignals.length) items.push("No route evidence found; routing may be custom, generated, or outside scanned files.");
  if (!componentSignals.length) items.push("No component candidates found; component naming or file layout may be nonstandard.");
  if (!testingSignals.testFiles.length && !Object.keys(testingSignals.testScripts).length) items.push("No test files or test scripts found.");
  if (allFiles.omitted) items.push(`Scan hit the max file limit; ${allFiles.omitted} traversal branches were omitted.`);
  return items;
}

function searchSource(pattern, category, claim) {
  const results = [];
  for (const file of sourceFiles) {
    const r = rel(file);
    const text = readText(r);
    if (!text) continue;
    const lines = text.split(/\r?\n/);
    for (let i = 0; i < lines.length; i += 1) {
      pattern.lastIndex = 0;
      if (pattern.test(lines[i])) {
        results.push({
          file: r,
          line: i + 1,
          excerpt: cleanExcerpt(lines[i]),
          evidence: addEvidence({ category, claim, file: r, line: i + 1, excerpt: lines[i] })
        });
        break;
      }
    }
  }
  return results;
}

function renderEvidenceMarkdown(facts) {
  const byCategory = new Map();
  for (const item of facts.evidence) {
    if (!byCategory.has(item.category)) byCategory.set(item.category, []);
    byCategory.get(item.category).push(item);
  }

  const lines = [
    "# Frontend Blueprint Evidence",
    "",
    `- Scanner: ${facts.scanner.name} ${facts.scanner.version}`,
    `- Generated: ${facts.scanner.generatedAt}`,
    `- Root: ${facts.scanner.root}`,
    `- Files scanned: ${facts.scanner.limits.scannedFiles}`,
    `- Source files scanned: ${facts.scanner.limits.scannedSourceFiles}`,
    ""
  ];

  for (const [category, items] of Array.from(byCategory.entries()).sort(([a], [b]) => a.localeCompare(b))) {
    lines.push(`## ${category}`, "");
    for (const item of items) {
      const location = item.line ? `${item.file}:${item.line}` : item.file;
      lines.push(`- ${item.id} ${location} - ${item.claim}`);
      if (item.excerpt) lines.push(`  - \`${escapeBackticks(item.excerpt)}\``);
    }
    lines.push("");
  }

  if (facts.uncertainties.length) {
    lines.push("## Scanner Uncertainties", "");
    for (const item of facts.uncertainties) lines.push(`- ${item}`);
    lines.push("");
  }

  return `${lines.join("\n")}\n`;
}

function escapeBackticks(value) {
  return value.replace(/`/g, "\\`");
}
