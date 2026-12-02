const fs = require('fs');
const path = require('path');
const D = 'work/langgap';

function readJson(f) {
  try {
    let t = fs.readFileSync(f, 'utf8').replace(/^\uFEFF/, '');
    return JSON.parse(t);
  } catch (e) { return null; }
}
function mergeDir(dir) {
  const out = {};
  if (!fs.existsSync(dir)) return out;
  for (const f of fs.readdirSync(dir)) {
    const ns = f.split('__')[0];
    const j = readJson(path.join(dir, f));
    if (j) (out[ns] ||= {}), Object.assign(out[ns], j);
  }
  return out;
}
const en = mergeDir(path.join(D, 'en'));
const own = mergeDir(path.join(D, 'own'));
const cnv = {};
for (const f of fs.readdirSync(path.join(D, 'cnv'))) {
  const j = readJson(path.join(D, 'cnv', f));
  if (j) cnv[f.replace('.json', '')] = j;
}

const report = [];
const missingDump = {};
let totalMissing = 0;
const latin = v => /[A-Za-z]{2}/.test(String(v));
for (const ns of Object.keys(en)) {
  // In-game priority: mod_resources (own) is listed BEFORE the language pack zip (cnv)
  // in options.txt, so cnv wins. Merging the other way let a mod's verbatim-English
  // stub mask a good translation from the language pack.
  const have = { ...(own[ns] || {}), ...(cnv[ns] || {}) };
  const miss = Object.keys(en[ns]).filter(k => {
    if (!(k in have)) return true;
    const h = String(have[k]);
    if (!h.trim()) return true;
    return h === String(en[ns][k]) && latin(h);
  });
  totalMissing += miss.length;
  report.push({ ns, enKeys: Object.keys(en[ns]).length, cnKeys: Object.keys(have).length, miss: miss.length, src: (own[ns] ? 'own' : '') + (cnv[ns] ? (own[ns] ? '+pack' : 'pack') : (cnv[ns] ? 'pack' : 'none')) });
  if (miss.length) missingDump[ns] = Object.fromEntries(miss.map(k => [k, en[ns][k]]));
}
report.sort((a, b) => b.miss - a.miss);
console.log('ns\ten\tcn\tmiss\tsrc');
for (const r of report) if (r.miss) console.log(`${r.ns}\t${r.enKeys}\t${r.cnKeys}\t${r.miss}\t${r.src}`);
console.log('\n--- 已完全覆盖或无英文键 ---');
console.log(report.filter(r => !r.miss).map(r => r.ns).join(', '));
console.log('\nTOTAL missing keys:', totalMissing);
fs.mkdirSync('work/langgap/miss', { recursive: true });
for (const ns of Object.keys(missingDump)) {
  const n = Object.keys(missingDump[ns]).length;
  if (n >= 1) fs.writeFileSync(`work/langgap/miss/${ns}.json`, JSON.stringify(missingDump[ns], null, 1));
}
let pruned = 0;
for (const f of fs.readdirSync('work/langgap/miss')) {
  if (!f.endsWith('.json')) continue;
  const ns = f.slice(0, -5);
  if (missingDump[ns] && Object.keys(missingDump[ns]).length) continue;
  fs.unlinkSync(`work/langgap/miss/${ns}.json`);
  console.log('pruned stale miss table:', ns);
  pruned++;
}
console.log('pruned:', pruned);
