# Tiangong Tech（天宫科技）

为 **RimWorld 1.7** 开发的原创科技 Mod 系列。以「沉默的轨道科研联合体」为世界观背景，沿能源、物质与生命方向逐步扩展模块化科技。

- 当前版本：**1.4.0**（`modVersion` 与程序集 `FileVersion 1.4.0.0` 一致）
- Mod 显示名（`About.xml` 的 `<name>`）：**Tiangong Tech**（所有语言下 Mod 列表显示英文名；中文本地化下建筑、研究、Mod 设置分类仍显示「天宫科技」等中文名）
- `packageId`：`muo.tiangong.tech`；程序集：`Assemblies/TiangongTech.dll`（命名空间 `TiangongTech`）
- 作者：`muo`；依赖：**无外部 Mod、无 Harmony、无 DLC 依赖**

![预览图](TiangongTech/About/Preview.png)

## 内容导航

本文按以下顺序组织：当前模块与数值 → 研究页签与研究树 → 安装、游戏同步与上传创意工坊 → 仓库结构 → 构建、同步与离线校验 → 兼容性与安全性 → 验证范围与开发状态 → RimWorld 1.7 开发硬性规则（避坑清单） → 开发路线图。

---

## 当前模块与数值（v1.4.0 · 储能进阶）

### 纯闭环体系：只用自己的合金

1. **唯一中间体**：所有天宫建筑（熔炉、聚能电源、超导储能环、档案终端）只用「天宫合金」建造，不额外消耗钢铁或零部件。
2. **绝对自给自足**：
   - 合金本身 `MarketValue = 0`、`tradeability = None`、无 `tradeTags`、`allowedArchonexusCount = 0`（不能供奉给超凡方块）、`smeltable = false` 且无 `stuffProps`（不可作为建筑材料或回炉成普通金属），不进商人库存、常规任务奖励与战利品，也不计入殖民地财富。
   - 四座天宫建筑同样全部 `tradeability = None` 且 `<minifiedDef />` 配 `<thingCategories Inherit="false" />`（不可打包倒卖）。
3. **开局即通、无死锁**：
   - `TiangongGameComponent` 在 `StartedNewGame()` 与 `LoadedGame()` 中执行 `EnsureAlloyTechUnlocked()`：若「天宫合金冶炼」未完成，调用 `ResearchManager.FinishProject(project, false, null, false)` 静默完成（不弹信件，所有剧本通用）。
   - 同组件执行 `EnsureStarterFurnace()`：标记 `starterAlloyFurnaceSpawned` 为 false 时，在起始点附近半径 3–20 格寻找可站立、无建筑、无物品且承重大于要求的位置，`GenSpawn.Spawn` 放置一台成品「天宫合金熔炉」并用 `Scribe` 持久化标记，绝不重复放置或覆盖物品。
4. **不占用原版设备**：熔炼配方只挂在专属熔炉上，原版电熔炉完全不受影响。
5. **本地化**：`Languages/ChineseSimplified/` 与 `Languages/English/` 完整覆盖全部物品/建筑名称与描述、配方、研究项目与完成信、研究页签、WorkGiver 派工与 Mod 设置界面。

### 模块 01 · 天宫聚能电源（`TiangongPowerSupply`）

| 项目 | 游戏内效果 |
| --- | --- |
| 占地面积 | `1×1`（「电力」分类，uiOrder 2025） |
| 发电功率 | 接入电网后持续输出 **4,000 W**（平衡回调自早期测试的 8,000 W，与储能环组成发电+调峰配合），不需要燃料，不储存电量 |
| 美观 / 防火 / EMP | 美观固定 **+50**（参考原版小雕塑基准，原版电池为 -15）；`Flammability = 0` 不可燃；**会被 EMP 短暂眩晕**（含原版 `CompProperties_Stunnable`，免日常故障维护） |
| 造价（标准基础值） | **30 天宫合金**（工作量 2,400、建造技能 0、纯合金无其他材料） |
| 研究门槛 | **天宫聚能电源**（`TiangongPowerSupplyTech`）：前置原版电力 `Electricity` 与天宫合金冶炼，1,600 研究点，任意研究台可研究。研究完成前不在「电力」栏显示；已建好的电源不受影响 |
| 交易与打包 | 不可交易（`tradeability = None`）、不可打包（空 `minifiedDef`） |

### 模块 02 · 天宫超导储能环（`TiangongSuperconductingRing`）

| 项目 | 游戏内效果 |
| --- | --- |
| 占地与分类 | `2×2`（「电力」分类，uiOrder 2026，紧接聚能电源） |
| 储能容量 | 单台 **2,000 Wd**（原版普通电池 XML 中为 600 Wd、类默认字段为 1,000 Wd） |
| 充放与效率 | 充电效率 **95%**；`PowerNet` 对充放电不设单台功率上限，仅受电网富余功率/缺口与剩余容量约束；`CompPowerBattery` 固有自放电约 **5 W** |
| 安全与防火 | `Flammability = 0`、`shortCircuitInRain = false`、无 `CompBreakdownable`；`thingClass` 为 `TiangongTech.TiangongSuperconductingRingBuilding`（**直接继承普通 `Verse.Building`** 而非 `Building_Battery`，原版爆炸引信与火焰倒计时只在 `Building_Battery` 中），**无爆炸机制**；带 `CompProperties_Stunnable`（会被 EMP 短暂眩晕，但不爆炸也不损失已储电量） |
| 电量显示与充电动画 | **内圈定制圆环充电动画**：在内圈暗槽（半径 `0.28～0.42` 格）画暗色底环，亮青色能量弧从正上方随蓄电量顺时针旋转填充，弧尖带亮白头标，充满后有一段高光亮弧沿内圈缓慢巡游。由自定义类 `DrawAt` 用 `Graphics.DrawMesh` 绘制；检查面板同时显示储电量/效率/自放电 |
| 美观度 | 固定 **+50** |
| 造价（标准基础值） | **30 天宫合金**（纯合金，工作量 3,000、建造技能 4、耐久 400；默认拆除返还 75% 随难度缩放） |
| 研究门槛 | **天宫超导储能环**（`TiangongSuperconductingRingTech`）：前置 `TiangongPowerSupplyTech`，**1,100 研究点**，任意研究台可研究，页签 `TiangongTechTab`，坐标 `(5, 1.5)` |
| 交易与打包 | `tradeability = None`、空 `<minifiedDef />`（配 `<thingCategories Inherit="false" />`） |

> **1.7 组件与程序集核实说明**：
> - RimWorld 1.7 中**不存在 `CompPowerStorage` 类型**。原版电池使用 `CompProperties_Battery`（字段 `storedEnergyMax`、`efficiency`）+ 父类 `CompProperties_Power`（字段 `shortCircuitInRain`、`transmitsPower`），`compClass` 为 `RimWorld.CompPowerBattery`。储能环 XML 已按此完整写出。
> - 1.7 中 `Material` 等 Unity 渲染类型位于游戏根目录的 `Waylith.dll`（`Graphics.DrawMesh` 与 `SolidColorMaterials` 依赖它），因此 `TiangongTech.csproj` 引用了 `Waylith.dll`（`<Private>false</Private>`，不复制进 Mod 目录）。

### 模块 03 · 天宫合金与专属熔炉

#### 天宫合金（`TiangongAlloy`）

| 项目 | 数值 |
| --- | --- |
| 类型 | 制造资源（`Manufactured` 分类），堆叠上限 75，重量 0.4 kg |
| 市场价值 | **0**（不计入财富、不可买卖） |
| 交易与刷新 | `tradeability = None`、无 `tradeTags`、`allowedArchonexusCount = 0`；不进商人库存/异域标签/常规战利品与任务奖励 |
| 其他特性 | 可燃性 0；不可熔炼回原材料；不作为建筑材料出现 |
| 唯一来源 | 在天宫合金熔炉中用矿物熔炼 |

#### 天宫合金熔炉（`TiangongAlloyFurnace`）

| 项目 | 数值 |
| --- | --- |
| 类型与占地 | `Building_WorkTable`，`2×2`，不可打包 |
| 分类 | 「建筑规划 → 生产」（uiOrder 2615） |
| 造价（标准基础值） | **10 天宫合金**（工作量 2,000、建造 4 级、耐久 300） |
| 美观度 | **+50**（统一四建筑克制科技美学，已修正早期异常的 600 设定） |
| 电力 | **0 W**——内置自持电弧核心，无任何 `Power` 组件，永不缺电、无短路风险 |
| 解锁 | 无需研究前置（合金冶炼开局已解锁）；每个新殖民地开局自动在起始点附近赠送一台成品 |
| 专属派工 | `WorkGiverDef` `DoBillsTiangongAlloyFurnace`（`giverClass = WorkGiver_DoBill`，`workType = Crafting`，需 `Manipulation` 能力）在 `<fixedBillGiverDefs>` 中点名该熔炉 |

#### 熔炼配方（`Make_TiangongAlloy`）与销毁配方（`Destroy_TiangongAlloy`）

- **价值换算**：`<ingredientValueGetterClass>` 写完整命名空间类名 `TiangongTech.TiangongAlloyValueGetter`（继承 `IngredientValueGetter`），原版按 `Ceiling(目标点值 ÷ 矿物市场价值)` 计算消耗并支持混合矿物取料。
- **单批数值**：单原料槽目标点值 `<count>18</count>`，每批产出 **2 天宫合金**，工作量 1,200，速度受 `SmeltingSpeed` 影响，**无制作技能门槛**。

| 矿物 | 原版市场价值 | 每批消耗 | 折合每 1 合金 | 投入总市场价值 | 产出 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 玻璃钢 Plasteel | 9.0 | **2** | 1 | 18 | 2 天宫合金 |
| 钢铁 Steel | 1.9 | **10** | 5 | 19 | 2 天宫合金 |
| 铀 Uranium | 6.0 | **3** | 1.5 | 18 | 2 天宫合金 |
| 白银 Silver | 1.0 | **18** | 9 | 18 | 2 天宫合金 |
| 黄金 Gold | 10.0 | **2** | 1 | 20 | 2 天宫合金 |
| 翡翠 Jade | 5.0 | **4** | 2 | 20 | 2 天宫合金 |

> 不使用原版 `ResourcesRaw` 分类（木柴也属于该分类），过滤器显式限定上述 6 种矿物。
>
> **多余合金销毁**：并列在账单页的「销毁多余合金」配方，纯销毁无 `<products>` 残留，每批消耗 **10 合金**、工作量 **300**，支持「维持库存至指定数量」，不会越堆越满也不会被刷钱。

### 模块 04 · 天宫档案终端（`TiangongArchiveTerminal`）

| 项目 | 数值 |
| --- | --- |
| 占地与位置 | `2×2`，「建筑规划 → 生产」分类（uiOrder 2620），不可打包（`<minifiedDef />`） |
| 造价（标准基础值） | **40 天宫合金**（纯合金，随通用难度缩放） |
| 工作量 / 耐久 / 建造技能 | 5,000（固定）/ 300 / 建造 6 级 |
| 美观度 / 可燃性 / 拆除返还 | +50 / 0.2 / 默认 75%（标准难度，随通用难度返还比例缩放） |
| 耗电 | **500 W**（`CompPowerTrader`，支持开关） |
| 研究加成 | `CompProperties_Facility` 设施，为连接的高级研究台提供 **+0.15 研究速度**（可与多分析仪叠加：1.0 + 0.1 + 0.15 = **1.25**） |
| 连接规则 | 距高级研究台中心 ≤ **8 格**、视线无遮挡；`maxSimultaneous = 1`（每台高级研究台限连一台） |
| 定位 | 本身是研究设施，研究员仍在原版高级研究台上工作；不可交易（`tradeability = None`） |
| 解锁研究 | **天宫档案终端**：前置微电子基础 `MicroelectronicsBasics`（与合金冶炼），2,400 研究点，需在高级研究台研究 |

### 通用难度设置（作用于所有天宫建筑）

在 **Options → Mod settings → 天宫科技**（英文界面为 `Tiangong Tech`；Mod 列表名称统一为英文 `Tiangong Tech`）中设置默认难度。各殖民地创建时锁定难度，中途修改全局设置不影响当前存档（老存档已锁定的材料倍率与返还比例沿用存档原值）。

**设置界面布局**：存档内顶部单独显示「当前殖民地生效设置」面板与实际生效造价表；下方是新殖民地全局预设（单选行右侧直接显示材料/返还摘要，带悬停提示）与三列对齐的预设造价预览表。三档预设的返还统一固定为 **75%**。

| 预设 | 合金用量倍率 | 拆除返还 | 熔炉 / 电源 / 储能环 / 终端造价（合金） |
| --- | ---: | ---: | --- |
| 轻松 | 50% | 75% | 5 / 15 / 15 / 20 |
| 标准（默认） | 100% | 75% | 10 / 30 / 30 / 40 |
| 硬核 | 200% | 75% | 20 / 60 / 60 / 80 |
| 自定义 | 10%–500%（默认 100%） | 0%–100%（默认 75%） | 向上取整且至少 1 |

- **造价计算**：`TiangongDefTuner` 缓存不可变的 XML 基础造价快照，按 `基础合金数 × 材料倍率` 向上取整（至少 1），反复切换难度不叠乘。四座建筑基础合金值（10 / 30 / 30 / 40）均为偶数，50% 下正好整除。
- **拆除返还**：三档预设统一固定 **75%**（自定义可调 0%–100%，默认 75%）。原版按 `当前造价 × 返还比例` 调用 `RoundRandom` 概率取整、封顶不超过造价；返还只影响拆建布局容错，因合金价值为 0 且不可交易不会产生利润或影响产能平衡。
- **不变的部分**：建造工作量、熔炼配方、聚能电源 4,000 W 发电/美观/不可燃、储能环 2,000 Wd 储能、终端研究加成均固定。
- **旧存档兼容**：早期锁定钢铁数的存档会换算为材料倍率；1.2.0 起的存档沿用 `lockedMaterialPercent` 与 `lockedRefundPercent`。旧存档首次载入新版时自动解锁「天宫合金冶炼」，开局赠送熔炉标记未置位时尝试补放一台。

---

## 研究页签与研究树

`Defs/ResearchProjectDefs/TiangongResearch.xml` 定义独立研究页签 `TiangongTechTab`（中文「天宫科技」，英文 `Tiangong Tech`）：

```text
天宫合金冶炼（baseCost 1,200，开局由 TiangongGameComponent 自动 FinishProject 显示已完成）
      └── 解锁专属天宫合金熔炉上的「熔炼天宫合金」配方

原版电力 Electricity + 天宫合金冶炼
      └── 天宫聚能电源（1,600 研究点，任意研究台，坐标 2.5,1.5）──→ 解锁建造聚能电源（「电力」分类）
              └── 天宫超导储能环（1,100 研究点，任意研究台，坐标 5,1.5，前置 TiangongPowerSupplyTech）

微电子基础（原版 MicroelectronicsBasics） + 天宫合金冶炼（2,400 研究点，需高级研究台）
      └── 天宫档案终端 ──→ 解锁建造档案终端（「生产」分类）
```

补丁 `Patches/TiangongResearchBenchFacilities.xml` 通过 `PatchOperationAdd` 向 `HiTechResearchBench` 的 `linkableFacilities` 追加 `TiangongArchiveTerminal`，保留原有 `MultiAnalyzer`，不覆盖任何原版定义。

---

## 安装、游戏同步与上传创意工坊

### 开发版安装与同步（两目录模型）
仓库内只维护 **Git 跟踪的唯一源目录 `TiangongTech/`**。游戏运行与工坊上传共用游戏安装目录下的 `RimWorld/Mods/TiangongTech`：

```powershell
# 一键把 TiangongTech/ 的 6 个运行子目录同步到游戏 Mods\TiangongTech
# （不带 Source/ 和 Tools/，保留 PublishedFileId.txt，同步后自动跑离线校验并比对 SHA256）
python TiangongTech/Tools/sync_targets.py
```
1. 关闭 RimWorld，运行上面的同步命令。
2. 启动游戏，在 Mod 列表启用 **Tiangong Tech**（`packageId` 为 `muo.tiangong.tech`）。

### 玩家手动安装发布包
使用 `package.py` 生成的 `TiangongTech-1.4.0.zip`（只含运行文件与工具，不含 C# 源码），将压缩包内的 `TiangongTech` 文件夹解压到 `RimWorld/Mods/` 下，确保 `Mods/TiangongTech/About/About.xml` 存在，然后在 Mod 列表启用 **Tiangong Tech**。正常玩家也可直接从 Steam 创意工坊订阅安装。

### 上传 Steam 创意工坊
- RimWorld 内置工坊上传器只能从本地 `RimWorld/Mods/` 中选择 Mod 上传。上传前跑一次 `python TiangongTech/Tools/sync_targets.py`（会顺手清理 `Assets.zip*` 缓存并同步最新文件），然后在游戏工坊上传器里选择 **Tiangong Tech** 即可。上传目标由本地 `About/PublishedFileId.txt` 决定：该文件存在时更新对应的既有工坊物品；不存在时由 Steam 分配全新物品 ID 并自动写回该文件。
- 游戏内上传器只上传 `About/About.xml`、`About/Preview.png` 和运行文件，**不会自动读取仓库里的工坊文案**。工坊网页介绍需在 Steam 工坊网页端「编辑描述」中手动粘贴：
  - 英文版：`docs/workshop/SteamWorkshop_Description_EN.bbcode.txt`
  - 中文版：`docs/workshop/SteamWorkshop_Description_CN.bbcode.txt`
  - `About.xml` 内置英文简介；独立中文 About 简介在 `docs/workshop/About_Description_CN.txt`。
  - 两张 bbcode 中的 5 张模块图标通过 GitHub Raw 外链引用 `docs/workshop/icons/`（文件已推送到 GitHub）。

---

## 仓库结构

- [TiangongTech](TiangongTech)：**Git 跟踪的唯一 Mod 源目录**。
  - `About/`：`About.xml`（英文名 `Tiangong Tech`、英文简介、`1.4.0`）、`Preview.png`（纯品牌深空主视觉横幅，1234×500 RGB，不含物品卡片）、`ModIcon.png`（简约科技风青色断口圆环 + 「天」字徽标，256×256 RGBA）。
  - `Assemblies/TiangongTech.dll`：编译后的唯一程序集（`FileVersion 1.4.0.0`）。
  - `Defs/`、`Patches/`、`Languages/`、`Textures/`：全部 XML 定义、补丁、中英双语本地化与贴图（贴图由 `Tools/generate_assets.py` 程序绘制，内置像素宽度断言）。
  - [Source/TiangongTech](TiangongTech/Source/TiangongTech)：C# 源码与 `TiangongTech.csproj`（含 `TiangongMod` 设置窗口与 `TiangongDefTuner` 造价调整、`TiangongGameComponent` 开局解锁/赠炉、`TiangongAlloyValueGetter` 原料计量、`TiangongSuperconductingRingBuilding` 圆环充电动画；`Source/` 不进游戏运行包）。
  - [Tools](TiangongTech/Tools)：素材生成 `generate_assets.py`、离线校验 `validate_mod.py`、打包 `package.py`、游戏目录同步 `sync_targets.py`、一键检查 `run_checks.ps1`。
- [docs/workshop](docs/workshop)：创意工坊展示物料（中英文工坊 bbcode、中文 About 简介、模块图鉴 `Modules_Overview.png`、5 个 160×160 外链图标 `icons/`），不属于 Mod 运行目录。
- [ROADMAP.md](ROADMAP.md)：长期版本规划、模块设计方案与完整 1.7 避坑清单。

> 已移除重复的 `TiangongTech_Workshop/` 目录与内层 `TiangongTech/README.md`，仓库只保留这一份 README 与两目录同步流程。

---

## 构建、同步与离线校验

推荐使用一键检查脚本 `Tools/run_checks.ps1`（已保存为**带 BOM 的 UTF-8**，兼容 Windows PowerShell 5.1）。它会自动定位 `.build-tools/.dotnet` 本地 .NET 10 SDK 或系统 SDK 10（加 `-InstallSdk` 可用 Python 自动下载官方 SDK 10.0.405），隔离 `DOTNET_ROOT`/`NUGET_PACKAGES`/`TEMP` 等环境变量后编译 Release，跑离线校验器，并在 `.build-tools/` 下编译运行临时 C# 原生测试工程（结束后自动删除临时工程，保留 SDK 缓存）：

```powershell
# 在仓库根目录执行（调用系统 Windows PowerShell）：
powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1

# 改完代码/定义后一键：编译 -> 同步到游戏 Mods -> 校验开发目录与游戏目录 -> 原生测试：
powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1 -SyncTargets -ValidateAllTargets

# 本地尚无 .build-tools/.dotnet 时自动下载 SDK：
powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1 -InstallSdk
```

常用可选参数：`-SyncTargets`（同步到游戏 Mods）、`-ValidateAllTargets`（一并校验存在的本地/游戏目录）、`-GameRoot <路径>`、`-PythonPath <python.exe>`、`-ExtraModRoots <目录数组>`、`-SkipBuild`、`-SkipNativeTests`。

### 手动命令（需要 .NET 10 SDK 与 Python 3 + Pillow/numpy）

```powershell
dotnet build TiangongTech/Source/TiangongTech/TiangongTech.csproj -c Release
python TiangongTech/Tools/generate_assets.py
python TiangongTech/Tools/validate_mod.py TiangongTech --game "D:\Steam\steamapps\common\RimWorld"
python TiangongTech/Tools/sync_targets.py
python TiangongTech/Tools/package.py --out <临时输出目录>
```

> 小提示：清理 `bin`/`obj` 时请使用明确写死的绝对路径删除，不要在 `-LiteralPath` 下搭配 `-Include` 递归删除；RimWorld 运行后会在游戏 Mods 目录根部自动生成 `Assets.zip*`，离线校验器会自动忽略这类缓存。

---

## 兼容性与安全性

- 目标版本：RimWorld **1.7**（按本机 1.7.5041 rev1065 的原版 XML 与程序集核实）。
- 不覆盖任何原版定义：全部 `defName` 与原版 `10,532` 个定义比对无重名。
- 唯一原版 XML 改动是 `PatchOperationAdd` 向高级研究台设施列表追加终端；不修改原版电熔炉、不加 `recipeUsers` 补丁。
- C# 程序集不使用 Harmony，仅调整本 Mod 四座建筑的 `costList` 与 `resourcesFractionWhenDeconstructed`，以及读取本 Mod 电池组件的电量绘制圆环。
- **平衡定位（1.4.0 温和回调）**：聚能电源定档 **4,000 W**、标准造价 **30 合金**、研究 **1,600 点**（前置原版电力 1,600 点）；电气建筑**免日常故障维护但会被 EMP 短暂眩晕**；四座建筑统一美观 **+50**；合金价值 0 带来的**低财富**是本 Mod 明确保留的闭环特色。
- 移除 Mod 前建议先拆除已建造的天宫建筑并处理库存中的天宫合金。

---

## 验证范围与开发状态

**已通过的自动化验证**（可用 `run_checks.ps1` 一键复现）：
- Python 离线校验（`-X utf8 -W error`）：`About` 元数据与英文简介、独立中文简介与中英文工坊 bbcode、定义字段、禁交易/不可打包标记、合金价值与 Archonexus 限制、纯合金造价、熔炉 0 W 无耗电组件、6 种矿物过滤、完整命名空间 `ingredientValueGetterClass`、研究前置与坐标非负不重叠、补丁 XPath、中英双语键完整且无孤儿键、贴图尺寸与透明边距、WorkGiver 对 `<recipes>` 工作台的硬覆盖断言（做过负例拦截测试）、自定义建筑类直接继承 `Building` 且用 `Graphics.DrawMesh` 绘制的源码断言。
- 游戏原生解析器与数值测试：把 `TiangongTech.dll` 注册进真实 `ModContentPack`/`GenTypes` 后，`DirectXmlToObjectNew.DefFromNodeNew` 反序列化全部 **13 个**自定义 Def 并通过 `DirectXmlCrossRefLoader` 解析跨引用；`CompPowerBattery` 原生解析为 2,000 Wd / 效率 0.95（实测 50% 储电 1,000 Wd、充入 1,000 电变为 1,950 Wd、放电 950 Wd）；`thingClass` 解析为 `TiangongSuperconductingRingBuilding`、直接继承 `Building`、覆写 `DrawAt` 且不继承 `Building_Battery.PostApplyDamage`、可正常实例化；`WorkGiverDef.Worker` 实例化为 `WorkGiver_DoBill`、`IngredientValueGetter` 实例化为 `TiangongAlloyValueGetter`；四座建筑在轻松（50%/75%）、标准（100%/75%）、硬核（200%/75%）、自定义及切回轻松的反复 `Apply` 下造价与返还防叠乘测试通过，并断言三档预设返还恒为 75%。
- 三目录（历史上含已删除的暂存目录）到两目录同步的 40 个运行文件 SHA256 一致性已多次核对，本地 `PublishedFileId.txt` 若存在则保持原值不变。

**人工实机确认情况**：圆环充电动画已在游戏中实机查看并调整至内圈（半径 `0.28～0.42` 格）；其余常规体验（研究页签连线视觉、长期负载下充放电曲线、熔炉混合矿物账单体验、终端摆放连线等）建议在正常游玩中留意。

---

## RimWorld 1.7 开发硬性规则（避坑清单）

新增或修改内容前务必核对（多项已由 `validate_mod.py` 硬编码拦截）：

1. **工作台必须有 `WorkGiverDef`**：带 `<recipes>` 的 `Building_WorkTable` 必须被某个 `giverClass = WorkGiver_DoBill` 的 `WorkGiverDef` 在 `<fixedBillGiverDefs>` 中点名，否则报 `Can't find a WorkGiver for a BillGiver` 并提示「没有人能使用」。
2. **自定义 C# `Type` 的 XML 引用写完整命名空间限定名**：原版 `GenTypes.IgnoredNamespaceNames` 只含内置命名空间，写裸类名会解析为 null（例如 `TiangongTech.TiangongAlloyValueGetter`、`TiangongTech.TiangongSuperconductingRingBuilding`）。
3. **研究坐标 `researchViewX / researchViewY` 必须 ≥ 0 且互不重叠**：默认「未设置」值 `-1` 会报错，小数坐标允许。
4. **不可打包建筑三件套**：`<minifiedDef />` 配 `<thingCategories Inherit="false" />`；`passability` 用 `PassThroughOnly`（`fillPercent` 0.5）而非 `Impassable`；`graphicData/shadowData` 不与 `staticSunShadowHeight > 0` 同时出现。
5. **物品与配方描述保持原版式纯文字**：只写外观/原理/来历，不写「不可交易 / 不可打包 / 没有市场价值」等元机制词，也不写数值单位（禁交易由 XML 字段与原版 UI 承担）。
6. **1.7 类型位置**：储能组件是 `CompProperties_Battery` + `CompPowerBattery`（无 `CompPowerStorage`）；`Material` 等渲染类型在 `Waylith.dll`；`PowerNet` 充放不设单台功率上限。
7. **PowerShell 编码**：`run_checks.ps1` 含中文，修改后必须以 **UTF-8 with BOM** 写回，否则 WinPS 5.1 会按 GBK 解析乱码。

---

## 开发路线图

完整的版本规划、各模块数值建议与更多 1.7 避坑细节见 [ROADMAP.md](ROADMAP.md)。推荐推进顺序：

1. **v1.4 储能进阶（当前版本 1.4.0）**：天宫超导储能环（含内圈圆环充电动画、2,000 Wd 容量）、专属熔炉 `WorkGiverDef` 覆盖硬断言、一键脚本与两目录同步已落地；「二级超导合金」确认顺延至 v1.5。
2. **v1.5 物质循环**：「天宫物质重构台」（矿物按市场价值在耗电条件下互转）与「精密组件打印台」，以及二级超导合金。
3. **v1.6 生命回响**：「天宫纳米监护阵列」与合成营养/生态模块；DLC 内容用 `MayRequire` 做可选联动，保持主包零 DLC 依赖。
4. **v2.0 深空回音（终局）**：信号碎片远征任务链 →「轨道回响信标」巨构 → 揭晓「蓝图只讲怎么做不讲为什么」的谜底，提供专属结局或永续庇护增益。
