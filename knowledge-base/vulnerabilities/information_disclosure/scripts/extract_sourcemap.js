#!/usr/bin/env node
/*
 * extract_sourcemap.js — unpack `sourcesContent` from a .js.map back into real source files.
 *
 * Usage:  node extract_sourcemap.js <app.js.map> [outdir]
 *         (default outdir: ./extracted_files)
 *
 * Validation bar: the extracted tree must contain identifiable APPLICATION source — component
 * files, API clients, business logic. A tree that is only webpack bootstrap / vendor runtime is
 * NOT a finding. Maps with null or empty sourcesContent are stripped — also not a finding.
 *
 * After extracting, sweep for build-time secrets:
 *     grep -r "NEXT_PUBLIC_" extracted_files/ | cut -d= -f1 | sort -u
 *   plus the provider patterns in ../payloads/secret_regex_patterns.md
 */
const fs = require('fs');
const path = require('path');

const mapFile = process.argv[2];
const outDir = process.argv[3] || 'extracted_files';

if (!mapFile) {
  console.error('usage: node extract_sourcemap.js <app.js.map> [outdir]');
  process.exit(1);
}

const map = JSON.parse(fs.readFileSync(mapFile, 'utf8'));

if (!Array.isArray(map.sourcesContent) || map.sourcesContent.every((c) => !c)) {
  console.error('sourcesContent is absent or empty — this map is stripped. Not a finding.');
  process.exit(2);
}

let written = 0;
let vendorOnly = 0;

map.sources.forEach((src, i) => {
  const content = map.sourcesContent[i];
  if (!content) return;

  // Normalise webpack-style prefixes and refuse to escape outDir
  const rel = src.replace(/^(webpack:\/\/|webpack:\/\/\/|\.\/)/, '').replace(/^(\.\.\/)+/, '');
  const dest = path.resolve(outDir, rel);
  if (!dest.startsWith(path.resolve(outDir) + path.sep)) return;

  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.writeFileSync(dest, content);
  written++;
  if (/node_modules|webpack\/bootstrap|webpack\/runtime/.test(rel)) vendorOnly++;
});

console.log(`Extracted ${written} files to ${outDir}/`);
console.log(`  vendor/runtime files: ${vendorOnly}`);
console.log(`  application files:    ${written - vendorOnly}`);
if (written - vendorOnly === 0) {
  console.log('  -> only bundler runtime recovered. NOT reportable on its own.');
}
