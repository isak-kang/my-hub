// License checks and notices for what this app ships.
//   node scripts/licenses.mjs check    fail if a dependency has a license we cannot ship
//   node scripts/licenses.mjs notices  write dist/THIRD_PARTY_LICENSES.txt (run after vite build)
//
// "Shipped" means production dependencies (package.json "dependencies"): their code and
// fonts end up in dist/. Build tools live in devDependencies and are not distributed,
// except the few in SHIPPED_DEV whose CSS or copied code does end up in dist/.
import { execFileSync } from "node:child_process"
import { existsSync, readdirSync, readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"

// Licenses that allow shipping the code in a closed or public app, with attribution.
const SHIPPABLE = new Set([
  "MIT",
  "ISC",
  "Apache-2.0",
  "BSD-2-Clause",
  "BSD-3-Clause",
  "0BSD",
  "Unlicense",
  "CC0-1.0",
  "BlueOak-1.0.0",
  "OFL-1.1", // fonts: the license must travel with the font files (see notices)
])
// devDependencies whose output is in dist/: CSS imported in src/index.css, and shadcn,
// whose component code is copied into src/components/ui.
const SHIPPED_DEV = new Set(["tailwindcss", "tw-animate-css", "shadcn"])

// Licenses we do not accept even for build tools, because they can reach the output
// or the repository (strong copyleft, non-commercial, no license).
const FORBIDDEN =
  /(^|[^L])GPL|AGPL|SSPL|EUPL|CC-BY-NC|CC-BY-ND|BUSL|Commons-Clause|UNLICENSED|Unknown/i

function licenses(scope) {
  const out = execFileSync(
    "pnpm",
    ["licenses", "list", `--${scope}`, "--json"],
    {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "ignore"],
    }
  )
  const byLicense = out.trim() ? JSON.parse(out) : {}
  return Object.entries(byLicense).flatMap(([license, pkgs]) =>
    pkgs.map((pkg) => ({ ...pkg, license }))
  )
}

// "(MIT OR CC0-1.0)" is fine if any branch is fine; "A AND B" needs both.
function accepted(expr, ok) {
  const clean = expr.replace(/[()]/g, "").trim()
  if (/\sOR\s/i.test(clean))
    return clean.split(/\s+OR\s+/i).some((e) => accepted(e, ok))
  if (/\sAND\s/i.test(clean))
    return clean.split(/\s+AND\s+/i).every((e) => accepted(e, ok))
  return ok(clean)
}

function shipped() {
  const dev = licenses("dev").filter((pkg) => SHIPPED_DEV.has(pkg.name))
  const found = new Set(dev.map((pkg) => pkg.name))
  const lost = [...SHIPPED_DEV].filter((name) => !found.has(name))
  if (lost.length) {
    console.error(
      `SHIPPED_DEV lists ${lost.join(", ")}, which are not in devDependencies.`
    )
    process.exit(1)
  }
  return [...licenses("prod"), ...dev]
}

function check() {
  const problems = []
  for (const pkg of shipped()) {
    if (!accepted(pkg.license, (l) => SHIPPABLE.has(l))) {
      problems.push(
        `shipped: ${pkg.name} is ${pkg.license}, which is not in the shippable list`
      )
    }
  }
  for (const pkg of licenses("dev")) {
    if (accepted(pkg.license, (l) => FORBIDDEN.test(l))) {
      problems.push(
        `devDependencies: ${pkg.name} is ${pkg.license}, which is not allowed`
      )
    }
  }
  if (problems.length) {
    console.error(problems.join("\n"))
    console.error("\nSee THIRD_PARTY_NOTICES.md for the license policy.")
    process.exit(1)
  }
  console.log("licenses: ok")
}

// LICENSE / NOTICE files at the package root, else one level down (e.g. pretendard/dist).
function legalFiles(dir) {
  const pick = (d) =>
    existsSync(d)
      ? readdirSync(d, { withFileTypes: true })
          .filter(
            (e) => e.isFile() && /^(licen[cs]e|copying|notice)/i.test(e.name)
          )
          .map((e) => join(d, e.name))
      : []
  const top = pick(dir)
  if (top.length) return top
  for (const sub of ["dist", "docs"]) {
    const found = pick(join(dir, sub))
    if (found.length) return found
  }
  return []
}

// A package published without its license file: keep a copy of the upstream text in
// licenses/<name>.txt (scoped names: "@scope__name.txt").
function vendoredLicense(name) {
  const file = join("licenses", `${name.replace("/", "__")}.txt`)
  return existsSync(file) ? [file] : []
}

function notices() {
  const pkgs = shipped().sort((a, b) => a.name.localeCompare(b.name))
  const parts = [
    "Third-party software included in this build",
    "=".repeat(44),
    "",
    "This file lists the open-source packages and fonts bundled in this app, with their",
    "license texts, as their licenses require.",
    "",
  ]
  const missing = []
  for (const pkg of pkgs) {
    const shipped = legalFiles(pkg.paths[0])
    const files = shipped.length ? shipped : vendoredLicense(pkg.name)
    if (!files.length) missing.push(pkg.name)
    parts.push(
      "-".repeat(72),
      `${pkg.name}@${pkg.versions.join(", ")}  (${pkg.license})`
    )
    if (pkg.homepage) parts.push(pkg.homepage)
    parts.push("")
    for (const file of files) parts.push(readFileSync(file, "utf8").trim(), "")
  }
  if (missing.length) {
    console.error(
      `notices: no license text for ${missing.join(", ")}.\n` +
        "Save the upstream license as licenses/<name>.txt (see THIRD_PARTY_NOTICES.md)."
    )
    process.exit(1)
  }
  writeFileSync(join("dist", "THIRD_PARTY_LICENSES.txt"), parts.join("\n"))
  console.log(
    `notices: ${pkgs.length} packages -> dist/THIRD_PARTY_LICENSES.txt`
  )
}

const command = process.argv[2]
if (command === "check") check()
else if (command === "notices") notices()
else {
  console.error("usage: node scripts/licenses.mjs <check|notices>")
  process.exit(2)
}
