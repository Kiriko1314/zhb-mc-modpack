# -*- coding: utf-8 -*-
"""
patch_backpack_slots.py —— 把精妙背包的槽位数从 144 改成 256（字节码定长替换）

为什么能这么改：
  mod 里写死的 `sipush 144`（0x11 0x00 0x90）和 `sipush 256`（0x11 0x01 0x00）
  都是 **3 字节定长指令**，替换后 class 文件长度不变，
  所以 StackMapTable 的偏移、方法体长度、异常表全部不需要重算——
  只要改的是同长度指令，字节码补丁就是安全的。
  如果换成变长指令（bipush↔sipush、图标号扩容）就会破坏偏移，必须用 ASM/Javassist。

为什么要配合同时改配置文件：
  jar 里那个 144 是「代码默认值」，`sophisticatedbackpacks-server.toml` 里的
  `inventorySlotCount` 是「配置值」。只改配置，mod 内部按默认值算的容量/升级判定仍会撞 144；
  只改字节码，存档里已生成的背包尺寸仍按旧配置。两边一起改才生效。

用法（**只会修改你本机已有的 jar，不下载、不分发任何 mod 文件**）：
  python tools/patch_backpack_slots.py <你的 jar 路径> --old 144 --new 256
  python tools/patch_backpack_slots.py <jar> --old 144 --new 256 --dry-run   # 只看会改几处
"""
import os, re, sys, json, shutil, zipfile, argparse, struct

CLASS_RE = re.compile(r"(?i)(backpack.*config|config.*backpack)\.class$")


def encode_sipush(v):
    return b"\x11" + struct.pack(">h", v)


def patch(data, old_bytes, new_bytes):
    n = data.count(old_bytes)
    return data.replace(old_bytes, new_bytes), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jar")
    ap.add_argument("--old", type=int, default=144)
    ap.add_argument("--new", type=int, default=256)
    ap.add_argument("--class-regex", default=None, help="限定要扫描的 class 路径正则，默认只找 *backpack*config*.class")
    ap.add_argument("--all-classes", action="store_true", help="扫描 jar 内全部 class（谨慎，可能误伤）")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if not os.path.isfile(a.jar):
        print("找不到 jar：%s" % a.jar)
        return 2
    if not (32768 >= a.new >= 0) or not (32768 >= a.old >= 0):
        print("sipush 是有符号 16 位，超出 ±32767 请改指令长度，不要用本脚本")
        return 2

    ob, nb = encode_sipush(a.old), encode_sipush(a.new)
    if len(ob) != len(nb):
        print("两个值的指令长度不一致，定长替换前提不成立，终止")
        return 2

    rex = CLASS_RE if not a.class_regex else re.compile(a.class_regex)
    zin = zipfile.ZipFile(a.jar)
    out = {}
    total = 0
    scanned = 0
    for info in zin.infolist():
        name = info.filename
        data = zin.read(name)
        keep = True
        if name.endswith(".class"):
            if a.all_classes or rex.search(name):
                scanned += 1
                new_data, n = patch(data, ob, nb)
                if n:
                    out[name] = new_data
                    total += n
                    print("  %-72s 命中 %d 处" % (name, n))
        if keep and name not in out:
            out[name] = data
    zin.close()

    print("扫描 class %d 个，替换 %d 处（%d -> %d）" % (scanned, total, a.old, a.new))
    if not total:
        print("没有命中：可能该版本已把默认值挪到别处，或已被打过补丁。未写回任何文件。")
        return 1
    if a.dry_run:
        print("--dry-run：未写盘")
        return 0

    bak = a.jar + ".bak"
    if not os.path.exists(bak):
        shutil.copy2(a.jar, bak)
        print("原 jar 已备份为 %s" % os.path.basename(bak))
    tmp = a.jar + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in out.items():
            zout.writestr(name, data)
    os.replace(tmp, a.jar)
    print("已写回 %s" % os.path.basename(a.jar))

    # 回读校验：补丁必须真的落在盘上，且其它条目数量不变
    chk = zipfile.ZipFile(a.jar)
    hit = sum(chk.read(n).count(nb) for n in chk.namelist() if n.endswith(".class"))
    left = sum(chk.read(n).count(ob) for n in chk.namelist() if n.endswith(".class"))
    print("回读校验：新值出现 %d 处，旧值残留 %d 处，条目数 %d" % (hit, left, len(chk.namelist())))
    return 0 if hit >= total and left == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
