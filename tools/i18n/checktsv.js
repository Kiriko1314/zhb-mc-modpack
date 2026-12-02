// Validates translation TSVs against the missing-key table WITHOUT touching the pack.
const fs = require('fs');
const path = require('path');
const G = 'work/langgap';
const TRANS = 'work/trans';
const ns = process.argv[2] || 'thermal_shock';
const readJson = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8').replace(/^﻿/, '')); } catch { return null; } };
const cjk = v => /[\u3400-\u9fff]/.test(String(v));
const ph = s => (String(s).match(/%[0-9*\$a-z]/g) || []).length;

const raw = readJson(path.join(G, 'miss', ns + '.json')) || {};
const files = fs.readdirSync(TRANS).filter(f => f.endsWith('.tsv') && f.startsWith(ns));
const problems = [];
const covered = new Set();
let lines = 0;

for (const f of files) {
  const text = fs.readFileSync(path.join(TRANS, f), 'utf8');
  if (text.includes('\r')) problems.push(f + ': 含 CR 回车');
  const parts = text.split(/\n/);
  if (parts[parts.length - 1] !== '') problems.push(f + ': 末尾缺少换行');
  let n = 0;
  for (const line of parts) {
    if (!line.trim()) continue;
    n++;
    const tabs = line.split('\t').length - 1;
    if (tabs !== 1) { problems.push(f + ': 制表符 ' + tabs + ' 个 -> ' + line.slice(0, 50)); continue; }
    const i = line.indexOf('\t');
    const k = line.slice(0, i), v = line.slice(i + 1);
    if (!(k in raw)) { problems.push(f + ': 键不在缺失表 -> ' + k.slice(0, 60)); continue; }
    if (covered.has(k)) problems.push(f + ': 与其他文件重复 -> ' + k.slice(0, 60));
    covered.add(k);
    if (!cjk(v) && /[A-Za-z]{3}/.test(raw[k])) problems.push(f + ': 未译成中文 -> ' + k.slice(0, 50) + ' = ' + v.slice(0, 30));
    if (ph(raw[k]) !== ph(v)) problems.push(f + ': 占位符数量不符 ' + k.slice(0, 50) + ' (' + ph(raw[k]) + ' -> ' + ph(v) + ')');
    if (/\t/.test(v)) problems.push(f + ': 译文含制表符 -> ' + k.slice(0, 50));
  }
  lines += n;
  console.log(f + ': ' + n + ' 行');
}

// which pending keys of this namespace are still not covered?
const pendingGroups = {
  'block/fluid/biome/effect/...': /^(block|fluid|biome|effect|item_group|gamerule|key|death)\./,
  'item': /^item\./,
  'entity': /^entity\./,
  'subtitles': /^subtitles\./,
  'advancements': /^advancements\./,
  'gui': /^gui\./,
  'jei': /^jei\./,
  'painting': /^painting\./
};
console.log('\n已覆盖 ' + covered.size + ' / ' + lines + ' 行');
for (const [g, re] of Object.entries(pendingGroups)) {
  const all = Object.keys(raw).filter(k => re.test(k));
  const miss = all.filter(k => !covered.has(k));
  console.log('  ' + g + ': ' + (all.length - miss.length) + '/' + all.length + (miss.length ? '  缺 ' + miss.length + ' (例: ' + miss.slice(0, 2).map(k => k.slice(0, 40)).join(', ') + ')' : ''));
}
console.log(problems.length ? '\n!! ' + problems.length + ' 个问题：' : '\n无问题。');
problems.slice(0, 40).forEach(p => console.log('  ' + p));
