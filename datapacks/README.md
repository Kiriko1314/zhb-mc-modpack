# 数据包

这个目录只放**我自己从零写的**数据包；另外三个数据包里绝大多数文件是
「拿 mod 原版 JSON 改几个数值」的覆盖副本——那些 JSON 的版权归各 mod 作者，
整包上传等于再分发别人的文件，所以我换了个更该由程序做的做法：

**把它们压成一份变更清单，让读者用自己的 jar 重建。**

## 这里有什么

| 数据包 | 内容 | 为什么可以整包放 |
| --- | --- | --- |
| `zhb_starting_backpack/` | 开局背包 + 每游戏日一个神秘奖励袋（1 个隐藏 advancement + 2 个 mcfunction + 2 张 loot 表） | 全部文件都是我写的，里面只有物品 ID 和设计好的权重，没有复制任何 mod 的数据文件 |
| `zhb_curios_slots/` | 7 个命名空间 / 38 个饰品槽位声明，槽位扩到 2~3 倍 | 每个文件就是一行 `"size"` 这类几个字节的声明，是我加的配置而不是 mod 的内容 |

## 不在这里、走清单重建的三个包

| 数据包 | 意图 | 清单里的规模 |
| --- | --- | --- |
| `zhb_chest_loot_boost` | 提高帕斯特之梦 / Terramity 宝箱出货，并剔除「开箱 93% 概率什么都不掉」的空条目 | 见 `manifest/datapack-changes.json` |
| `zhb_terramity_balance` | Terramity 怪物掉落与矿脉分布重新配平 | 同上 |
| `zhb_tweaks` | 刷怪密度整体上调（多数群系 +20%）、部分群系额外掉落 | 同上 |

重建与校验：

```bash
python tools/datapacks.py extract --root <你的整合包版本目录> --vanilla <原版 1.20.1.jar>
python tools/datapacks.py rebuild --root <同上> --vanilla <同上>
```

`rebuild` 会把清单逐条回放到底层 JSON 上，再和我实际在用的文件比语义，
不一致数必须为 0。这个自测就是清单可信度的来源：**清单不是文档，是可执行的东西。**
