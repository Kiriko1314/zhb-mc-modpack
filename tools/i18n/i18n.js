const fs = require('fs');
const path = require('path');
const G = 'work/langgap';
const PACK = 'work/pack/assets';
const TRANS = 'work/trans';
const mode = process.argv[2];
const args = process.argv.slice(3);

const cjk = v => /[\u3400-\u9fff]/.test(String(v));
function readJson(f) { try { return JSON.parse(fs.readFileSync(f, 'utf8').replace(/^\uFEFF/, '')); } catch (e) { return null; } }
function rawMiss(ns) { return readJson(path.join(G, 'miss', ns + '.json')) || {}; }
function packFile(ns) { return path.join(PACK, ns, 'lang', 'zh_cn.json'); }
function allNs() { return fs.readdirSync(path.join(G, 'miss')).map(f => f.replace('.json', '')); }

let ownCache = {};
function ownMaps(ns) {
  if (ownCache[ns]) return ownCache[ns];
  const blanks = new Set();
  const other = new Set();
  const dir = path.join(G, 'own');
  if (fs.existsSync(dir)) for (const f of fs.readdirSync(dir)) {
    if (f.split('__')[0] !== ns) continue;
    const j = readJson(path.join(dir, f)) || {};
    for (const [k, v] of Object.entries(j)) {
      const s = String(v).trim();
      if (s === '') blanks.add(k);
      else if (!cjk(s)) other.add(k);
    }
  }
  return (ownCache[ns] = { blanks, other });
}
function ownBlank(ns) { return ownMaps(ns).blanks; }
function otherLangKeys(ns) { return ownMaps(ns).other; }

const PROPER = new Set(['Thermal Shock', 'Trueshock', 'Projekt Blizzard', 'Vilebath', 'Limbo', 'Aqeron',
  'Yoylecake', 'Thermo-February', 'HPSM', 'Carbor GL', 'Minecraft', 'JEI', 'Boss', 'Balm', 'Tetra',
  'Modrinth', 'CurseForge', 'Wiki', 'PasterDream', 'Terramity', 'GeckoLib', 'Patchouli']);
const alnum = s => String(s).toLowerCase().replace(/[^a-z0-9]/g, '');
function skipKey(k, v) {
  const s = String(v).trim();
  if (/\.sciname$/.test(k)) return true;
  if (/^painting\..*\.author$/.test(k)) return true;
  if (/^(?:modmenu\.nameTranslation|modmenu\.descriptionTranslation)\./.test(k)) return true;
  if (/^[IVXLC]+$/.test(s) || /^[ivxlc]+$/.test(s)) return true;
  if (/\.desc$/.test(k) && /^[A-Za-z0-9_. '\[\]\-]+ - [A-Za-z0-9_. '\[\]\-]+$/.test(s)) return true;
  if (/^(?:gui\.jade\.by|jade\..*\.by)$/.test(k)) return true;
  if (PROPER.has(s.replace(/[!！.。?？]+$/, ''))) return true;
  if (s === 'null') return true;
  if (/^[a-z0-9_]+(?:,[a-z0-9_]+)+$/.test(s)) return true;
  if (/^gamerule\./.test(k) && !/\s/.test(s) && /^[A-Za-z0-9_]+$/.test(s)) {
    if (k.split('.').some(seg => alnum(seg) === alnum(s) && alnum(s))) return true;
  }
  return false;
}

function pending(ns) {
  const raw = rawMiss(ns);
  const done = readJson(packFile(ns)) || {};
  const blanks = ownBlank(ns);
  const useful = v => {
    const s = String(v).trim();
    return s !== '' && s.length > 1 && !/^https?:\/\//.test(s)
      && !/^[0-9.,:;!?%\s-]*$/.test(s) && !/^[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$/.test(s);
  };
  return Object.entries(raw).filter(([k, v]) => useful(v) && !cjk(v) && !blanks.has(k)
    && !skipKey(k, v) && !(k in done && cjk(done[k])));
}

if (mode === 'dump') {
  const ns = args[0];
  const off = Number(args[1] || 0);
  const lim = Number(args[2] || 9999);
  const all = pending(ns);
  const filt = args[3] ? new RegExp(args[3]) : null;
  const base = filt ? all.filter(([k]) => filt.test(k)) : all;
  const list = base.slice(off, off + lim);
  if (!list.length) { console.log('# nothing pending for ' + ns); process.exit(0); }
  console.log(list.map(([k, v]) => k + '\t' + String(v).replace(/\n/g, '\\n').replace(/\t/g, ' ')).join('\n'));
  console.error('# pending=' + base.length + ' slice=' + list.length);
} else if (mode === 'stats') {
  let t = 0;
  const rows = allNs().map(ns => [ns, pending(ns).length]).filter(([, n]) => n > 0);
  rows.sort((a, b) => b[1] - a[1]);
  for (const [ns, n] of rows) { console.log(String(n).padStart(5) + '\t' + ns); t += n; }
  console.log('TOTAL pending:', t);
} else if (mode === 'build') {
  const acc = {};
  for (const f of fs.readdirSync(TRANS)) {
    if (!f.endsWith('.tsv') || (args.length && !args.includes(f))) continue;
    const ns = f.split('.')[0];
    const map = (acc[ns] ||= {});
    for (const line of fs.readFileSync(path.join(TRANS, f), 'utf8').split(/\r?\n/)) {
      if (!line.trim() || line.startsWith('#')) continue;
      const i = line.indexOf('\t');
      if (i < 0) { console.log('!! 缺少制表符 ' + f + ' -> ' + line.slice(0, 60)); continue; }
      map[line.slice(0, i)] = line.slice(i + 1).replace(/\\n/g, '\n');
    }
  }
  let written = 0;
  const problems = [];
  const ph = s => (String(s).match(/%[0-9*\$a-z]/g) || []).length;
  for (const ns of Object.keys(acc)) {
    const raw = rawMiss(ns);
    const dst = packFile(ns);
    const cur = readJson(dst) || {};
    const map = acc[ns];
    for (const k of Object.keys(map)) {
      if (!(k in raw) && !(k in cur)) { problems.push(ns + ': 键不在缺失表中 -> ' + k); delete map[k]; continue; }
      if (ownBlank(ns).has(k) && !(k in cur)) { problems.push(ns + ': 模组语言文件中有意留空，跳过 -> ' + k); delete map[k]; continue; }
      const src = k in raw ? raw[k] : cur[k];
      if (map[k] === src) { delete map[k]; continue; }
      if (cjk(src)) continue;
      if (ph(src) !== ph(map[k])) problems.push(ns + ': 占位符数量不符 ' + k + ' (' + ph(src) + ' -> ' + ph(map[k]) + ')');
    }
    if (!Object.keys(map).length) continue;
    const merged = { ...cur, ...map };
    let dropped = 0;
    for (const k of Object.keys(merged)) {
      if (k in raw && merged[k] === raw[k]) { delete merged[k]; dropped++; }
    }
    fs.mkdirSync(path.dirname(dst), { recursive: true });
    fs.writeFileSync(dst, JSON.stringify(merged, null, 1));
    const kept = Object.keys(map).filter(k => k in merged).length;
    written += kept;
    console.log(ns + ': 本次 ' + kept + ' 条，累计 ' + Object.keys(merged).length + ' 条，仍缺 ' + pending(ns).length + ' 条' + (dropped ? '，剔除与英文相同 ' + dropped + ' 条' : ''));
  }
  console.log('合计写入 ' + written + ' 条');
  if (problems.length) { console.log('\n!! 问题:'); problems.forEach(x => console.log('  ' + x)); }
} else if (mode === 'otherlang') {
  const dir = path.join(G, 'own');
  for (const ns of allNs().sort()) {
    const o = otherLangKeys(ns);
    const vals = {};
    for (const f of fs.readdirSync(dir)) {
      if (f.split('__')[0] !== ns) continue;
      Object.assign(vals, readJson(path.join(dir, f)) || {});
    }
    const hits = pending(ns).filter(([k]) => o.has(k));
    if (!hits.length) continue;
    console.log('### ' + ns + ' (' + hits.length + ')');
    for (const [k, v] of hits) console.log('  ' + k + '  own=' + JSON.stringify(vals[k]).slice(0, 40) + '  en=' + JSON.stringify(String(v)).slice(0, 60));
  }
}
