# 配置

`mods/` 里 157 个 mod 首次运行会生成 800 多个配置文件，**绝大多数我没动过**——
那些不是我的产出，上传它们只会让仓库看起来很大。这里只放我确实改过的 9 个 + 客户端设置。

| 文件 | 改了什么 | 为什么 |
| --- | --- | --- |
| `sophisticatedbackpacks-server.toml` | 6 个等级背包 `inventorySlotCount = 256` | 原版上限 144 格；这个数字同时被 jar 里的代码默认值卡着，所以必须和 `tools/patch_backpack_slots.py` 一起改，只改一边会出现「配置说 256、代码算 144」的错位 |
| `dream_relics-common.toml` | 26 个遗物的掉落概率 | 旧梦遗物是后期配装的核心材料来源，默认概率下刷一下午凑不齐一套 |
| `enigmaticlegacy-common.omniconf` | `CursedRingUltraHardcore=true`、`RingoftheSevenCursesEnabled=true`，并关掉七咒之戒除末影人仇恨外的全部负面效果 | 想要「自动佩戴 + 强力词条」，但不想要「穿甲减伤、睡觉失眠」这种在整合包里纯属惩罚的代价。**注意自动佩戴是 mod 内置开关，不是数据包做的**，我一开始误以为是自己的 advancement 生效，实际是这一行 |
| `cataclysm-common.toml` | 10 个 boss 的 `damage_cap` / `dps_cap` 全部 999999.0 | 灾变 boss 对单次伤害和 DPS 设了上限，后期装备成型后打不动，20 处一起放开 |
| `lycanitesmobs-common.toml` | `bossDamageCap = 0` | 同上，0 表示禁用 |
| `forge-client.toml` | `alwaysSetupTerrainOffThread = true` | 地形构建放子线程，配合 Embeddium 减少卡帧 |
| `ferritecore-mixin.toml` | `compactFastMap = true` | 方块状态用更紧凑的表示换内存，150+ mod 的包内存吃紧 |
| `neat-client.toml` | `only_health_bar_for_target = true` | 只对当前目标显示血条，屏幕干净 |
| `fpsreducer/fpsreducer-client.toml` | `waitingTime = 300` | 挂机 5 分钟后降帧，笔记本降温 |
| `options.txt` | 视距/模拟距离 11、mipmap 4、自动跳跃关闭、48 个快捷键置空、若干改键 | 见下 |

## options.txt 值得单独说的两件事

**一是快捷键冲突。** 精妙背包的排序默认占 `` ` ``，和 FTB Ultimine 的连锁破坏撞车；
Map Atlases 的 M / B 和 Xaero 的小地图/大地图撞车。做法是把不需要的 48 个绑定改成
`key.keyboard.unknown`（置空），把真正要用的挪到不冲突的键：排序 → `=`，
转移物品 → `[` 和 `;`。改完逐条按一遍才确认没有二次冲突。

**二是视距和内存的取舍。** 130+ mod 的包，视距 12 在 8G 内存下会频繁 GC，
帧率掉到 13 以下；实测能稳定住的组合是视距 11 / 模拟距离 11 + 渲染距离内的实体剔除。
`mipmapLevels` 不能设成 0——会把资源包选择界面卡死（未响应），保持 4。

## 怎么放回你的整合包

按同样的相对路径放进 `<版本目录>/config/` 即可（`options.txt` 放在版本目录根而不是 config/ 下）。
`options.txt` 里有你的键位与画面偏好，**建议只挑需要的行抄，别整文件覆盖**。
