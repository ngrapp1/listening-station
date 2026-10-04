#!/usr/bin/env node
// PLAN.md §3b: "No magic numbers in shader or CSS source; a lint check fails
// the build if a literal appears where a parameter belongs."
//
// Scans every .wgsl, .glsl and .css file under src/. Structural numbers are
// allowed (0, 1, 2, 0.5, bit-op integers, 100%, 1px used as a unit
// multiplier, ...). Anything else needs to be a registry parameter, or the
// line must say why it is not: `// lint-allow: <reason>` (or /* lint-allow */).

import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const SRC = join(root, "src");

const SHADER_OK = new Set(["0", "1", "2", "0.0", "1.0", "2.0", "0.5", "0.", "1.", "2."]);
const CSS_OK = new Set(["0", "1", "100%", "-100%", "50%", "-50%", "100vh", "100vw", "1px", "1em", "1ms", "1s", "1deg", "1fr"]);

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p, out);
    else if (/\.(wgsl|glsl|css)$/.test(name)) out.push(p);
  }
  return out;
}

/** Remove comments, keeping line structure; returns [code lines, allow flags]. */
function strip(text) {
  const lines = text.split("\n");
  const allow = lines.map((l) => /lint-allow/.test(l));
  let src = text.replace(/\/\*[\s\S]*?\*\//g, (m) => m.replace(/[^\n]/g, " "));
  src = src.replace(/\/\/[^\n]*/g, (m) => " ".repeat(m.length));
  return [src.split("\n"), allow];
}

const problems = [];

for (const file of walk(SRC)) {
  const isCss = file.endsWith(".css");
  const [lines, allow] = strip(readFileSync(file, "utf8"));
  lines.forEach((line, i) => {
    line = String(line);
    if (allow[i]) return;
    if (isCss) {
      // Declarations only: text after the last "{" on the line, split on ";".
      const start = line.includes("{") ? line.lastIndexOf("{") + 1 : 0;
      let col = start;
      for (const part of line.slice(start).split(";")) {
        const colon = part.indexOf(":");
        if (colon >= 0 && !/^\s*@/.test(part)) {
          const at = col + colon + 1;
          const value = part.slice(colon + 1);
          // Hex colours are always a parameter's job.
          for (const m of value.matchAll(/#[0-9a-fA-F]{3,8}\b/g)) problems.push([file, i, at + m.index, m[0]]);
          for (const m of value.matchAll(/(?<![\w-])-?(\d*\.\d+|\d+)([a-z%]*)/gi)) {
            if (!CSS_OK.has(m[0])) problems.push([file, i, at + m.index, m[0]]);
          }
        }
        col += part.length + 1;
      }
    } else {
      // Binding/location indices are wiring, not values.
      line = line.replace(/@(group|binding|location)\(\s*\d+\s*\)/g, (m) => " ".repeat(m.length));
      for (const m of line.matchAll(/(?<![\w.])(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?([fuih])?(?![\w.])/g)) {
        const lit = m[0];
        if (m[3] === "u" || m[3] === "i") continue; // integer/bit ops
        if (SHADER_OK.has(lit.replace(/f$/, ""))) continue;
        problems.push([file, i, m.index, lit]);
      }
    }
  });
}

if (problems.length) {
  for (const [f, i, c, lit] of problems) console.error(`${relative(root, f)}:${i + 1}:${c + 1}: literal ${lit} — use a registry parameter (registry/params.toml) or mark the line lint-allow with a reason`);
  console.error(`\nlint-literals: ${problems.length} problem(s)`);
  process.exit(1);
}
console.log(`lint-literals: ${walk(SRC).length} files clean`);
