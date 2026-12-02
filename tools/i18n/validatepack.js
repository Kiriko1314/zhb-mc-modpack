const fs = require('fs');
const path = require('path');
const PACK = 'work/pack';
const cjk = v => /[\u3400-\u9fff]/.test(String(v));

function walk(dir, out = []) {
  for (const f of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, f.name);
    if (f.isDirectory()) walk(p, out);
    else if (f.name === 'zh_cn.json') out.push(p);
  }
  return out;
}

const files = walk(path.join(PACK, 'assets'));
let total = 0, problems = [];
for (const f of files) {
  const raw = fs.readFileSync(f, 'utf8').replace(/^﻿/, '');
  let j;
  try { j = JSON.parse(raw); } catch (e) { problems.push('JSON 解析失败 ' + f + ' -> ' + e.message); continue; }
  const keys = [...raw.matchAll(/^\s*"((?:[^"\\]|\\.)*)"\s*:/gm)].map(m => m[1]);
  const seen = new Set(), dup = [];
  for (const k of keys) { if (seen.has(k)) dup.push(k); seen.add(k); }
  if (dup.length) problems.push('重复键 ' + f + ' -> ' + dup.slice(0, 5).join(', '));
  const noCJK = Object.entries(j).filter(([, v]) => typeof v === 'string' && !cjk(v)).map(([k]) => k);
  const notString = Object.entries(j).filter(([, v]) => typeof v !== 'string').map(([k]) => k);
  if (notString.length) problems.push('值不是字符串 ' + f + ' -> ' + notString.slice(0, 5).join(', '));
  total += Object.keys(j).length;
  console.log(String(Object.keys(j).length).padStart(5) + '  ' + path.relative(path.join(PACK, 'assets'), f).replace(/\\/g, '/') + (noCJK.length ? '   非中文值 ' + noCJK.length : ''));
}
console.log('\n文件数 ' + files.length + '，键总数 ' + total);
if (problems.length) { console.log('\n!! 问题：'); problems.forEach(p => console.log('  ' + p)); }
else console.log('全部 JSON 有效，无重复键。');
