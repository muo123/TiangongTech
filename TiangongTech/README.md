# 天宫科技 · Tiangong Tech

为 **RimWorld 1.7** 编写的科技 Mod 系列（当前版本 **1.4.0**），包含一个轻量 C# 程序集（四档难度设置与殖民地存档锁定、开局科技解锁与初始熔炉放置、按矿物市场价值换算的原料计量器），无外部 Mod、Harmony 或 DLC 依赖。当前开放模块：**天宫聚能电源**、**天宫超导储能环**、**天宫合金熔炉**、**天宫合金**、**天宫档案终端**，以及独立的 **「天宫科技」研究页签**。

> **命名统一说明**：`packageId` 为 `muo.tiangong.tech`，程序集/DLL 为 `TiangongTech.dll`，C# 命名空间统一为 `TiangongTech`，聚能电源 `defName` 为 `TiangongPowerSupply`（研究项目 `defName` 为 `TiangongPowerSupplyTech`）。本版采用全新包标识，旧版本存档请视为新 Mod 处理。

![天宫科技预览](About/Preview.png)

## 1.4.0 核心设计：纯闭环制造体系（新增超导储能）

1. **唯一中间体**：所有天宫建筑只用「天宫合金」建造；钢材、零件等其他材料一律不再需要。
2. **绝对自给自足**：
   - 合金本身 `MarketValue = 0`、`tradeability = None`、无 `tradeTags`、`allowedArchonexusCount = 0`（不能供奉给超凡方块）、`smeltable = false` 且无 `stuffProps`（不可作为建筑材料或回炉成普通金属），不会出现在商人库存或常规任务奖励中，也不计入殖民地财富。
   - 四座天宫建筑同样全部 `tradeability = None` 且 `<minifiedDef />`（不可打包搬运成可交易小件）。
3. **开局即通、无死锁**：开局自带「天宫合金冶炼」科技，并在玩家起始基地附近赠送 **一台成品「天宫合金熔炉」**（0 W 自供电）。之后扩张第二座熔炉或建造电池/储能环/终端，所需的合金全由这台初始熔炉产出。
4. **不占用原版设备**：熔炼配方只挂在专属熔炉上，原版电熔炉完全不受影响。

---

## 模块 01 · 天宫聚能电源（`TiangongPowerSupply`）

| 项目 | 游戏内效果 |
| --- | --- |
| 占地面积 | `1×1`（「电力」分类，uiOrder 2025） |
| 发电功率 | 建成并接入电网后持续输出 **8,000 W**，不需要燃料，不储存电量 |
| 美观度 | 固定 **+50**（与原版小型雕塑基准一致，不随品质浮动） |
| 防火 | `Flammability = 0`，不会起火 |
| 造价（标准基础值） | **20 天宫合金**（纯合金，无钢铁/零部件） |
| 工作量 / 建造技能 | 2,400（固定）/ 0 |
| 研究门槛 | 需研究 **天宫聚能电源**（`TiangongPowerSupplyTech`）：前置为原版电力（`Electricity`）与天宫合金冶炼，800 研究点，任意研究台可研究。研究完成后显示在「电力」分类；已建好的电源不受研究状态影响 |
| 交易与打包 | 不可交易（`tradeability = None`）、不可打包（空 `minifiedDef`） |

## 模块 02 · 天宫超导储能环（`TiangongSuperconductingRing`）

| 项目 | 游戏内效果 |
| --- | --- |
| 占地与分类 | `2×2`（「电力」分类，uiOrder 2026，紧接聚能电源） |
| 储能容量 | 单台 **2,000 Wd**（原版普通电池 XML 中为 600 Wd、类默认字段为 1,000 Wd） |
| 充放与效率 | 充电效率 **95%**；`PowerNet` 对充放电不设单台功率上限，仅受电网富余功率/缺口与剩余容量约束，瞬时充放充足；`CompPowerBattery` 固有自放电约 **5 W** |
| 安全与防火 | `Flammability = 0`、`shortCircuitInRain = false`、无 `CompBreakdownable`；`thingClass` 为 `TiangongTech.TiangongSuperconductingRingBuilding`（直接继承普通 `Verse.Building` 而非 `Building_Battery`，原版爆炸引信只在 `Building_Battery` 中），**无爆炸机制** |
| 电量显示与充电动画 | **自定义圆环充电动画**：暗色底环上亮青色能量弧从正上方随蓄电量顺时针旋转填充（弧尖带亮白头标，充满后有一段高亮光弧沿环巡游），由自定义类 `DrawAt` 用 `Graphics.DrawMesh` 绘制；检查面板同时显示储电量/效率/自放电 |
| 美观度 | 固定 **+50**（与聚能电源一致的克制风格，对平原版小雕塑基准 50，原版电池 -15） |
| 造价（标准基础值） | **30 天宫合金**（纯合金，工作量 3,000、建造技能 4、耐久 400） |
| 研究门槛 | **天宫超导储能环**（`TiangongSuperconductingRingTech`，中文名与建筑一致）：前置 `TiangongPowerSupplyTech`，**1,100 研究点**，任意研究台可研究，页签 `TiangongTechTab`，坐标 `(5, 1.5)` |
| 交易与打包 | `tradeability = None`、空 `<minifiedDef />`（配空 `<thingCategories Inherit="false" />`） |

> **1.7 API 核实说明**：RimWorld 1.7 程序集中**不存在 `CompPowerStorage` 类型**。原版电池使用 `CompProperties_Battery`（继承 `CompProperties_Power`，字段为 `storedEnergyMax`、`efficiency` 及父类的 `shortCircuitInRain`、`transmitsPower` 等），默认 `compClass` 即为 `RimWorld.CompPowerBattery`。储能环显式写出 `Class="CompProperties_Battery"` 与 `<compClass>CompPowerBattery</compClass>`，并在原生测试中验证解析、自定义建筑类 `DrawAt` 覆写与无爆炸继承链、以及组件充放行为。

## 模块 03 · 天宫合金与专属熔炉

### 天宫合金（`TiangongAlloy`）

| 项目 | 数值 |
| --- | --- |
| 类型 | 制造资源（`Manufactured` 分类），堆叠上限 75，重量 0.4 kg |
| 市场价值 | **0**（不计入财富、不可买卖） |
| 交易与刷新 | `tradeability = None`、无 `tradeTags`、`allowedArchonexusCount = 0`；不进商人库存/异域标签/常规战利品与任务奖励 |
| 其他特性 | 可燃性 0；不可熔炼回原材料；不作为建筑材料出现 |
| 唯一来源 | 在天宫合金熔炉中用矿物熔炼 |

> 小人派工：熔炉由专属 `WorkGiverDef` `DoBillsTiangongAlloyFurnace` 负责派活，归入「手工（Crafting）」工作类型（与原版电熔炉一致），需要「操作（Manipulation）」能力；工作台建成后自带「熔炼天宫合金」账单。

### 天宫合金熔炉（`TiangongAlloyFurnace`）

| 项目 | 数值 |
| --- | --- |
| 类型与占地 | `Building_WorkTable`，`2×2`，不可打包 |
| 分类 | 「建筑规划 → 生产」分类（uiOrder 2615） |
| 造价（标准基础值） | **10 天宫合金**（工作量 2,000、建造 4 级、耐久 300） |
| 电力 | **0 W**——内置自持电弧核心，无任何 `Power` 组件，永不缺电、无短路风险 |
| 解锁 | 无需研究前置（合金冶炼科技开局已解锁）；每个新殖民地开局自动在起始点附近赠送一台成品 |
| 交易 | 不可交易、不可打包 |

### 合金熔炼配方（`Make_TiangongAlloy`）

- **配方位置**：只列在 `TiangongAlloyFurnace` 的 `<recipes>` 中；**不修改原版电熔炉**。
- **价值换算**：`<ingredientValueGetterClass>` 指定完整类名 `TiangongTech.TiangongAlloyValueGetter`（继承 `IngredientValueGetter`）。它返回矿物的基础市场价值作为单位当量，原版 `IngredientCount.CountRequiredOfFor` 自动按 `Ceiling(目标点值 ÷ 矿物市场价值)` 计算数量，原版取料逻辑（支持混合矿物）与账单说明原生兼容。
- **数值**：单原料槽 `<count>18</count>`（每批目标市场价值 18），产出 **2 天宫合金**，工作量 1,200，速度受 `SmeltingSpeed` 影响，**无制作技能门槛**。

| 矿物 | 原版市场价值 | 每批消耗 | 投入总市场价值 | 产出 |
| --- | ---: | ---: | ---: | --- |
| 玻璃钢 Plasteel | 9.0 | **2** | 18 | 2 天宫合金 |
| 钢铁 Steel | 1.9 | **10** | 19 | 2 天宫合金 |
| 铀 Uranium | 6.0 | **3** | 18 | 2 天宫合金 |
| 白银 Silver | 1.0 | **18** | 18 | 2 天宫合金 |
| 黄金 Gold | 10.0 | **2** | 20 | 2 天宫合金 |
| 翡翠 Jade | 5.0 | **4** | 20 | 2 天宫合金 |

> 特意不使用原版 `ResourcesRaw` 原料分类，因为木柴也属于该分类；过滤器和固定过滤器显式列出上述 6 种矿物。

### 多余合金销毁（`Destroy_TiangongAlloy`）

- 与熔炼配方并列在熔炉的「账单」页，由同一个派工 `DoBillsTiangongAlloyFurnace`（手工 Crafting）负责，无需额外研究。
- 采用原版 `DestroyWeapon` 式的**纯销毁结构**（无 `<products>` 节点）：每批消耗 **10 天宫合金**、工作量 **300**，不产出任何材料，因此不会被拿来套取利润。
- 支持原版所有账单数量设置，例如设成“永久”或“直到库存达到 X”来维持合金储备上限。

## 模块 04 · 天宫档案终端（`TiangongArchiveTerminal`）

| 项目 | 数值 |
| --- | --- |
| 占地 | `2×2`，不可打包搬运（`<minifiedDef />`） |
| 建造位置 | 「建筑规划 → 生产」分类（uiOrder 2620） |
| 造价（标准基础值） | **40 天宫合金**（纯合金，随通用难度缩放） |
| 工作量 / 耐久 / 建造技能 | 5,000（固定）/ 300 / 建造 6 级 |
| 美观度 / 可燃性 / 拆除返还 | +600 / 0.2 / 默认 75%（标准难度，随通用难度返还比例缩放） |
| 耗电 | **500 W**（`CompPowerTrader`，支持开关，雨天短路按室内电器规则处理） |
| 研究加成 | 通过设施系统（`CompProperties_Facility`）为连接的高级研究台提供 **+0.25 研究速度** |
| 连接规则 | 中心距离不超过 **8 格**、视线无遮挡；`maxSimultaneous = 1`（每台高级研究台最多连接一台终端） |
| 与多分析仪叠加 | 可共存：高级研究台基础 1.0 + 多分析仪 0.1 + 档案终端 0.25 = **1.35** |
| 交易 | 不可交易（`tradeability = None`） |
| 解锁研究 | **天宫档案终端**：前置为微电子基础（`MicroelectronicsBasics`），2,400 研究点，需在高级研究台研究 |

终端定位为**研究设施**，本身不能站人做研究；研究员仍在原版高级研究台上工作，兼容性最好。

---

## 通用难度设置（作用于所有天宫建筑）

在 **Options → Mod settings → 天宫科技**（英文界面为 `Tiangong Tech`；Mod 列表名称统一显示为英文 `Tiangong Tech`）中选择新殖民地的默认难度。每个殖民地会在创建（或旧存档首次载入）时锁定自己的难度，之后修改全局设置不会改变当前存档。

| 预设 | 合金用量倍率 | 拆除返还 | 熔炉 / 电源 / 储能环 / 终端造价（合金） |
| --- | ---: | ---: | --- |
| 轻松 | 50% | 100% | 5 / 10 / 15 / 20 |
| 标准（默认） | 100% | 75% | 10 / 20 / 30 / 40 |
| 硬核 | 200% | 50% | 20 / 40 / 60 / 80 |
| 自定义 | 10%–500%（默认 100%） | 0%–100%（默认 75%） | 向上取整且至少 1 |

- **造价计算**：`基础合金数 × 材料倍率` 向上取整（至少 1）。`TiangongDefTuner` 缓存了不可变的 XML 基础造价快照，反复切换不会叠乘。四座建筑的基础合金值（10 / 20 / 30 / 40）都是偶数，50% 下正好整除。
- **拆除返还**：原版按 `当前造价 × 返还比例` 调用 `RoundRandom` 概率取整，封顶不超过造价。由于合金价值为 0 且不可交易，轻松 100% 全额返还也不可能刷钱。
- **不变的部分**：建造工作量、熔炼配方（不按难度缩放）、电池 8,000 W 发电/美观/不可燃、终端研究加成均固定。
- **旧存档兼容**：1.0.26 及更早锁定钢铁数的存档会按旧基准换算为材料倍率；1.2.0 存档沿用已锁定的 `lockedMaterialPercent` 与 `lockedRefundPercent`。旧存档首次载入 1.3.0 时也会自动解锁「天宫合金冶炼」；开局赠送熔炉的标记（`starterAlloyFurnaceSpawned`）在旧存档上首次运行时会尝试补放一台（若找不到合适空地则下次读档再试），已有标记后不重复放置。

## 研究页签「天宫科技」

`Defs/ResearchProjectDefs/TiangongResearch.xml` 定义了 `TiangongTechTab`（中文显示「天宫科技」）：

```text
天宫合金冶炼（baseCost 1,200，开局由组件自动 FinishProject，显示已完成）
      └── 解锁专属天宫合金熔炉上的「熔炼天宫合金」配方

原版电力 Electricity + 天宫合金冶炼
      └── 天宫聚能电源（800 研究点，任意研究台，坐标 2.5,1.5）──→ 解锁建造天宫聚能电源（「电力」分类）
              └── 天宫超导储能环（1,100 研究点，任意研究台，坐标 5,1.5，前置 TiangongPowerSupplyTech）──→ 解锁建造天宫超导储能环

微电子基础（原版前置） + 天宫合金冶炼（2,400 研究点，高级研究台） ──→ 天宫档案终端 ──→ 解锁建造档案终端
```

`TiangongGameComponent` 在 `StartedNewGame()` 与 `LoadedGame()` 中执行：
1. `EnsureAlloyTechUnlocked()`：若 `TiangongAlloySmelting` 尚未完成，调用 `Find.ResearchManager.FinishProject(project, false, null, false)` 静默完成（不弹完成信件）。
2. `EnsureStarterFurnace()`：若 `StarterFurnaceSpawned` 为 false，在 `PlayerHomeMaps` 首张地图（备选 `CurrentMap`）围绕 `MapGenerator.PlayerStartSpot` 半径 3–20 格寻找可站立、无建筑、无物品且满足地形承重要求的位置，`GenSpawn.Spawn` 放置一台 `Faction.OfPlayer` 的成品熔炉；成功后置 `StarterFurnaceSpawned = true` 并用 `Scribe` 持久化。

## 安装

1. 关闭 RimWorld。
2. 运行 `python Tools/sync_targets.py` 自动将 6 个纯运行子目录同步到游戏 `Mods\TiangongTech`（保留 `PublishedFileId.txt`，不含 `Source/`/`Tools/`）。RimWorld 内置工坊上传器直接从本地 `Mods` 目录选择 Mod 上传，因此上传时也使用这一份目录。
3. 启动游戏，在 Mod 列表启用 **Tiangong Tech**（中文原名「天宫科技」，`packageId` 为 `muo.tiangong.tech`）。
4. 把含 `Patches/`、`Assemblies/` 的整个文件夹一起复制。

## 兼容性与安全性

- 目标版本：RimWorld **1.7**（已按本机 1.7.5041 rev1065 的原版 XML 与程序集核对）。
- 不覆盖任何原版定义：所有新增内容都是独立 `defName`（与原版 `10,532` 个定义比对无重名）。
- **唯一**的原版 XML 改动通过标准补丁 `Patches/TiangongResearchBenchFacilities.xml`（`PatchOperationAdd`）完成：向 `HiTechResearchBench` 的可连接设施列表**追加** `TiangongArchiveTerminal`，保留原有的 `MultiAnalyzer`。
- 不使用原版电熔炉、不加 `recipeUsers` 补丁；C# 程序集不使用 Harmony，仅调整本 Mod 四座建筑（熔炉、聚能电源、超导储能环、档案终端）的 `costList` 与 `resourcesFractionWhenDeconstructed`。
- 移除 Mod 前建议先拆除已建造的天宫建筑并处理库存中的天宫合金。

## 开发目录结构

- `About/`：`About.xml`（`1.4.0`）、`Preview.png`（五模块卡片，1234×500）、`ModIcon.png`。
- `Assemblies/TiangongTech.dll`：编译后的程序集（版本 `1.4.0.0`，C# 命名空间 `TiangongTech`）。
- `Defs/`：聚能电源、超导储能环、合金熔炉、档案终端、天宫合金、熔炼配方、研究与页签定义。
- `Patches/`：高级研究台设施连接补丁。
- `Languages/`：简体中文与英文本地化（ThingDef、RecipeDef、ResearchProjectDef、ResearchTabDef、设置页与配方计量 Keyed 文本）。
- `Textures/`：聚能电源贴图（128×128）、合金图标（128×128）、超导储能环贴图（256×256）、终端贴图（256×256）、合金熔炉贴图（256×256），全部由 `Tools/generate_assets.py` 程序绘制（内置卡片中英文像素宽度断言）。
- `Source/TiangongTech/`：C# 源码与 `TiangongTech.csproj`（仅开发目录，不进运行包）。
- `Tools/`：素材生成、离线校验、一键检查（`run_checks.ps1`）与打包脚本（游戏运行不需要）。

## 离线校验与构建

### 一键检查脚本（推荐）

`Tools/run_checks.ps1` 会自动定位 `.build-tools/.dotnet` 本地 .NET 10 SDK（或系统 SDK 10；加 `-InstallSdk` 可用 Python 自动下载解压官方 SDK），隔离 `DOTNET_ROOT`/`NUGET_PACKAGES` 等环境变量后编译 C#、以 `-X utf8 -W error` 跑 `validate_mod.py`，并在 `.build-tools/` 下编译运行临时原生测试工程（结束后自动删除该测试工程，保留 SDK 缓存）。脚本已保存为带 BOM 的 UTF-8，兼容 Windows PowerShell 5.1：

```powershell
# 在仓库根目录执行（Windows PowerShell 或 PowerShell 7 均可）：
powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1
# 三目录同步后，一次校验开发目录、工坊目录与游戏 Mods 目录：
powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1 -ValidateAllTargets
# 本地尚无 .build-tools/.dotnet 时自动下载 SDK：
powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1 -InstallSdk
```

可选参数：`-GameRoot <路径>`、`-PythonPath <python.exe>`、`-ExtraModRoots <目录数组>`、`-SkipBuild`、`-SkipNativeTests`。

### 手动命令

```powershell
python Tools/generate_assets.py
python Tools/validate_mod.py .
python Tools/sync_targets.py   # 一键同步 6 个运行目录到游戏 Mods\TiangongTech（工坊上传也从这里选）
python Tools/validate_mod.py "D:\Steam\steamapps\common\RimWorld\Mods\TiangongTech"
python Tools/package.py --out <临时目录>
dotnet build Source/TiangongTech/TiangongTech.csproj -c Release
```

## 已验证与待验证范围

已通过的离线验证：

- Python 离线校验（含 `-W error`）：定义字段、禁交易/不可打包标记、合金 MarketValue=0 与 Archonexus=0、纯合金造价、熔炉无耗电组件与专属配方、6 种矿物过滤、`ingredientValueGetterClass` 完整类名、研究页签与前置、研究坐标非负且不重叠、补丁 XPath、双语文本键完整性与无孤儿键、贴图尺寸与透明边距、预览图尺寸、**所有含 `<recipes>` 的 `Building_WorkTable` 必须出现在某个 `WorkGiverDef` 的 `fixedBillGiverDefs` 中**（已做人为移除 WorkGiver 的负例测试确认拦截）、`defName` 与原版引用存在性。
- 游戏原生解析器与测试（`run_checks.ps1` 自动在 `.build-tools` 下编译 .NET 10 测试工程运行）：将 `TiangongTech.dll` 注册进真实 `ModContentPack`/`GenTypes` 后，`DirectXmlToObjectNew.DefFromNodeNew` 成功反序列化全部 **13 个**自定义 Def 并通过 `DirectXmlCrossRefLoader` 解析跨引用；原生 `CompProperties_Battery` 解析为 `CompPowerBattery`（容量 2,000 Wd、效率 0.95、`shortCircuitInRain=false`、`transmitsPower=true`），普通 `Building` 实例（非 `Building_Battery`）具备 95% 效率充放（`AddEnergy(1000)` 增加 950 Wd、`DrawPower` 瞬时放电）且非发电组件；新研究 `TiangongSuperconductingRingTech`（1,100 点、前置解析为 `TiangongPowerSupplyTech` 实例、任意研究台、坐标不重叠）断言通过；`WorkGiverDef.Worker` 实例化为 `WorkGiver_DoBill`、`RecipeDef.IngredientValueGetter` 实例化为 `TiangongAlloyValueGetter`；程序集版本 `1.4.0.0` 下四座建筑（熔炉/电源/储能环/终端）在轻松（5/10/15/20，返还 1.0）、标准（10/20/30/40，0.75）、硬核（20/40/60/80，0.5）、自定义 75%/60%（8/15/23/30，0.6）及切回轻松反复 `Apply` 的防叠乘测试全部通过。

**尚未人工实机验证**：真实游戏界面中的研究页签坐标排版、超导储能环接入电网后的充放曲线与检查面板显示、熔炉账单页混合矿物显示与小人取料、开局赠送熔炉落点、终端连线与增益生效、存读档轮次仍需在 RimWorld 1.7 中运行确认。

## 后续开发规划与 1.7 避坑清单

后续版本的模块方案、数值建议与推荐开发顺序（`v1.4 储能进阶 → v1.5 物质循环 → v1.6 生命回响 → v2.0 深空回音`）已整理在仓库根目录的 [ROADMAP.md](../ROADMAP.md)。

以下为真机日志与程序集验证沉淀的硬性规则，新增内容前务必核对：

1. **工作台必须有 `WorkGiverDef`**：带 `<recipes>` 的 `Building_WorkTable` 必须被某个 `WorkGiver_DoBill` 类型的 `WorkGiverDef` 在 `<fixedBillGiverDefs>` 中点名（本 Mod 熔炉由 `DoBillsTiangongAlloyFurnace` 负责），否则报 `Can't find a WorkGiver for a BillGiver` 并提示「没有人能使用」。同熔炉新增配方自动沿用该 WorkGiver。
2. **自定义 C# `Type` 的 XML 引用写完整命名空间限定名**：原版 `GenTypes.IgnoredNamespaceNames` 只含 `RimWorld`、`Verse`、`LudeonTK`、`System` 等内置命名空间。例如 `ingredientValueGetterClass` 必须写 `TiangongTech.TiangongAlloyValueGetter`；写裸类名会解析为 null（校验器已对此做硬性断言）。
3. **研究坐标 `researchViewX / Y` 必须 ≥ 0**：默认「未设置」值为 `-1`，负数会报 `researchViewX and/or researchViewY not set`（小数允许，不能为负；校验器已硬性检查）。
4. **不可打包建筑三件套**：`<minifiedDef />` 配 `<thingCategories Inherit="false" />`；`passability` 用 `PassThroughOnly`（`fillPercent` 0.5）而非 `Impassable`；`graphicData/shadowData` 不与 `staticSunShadowHeight > 0` 同时出现（校验器已硬性检查）。
5. **物品与配方描述保持原版式纯文字**：只写外观/原理/来历，不写「不可交易 / 不可打包 / 没有市场价值」等元机制词，也不写数值单位（禁交易由 XML 字段与原版 UI 承担；校验器已硬性检查）。
