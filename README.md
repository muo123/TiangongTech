# TiangongTech · 天宫科技

为 **RimWorld 1.7** 开发的原创科技 Mod 系列仓库。以「沉默的轨道科研联合体」为世界观背景，沿能源、物质与生命方向逐步扩展模块化科技。

## 当前模块（v1.4.0 · 储能进阶）

![天宫科技预览](TiangongTech/About/Preview.png)

### 纯闭环体系：只用自己的合金

- 所有天宫建筑（聚能电源、超导储能环、天宫合金熔炉、档案终端）**只消耗「天宫合金」建造**。
- 天宫合金 `MarketValue = 0`、不可交易、不可打包成商品、无交易标签、不能作为超凡方块（Archonexus）供奉物，不会出现在商人库存、任务奖励或常规遗迹战利品中，也无法回炉炼成普通金属。
- 四座天宫建筑均设置 `tradeability = None` 与不可打包（空 `minifiedDef`），杜绝打包倒卖。

### 开局自带科技与专属熔炉

- 开局（以及载入旧存档时）由 `TiangongGameComponent` 调用原生 `ResearchManager.FinishProject` 静默解锁 **「天宫合金冶炼」**（无弹窗，所有剧本通用，研究页中显示为已完成）。
- 每个新殖民地会在玩家起始点附近空地自动放置 **一台成品「天宫合金熔炉」**（存档记录标记 `starterAlloyFurnaceSpawned`，只放置一次，不覆盖周围物品与建筑）。这样即使熔炉自身也只耗合金建造，也绝不会有“第一台熔炉造不出来”的死锁。

### 专属设备：天宫合金熔炉（不使用原版电熔炉）

- `2×2` 独立工作台，位于「生产」分类（uiOrder 2615），**内置自持电弧核心，0 耗电**，无研究前置。
- 标准基础造价 **10 天宫合金**（工作量 2,000、建造技能 4）。
- 配方 **「熔炼天宫合金」** 只挂在这座专属熔炉上，不使用原版电熔炉；无制作技能门槛，工作量 1,200，允许混用多种矿物。
- 配方采用自定义 `TiangongAlloyValueGetter`（继承原版 `IngredientValueGetter`），按各矿物的原版基础市场价值自动换算每批投入量（每批目标点值 18，产出 **2 天宫合金**）：

| 矿物 | 原版市场价值 | 每批消耗（产出 2 合金） | 折合每 1 合金 |
| --- | ---: | ---: | ---: |
| 玻璃钢（Plasteel） | 9.0 | **2** | 1 玻璃钢 |
| 钢铁（Steel） | 1.9 | **10** | 5 钢铁 |
| 铀（Uranium） | 6.0 | **3** | 1.5 铀 |
| 白银（Silver） | 1.0 | **18** | 9 白银 |
| 黄金（Gold） | 10.0 | **2** | 1 黄金 |
| 翡翠（Jade） | 5.0 | **4** | 2 翡翠 |

### 模块 01 · 天宫聚能电源

- 占地 `1×1`，持续输出 **8,000 W**，无需燃料、不储电、可燃性为 0，美观度固定 **+50**（与原版小型雕塑基准一致）。
- 标准基础造价 **20 天宫合金**（工作量 2,400、建造技能 0），位于「电力」分类，不可交易、不可打包。
- 需研究 **天宫聚能电源**（`TiangongPowerSupplyTech`）解锁：前置为原版**电力**（`Electricity`）与**天宫合金冶炼**（`TiangongAlloySmelting`），**800 研究点**，任意研究台可研究。研究完成前电池不在「电力」建筑栏显示；旧存档已建好的电源不受影响继续供电。

### 模块 02 · 天宫超导储能环

- 占地 `2×2`，位于「电力」分类（uiOrder 2026，紧接聚能电源），补足聚能电源“持续发电但不储电”的短板。
- 单台储能 **2,000 Wd**（对比原版普通电池 XML 中的 600 Wd），充电效率 **95%**，固有自放电约 **5 W**（来自原版组件）。
- 采用 1.7 原版 `CompProperties_Battery` + `CompPowerBattery` 组件（**1.7 中不存在 `CompPowerStorage` 类型**）。经核实 `PowerNet` 充放电不设单台功率上限，充放速率只受电网富余功率与剩余容量限制，因此瞬时充放充足。
- **安全特性**：`Flammability = 0`、`shortCircuitInRain = false`、无故障组件；`thingClass` 为普通 `Verse.Building` 而非 `Building_Battery`（原版引信与爆炸逻辑全部写在 `Building_Battery` 中），因此**无爆炸机制**。自带定制圆环充电动画（青色能量弧从正上方随蓄电量顺时针旋转填充、充满后有高光亮弧巡游，由自定义普通 `Building` 子类 `DrawAt` 绘制，不继承爆炸逻辑），检查面板同时显示电量与效率。
- 美观度 **+50**（与聚能电源一致的克制风格，参考原版小雕塑基准，原版电池为 -15）。标准基础造价 **30 天宫合金**（工作量 3,000、建造技能 4、耐久 400），不可交易、不可打包。
- 解锁研究：**天宫超导储能环**（`TiangongSuperconductingRingTech`，与建筑同名）：前置为 `TiangongPowerSupplyTech`，**1,100 研究点**，任意研究台可研究，位于「天宫科技」页签，坐标 `(5, 1.5)`（非负且不与其它节点重叠）。

### 模块 03 · 天宫档案终端

- `2×2` 研究设施（「生产」分类，uiOrder 2620），标准基础造价 **40 天宫合金**（工作量 5,000、建造 6 级），耗电 **500 W**。
- 连接到附近（≤8 格、视线无遮挡）的原版**高级研究台**，提供 **+0.25 研究速度**；每台高级研究台最多连一台，可与多分析仪共存叠加（合计研究速度 1.35）。
- 通过研究 **天宫档案终端**（前置：微电子基础，2,400 研究点，需在高级研究台研究）解锁；不可交易、不可打包。

### 通用难度（作用于所有天宫建筑）

在 Mod 设置「天宫科技」中选择四档难度，统一缩放所有天宫建筑（熔炉、聚能电源、超导储能环、档案终端）的**天宫合金用量**与**拆除返还比例**：

| 难度 | 合金用量倍率 | 拆除返还 | 熔炉 / 电源 / 储能环 / 终端造价（合金） |
| --- | ---: | ---: | --- |
| 轻松 | 50% | 100% | 5 / 10 / 15 / 20 |
| 标准（默认） | 100% | 75% | 10 / 20 / 30 / 40 |
| 硬核 | 200% | 50% | 20 / 40 / 60 / 80 |
| 自定义 | 10%–500% | 0%–100% | 按滑块实时预览（向上取整） |

- 每个殖民地创建时锁定难度；建造工作量、合金熔炼配方、聚能电源 8,000 W 发电、储能环 2,000 Wd 储能与美观/不可燃特性均不随难度变化。

### 研究与补丁

- 新增独立研究页签 **「天宫科技」**（`TiangongTechTab`）：「天宫合金冶炼」开局即完成；「天宫聚能电源」（前置：电力、天宫合金冶炼，800 点）与「天宫超导储能环」（前置：天宫聚能电源，1,100 点，任意研究台）与「天宫档案终端」需正常研究。
- 含一项标准补丁 `Patches/TiangongResearchBenchFacilities.xml`：通过 `PatchOperationAdd` 向原版高级研究台的可连接设施列表追加终端，不覆盖原版定义；**不修改原版电熔炉**。

## 仓库结构

- [TiangongTech](TiangongTech)：**Git 跟踪的唯一 Mod 源目录**，包含全部 6 个运行子目录，以及 C# 源码、工具与开发文档（工坊物料文案统一在仓库根目录 [docs/workshop](docs/workshop) 下）。
- 游戏本地目录 `RimWorld/Mods/TiangongTech`（不进 Git）：同时承担**游戏运行**与 **RimWorld 内置工坊上传器选择本地 Mod 上传**两种用途。每次改完源码后运行 `python TiangongTech/Tools/sync_targets.py` 即可把 `TiangongTech/` 的 6 个运行子目录同步过去（不会带入 `Source/`、`Tools/`，并自动保留 `About/PublishedFileId.txt` 以更新既有工坊物品 `3864154779`）。仓库内不再维护重复的 `TiangongTech_Workshop/` 副本。
  - [Source/TiangongTech](TiangongTech/Source/TiangongTech)：C# 源码与项目 `TiangongTech.csproj`（编译输出 `Assemblies/TiangongTech.dll`，命名空间 `TiangongTech`），包含 Mod 通用难度设置界面、材料倍率与返还比例、殖民地存档锁定与建筑定义调整、开局解锁科技/放置熔炉组件（`TiangongGameComponent`）、按价值换算的 `TiangongAlloyValueGetter`。
  - [Defs](TiangongTech/Defs) 与 [Patches](TiangongTech/Patches)：全部 XML 定义与设施连接补丁。
  - [Tools](TiangongTech/Tools)：素材生成、离线校验与打包脚本。
  - [README.md](TiangongTech/README.md)：完整功能、数值、兼容性与验证说明。

> Mod 显示名（`About.xml` 的 `<name>`）已统一为英文 **Tiangong Tech**（所有语言下 Mod 列表均显示英文名）；中文本地化下建筑/研究/设置分类仍显示中文「天宫科技」等名称，英文本地化完整覆盖全部物品、研究、页签与设置。`packageId` 为 `muo.tiangong.tech` 保持不变，程序集为 `TiangongTech.dll`。简介与工坊文案中英各一份独立版本：`About.xml` 内置英文简介，中文版存于 `docs/workshop/About_Description_CN.txt`；中文工坊文案为 `docs/workshop/SteamWorkshop_Description_CN.bbcode.txt`，英文工坊文案为 `docs/workshop/SteamWorkshop_Description_EN.bbcode.txt`（与工坊图鉴和图标统一放在 `docs/workshop/` 物料目录下，不进入 Mod 目录）。

## 构建与校验

推荐使用一键检查脚本（自动定位 `.build-tools/.dotnet` 本地 .NET 10 SDK 或系统 SDK 10，隔离环境变量后编译 C#、跑离线校验与原生反序列化/储能数值测试；加 `-InstallSdk` 可自动下载 SDK）：

```powershell
powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1
# 三目录同步后，一次校验开发目录、工坊目录与游戏 Mods 目录：
powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1 -ValidateAllTargets
```

手动命令（需要 .NET 10 SDK，并安装 RimWorld 1.7）：

```powershell
dotnet build TiangongTech/Source/TiangongTech/TiangongTech.csproj -c Release
```

生成贴图并校验纯运行目录（需要 Python 3、Pillow、numpy）：

```powershell
python TiangongTech/Tools/generate_assets.py
# 一键同步到游戏 Mods 目录（游戏运行与工坊上传共用）
python TiangongTech/Tools/sync_targets.py
python TiangongTech/Tools/validate_mod.py "D:\Steam\steamapps\common\RimWorld\Mods\TiangongTech" --game "D:\Steam\steamapps\common\RimWorld"
```

## 开发状态

- 当前版本：`1.4.0`
- 作者：`muo`
- Mod 包标识：`muo.tiangong.tech`
- 已通过：Python 离线校验（`-W error` 无警告，含**所有带 `<recipes>` 的 `Building_WorkTable` 必须出现在某个 `WorkGiverDef` 的 `fixedBillGiverDefs` 中**的硬断言及负例拦截测试）、RimWorld 1.7 原生 `DirectXmlToObjectNew.DefFromNodeNew` 反序列化全部 13 个自定义 Def 并解析跨引用、超导储能环原生 `CompProperties_Battery`（2,000 Wd / 效率 0.95 / 雨天不短路 / `CompPowerBattery`）与圆环充电动画普通 `Building` 子类无爆炸继承链断言、储能研究前置与坐标断言、`TiangongAlloyValueGetter` 完整类名解析、`IngredientCount` 矿物数量实测、程序集版本 `1.4.0.0`、四座建筑纯合金造价在四档难度与反复切换下的防叠乘测试（`Tools/run_checks.ps1` 一键复现）。
- **待人工实机确认**：游戏内研究页签排版、超导储能环接入电网后的充放表现与检查面板电量显示、专属熔炉账单换算与「销毁多余合金」执行、开局赠送熔炉落点、终端连线与研究加速效果，以及存档/读档轮次。

## 开发路线图与推荐顺序

完整的版本规划、各模块数值建议与 RimWorld 1.7 开发避坑清单见根目录 **[ROADMAP.md](ROADMAP.md)**。

推荐的推进顺序为：

1. **v1.4 储能进阶**：「天宫超导储能环」核心模块、预览卡片与校验器工作台 `WorkGiverDef` 覆盖硬断言、一键脚本 `run_checks.ps1` 已落地；可选的「二级超导合金」配方已确认顺延至 v1.5 物质循环。
2. **v1.5 物质循环**：「天宫物质重构台」（矿物按市场价值在耗电条件下互转，用电力成本平衡）与「精密组件打印台」（作为合金的长期消耗口）。
3. **v1.6 生命回响**：「天宫纳米监护阵列」（仿原版生命监护仪连接病床的纯 XML 设施）+ 合成营养/生态模块；DLC 内容用 `MayRequire` 做可选联动，保持主包零 DLC 依赖。
4. **v2.0 深空回音（终局）**：信号碎片远征任务链（奖励蓝图密钥而非可卖物资）→「轨道回响信标」巨构 → 揭晓「蓝图只讲怎么做不讲为什么」的谜底，提供专属结局或永续庇护增益。
