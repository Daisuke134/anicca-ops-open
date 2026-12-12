#!/usr/bin/env node
// gate.js — pixelmatch pass/fail gate (Issue #1279, anicca-ops)
// diff.js only prints a diff percentage and always exits 0. This wrapper
// turns the number into a verdict: exit 0 = inside the surface's proven
// pass range, exit 1 = outside, exit 2 = usage/input error.
// Pass ranges are the measured ranges from the 2026-11-15 rebuild
// verification (AGENTS.md / Issue #1279), with the EN surface recalibrated
// 2026-12-12 to the frozen text-only format's measured winner-reference
// distribution (files/pixelmatch-band-2026-12-12/EN-BAND-RECALIBRATION.md):
//   jp    1.8–3.0 %   (Japanese slideshow surfaces)
//   en    2.0–7.5 %   (English surfaces; recalibrated 2026-12-12)
//   honne 2.7–4.8 %   (Honne surfaces)
// Usage:
//   node gate.js <jp|en|honne> <imgA.png> <imgB.png> [label]
//   node gate.js --check-pct <jp|en|honne> <pct>   (verdict logic only, for tests)
// Note: pixelmatch cannot detect clipped text edges etc.; those remain
// visual-only checks (recorded as such in the best-practice audit).
const fs = require('fs');

const RANGES = {
  jp: [1.8, 3.0],
  en: [2.0, 7.5],
  honne: [2.7, 4.8],
};

function verdict(surface, pct) {
  const r = RANGES[surface];
  if (!r) return null;
  return pct >= r[0] && pct <= r[1];
}

function report(surface, pct, label) {
  const ok = verdict(surface, pct);
  const [lo, hi] = RANGES[surface];
  console.log(
    `${label ? label + ': ' : ''}surface=${surface} diff=${pct.toFixed(1)}% range=${lo}-${hi}% verdict=${ok ? 'PASS' : 'FAIL'}`
  );
  return ok;
}

const args = process.argv.slice(2);

if (args[0] === '--check-pct') {
  const surface = args[1];
  const pct = Number(args[2]);
  if (!RANGES[surface] || !Number.isFinite(pct)) {
    console.error('usage: gate.js --check-pct <jp|en|honne> <pct>');
    process.exit(2);
  }
  process.exit(report(surface, pct, 'check-pct') ? 0 : 1);
}

const [surface, fileA, fileB, label] = args;
if (!RANGES[surface] || !fileA || !fileB) {
  console.error('usage: gate.js <jp|en|honne> <imgA.png> <imgB.png> [label]');
  process.exit(2);
}

let a, b;
try {
  const { PNG } = require('pngjs');
  a = PNG.sync.read(fs.readFileSync(fileA));
  b = PNG.sync.read(fs.readFileSync(fileB));
} catch (e) {
  console.error(`gate: cannot read input PNGs: ${e.message}`);
  process.exit(2);
}
if (a.width !== b.width || a.height !== b.height) {
  console.error(`gate: dimension mismatch ${a.width}x${a.height} vs ${b.width}x${b.height} (run prep.py first)`);
  process.exit(2);
}

const pixelmatch = require('pixelmatch');
const { width, height } = a;
const n = pixelmatch(a.data, b.data, null, width, height, { threshold: 0.1 });
const pct = (100 * n) / (width * height);
process.exit(report(surface, pct, label) ? 0 : 1);
