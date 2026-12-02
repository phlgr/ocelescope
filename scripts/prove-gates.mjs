#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const corpus = path.join(root, "scripts", "slop-corpus");
const cases = JSON.parse(
  fs.readFileSync(path.join(corpus, "cases.json"), "utf8"),
);

const plantDirs = [
  ...new Set(cases.map((c) => path.join(root, path.dirname(c.plantAt)))),
];
const removePlants = () => {
  for (const dir of plantDirs) fs.rmSync(dir, { recursive: true, force: true });
};

const run = (command, args) => {
  const result = spawnSync(command, args, {
    cwd: root,
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
  });
  if (result.error) throw result.error;
  return result;
};

const oxlintFindings = (files) => {
  const bin = path.join(root, "node_modules", ".bin", "oxlint");
  const result = run(bin, [
    "--type-aware",
    "-c",
    "src/frontend/.oxlintrc.json",
    "-f",
    "json",
    ...files,
  ]);
  const report = JSON.parse(result.stdout);
  const found = new Map();
  for (const diagnostic of report.diagnostics) {
    const file = path.resolve(root, diagnostic.filename);
    if (!found.has(file)) found.set(file, new Set());
    found.get(file).add(diagnostic.code);
  }
  return (c) => found.get(path.join(root, c.plantAt))?.has(c.expect) ?? false;
};

const importLinterFindings = () => {
  const result = run("uv", ["run", "lint-imports", "--no-cache"]);
  const broken = new Set(
    result.stdout
      .split("\n")
      .filter((line) => line.endsWith(" BROKEN"))
      .map((line) => line.slice(0, -" BROKEN".length).trim()),
  );
  return (c) => broken.has(c.expect);
};

for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => {
    removePlants();
    process.exit(130);
  });
}

removePlants();
let caught;
try {
  for (const c of cases) {
    const target = path.join(root, c.plantAt);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.copyFileSync(path.join(corpus, "fixtures", c.fixture), target);
  }
  const byGate = {
    oxlint: oxlintFindings(
      cases.filter((c) => c.gate === "oxlint").map((c) => c.plantAt),
    ),
    "import-linter": importLinterFindings(),
  };
  caught = cases.map((c) => {
    const check = byGate[c.gate];
    if (!check) throw new Error(`${c.id}: unknown gate "${c.gate}"`);
    return check(c);
  });
} finally {
  removePlants();
}

const width = Math.max(...cases.map((c) => c.id.length));
cases.forEach((c, i) => {
  const mark = caught[i] ? "caught" : "MISSED";
  console.log(`${mark}  ${c.id.padEnd(width)}  ${c.gate}: ${c.expect}`);
});
const missed = caught.filter((hit) => !hit).length;
console.log(
  `\n${cases.length - missed}/${cases.length} planted examples caught by their gate.`,
);
process.exit(missed ? 1 : 0);
