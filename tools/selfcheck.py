# -*- coding: utf-8 -*-
"""
selfcheck.py —— 仓库自检：脱敏红线 + 数字对账

跑法：python tools/selfcheck.py
任何一项不为 0，就不该 push。

两类检查：
  A. 红线扫描（必须全 0）：本机绝对路径、真实姓名/学号、游戏内玩家名与 UUID、
     mod jar 等二进制分发物、超过 5MB 的单文件。
  B. 口径对账：README 里每个数字都应该能在这里现算出来，
     算完写进 manifest/repo-metrics.json，改 README 前先跑它。
"""
import os, re, sys, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))

TEXT_EXT = (".md", ".json", ".py", ".js", ".tsv", ".txt", ".toml", ".mcfunction",
            ".mcmeta", ".cfg", ".yml", ".yaml", ".ini", ".properties", ".lang")

# A. 红线
BANNED = [
    ("本机绝对路径", re.compile(r"[A-Za-z]:[\\/](Users|MC|Program Files|ProgramData)", re.I)),
    ("真实姓名/学号", re.compile(u"(赵海博|赵海波|郑州工业应用技术学院)")),
    ("游戏内玩家名/UUID", re.compile(r"(AyerLander|Kkiiriko|136ad399-7987|6d94625c-c5b8)")),
    ("毕设系统里的私人字段", re.compile(r"(live-agency|ruoyi|毕业设计|答辩)")),
]
BANNED_FILES = [
    ("mod jar / 二进制分发物", re.compile(r"\.(jar|zip|dll|exe|pak)$", re.I)),
    ("启动器与账号缓存", re.compile(r"(usercache|usernamecache|Setup\.ini|CustomSkinLoader)", re.I)),
]

SKIP_DIRS = {".git", "__pycache__", "node_modules"}
# 本文件自带上面那些正则的字面量，扫自己必然报警，属于已知例外
SELF = os.path.relpath(os.path.abspath(__file__), ROOT).replace("\\", "/")


def iter_files():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            yield os.path.join(dp, f)


def main():
    hits = {name: [] for name, _ in BANNED}
    filehits = {name: [] for name, _ in BANNED_FILES}
    big = []
    n_text = n_all = 0
    total = 0
    for p in iter_files():
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        if rel == SELF:
            continue
        n_all += 1
        sz = os.path.getsize(p)
        total += sz
        if sz > 5_000_000:
            big.append("%s (%.1fMB)" % (rel, sz / 1048576.0))
        for name, rx in BANNED_FILES:
            if rx.search(os.path.basename(p)) or rx.search(rel):
                filehits[name].append(rel)
        if not p.lower().endswith(TEXT_EXT):
            continue
        n_text += 1
        try:
            t = open(p, "rb").read().decode("utf-8", "ignore")
        except OSError:
            continue
        for name, rx in BANNED:
            m = list(rx.finditer(t))
            if m:
                hits[name].append("%s (%d 处，首个：%s)" % (rel, len(m), t[max(0, m[0].start() - 20):m[0].end() + 20].replace("\n", " ")))

    # B. 口径对账
    metrics = {}
    assets = os.path.join(ROOT, "localization", "ZHB汉化补全", "assets")
    if os.path.isdir(assets):
        nss, keys, lines = 0, 0, 0
        per = {}
        for ns in sorted(os.listdir(assets)):
            lp = os.path.join(assets, ns, "lang")
            if not os.path.isdir(lp):
                continue
            n = 0
            for f in os.listdir(lp):
                if f.endswith(".json"):
                    txt = open(os.path.join(lp, f), encoding="utf-8").read()
                    try:
                        n += len(json.loads(txt))
                    except Exception:
                        pass
                    lines += txt.count("\n") + 1
            if n:
                nss += 1
                per[ns] = n
                keys += n
        metrics["i18n_namespaces"] = nss
        metrics["i18n_keys"] = keys
        metrics["i18n_lines"] = lines
        metrics["i18n_top"] = sorted(per.items(), key=lambda x: -x[1])[:5]

    ch = os.path.join(ROOT, "manifest", "datapack-changes.json")
    if os.path.isfile(ch):
        d = json.load(open(ch, encoding="utf-8"))
        s = d.get("stats", {})
        metrics["datapack_files_patched"] = s.get("files")
        metrics["datapack_ops"] = s.get("ops")
        metrics["datapack_pinned_arrays"] = s.get("pinned_arrays")
        metrics["datapack_new_files"] = s.get("no_base")

    dp = os.path.join(ROOT, "datapacks")
    if os.path.isdir(dp):
        metrics["datapacks_shipped"] = sorted(x for x in os.listdir(dp) if os.path.isdir(os.path.join(dp, x)))
        metrics["datapack_own_files"] = sum(
            len([f for f in fs]) for _, _, fs in os.walk(dp))

    cf = os.path.join(ROOT, "config")
    if os.path.isdir(cf):
        metrics["config_files"] = len([f for f in os.listdir(cf) if os.path.isfile(os.path.join(cf, f))])

    mj = os.path.join(ROOT, "manifest", "mods.json")
    if os.path.isfile(mj):
        d = json.load(open(mj, encoding="utf-8"))
        metrics["mods"] = d.get("summary", {})

    metrics["repo_files"] = n_all
    metrics["repo_bytes"] = total
    metrics["repo_text_files"] = n_text

    print("=== A. 红线（期望全部 0）===")
    bad = 0
    for name in hits:
        print("  [%s] %d" % (name, len(hits[name])))
        for h in hits[name][:5]:
            print("      " + h)
        bad += len(hits[name])
    for name in filehits:
        print("  [%s] %d" % (name, len(filehits[name])))
        for h in filehits[name][:5]:
            print("      " + h)
        bad += len(filehits[name])
    print("  [单文件 >5MB] %d" % len(big))
    for b in big[:5]:
        print("      " + b)
    bad += len(big)

    print("")
    print("=== B. 口径对账 ===")
    print(json.dumps(metrics, ensure_ascii=False, indent=1))
    os.makedirs(os.path.join(ROOT, "manifest"), exist_ok=True)
    json.dump(metrics, open(os.path.join(ROOT, "manifest", "repo-metrics.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("")
    print("红线合计 %d 处：%s" % (bad, "PASS" if bad == 0 else "FAIL —— 不要 push"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
