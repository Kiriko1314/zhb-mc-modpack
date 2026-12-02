# -*- coding: utf-8 -*-
"""
datapacks.py —— 整合包数值变更的「提取 / 重建」工具

设计动机：模组数据包里的绝大多数文件是「以 mod 原版 JSON 为基底的覆盖」，
把整包原样公开等于再分发别人的数据文件。所以这里把它们压成一份**变更清单**：
只记录「哪个文件的哪个路径，从什么值变成什么值」，读者拿到自己的 jar 就能重建。

  python tools/datapacks.py extract            # 从本地 jar 反推变更清单 -> manifest/datapack-changes.json
  python tools/datapacks.py rebuild --verify    # 按清单重建，并与现网数据包逐个比对
"""
import os, re, sys, json, zipfile, argparse, difflib

HERE = os.path.dirname(os.path.abspath(__file__))
PACK_ROOT = os.path.abspath(os.path.join(HERE, ".."))          # 仓库目录
# 本地整合包位置：不写死路径，靠环境变量或 --root 传（这份脚本是要公开的，别带上任何人的目录）
LOCAL_ROOT = os.environ.get("MODPACK_ROOT", "")
MANIFEST = os.path.join(PACK_ROOT, "manifest", "datapack-changes.json")

PACKS = ["zhb_chest_loot_boost", "zhb_curios_slots", "zhb_terramity_balance", "zhb_tweaks"]


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return "%.1f%s" % (n, u)
        n /= 1024.0
    return "%.1fTB" % n


class Jars:
    """把 mods/ 与原版 jar 里的 data/**.json 做成一个可按路径取基底的索引。"""

    def __init__(self, modpack_root, vanilla_jar=None):
        self.roots = {}          # path -> (zip_path, entry)
        mods = os.path.join(modpack_root, "mods")
        for j in sorted(os.listdir(mods)):
            if not j.lower().endswith(".jar"):
                continue
            p = os.path.join(mods, j)
            try:
                for n in zipfile.ZipFile(p).namelist():
                    n = n.replace("\\", "/")
                    if n.startswith("data/") and n.endswith(".json"):
                        self.roots.setdefault(n, (p, n))
            except Exception:
                pass
        vj = vanilla_jar or os.path.join(os.path.dirname(modpack_root),
                                         "1.20.1", "1.20.1.jar")
        if os.path.isfile(vj):
            try:
                for n in zipfile.ZipFile(vj).namelist():
                    if n.startswith("data/") and n.endswith(".json"):
                        self.roots.setdefault(n, (vj, n))
            except Exception:
                pass

    def get(self, rel):
        hit = self.roots.get(rel)
        if not hit:
            return None, None
        zp, entry = hit
        try:
            raw = zipfile.ZipFile(zp).read(entry)
            return json.loads(raw.decode("utf-8-sig")), os.path.basename(zp)
        except Exception:
            return None, None


def canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def diff_node(a, b, path, ops):
    """产出可无损回放的 ops：
       replace  -> 叶子值不同，钉住叶子
       set      -> 数组结构变了（增删），钉住整个数组
       add/remove(键) -> 对象多/少一个键，钉住该键或标记缺失"""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a:
            if k not in b:
                ops.append({"op": "absent", "path": path + "/" + k, "was": a[k]})
            else:
                diff_node(a[k], b[k], path + "/" + k, ops)
        for k in b:
            if k not in a:
                ops.append({"op": "set", "path": path + "/" + k, "to": b[k]})
    elif isinstance(a, list) and isinstance(b, list):
        if [canon(x) for x in a] == [canon(x) for x in b]:
            return
        sm = difflib.SequenceMatcher(None, [canon(x) for x in a], [canon(x) for x in b], autojunk=False)
        codes = sm.get_opcodes()
        # 长度变了（增删元素）就整段钉住；等长才逐位下钻，避免漏掉尾部元素
        if len(a) != len(b) or any(t[0] in ("insert", "delete") for t in codes):
            ops.append({"op": "set", "path": path, "to": b, "note": "数组长度/结构变更，整段钉住"})
            return
        for o, (x, y) in enumerate(zip(a, b)):
            diff_node(x, y, "%s/%d" % (path, o), ops)
    else:
        # 用 JSON 文本比较而不是 ==：2 与 2.0、true 与 1 在 Python 里相等，
        # 但游戏读到的类型不同；按文本比才能把这些「数值格式漂移」也记进清单，保证重建逐字节等价
        if canon(a) != canon(b):
            ops.append({"op": "replace", "path": path, "from": a, "to": b})


def apply_ops(base, ops):
    """按路径回放；先短路径后长路径，保证父级 set 覆盖其子级。"""
    cur = json.loads(json.dumps(base))
    for op in sorted(ops, key=lambda o: (o["path"].count("/"), len(o["path"]))):
        parts = [p for p in op["path"].split("/") if p != ""]
        try:
            if op["op"] == "set":
                if not parts:
                    cur = op["to"]
                    continue
                node = cur
                for p in parts[:-1]:
                    node = node[int(p)] if isinstance(node, list) else node[p]
                last = parts[-1]
                if isinstance(node, list):
                    i = int(last)
                    while len(node) <= i:
                        node.append(None)
                    node[i] = op["to"]
                else:
                    node[last] = op["to"]
            elif op["op"] == "replace":
                node = cur
                for p in parts[:-1]:
                    node = node[int(p)] if isinstance(node, list) else node[p]
                node[parts[-1]] = op["to"]
            elif op["op"] == "absent":
                node = cur
                for p in parts[:-1]:
                    node = node[int(p)] if isinstance(node, list) else node[p]
                if isinstance(node, dict):
                    node.pop(parts[-1], None)
        except Exception as ex:
            raise RuntimeError("回放失败 %s (%s): %s" % (op["path"], op["op"], ex))
    return cur


def scan(modpack_root, vanilla_jar=None):
    jars = Jars(modpack_root, vanilla_jar)
    ml = os.path.join(modpack_root, "moonlight-global-datapacks")
    out = {"generated_by": "tools/datapacks.py extract",
           "target": "moonlight-global-datapacks 里的覆盖型数据包",
           "note": "本清单不含任何 mod 文件内容；重建需要读者自己的 mods 目录与原版 jar。",
           "packs": {}}
    stats = {"files": 0, "ops": 0, "pinned_arrays": 0, "identical": 0, "no_base": 0, "own": 0}
    for pk in PACKS:
        pp = os.path.join(ml, pk)
        if not os.path.isdir(pp):
            continue
        entries = []
        for dp, dn, fn in os.walk(pp):
            for f in sorted(fn):
                if not f.endswith(".json"):
                    continue
                rel = os.path.relpath(os.path.join(dp, f), pp).replace("\\", "/")
                if not rel.startswith("data/"):
                    continue
                ns = rel.split("/")[1]
                if ns == "zhb":
                    stats["own"] += 1
                    continue
                try:
                    mine = json.load(open(os.path.join(dp, f), encoding="utf-8-sig"))
                except Exception as ex:
                    print("解析失败", rel, ex)
                    continue
                base, src = jars.get(rel)
                if base is None:
                    stats["no_base"] += 1
                    entries.append({"file": rel, "kind": "new-file", "namespace": ns})
                    continue
                ops = []
                diff_node(base, mine, "", ops)
                if not ops:
                    stats["identical"] += 1
                    continue
                stats["files"] += 1
                stats["ops"] += len(ops)
                stats["pinned_arrays"] += sum(1 for o in ops if o["op"] == "set" and isinstance(o["to"], list))
                entries.append({"file": rel, "kind": "patch", "namespace": ns,
                                "base_file": src, "ops": ops})
        out["packs"][pk] = entries
    out["stats"] = stats
    return out


def rebuild_verify(modpack_root, manifest_path, vanilla_jar=None):
    data = json.load(open(manifest_path, encoding="utf-8"))
    jars = Jars(modpack_root, vanilla_jar)
    ml = os.path.join(modpack_root, "moonlight-global-datapacks")
    ok = bad = miss = 0
    bad_list = []
    for pk, entries in data["packs"].items():
        for e in entries:
            if e["kind"] != "patch":
                miss += 1
                continue
            base, _ = jars.get(e["file"])
            if base is None:
                bad += 1
                bad_list.append("%s: 找不到基底 %s" % (pk, e["file"]))
                continue
            try:
                got = apply_ops(base, e["ops"])
            except Exception as ex:
                bad += 1
                bad_list.append("%s: %s" % (pk, ex))
                continue
            real = json.load(open(os.path.join(ml, pk, e["file"]), encoding="utf-8-sig"))
            if canon(got) == canon(real):
                ok += 1
            else:
                bad += 1
                bad_list.append("%s: 内容不一致 %s" % (pk, e["file"]))
    return ok, bad, miss, bad_list


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["extract", "rebuild"])
    ap.add_argument("--root", default=LOCAL_ROOT, help="本地整合包版本目录")
    ap.add_argument("--vanilla", default=None, help="原版 1.20.1.jar 路径")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--out", default=MANIFEST)
    a = ap.parse_args()
    if not a.root or not os.path.isdir(os.path.join(a.root, "mods")):
        print("请用 --root 指定你的整合包版本目录（下面要有 mods/ 和 moonlight-global-datapacks/），"
              "或设环境变量 MODPACK_ROOT。")
        return 2

    if a.cmd == "extract":
        r = scan(a.root, a.vanilla)
        d = os.path.dirname(os.path.abspath(a.out))
        os.makedirs(d, exist_ok=True)
        json.dump(r, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        s = r["stats"]
        print("files_patched=%d ops=%d pinned_arrays=%d identical=%d no_base=%d own_zhb=%d size=%s"
              % (s["files"], s["ops"], s["pinned_arrays"], s["identical"], s["no_base"], s["own"],
                 human(os.path.getsize(a.out))))
    else:
        ok, bad, miss, lst = rebuild_verify(a.root, a.out, a.vanilla)
        print("rebuild 一致 %d / 不一致 %d / 跳过(new-file) %d" % (ok, bad, miss))
        for l in lst[:20]:
            print("  !", l)


if __name__ == "__main__":
    main()
