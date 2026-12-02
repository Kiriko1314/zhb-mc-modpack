# 工程笔记：排查过程与坑点

这份文档只记「下次还会踩、且搜不到现成答案」的东西。
通用知识（怎么装 Forge、数据包目录结构）不写，官方文档比我写得好。

---

## 一、mod 冲突的判定口径

**目的**：157 个 jar，判断「有没有装重」「能不能被 Forge 加载」，而不是靠猜。

| 判据 | 做法 | 为什么 |
| --- | --- | --- |
| 真重复 | 解每个 jar 的 `META-INF/mods.toml`，**只取 `[[mods]]` 段**里的 modId，再按 modId 聚合 | 全文 grep 会把 `[[dependencies.forge]]` 里的 modId 也算进来。naive 版报出 27 组「重复」，按段解析后真重复是 0 组（早期确实有 6 个重复 jar，已清到 `_removed_backup/`） |
| 静默失效 | jar 里**只有** `fabric.mod.json`、没有 `mods.toml` → Forge 直接忽略，**不报错** | 这是最难查的一类：mod 文件在、不崩、功能就是没有 |
| 名字骗人 | 带 `neo` / `neoforge` 的 1.20.1 jar（`azurelib-neo`、`aether`、`biomancy`）看它 `mods.toml` 声明的依赖，不看文件名 | 实际依赖写的是 `forge`，在 Forge 上正常跑 |
| 容器 jar | `kotlinforforge-*-all.jar` 这类把依赖嵌在 `META-INF/jarjar/` 里 | 外层只声明自己一个 modId，内嵌库不该被算成「重复」 |
| 一个 jar 占多个 id | Embeddium 同时注册 `embeddium` / `rubidium` / `sodium` | 所以它和 Rubidium、和任何自称 sodium 的移植版必然撞车，光看文件名看不出来 |

脚本：`python tools/scan_mods.py <你的 mods 目录>`，输出 `manifest/mods.json` + `mods.md`，
`--dupes` 只打可疑重复组。

---

## 二、一次崩溃的完整根因链（ImmediatelyFast × Oculus）

**症状**：游戏在 Window 初始化阶段直接崩，日志里一条：

```
java.lang.ClassNotFoundException: net.coderbot.iris.vertices.ImmediateState
```

**第一结论（错的）**：Oculus 光影加载器坏了 / 光影包不兼容。
理由很自然——类名里带 `iris`，报的是它的内部类。

**实际根因**：ImmediatelyFast 的 Iris 兼容分支里试图加载
`net.coderbot.iris.vertices.ImmediateState`。这个类**只存在于 Fabric 版 Iris**；
Forge 移植版是 Oculus，包路径和类结构都不一样，1.8.0 里没有这个类。
于是 `Class.forName` 抛异常，而它发生在渲染器注册阶段，游戏起不来。

**判定依据**：崩溃栈落在 ImmediatelyFast 的类里而不是 Oculus 的类里；
Oculus 自身的 mixin 只是被 Embeddium 的 `MixinTaintDetector` 报了个「污染内部类」的**警告**，
警告不导致崩溃——这一步差点让我去追错方向。

**处置**：从本地 `mods/` 和分发清单里移除 ImmediatelyFast。
代价是失去一部分实体/文字渲染加速，收益是包能正常启动。在 150+ mod 的包里，
**「少一个优化 mod」永远比「起不来」便宜**。

**可复用的结论**：Forge 上装任何声称「优化光影/Iris」的 mod，先确认它有没有做 Oculus 适配，
而不是看它对 Fabric 的支持有多好。

---

## 三、把 Forge 从 47.2.20 升到 47.4.20

**起因**：不是想尝鲜，是三个 mod 各自要求 `≥47.2.30`、`≥47.3`、`≥47.4.0`，
取交集只能升到 47.4.x。

**为什么只能改 json**：这个版本目录是我手工建的，PCL 对它**没有「自动安装」页**，
界面里升不了 Forge。

**机制**：Forge universal jar 不在版本 json 的 `libraries` 里，
启动参数 `--fml.forgeVersion` 会拿它去 `.minecraft/libraries/net/minecraftforge/forge/<mc>-<forge>/` 定位。
所以改版本要**同时**动三处：`--fml.forgeVersion`、fmlloader、fmlearlydisplay。
47.2 → 47.4 还必须同步 `coremods`（5.0.1 → 5.2.4）与 `eventbus`（6.0.5 → 6.2.33），
其余（modlauncher 10.0.9 / bootstraplauncher 1.1.2 / securejarhandler 2.1.10 /
accesstransformers 8.0.4 / forgespi 7.0.1 / mergetool / unsafe / JarJar 0.3.19）不变。

**最省事的正确做法**：从同机器上**另一个已经跑通的**同 MC 版本 json 里
（我用的是本地 BMC4，正好 47.4.20）整条拷贝 library 条目——带着 sha1，
避免手填校验和导致下载失败。改之前先确认 `.minecraft/libraries` 里已经有 47.4.x 的缓存。

**改文件前先留后路**：`ZHB的整合包.json.bak-forge47.2.20`。这一步不是仪式，
升完第一次启动失败时唯一能做的就是把名字改回去。

---

## 四、字节码补丁为什么可以这么改

精妙背包的 144 格上限同时存在于两处：jar 里的代码默认值，和 `config/sophisticatedbackpacks-server.toml`。
只改配置，mod 内部按默认值算的部分仍会撞 144；只改字节码，已生成背包的尺寸还按旧配置。
所以**必须一起改**，配置那部分见 `config/README.md`。

字节码侧的改动是把 `sipush 144`（`11 00 90`）换成 `sipush 256`（`11 01 00`）。
之所以安全：**两条都是 3 字节定长指令**，替换后 class 文件长度不变，
因此 StackMapTable 里的偏移、方法体 `code_length`、异常表位置全都不用手算。
一旦需要变长（`bipush` ↔ `sipush`、常量池编号从 u1 扩到 u2），这个方法就作废，得用 ASM/Javassist。

脚本 `tools/patch_backpack_slots.py` 里有两道保险：`--dry-run` 只看命中数；
写回后**重新打开 jar 回读**，确认新值数量对得上、旧值残留为 0，才认这次补丁成功。

---

## 五、纯坑清单（每条都真实发生过）

- **Moonlight 全局数据包里的 mcfunction 不被原版 `/function` 认**（报「未知的函数」），
  但 advancement 奖励里的 `function` 字段能正常调用。所以调试只能靠触发 advancement，不能用命令直接试。
- **`mipmapLevels: 0` 会把资源包选择界面卡死**（未响应）。保持 ≥1，默认 4 就别动。
- **loot 表 `type` 必须是 `minecraft:generic`** 才能被 `loot give @s loot <表>` 正常调用；
  写成 `minecraft:advancement_reward` 会**静默失败**——不报错，什么都不给。
- **背包满时直接 `give` 会丢东西**。改成走 loot 表 + `loot give`，溢出物掉地上而不是消失。
- **计分板必须先创建再用**：`daily_bag_tick` 里 `store result` 依赖 `zhb.neg`，
  如果 `give_starting_bag` 没先 `scoreboard objectives add zhb.neg dummy`，
  整条链**静默失败**，表现是「每日袋从来不出现」，而且没有任何报错。
  初始化顺序也一样：先写 `bag_time`，再置 `initialized` 标志，反了会第一tick 就判成「已初始化」。
- **「每游戏日」要用 `time query gametime` 而不是真实时间**：24000 tick，否则暂停也算时间。
- **PCL 的 `Setup.ini` 里 `VersionRamCustom` / `VersionAdvanceJvm` 可能根本不被识别**，
  改内存最稳的做法是在 PCL 界面里手动设，改完启动一次看 F3 确认。
- **`resourcePacks` 数组末尾优先级最高**，而且这个字段**只在游戏关闭时改有效**，
  游戏开着改完退出会被覆盖回去。
- **中文字段名会毁掉批处理脚本**：`options.txt` 里 `"file/ZHB汉化补全"` 这种带中文的项，
  在 shell 脚本里传参要全程 UTF-8，别混 GBK。
- **视距与内存**：130+ mod、视距 12 时 8G 内存频繁 GC，帧率掉到 13 以下；
  实测稳定的组合是视距 11 / 模拟距离 11。这不是「越大越好」的问题，是 GC 抖动的问题。

---

## 六、快捷键冲突

**症状**：按 `` ` `` 本该连锁破坏，结果触发了精妙背包的物品排序；按 M/B 两张地图抢同一个键。

**做法**：不是给每个 mod 重新分配（键位是有限的），而是**先决定谁必须占着**：
Xaero 的小地图/大地图和 FTB Ultimine 是高频操作，保留；
Map Atlases 的重复功能（已有 Xaero）和 5 个升级槽切换键直接置 `key.keyboard.unknown`。
低频但需要的挪到不冲突的位：排序 → `=`，转移物品 → `[` 和 `;`。

**结果**：`config/options.txt` 里 48 个绑定被置空。
**验收方式不是「配置文件里改了」**，而是逐键按一遍确认没有二次冲突——
`options.txt` 写对不等于游戏里没撞。
