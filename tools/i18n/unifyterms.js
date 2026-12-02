// Normalizes proper nouns across all thermal_shock chunks.
// Dictionary is derived from the item/block/entity/fluid/effect name keys the agents
// already translated, so prose and recipe labels agree with the tooltips by construction.
// A manual table covers coined terms that have no name key of their own.
const fs = require('fs');
const path = require('path');
const TRANS = 'work/trans';
const G = 'work/langgap';
const NS = 'thermal_shock';
const dry = process.argv.includes('--dry');

const readJson = f => { try { return JSON.parse(fs.readFileSync(f, 'utf8').replace(/^\uFEFF/, '')); } catch { return null; } };
const miss = readJson(path.join(G, 'miss', NS + '.json')) || {};

const files = fs.readdirSync(TRANS).filter(f => f.startsWith(NS + '.') && f.endsWith('.tsv'));
const rows = [];
for (const f of files) {
  const lines = fs.readFileSync(path.join(TRANS, f), 'utf8').split(/\r?\n/);
  const keep = [];
  for (const line of lines) {
    if (!line.trim() || line[0] === '#') { keep.push(line); continue; }
    const i = line.indexOf('\t');
    keep.push([line.slice(0, i), line.slice(i + 1)]);
  }
  rows.push({ f, lines: keep });
}

const lookup = new Map();
for (const { lines } of rows) for (const e of lines) if (Array.isArray(e)) lookup.set(e[0], e[1]);

// --- auto dictionary from name keys ---
const dict = new Map();
const add = (en, cn) => {
  en = String(en).replace(/§./g, '').trim();
  cn = String(cn).replace(/§./g, '').trim();
  if (!en || !cn || en === cn) return;
  if (!/[A-Za-z]{3}/.test(en)) return;
  const key = en.toLowerCase();
  if (dict.has(key) && dict.get(key) !== cn) return; // first wins
  dict.set(key, cn);
};
for (const [k, v] of Object.entries(miss)) {
  if (!/^(item|block|entity|fluid|effect)\./.test(k)) continue;
  if (/\.desc(ription)?(_\d+)?$/.test(k)) continue;
  if (lookup.has(k)) add(v, lookup.get(k));
}

// --- manual table: coined terms with no name key, plus fixes the auto dict cannot infer ---
const MANUAL = {
  'Atlas': '阿特拉斯',
  'Skorio': '熔渣花',
  'Verdium': '翠金',
  'Glauko': '苍蓝草',
  'Hearthfly': '暖炉藤',
  'Nitelite': '夜光石',
  'Lunalemon': '月柠檬',
  'Mithral': '秘银',
  'Spice': '香料',
  'Flare Core': '照明弹核心',
  'Skorio Petal': '熔渣花瓣',
  'Skorio花瓣': '熔渣花瓣',
  'Cryonix Alloy': '寒晶合金',
  'Cryonix': '寒晶',
  'Enderite': '末影合金',
  'Voidflare': '虚空耀焰',
  'Sentry': '哨卫',
  'Rustsilk': '锈丝',
  'Squalls': '狂风兽',
  'EXP': '经验值',
  'Stellar废料': '星辰废料',
  'Violet海玻璃珠': '紫海玻璃珍珠',
  'Bioelectric Sac': '生物电囊',
  'Blizzard Project': 'Projekt Blizzard',
  'Vilebath Castle': 'Vilebath 城堡',
  'Lil\u2019 Jelly': '小凝胶',
  "Lil' Jelly": '小凝胶',
};
for (const [en, cn] of Object.entries(MANUAL)) dict.set(en.toLowerCase(), cn);

// Applied longest-first so "Bioelectric Sac" wins over "Bioelectric".
const terms = [...dict.entries()].sort((a, b) => b[0].length - a[0].length);
const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const patterns = terms.map(([en, cn]) => [new RegExp('(?<![A-Za-z])' + esc(en) + '(?![A-Za-z])', 'gi'), cn, en]);

// Keys whose values must stay verbatim: disc attributions, painting credits, template placeholders.
const skip = k => /\.desc$/.test(k) || /^painting\..*\.(author|title)$/.test(k);

let hits = 0, touchedKeys = 0;
const log = [];
for (const { lines } of rows) {
  for (const e of lines) {
    if (!Array.isArray(e)) continue;
    const [k, v] = e;
    if (skip(k)) continue;
    let nv = v;
    const codes = [];
    nv = nv.replace(/§./g, m => { codes.push(m); return '\uE000' + (codes.length - 1) + '\uE001'; });
    for (const [re, cn, en] of patterns) {
      if (!re.test(nv)) continue;
      re.lastIndex = 0;
      nv = nv.replace(re, cn);
    }
    nv = nv.replace(/\uE000(\d+)\uE001/g, (m, i) => codes[+i]);
    if (nv !== v) {
      let pv;
      do { pv = nv; nv = nv.replace(/([\u3400-\u9fff]) ([\u3400-\u9fff])/g, '$1$2'); } while (nv !== pv);
      hits++; touchedKeys++;
      e[1] = nv;
      if (dry || log.length < 40) log.push('  ' + k + '\n    - ' + v.slice(0, 92) + '\n    + ' + nv.slice(0, 92));
    }
  }
}

console.log('词条 ' + dict.size + ' 条，改写 ' + touchedKeys + ' 个键');
console.log(log.join('\n'));
if (dry) { console.log('\n(--dry，未写入)'); process.exit(0); }
for (const { f, lines } of rows) {
  const out = lines.map(e => Array.isArray(e) ? e[0] + '\t' + e[1] : e).join('\n');
  fs.writeFileSync(path.join(TRANS, f), out.endsWith('\n') ? out : out + '\n');
}
console.log('\n已写回 ' + files.length + ' 个文件');
