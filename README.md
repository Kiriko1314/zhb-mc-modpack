# ZHB的整合包 · Forge 1.20.1 工程记录

一个我自己手搭的 Minecraft Forge 整合包（157 个 mod，PCL 启动，偏生物/结构/探险）。
**但这个仓库里一个 mod 文件都没有**——jar 的版权是各位作者的，860 MB 也不该塞进 git。

这里放的是我在搭包过程中真正属于我的三件事：一条**汉化补全流水线**、一套**把数据包变成可回放变更清单**的做法，
以及一份**让 157 个 mod 共存的排查记录**。它们是工程，不是配置清单。

> 整合包本身仍是半成品，只在群里小范围玩过。所以我不承诺「照着这个仓库能一键装出同款」，
> 但承诺**每一个数字都能用仓库里的脚本现算出来**（`python tools/selfcheck.py`）。

---

## 一、规模与口径

| 东西 | 数量 | 怎么复算 |
| --- | --- | --- |
| 我写的中文译文 | 79 个命名空间 / **4,718 键** / 4,883 行 | `python tools/selfcheck.py` |
| 汉化管线的脚本 | 6 个 Node 脚本 + 1 张术语表 | `tools/i18n/` |
| 数据包 | 5 个包 / 302 文件（本地） | 见下 |
| ↳ 整包上传（100% 我自己写的） | 2 个包 / 45 文件 | `datapacks/` |
| ↳ 只上传变更清单 | **279 个文件 / 1,716 条操作 / 47 段整钉数组** | `manifest/datapack-changes.json` |
| 我改过的配置文件 | 10 个（从 845 个自动生成文件里挑出来的） | `config/README.md` |
| 置空的快捷键 | 48 个 | `config/options.txt` |
| 本仓库 | 160 个文件 / 约 1.0 MB | `python tools/selfcheck.py` 的 `repo_files_total`（恒含两个自指文件：自检脚本与本指标文件；`repo_files`=158 是排除它们后的稳定口径，clone 后重跑不会漂移） |

**故意不算进来的**：157 个 mod jar（859.5 MB，别人写的）、`mods/` 首次运行生成的 845 个 config（我没动的默认值）、
世界存档、地图坐标、皮肤与账号缓存。后者里确实有我的游戏名和 UUID，所以连目录都没进镜像。

---

## 二、三个我愿意被追问的设计

### 1. 汉化补全：先算清「缺什么」，再决定「什么不该翻」

155 个 mod 装完，界面里仍然一片英文。社区语言整合包（2,100 命名空间 / 270,835 键）已经覆盖大头，
所以真正要回答的是：**剩下的缺口在哪、有多大、哪些其实不该动。**

```mermaid
flowchart LR
  A["mod jar<br/>en_us.json"] --> G["langgap.js<br/>三源合并算缺口"]
  B["mod jar<br/>自带 zh_cn"] --> G
  C["社区语言整合包<br/>zh_cn"] --> G
  G --> M["miss/*.json<br/>缺口表"]
  M --> T["trans/*.tsv<br/>译文分片"]
  T --> K["checktsv.js<br/>落盘前校验"]
  K --> B2["i18n.js build<br/>合并进包"]
  B2 --> U["unifyterms.js<br/>跨分片统一专名"]
  U --> L["applylabels.js<br/>回填配方文本"]
  L --> V["validatepack.js<br/>整包体检"]
  V --> P["ZHB汉化补全<br/>79 命名空间 / 4,718 键"]
```

两个不那么显眼但决定质量的点：

- **合并顺序**：游戏里 `mod_resources` 排在语言整合包之前，模组自带的「原样英文桩」会把社区已经译好的条目挡掉。
  所以算缺口时必须让社区包覆盖模组自带译文，反过来就会误判成「已覆盖」。
- **不该翻的比该翻的更需要判断**：唱片署名 `ThermaDev - Snow Waltz`、画作者 `Kirby K.`、
  拉丁学名 `*.sciname`、`XX` / `LOREM IPSUM` 这类占位标签、以及**作者故意留空**的
  `config.*.tooltip`（留空是为了让多行英文并成一行中文，填上反而多出一行）。
  这些规则写死在 `i18n.js` 的 `skipKey()` 里，判断依据在 `localization/thermal_glossary.md`。

**边界是实测的**：拿我的包和社区包做键交集，重叠只有 24 个键，其中**译文完全相同的是 0 个**——
证明这个包真的只在填空，而不是把别人的成果换个目录再发一遍。

完整流程与每步在防什么，写在 [`tools/i18n/README.md`](tools/i18n/README.md)。

### 2. 数据包不上传副本，上传一份「可回放的变更清单」

5 个数据包、302 个文件里，绝大部分是**拿 mod 原版 JSON 改几个数值**的覆盖副本
（Terralith 群系的刷怪权重、帕斯特之梦的宝箱战利品表……）。整包传上去等于再分发别人的数据文件，
而且读者也看不出我到底改了什么。

所以换了个做法：把每个覆盖文件反推成**「哪个文件的哪个路径，从什么值变成什么值」**，
仓库只放清单和重建脚本。

```mermaid
flowchart LR
  J["你本地的 mods/*.jar<br/>+ 原版 1.20.1.jar"] --> E["tools/datapacks.py extract<br/>反推变更"]
  E --> CH["manifest/datapack-changes.json<br/>279 文件 / 1,716 条操作"]
  CH --> R["tools/datapacks.py rebuild<br/>回放到底层 JSON"]
  R --> Q{"与我在用的文件逐文件比语义"}
  Q -- "一致 279 / 不一致 0" --> OK["清单可信"]
  Q -- 有出入 --> N["清单有缺陷，回头修 diff"]
```

这条路上最有价值的一个 bug：初版 diff 用 Python 的 `==` 比较叶子值，于是 `2.0` 和 `2` 被判成相等，
重建结果和实际在用的包对不上（41 个文件不一致）。真实原因不是逻辑错，
**是我早前那个生成脚本在序列化时把 `mood_sound.offset` 的 `2.0` 写成了 `2`**——
游戏读到的类型不一样。改成按 JSON 文本比较后，279 个文件全部一致、0 处不一致。
这件事的直接结论：**清单不能只是文档，它必须能跑，跑出来的结果必须能和实物对上。**

同一份纪律也用在「数组变了」的情形：长度变化的地方不记零碎的下标增删（回放时下标会漂），
而是整段钉住（47 处），这样重建是唯一确定的。

### 3. 让 157 个 mod 共存：判定口径比修复更值钱

搭包最常犯的不是「装多了」，是**判错**。几个我踩过后写死的判据：

| 现象 | 判据 | 反直觉的地方 |
| --- | --- | --- |
| 同一个 mod 装了两份 | 提取每个 jar `META-INF/mods.toml` 中 **`[[mods]]` 段**的 modId 再比对 | 直接全文 grep modId 会被 `[[dependencies]]` 污染：naive 版报出 27 组「重复」，按段解析后真重复是 **0 组** |
| Fabric 版混进 Forge | 只判断有没有 `mods.toml` | 只有 `fabric.mod.json` 的 jar **不报错、静默不加载**，最容易被当成「mod 坏了」 |
| 名字带 neo 的 jar 能不能用 | 看 `mods.toml` 里的依赖，别看文件名 | `azurelib-neo`、`aether`、`biomancy` 在 1.20.1 的 Forge 上正常 |
| JarJar 容器 | 内嵌 mod 在 `META-INF/jarjar/` | `kotlinforforge-*-all.jar` 里嵌了一堆库，外层只声明自己，不算重复 |
| Embeddium / Rubidium | Embeddium 同时注册 `embeddium`+`rubidium`+`sodium` | 和 Rubidium 硬冲突，二选一，且不能靠 modId 名字看出来 |

一次完整的根因排查记录（值得单独看，因为它**推翻了我自己的第一结论**）：
加载到一半崩溃，报 `ClassNotFoundException: net.coderbot.iris.vertices.ImmediateState`。
第一反应是 Oculus 光影mod坏了；实际是 ImmediatelyFast 的 Iris 兼容代码写的是 **Fabric 版 Iris 的类名**，
而 Forge 移植版 Oculus 没有这个类——在 Window 初始化阶段就炸。处置：从本地和分发清单里移除 ImmediatelyFast，
代价是一点图形性能，收益是包能启动。细节在 [`docs/engineering-notes.md`](docs/engineering-notes.md)。

还有一处是**改代码而不是改配置**：精妙背包的 144 格上限同时被 jar 里的 `sipush 144` 和 config 卡着，
只改 config 会出现「配置说 256、代码算 144」。字节码补丁之所以安全，
是因为 `sipush 144` → `sipush 256` 是 **3 字节定长指令**，长度不变，
StackMapTable 偏移、方法体长度、异常表全都不用重算；换成变长指令就必须上 ASM。
脚本（带 dry-run 和写回后的回读校验）在 [`tools/patch_backpack_slots.py`](tools/patch_backpack_slots.py)。

---

## 三、目录结构

```
zhb-mc-modpack/
├── localization/
│   ├── ZHB汉化补全/            资源包本体：assets/<ns>/lang/zh_cn.json（79 个命名空间）
│   └── thermal_glossary.md     术语表——所有分片共用，译名一致性的唯一来源
├── datapacks/
│   ├── zhb_starting_backpack/  开局背包 + 每游戏日一个神秘袋（完全自研）
│   └── zhb_curios_slots/       7 个命名空间 / 38 个饰品槽位声明（完全自研）
├── manifest/
│   ├── datapack-changes.json   279 个覆盖文件的 1,716 条可回放变更
│   ├── mods.json / mods.md     157 个 jar 的元数据清单（文件名 / modId / 是否 Forge 可加载）
│   ├── pack.json               MC 与 Forge 版本口径
│   └── repo-metrics.json       本 README 每个数字的现算结果
├── config/                     我确实改过的 10 个配置 + README 说明每一处为什么改
├── tools/
│   ├── i18n/                   汉化管线 6 个脚本 + 流程说明
│   ├── datapacks.py            数据包变更的 extract / rebuild / 自测
│   ├── scan_mods.py            mod 清单与冲突体检
│   ├── patch_backpack_slots.py 定长指令字节码补丁（带 dry-run 与回读校验）
│   └── selfcheck.py            红线扫描 + 数字对账
└── docs/                       工程笔记：排查记录、平衡设计意图、重建步骤
```

---

## 四、想按自己的机器复现

1. **装 mod 本体**：照 [`manifest/mods.md`](manifest/mods.md) 逐个下载**同名同版本**的 jar 放进 `mods/`。
   这一步必须你自己做——不只是版权问题，也是因为我没法替你验证下载源。
2. **重建数据包**：`python tools/datapacks.py extract --root <你的版本目录>`，然后 `rebuild` 自测；
   不一致数必须是 0，否则说明你的 mod 版本和我锚定的不一致，清单需要重算。
3. **放配置**：把 `config/` 下的文件按同名相对路径放进你的 `config/`；
   `options.txt` 建议**只挑需要的行抄**，别整文件覆盖你的键位和画面设置。
4. **汉化包**：把 `localization/ZHB汉化补全/` 放进 `resourcepacks/`，
   并在 `options.txt` 的 `resourcePacks` 数组**末尾**加上 `file/ZHB汉化补全`（末尾优先级最高，
   且只能在游戏关闭时改，否则会被覆盖）。
5. **加载器**：MC 1.20.1 + Forge 47.4.20。手动建的版本目录在 PCL 里没有「自动安装」页，
   升级 Forge 只能改版本 json 的三个参数（`--fml.forgeVersion` / fmlloader / fmlearlydisplay），
   同时同步 `coremods` 与 `eventbus` 的版本——原因写在 [`docs/engineering-notes.md`](docs/engineering-notes.md)。

---

## 五、已知不足

1. **没有成品截图，也没有一键安装包**。这个包是群里自玩的私有版本，早已停更；留存的第一人称截图里
   挂着 minimap 的传送点与坐标读数，既不适合公开，也证明不了本仓库的任何一件活——所以我选择不放图，
   而不是补一张撑门面的图。这个仓库的承诺只有「数字能现算」，没有「看起来好看」。
2. **变更清单锚定具体 mod 版本**：mod 一升级，底层 JSON 变了，回放可能报错或产出错值。
   `rebuild` 自测是这条的防线，但它只在版本一致时成立——不是通用兼容。
3. **数值平衡是手感调的，没有量化验证**：刷怪密度 +20%、宝箱掉率翻倍这类改动，
   我没有掉落统计或帧率数据支撑，只有「玩起来不无聊」这一个依据。
4. **汉化只补缺口**：凡是社区包已覆盖的键我一行不改，因此整体质量受上游影响，
   某些模组的术语会和我术语表里的写法不一致（这是我故意接受的代价，为了不做二次分发）。
5. **没有 CI**：所有校验脚本都要手跑，改一次 mod 列表得自己记得重算清单。
6. **160 个文件里没有一个自动化测试**：数据包改动只能靠 `rebuild` 的语义比对，
   不能验证「进游戏后真的按预期掉落」——那需要实机跑，我还没做。

---

## 六、许可与致谢

- **本仓库不含任何 mod 的可执行文件**：`mods/`、客户端 jar、光影、原版资源一律未上传；
  `manifest/` 只有文件名、modId、体积这类元数据。各 mod 版权归其作者。
- 汉化范围严格限定为「模组语言整合包与模组自带 zh_cn 都没覆盖的键」。
  我依赖的社区资源包是 [CFPAOrg/Minecraft-Mod-Language-Package](https://github.com/CFPAOrg/Minecraft-Mod-Language-Package)
  （以「Converted」格式的资源包分发，采用 **CC BY-NC-SA 4.0** 许可）。**玩家按第四节装好社区包后，
  在游戏里看到的绝大部分中文译文出自他们**，特此致谢并按其条款署名；而本仓库这个补全包只收录他们没覆盖的键，
  实测我的包与其重叠 24 个键、**无一条译文相同**，所以本仓库不构成对该社区包的再分发；
  需要完整汉化请直接使用社区包。
- `datapacks/` 与 `config/` 是围绕模组数值做的覆盖，其中引用的物品 ID / 路径标识归属各模组作者；
  若任何作者认为不便公开，说明来意我即刻删除。
- **关于许可**：本仓库公开托管，仅用于个人作品集展示，**未授予任何开源许可**。
  自研部分（汉化译文、数据包、脚本、文档）的著作权归作者所有，未经许可不得再分发、转让或用于商业用途。
  This repository is public for portfolio purposes only; no open-source license is granted for the material written here.
