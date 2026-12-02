// Replaces English item names inside thermal_shock recipe-label strings with the
// Chinese names already translated for that item's own key, so labels match tooltips.
const fs = require('fs');
const path = require('path');
const G = 'work/langgap';
const PACK = 'work/pack/assets';
const NS = process.argv[2] || 'thermal_shock';
const dry = process.argv.includes('--dry');

const readJson = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8').replace(/^﻿/, '')); } catch { return null; } };

const raw = readJson(path.join(G, 'miss', NS + '.json')) || {};
const pack = readJson(path.join(PACK, NS, 'lang', 'zh_cn.json')) || {};

// English display name -> Chinese display name, from the name keys we already translated.
const dict = new Map();
for (const [k, v] of Object.entries(pack)) {
  if (!/^(item|block|entity|fluid|effect)\./.test(k)) continue;
  const src = raw[k];
  if (src == null) continue;
  const en = String(src).replace(/§./g, '').trim();
  const cn = String(v).replace(/§./g, '').trim();
  if (!en || !cn || en === cn) continue;
  if (!/[A-Za-z]{2}/.test(en)) continue;
  const prev = dict.get(en.toLowerCase());
  if (prev && prev !== cn) dict.set(en.toLowerCase(), prev); // keep first, avoid churn
  else dict.set(en.toLowerCase(), cn);
}

let changed = 0, touched = 0;
const out = {};
for (const [k, v] of Object.entries(pack)) {
  if (!/^(gui|jei|tooltips?|text)\./.test(k)) continue;
  if (typeof v !== 'string' || !v.includes('>')) continue;
  touched++;
  const nv = v.replace(/(^|\n)(> ?)([^\n]+?)( x\d+)?$/gm, (m, pre, arrow, body, qty) => {
    const clean = body.replace(/§./g, '').trim();
    const hit = dict.get(clean.toLowerCase());
    if (!hit) return m;
    changed++;
    return pre + arrow + hit + (qty || '');
  });
  if (nv !== v) out[k] = nv;
}

console.log(NS + ': 词条 ' + dict.size + ' 条，扫描 ' + touched + ' 个键，替换 ' + changed + ' 处，涉及 ' + Object.keys(out).length + ' 个键');
if (dry) {
  Object.entries(out).slice(0, 15).forEach(([k, v]) => console.log('  ' + k + '  ->  ' + v));
} else {
  fs.writeFileSync(path.join(PACK, NS, 'lang', 'zh_cn.json'), JSON.stringify({ ...pack, ...out }, null, 1));
  console.log('已写回 ' + path.join(PACK, NS, 'lang', 'zh_cn.json'));
}
