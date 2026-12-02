# -*- coding: utf-8 -*-
"""
scan_mods.py —— 整合包 mod 清单与冲突体检

用途：
  python tools/scan_mods.py <mods 目录>            # 打印摘要，写 manifest/mods.json + mods.md
  python tools/scan_mods.py <mods 目录> --dupes     # 只输出「同一 modId 出现在多个 jar」的可疑清单

判定口径（踩过的坑，写在这里而不是让人再踩一遍）：
  1. 只认 jar 内 `META-INF/mods.toml` 的 `[[mods]]` 段里的 modId；
     `[[dependencies]]` 里也写 modId，那是「我依赖谁」，不是「我是谁」，混进来会假报重复。
  2. Fabric 的 jar 没有 mods.toml，只有 fabric.mod.json —— 在 Forge 上会被直接忽略，
     功能无效但不报错，所以必须单独标出来。
  3. kotlinforforge-*-all.jar 这类 JarJar 容器会在 META-INF/jarjar/ 里内嵌别人的 mod，
     外层 mods.toml 可能声明多个 modId，属于正常，不算重复。
  4. Embeddium 同时注册 embeddium / rubidium / sodium 三个 id，
     所以它和 Rubidium、和任何自称 sodium 的移植版都会撞车——二选一。
"""
import os, re, sys, json, zipfile, argparse, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
MANIFEST = os.path.join(ROOT, "manifest")

ARCHIVED = {"minecraft", "forge", "neoforge", "java", "mixin", "kotlin"}


def read_ids(jar_path):
    """返回 (mods.toml 声明的 modId 列表, 展示名, 是否有 fabric.mod.json, 是否有 mods.toml)"""
    ids, names, fabric = [], [], False
    try:
        z = zipfile.ZipFile(jar_path)
    except Exception as ex:
        return [], [], False, False, "读取失败:%s" % type(ex).__name__
    names_in = z.namelist()
    toml = [n for n in names_in if n.endswith("mods.toml")]
    fabric = any(n.endswith("fabric.mod.json") for n in names_in)
    if toml:
        try:
            t = z.read(toml[0]).decode("utf-8", "ignore")
        except Exception:
            t = ""
        # 只取 [[mods]] 段，跳过 [[dependencies.*]] 段
        for block in re.split(r"^\s*\[\[", t, flags=re.M):
            if not block.startswith("mods]]"):
                continue
            m = re.search(r'modId\s*=\s*"([^"]+)"', block)
            d = re.search(r'displayName\s*=\s*"([^"]+)"', block)
            if m:
                ids.append(m.group(1))
                names.append(d.group(1) if d else m.group(1))
    if not ids and fabric:
        try:
            d = json.loads(z.read([n for n in names_in if n.endswith("fabric.mod.json")][0]).decode("utf-8", "ignore"))
            ids.append(d.get("id", "?"))
            names.append(d.get("name", d.get("id", "?")))
        except Exception:
            pass
    return ids, names, fabric, bool(toml), None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mods_dir")
    ap.add_argument("--dupes", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(a.mods_dir):
        print("mods 目录不存在：%s" % a.mods_dir)
        return 2

    rows = []
    by_id = collections.defaultdict(list)
    for f in sorted(os.listdir(a.mods_dir)):
        p = os.path.join(a.mods_dir, f)
        if not f.lower().endswith(".jar"):
            rows.append({"file": f, "kind": "non-jar"})
            continue
        ids, names, fabric, has_toml, err = read_ids(p)
        forge_loadable = bool(has_toml)
        rows.append({
            "file": f, "size": os.path.getsize(p), "modIds": ids,
            "displayName": names[0] if names else "", "forgeLoadable": forge_loadable,
            "fabricOnly": (fabric and not has_toml), "error": err,
        })
        for i in ids:
            if i in ARCHIVED:
                continue
            by_id[i].append(f)

    dupes = {k: v for k, v in by_id.items() if len(v) > 1}
    dead = [r["file"] for r in rows if r.get("fabricOnly")]
    if a.dupes:
        print("同一 modId 多 jar：%d 组" % len(dupes))
        for k, v in sorted(dupes.items()):
            print("  %s" % k)
            for f in v:
                print("     %s" % f)
        return 0

    os.makedirs(MANIFEST, exist_ok=True)
    summary = {
        "jars": sum(1 for r in rows if r.get("modIds") is not None and "kind" not in r),
        "unique_mod_ids": len(by_id),
        "duplicate_id_groups": len(dupes),
        "fabric_only_ignored_by_forge": dead,
        "total_bytes": sum(r.get("size", 0) for r in rows),
    }
    json.dump({"summary": summary, "mods": rows},
              open(os.path.join(MANIFEST, "mods.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    md = ["# mod 清单（自动扫描生成）", "",
          "`python tools/scan_mods.py <你的 mods 目录>` 重新生成。",
          "这里只有文件名、modId、体积等**元数据**，不含任何 jar 本体——"
          "mod 版权归各自作者，请按 `docs/how-to-rebuild.md` 的清单自行下载。", ""]
    md.append("| # | 文件 | modId | Forge 可加载 |")
    md.append("| --- | --- | --- | --- |")
    for i, r in enumerate([r for r in rows if "kind" not in r], 1):
        ids = ", ".join(r["modIds"]) or "—"
        flag = "是" if r["forgeLoadable"] else "**否（Fabric-only，Forge 会忽略）**"
        md.append("| %d | %s | %s | %s |" % (i, r["file"], ids, flag))
    md += ["", "## 同一 modId 出现在多个 jar（%d 组）" % len(dupes), "",
           "多数是 JarJar 内嵌或前置库复用，**少数是真的装了两份**——"
           "真重复的表现是启动时 `Duplicate mod ID` 或直接崩。逐组人工判断，别自动删。", ""]
    for k, v in sorted(dupes.items()):
        md.append("- `%s`：%s" % (k, "、".join("`%s`" % x for x in v)))
    if dead:
        md += ["", "## 只有 fabric.mod.json、Forge 根本不会加载（%d 个）" % len(dead), ""]
        md += ["- `%s`" % f for f in dead]
    open(os.path.join(MANIFEST, "mods.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")

    print("jars=%d unique_ids=%d dupe_groups=%d fabric_only=%d size=%.1fMB"
          % (summary["jars"], summary["unique_mod_ids"], summary["duplicate_id_groups"],
             len(dead), summary["total_bytes"] / 1048576.0))
    print("wrote manifest/mods.json, manifest/mods.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
