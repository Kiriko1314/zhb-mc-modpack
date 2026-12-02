# 重建与安装

这个仓库**不含任何 mod 本体**，所以「装包」这件事必须由你自己完成下半部分。
下面每一步都写清楚它验什么、失败了说明什么。

---

## 0. 前置

- Minecraft 1.20.1 + Forge **47.4.20**（口径见 `manifest/pack.json`）
- Python 3.8+（只用标准库）、Node 18+（只有汉化管线需要）
- 一个原版 jar：`<.minecraft>/versions/1.20.1/1.20.1.jar`（重建数据包时要从里面取原版 loot 表作为基底）

## 1. 装 mod

```bash
python tools/scan_mods.py <你的版本目录>/mods --dupes
```

`manifest/mods.md` 是我这份包的完整清单（157 个 jar 的文件名、modId、是否 Forge 可加载）。
按**同名同版本**去 Modrinth / CurseForge 下载放进 `mods/`。

- 文件名带中文前缀的（如 `【灾变】L_Enders_Cataclysm-3.31.jar`）是汉化组的命名习惯，
  前缀不是文件名的一部分，按 `modId` 搜更快。
- `--dupes` 有输出说明你装重了，先解决重复再往下走，否则后面的失败原因会被污染。

## 2. 放配置

把 `config/` 下的文件按同样的相对路径放进你的 `config/`（`fpsreducer/` 是个子目录，保持层级）。
`options.txt` 例外：那是我的键位和画面偏好，**只抄你需要的行**，别整文件覆盖。

每一处改动为什么存在，见 [`../config/README.md`](../config/README.md)；
背包槽位那条还需要配合下一步的字节码补丁。

## 3. 字节码补丁（可选）

```bash
python tools/patch_backpack_slots.py <你的版本目录>/mods/sophisticatedbackpacks-1.20.1-3.26.3.2157.jar \
    --old 144 --new 256 --dry-run     # 先看命中几处
python tools/patch_backpack_slots.py <同一个 jar> --old 144 --new 256
```

会先把原 jar 备份成 `.jar.bak`，写回后**重新打开 jar 回读**校验：
新值出现次数要等于替换数、旧值残留必须为 0。任何一项不满足就退出码非 0，不要硬用。
原理和限制（只对定长指令安全）写在 `docs/engineering-notes.md` 第四节。

## 4. 重建数据包

```bash
# 从变更清单重建三个覆盖型数据包
python tools/datapacks.py extract --root <你的版本目录> --vanilla <原版 jar>   # 反推清单（我这份已带）
python tools/datapacks.py rebuild --root <你的版本目录> --vanilla <原版 jar>   # 回放 + 与在用文件比对
```

期望输出：`rebuild 一致 279 / 不一致 0 / 跳过(new-file) 8`。

**如果不一致数不为 0**：几乎一定是你的 mod 版本和我锚定的不同
（清单里的 `base_file` 字段标着每条变更来自哪个 jar）。此时不要照抄重建结果，
先在你自己的环境上重跑 `extract`，得到属于你版本的清单。

`zhb_starting_backpack` 和 `zhb_curios_slots` 是纯自研文件，直接在 `datapacks/` 里，
拷到 `<版本目录>/moonlight-global-datapacks/`（装了 Moonlight 会自动启用）
或放进存档的 `datapacks/`（需要 `/reload` 或重进世界）。

> Moonlight 全局数据包里的 mcfunction **不能用 `/function` 手动调**（原版命令认不到），
> 它只在 advancement 奖励里生效。调试时别把这个当成「我的函数写错了」。

## 5. 启用汉化资源包

把 `localization/ZHB汉化补全/` 整个目录放进 `<版本目录>/resourcepacks/`，然后二选一：

- 游戏里：资源包菜单，把它拖到**最下面**（列表里越靠下优先级越高）；
- 或改 `options.txt` 的 `resourcePacks` 数组，在**末尾**追加 `"file/ZHB汉化补全"`
  —— 只能在游戏**关闭**时改，开着改完退出会被写回覆盖。

它只补 4,718 个社区包和模组自身都没覆盖的键，所以：**整包移除不会影响其它汉化**。

## 6. 验收

| 检查 | 怎么看 | 不通过说明什么 |
| --- | --- | --- |
| 能不能启动 | 直接开 | 大概率是重复 modId 或 Fabric-only jar，回到第 1 步 |
| 数据包生效 | 进世界看饰品槽数量（`curios` 戒指槽应该是 6 而不是 2） | 包没放对位置或没 `/reload` |
| 每日袋子 | 第一天有背包、第二天才有第二个袋子 | 计分板或计时器链断了，见 `docs/balance-design.md` 第 5 节 |
| 汉化生效 | 打开 Thermal Shock 的 JEI 页面，条目应是中文 | 资源包优先级没排到最后 |
| 宝箱不再空 | 找几个帕斯特之梦的箱子开 | 只对**新生成**的箱子生效，别翻旧箱子验 |
| 仓库自身干净 | `python tools/selfcheck.py` 必须 `PASS` | 有人往仓库里塞了 jar 或本机路径 |
