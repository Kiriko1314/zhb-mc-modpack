# 汉化管线

`localization/ZHB汉化补全` 是成品，这里是把 4700+ 个缺口键变成成品的**流水线**。
脚本原本写死了我本机的路径，同步进仓库时只把路径常量改成 `work/` 下的相对目录，逻辑一行没动。

## 目录约定

在 `tools/i18n/` 旁边建一个 `work/`：

```
work/
├── langgap/
│   ├── en/     各 mod jar 里 assets/<ns>/lang/en_us.json（缺什么）
│   ├── own/    各 mod jar 里自带的 zh_cn.json（有的已译，含作者故意留空的键）
│   ├── cnv/    社区语言整合包解压出的 zh_cn.json
│   └── miss/   ← 本目录由 langgap.js 生成：算出来的缺口表
├── trans/      你的译文工作表 <ns>.<chunk>.tsv，每行「键<TAB>中文」
└── pack/assets/<ns>/lang/zh_cn.json   输出，即资源包的 assets
```

## 执行顺序

```bash
node langgap.js                 # ① 算缺口
node i18n.js stats              # ② 看每个命名空间还差多少
node i18n.js dump thermal_shock 0 200   # ③ 导出一批待译（可直接喂给翻译方）
#   ……填 work/trans/thermal_shock.1.tsv
node checktsv.js thermal_shock  # ④ 不写盘的校验：先看问题再落盘
node i18n.js build              # ⑤ 合并进包
node unifyterms.js --dry        # ⑥ 跨分片统一专有名词（先看不写）
node unifyterms.js
node applylabels.js thermal_shock --dry   # ⑦ 用已译物品名回填配方标签
node validatepack.js            # ⑧ 整包体检
```

## 每步在防什么

**① 缺口怎么算才算对。** 三个来源要合并：mod 自带 `en_us`、mod 自带 `zh_cn`、社区包 `zh_cn`。
判定「缺」有三种情形——键根本没有、有但值是空的、有但值和英文一模一样（模组的英文桩）。
`langgap.js` 里有个反直觉的顺序：合并时让社区包覆盖 mod 自带的 `own`，
因为游戏里 `mod_resources` 排在语言整合包**之前**，模组那句原样英文会把社区已译好的版本挡掉。

**④⑤ 落盘前后各一道闸。** `checktsv.js` 只读不写，查：CR 回车、末尾缺换行、
制表符不是 1 个、键不在缺口表里、跨分片重复、没译成中文、`%s`/`%d` 数量对不上、译文里混进 tab。
`i18n.js build` 再过滤两类不该入库的：mod 语言文件里**作者故意留空**的键（他用来合并 tooltip，
填上会多出一行），以及**译文与英文原值完全相同**的条目——那种条目对回退毫无增益，
反而会挡住社区包将来给出的更好翻译。

**⑥ 术语一致。** 155 个 mod 的缺口分片给多个会话并行翻译，一定会出现同一个专名两种译法。
词典从已经译好的 `item./block./entity.` 名键里自动长出来，再加一张人工表补那种
「没有名键、只出现在正文里」的造词（`Skorio → 熔渣花`、`Cryonix → 寒晶`），
按**最长优先**替换，先摘出 `§.` 颜色码占位再替换、替换完还原，最后清掉中文之间多余的空格。

**⑦ 配方标签。** JEI 里 `> Rinthium Pickaxe x1` 这种行不属于任何名键，
词典命中就整行回填，否则会出现「物品名已汉化、配方文本还是英文」的割裂。

## 故意不翻的东西

`i18n.js` 的 `skipKey()` 里是硬编码规则，不是偷懒：
拉丁学名 `*.sciname`、画作者 `painting.*.author`、罗马数字、唱片署名
（`作者 - 曲名` 格式）、`jade..by`、`null`、逗号分隔的内部 ID 列表、
gamerule 里值与键名同形的项，以及一张专有名词白名单
（Thermal Shock / Vilebath / Yoylecake / Modrinth ……）。
完整判断依据见 `../../localization/thermal_glossary.md`。

## 仓库里没有的部分

`work/langgap/` 和 `work/trans/`（120 个 TSV）**没有上传**——
那里面装着各 mod 的英文原文，属于 mod 作者的文本。
仓库只保留我自己产出的东西：最终 `zh_cn.json`、术语表、以及这套脚本。
