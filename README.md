# Tiangong Tech（天宫科技）

为 **RimWorld 1.7** 开发的原创科技 Mod 系列。以「沉默的轨道科研联合体」为世界观背景，沿能源、物质与生命方向逐步扩展模块化科技。

- 当前版本：**1.5.0**（`modVersion` 与程序集 `FileVersion 1.5.0.0` 一致）
- Mod 显示名（`About.xml` 的 `<name>`）：**Tiangong Tech**（所有语言下 Mod 列表显示英文名；中文本地化下建筑、研究、Mod 设置分类仍显示「天宫科技」等中文名）
- `packageId`：`muo.tiangong.tech`；程序集：`Assemblies/TiangongTech.dll`（命名空间 `TiangongTech`）
- 作者：`muo`；依赖：**无外部 Mod、无 Harmony、无 DLC 依赖**

![预览图](TiangongTech/About/Preview.png)

## 内容导航

本文按以下顺序组织：当前模块与数值 → 研究页签与研究树 → 安装、游戏同步与上传创意工坊 → 仓库结构 → 构建、同步与离线校验 → 兼容性与安全性 → 验证范围与开发状态 → RimWorld 1.7 开发硬性规则（避坑清单） → 开发路线图。

---

## 当前模块与数值（v1.5.0 · 物质循环）

### 纯闭环体系：只用自己的合金

1. **闭环建材**：基础天宫建筑只用「天宫合金」建造；高阶机器（天宫物质重构台、天宫组件打印台、深空信号监听站）额外使用二级中间体「天宫超导合金」（两种合金均不额外消耗钢铁或零部件）。
2. **绝对自给自足**：
   - 合金本身 `MarketValue = 0`、`tradeability = None`、无 `tradeTags`、`allowedArchonexusCount = 0`（不能供奉给超凡方块）、`smeltable = false` 且无 `stuffProps`（不可作为建筑材料或回炉成普通金属），不进商人库存、常规任务奖励与战利品，也不计入殖民地财富。
   - 全部天宫建筑（含欠压保护器）同样全部 `tradeability = None` 且 `<minifiedDef />` 配 `<thingCategories Inherit="false" />`（不可打包倒卖）；「天宫超导合金」与「天宫合金」同为 `MarketValue = 0`、`tradeability = None`、`allowedArchonexusCount = 0`、`smeltable = false`、无 `stuffProps`。
3. **开局即通、无死锁**：
   - `TiangongGameComponent` 在 `StartedNewGame()` 与 `LoadedGame()` 中执行 `EnsureAlloyTechUnlocked()`：若「天宫合金冶炼」未完成，调用 `ResearchManager.FinishProject(project, false, null, false)` 静默完成（不弹信件，所有剧本通用）。
   - 同组件执行 `EnsureStarterFurnace()`：标记 `starterAlloyFurnaceSpawned` 为 false 时，在起始点附近半径 3–20 格寻找可站立、无建筑、无物品且承重大于要求的位置，`GenSpawn.Spawn` 放置一台成品「天宫合金熔炉」并用 `Scribe` 持久化标记，绝不重复放置或覆盖物品。
4. **不占用原版设备**：熔炼配方只挂在专属熔炉上，原版电熔炉完全不受影响。
5. **本地化**：`Languages/ChineseSimplified/` 与 `Languages/English/` 完整覆盖全部物品/建筑名称与描述、配方、研究项目与完成信、研究页签、WorkGiver 派工与 Mod 设置界面。

### 模块 01 · 天宫聚能核心（`TiangongPowerSupply`）

| 项目 | 游戏内效果 |
| --- | --- |
| 占地面积 | `2×2`（与储能环同级阵列规格，「电力」分类，uiOrder 2025） |
| 发电功率 | 接入电网后持续输出 **5,000 W**（2×2 规格功率，恰好覆盖 Mod 四大用电设备满载总和，高于原版地热 3,600 W；叠加原版基地负载仍需储能环或第二台电源调峰），不需要燃料，不储存电量 |
| 美观 / 防火 / EMP | 美观固定 **+50**（参考原版小雕塑基准，原版电池为 -15）；`Flammability = 0` 不可燃；**会被 EMP 短暂眩晕**（含原版 `CompProperties_Stunnable`，免日常故障维护） |
| 造价（标准基础值） | **30 天宫合金**（工作量 2,400、建造技能 0、纯合金无其他材料） |
| 研究门槛 | **天宫聚能核心**（`TiangongPowerSupplyTech`）：前置原版电力 `Electricity` 与天宫合金冶炼，1,600 研究点，任意研究台可研究。研究完成前不在「电力」栏显示；已建好的电源不受影响。 |
| 交易与打包 | 不可交易（`tradeability = None`）、不可打包（空 `minifiedDef`） |

### 模块 01B · 天宫欠压保护器（`TiangongPowerGuardian`，v1.5 能源线原创组件）

> 定位说明：早期版本曾做过与原版电力开关/电缆重复的换皮断路器与电缆，已按反馈全部移除；本组件只做**原版没有**的自动负载保护功能（纯原版公开接口，不使用 Harmony）。

| 项目 | 游戏内效果 |
| --- | --- |
| 类型与占地 | `1×1` 电网串联节点，「电力」分类（uiOrder 2027，紧接储能环），不可打包、不可交易；`thingClass` 为自定义 `TiangongTech.TiangongPowerGuardianBuilding`（直接继承 `Verse.Building`） |
| 与原版开关的区别 | 原版电力开关只能**手动**拉闸；欠压保护器会**自动感知所在电网的电池储电百分比**，只需设定一个断电阈值：电量低于它就自动断开它守护的下游支路，回升到该百分比及以上自动恢复合闸（单阈值规则，不设第二个恢复值）——无需玩家盯着电量手动切负载 |
| 接法（支路串联） | 用普通电线把「主电网 / 发电与主储能侧」接到保护器一侧，把「可牺牲的下游负载支路」（如打印台 2,000 W、物质重构台 1,500 W）接在保护器另一侧；保护器串在中间，跳闸时两侧拆分为独立电网，主电网照明、冷藏与研究台照常运行 |
| 三档燃料槽阈值框 | 使用与原版燃料框同风格的三档刻度槽控件：框上方标题 `欠压保护：低档/中档/高档`，燃料槽填充为主电网实时电量，刻度与白色标线直接按真实断电位置（**20% / 30% / 45%**）绘制，槽内小字显示唯一的断电阈值；点击或左右拖动槽条在**低档（20%）/ 中档（30%，默认）/ 高档（45%）**三档间切换。规则极简：电量低于该阈值自动断开、回升到该阈值及以上自动恢复；防抖动由自动动作后最短 **1 游戏小时**（2,500 tick）间隔负责，不需要玩家理解第二个恢复数值 |
| 模式循环按钮 | 选中保护器后在 Gizmo 栏一键循环三态（按钮与模式名一致）：**自动保护**（默认）→ **手动供电**（强制导通，忽略自动保护）→ **手动断电**（强制隔离下游支路，便于检修或提前卸载）→ 回到自动 |
| 检查面板与存档 | `GetInspectString` 第一行显示精确状态（`自动保护：支路供电中` / `自动保护：支路已断电` / `手动模式：支路供电中` / `手动模式：支路已断电`），第二行并排显示 `电量{当前}% · 断电阈值{阈值}%`（故意不调原版基类，避免附带重复储电或误导性的「未连接电网」提示）；`ExposeData` 用 `Scribe_Values` 持久化模式、阈值档位、触点状态与最近自动切换 tick |
| 技术实现（无 Harmony） | `CompPowerTransmitter` 的 `TransmitsPowerNow` 在原版里直接转发给 `Building.TransmitsPowerNow`；本类覆写 `public override bool TransmitsPowerNow` 返回触点状态，切换时调用原版公开的 `Map.powerNetManager.Notfiy_TransmitterTransmitsPowerNowChanged(PowerComp)` 拆分/合并电网（与原版开关完全同一套机制）；不使用 `CompFlickable`，因此也没有 `_Off` 贴图依赖；电量通过 `Map.powerNetGrid.TransmittedPowerNetAt` 读取周围 8 格（含斜角）相邻电网并挑选电池总容量最大的主侧网汇总（跳闸后保护器自身 `PowerNet` 为空时仍能持续正确监测主电网电量），最近有效读数持久化防重建闪变 |
| 自身属性与造价 | **0 W 耗电**（`CompPowerTransmitter` 而非 Trader）、不可燃（Flammability 0）、美观 +50、无日常故障维护（无 Breakdownable）；标准造价 **20 天宫合金**（工作量 1,600、建造技能 4，纳入难度缩放：轻松 10 / 标准 20 / 硬核 40） |
| 研究门槛 | **天宫超导储能环**（`TiangongSuperconductingRingTech`）：前置聚能核心，1,100 研究点——保护器监测储能电池余量，归入储能科技解锁 |

### 模块 02 · 天宫超导储能环（`TiangongSuperconductingRing`）

| 项目 | 游戏内效果 |
| --- | --- |
| 占地与分类 | `2×2`（「电力」分类，uiOrder 2026，紧接聚能核心） |
| 储能容量 | 单台 **2,000 Wd**（原版普通电池 XML 中为 600 Wd、类默认字段为 1,000 Wd） |
| 充放与效率 | 充电效率 **95%**；`PowerNet` 对充放电不设单台功率上限，仅受电网富余功率/缺口与剩余容量约束；`CompPowerBattery` 固有自放电约 **5 W** |
| 安全与防火 | `Flammability = 0`、`shortCircuitInRain = false`、无 `CompBreakdownable`；`thingClass` 为 `TiangongTech.TiangongSuperconductingRingBuilding`（**直接继承普通 `Verse.Building`** 而非 `Building_Battery`，原版爆炸引信与火焰倒计时只在 `Building_Battery` 中），**无爆炸机制**；带 `CompProperties_Stunnable`（会被 EMP 短暂眩晕，但不爆炸也不损失已储电量） |
| 电量显示与充电动画 | **内圈定制圆环充电动画**：在内圈暗槽（半径 `0.28～0.42` 格）画暗色底环，亮青色能量弧从正上方随蓄电量顺时针旋转填充，弧尖带亮白头标，充满后有一段高光亮弧沿内圈缓慢巡游；此外**外圈细环（半径 `0.445～0.48` 格）显示瞬时充/放电光环**：充电时亮青色、放电时暖橙色，亮度随瞬时功率（忽略约 5 W 自放电底噪，2,500 W 满标）平滑变化。由自定义类 `DrawAt` 用 `Graphics.DrawMesh` 绘制；检查面板同时显示储电量/效率/自放电以及实时充电/放电功率行（`GetInspectString`） |
| 美观度 | 固定 **+50** |
| 造价（标准基础值） | **30 天宫合金**（纯合金，工作量 3,000、建造技能 4、耐久 400；默认拆除返还 75% 随难度缩放） |
| 研究门槛 | **天宫超导储能环**（`TiangongSuperconductingRingTech`）：前置 `TiangongPowerSupplyTech`，**1,100 研究点**，任意研究台可研究，页签 `TiangongTechTab`，紧凑正交网格坐标 `(1, 0.7)` |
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
| 专属派工 | `WorkGiverDef` `DoBillsTiangongAlloyFurnace`（`giverClass = WorkGiver_DoBill`，`workType = Crafting`，需 `Manipulation` 能力）在 `<fixedBillGiverDefs>` 中点名该熔炉；熔炉上的超导合金新账单同样由它自动接管 |

#### 熔炼配方（`Make_TiangongAlloy` / 批量 `Make_TiangongAlloyBatch`）与销毁配方（`Destroy_TiangongAlloy`）

- **价值换算**：`<ingredientValueGetterClass>` 写完整命名空间类名 `TiangongTech.TiangongAlloyValueGetter`（继承 `IngredientValueGetter`），原版按 `Ceiling(目标点值 ÷ 矿物市场价值)` 计算消耗并支持混合矿物取料。
- **单批数值**：单原料槽目标点值 `<count>18</count>`，每批产出 **2 天宫合金**，工作量 1,200，速度受 `SmeltingSpeed` 影响，**无制作技能门槛**。
- **批量熔炼数值**（`Make_TiangongAlloyBatch`）：同一价值换算与混料规则，目标点值 **90**（5 倍）产出 **10 天宫合金**，严格等比零材料增益，工作量 **5,400**（5 次单批共 6,000，省 10% 重复工时），`targetCountAdjustment = 10`；紧随「熔炼天宫合金」显示在账单添加菜单第 2 项，开局冶炼科技解锁即可用。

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

### 模块 05 · 天宫超导合金（`TiangongSuperconductingAlloy`，v1.5 二级中间体）

| 项目 | 数值 |
| --- | --- |
| 类型与定位 | 二级闭环中间体（`Manufactured` 分类），堆叠上限 75，重量 0.5 kg；为后续高阶设备（本版用于物质重构台造价，后续用于 v1.6/v2.0 模块）提供合金大消耗口；**外观为圆环超导线圈 + 悬浮发光核心**（非方锭造型，与天宫合金的蓝色双方锭在轮廓和配色上一眼可辨） |
| 闭环保护 | `MarketValue = 0`、`tradeability = None`、`allowedArchonexusCount = 0`、无 `tradeTags`、`smeltable = false`、无 `stuffProps`、`Flammability = 0`、可燃性零 |
| 制作地点 | 挂在**现有天宫合金熔炉**的 `<recipes>`（配方 `Make_TiangongSuperconductingAlloy`），不占用原版电熔炉，沿用现有 `DoBillsTiangongAlloyFurnace` 派工 |
| 单批配方 | **只用天宫合金**（单一原料槽、纯字面数量，无 `ingredientValueGetterClass`）：消耗 **10 天宫合金 → 产出 2 天宫超导合金**（5:1 精炼提纯比），账单页由原版 UI 直接显示标准个数 |
| 工作量与技能 | 工作量 **1,800**，`workSpeedStat = SmeltingSpeed`，无制作技能门槛；`targetCountAdjustment = 2` |
| 默认账单与解锁 | **不自动添加默认账单**，由玩家在熔炉账单页手动添加；`<researchPrerequisite>` 为天宫超导合金科技 |
| 解锁研究 | **天宫超导合金**（`TiangongSuperconductingAlloyTech`）：前置**天宫档案终端** `TiangongArchiveTerminal`（承接深层档案解码科技线，而非能源线），**1,800 研究点**，任意研究台可研究，紧凑正交网格坐标 `(2, 0)` |
| 批量精炼配方 | 熔炉账单页另有「批量精炼超导合金」（`Make_TiangongSuperconductingAlloyBatch`）：字面 **25 天宫合金 → 5 超导合金**（严格保持 5:1 材料比例不变，零材料增益），工作量 **4,200**（相比 5 次单批 4,500 仅省约 6.7% 重复升降温炉工工时），工作量 600/4,200 系列均无技能门槛，沿用熔炉现有 WorkGiver，纯为后期大宗精炼减少重复点单。 |
| 超导回炉配方 | 熔炉账单页另有「回炉多余超导合金」（`Reclaim_TiangongSuperconductingAlloy`）：字面 **2 超导合金 → 6 天宫合金**，工作量 600，无技能门槛。锻造 2 超导原本花掉 10 基础合金，回炉只还 6 个（40% 损耗），往返严格亏损，绝无刷合金循环 |

### 模块 06 · 天宫物质重构台（`TiangongMatterReconstructor`，v1.5）

| 项目 | 数值 |
| --- | --- |
| 类型与占地 | `Building_WorkTable`，`2×2`，「生产」分类（uiOrder 2625），不可打包、不可交易 |
| 造价（标准基础值） | **40 天宫合金 + 10 天宫超导合金**（双材料，工作量 4,000，建造技能 6，耐久 350） |
| 美观 / 防火 / EMP | 美观固定 **+50**；`Flammability = 0.2`；带 `CompProperties_Stunnable` **会被 EMP 短暂眩晕**；无 `CompBreakdownable`（免日常故障维护） |
| 耗电与停工 | `CompPowerTrader` **持续耗电 1,500 W**（`shortCircuitInRain = true`，需有顶遮蔽防雨天短路），配 `CompProperties_Flickable` 开关与柔和青色微光。1.7 原版 `Building_WorkTable.UsableForBillsAfterFueling` 原生检查 `powerComp.PowerOn`，**断电、缺电或关闭开关时账单自动停工**，无需自定义 C# 工作台逻辑 |
| 转化配方 | **6 对 12 条纯 XML 固定账单**（无 `ingredientValueGetterClass`、单原料单产物字面数量），只挂在重构台 `<recipes>` 中，不写 `recipeUsers`（原版电熔炉等完全不受影响）；`<recipes>` 按**原料分组**排序（钢铁→…、玻璃钢→…、铀→…、白银→…、黄金→…、翡翠→…，同组内按目标矿物梯次排列），原版「添加账单」菜单严格按此顺序显示（经 `ITab_Bills` IL 核实） |
| 解锁研究 | **天宫物质重构台**（`TiangongMatterReconstructorTech`）：前置 `TiangongSuperconductingAlloyTech`，**2,400 研究点**，任意研究台可研究，紧凑网格坐标 `(3, 0)`；12 条配方 `researchPrerequisite` 同步指向它 |
| 专属派工 | 新增 `WorkGiverDef` `DoBillsTiangongMatterReconstructor`（`giverClass = WorkGiver_DoBill`，`workType = Crafting`，`priorityInType = 70`，`Manipulation` 能力），`fixedBillGiverDefs` 点名重构台 |

#### 物质重构 12 条固定配方（输入价值 vs 产出价值按原版 MarketValue 计算）

| 配方 defName | 投入 → 产出（每批） | 投入价值 → 产出价值 | 转化效率 | 工作量 |
| --- | --- | ---: | ---: | ---: |
| `Reconstruct_PlasteelFromSteel` | 100 钢铁 → 19 玻璃钢 | 190 → 171 | 90.0% | 1,000 |
| `Reconstruct_SteelFromPlasteel` | 20 玻璃钢 → 85 钢铁 | 180 → 161.5 | 89.7% | 1,000 |
| `Reconstruct_UraniumFromSteel` | 70 钢铁 → 20 铀 | 133 → 120 | 90.2% | 1,000 |
| `Reconstruct_SteelFromUranium` | 20 铀 → 57 钢铁 | 120 → 108.3 | 90.3% | 1,000 |
| `Reconstruct_GoldFromSilver` | 100 白银 → 9 黄金 | 100 → 90 | 90.0% | 1,000 |
| `Reconstruct_SilverFromGold` | 10 黄金 → 90 白银 | 100 → 90 | 90.0% | 1,000 |
| `Reconstruct_JadeFromSilver` | 100 白银 → 18 翡翠 | 100 → 90 | 90.0% | 1,000 |
| `Reconstruct_SilverFromJade` | 20 翡翠 → 90 白银 | 100 → 90 | 90.0% | 1,000 |
| `Reconstruct_UraniumFromPlasteel` | 20 玻璃钢 → 27 铀 | 180 → 162 | 90.0% | 1,000 |
| `Reconstruct_PlasteelFromUranium` | 20 铀 → 12 玻璃钢 | 120 → 108 | 90.0% | 1,000 |
| `Reconstruct_JadeFromPlasteel` | 20 玻璃钢 → 32 翡翠 | 180 → 160 | 88.9% | 1,000 |
| `Reconstruct_PlasteelFromJade` | 20 翡翠 → 10 玻璃钢 | 100 → 90 | 90.0% | 1,000 |

> 单向转化效率严格保持在 **88.9%–90.3%**（ROADMAP 建议 85%～100% 区间内），6 对往返价值保留率仅 **80.0%–81.4%**（每往返净损耗约 19%–20%），再叠加 1,500 W 持续耗电与工作量，绝不存在倒换套利；重构配方不消耗价值 0 的天宫合金，只用普通可交易矿物互转。`workSpeedStat` 为 `SmeltingSpeed`，`effectWorking` 为 `Smelt`。

### 模块 07 · 天宫组件打印台（`TiangongComponentPrinter`，v1.5 扩展）

| 项目 | 数值 |
| --- | --- |
| 类型与占地 | `Building_WorkTable`，**`5×2`（与原版装配台 `FabricationBench` 完全同尺寸，校验器直接读取原版 XML `<size>` 对比）**，「生产」分类（uiOrder 2630），不可打包、不可交易 |

| 造价（标准基础值） | **30 天宫合金 + 15 天宫超导合金**（工作量 5,000，建造技能 6，耐久 350） |
| 美观 / 防火 / EMP | 美观固定 **+50**；`Flammability = 0.2`；会被 EMP 短暂眩晕（`Stunnable`）；无 `CompBreakdownable` |
| 耗电与停工 | `CompPowerTrader` **持续耗电 2,000 W**（带开关 `Flickable`，有顶需求 `shortCircuitInRain = true`）；断电或关闭开关时原版自动暂停账单 |
| 解锁研究 | **天宫组件打印**（`TiangongComponentPrintingTech`）：前置 `TiangongSuperconductingAlloyTech`（与物质重构台同级、都直接接在天宫超导合金之后），**2,600 研究点**，任意研究台可研究，正交网格坐标 `(3, 0.7)`（物质重构台正下方） |
| 专属派工 | 新增 `WorkGiverDef` `DoBillsTiangongComponentPrinter`（`Crafting`、`priorityInType = 60`、`Manipulation`） |

#### 打印台两条配方与「防印钞」核算

合金本身市价 0，但按熔炉配方可算出其**隐含矿物成本**：1 天宫合金需约 18 点矿物价值产出 2 个 → **1 基础合金 ≈ 9 点矿物价值**；**1 超导合金 = 5 基础合金 ≈ 45 点矿物价值**。校验器从 XML 实时计算投入隐含成本与原版产出 MarketValue，硬断言 `产出价值 / 投入隐含成本 < 0.90`：

| 配方 | 字面投入 → 产出 | 工作量 | 技能 | 产出市价 vs 投入隐含成本 |
| --- | --- | ---: | ---: | ---: |
| `Print_TiangongComponentIndustrial` | **8 天宫合金**（纯天宫合金，无钢铁）→ 1 工业零部件 | 2,400 | Crafting 8 | 32 / 72 ≈ **44.4%** |
| `Print_TiangongComponentSpacer` | **4 超导合金 + 6 天宫合金**（纯天宫合金系，无玻璃钢）→ 1 高级零部件 | 4,800 | Crafting 12 | 200 / 234 ≈ **85.5%** |

> **原料只用天宫材料**：两条打印配方的原料槽严格限定为「天宫合金」和「天宫超导合金」（校验器硬断言 `输入原料集合 ⊆ {天宫合金, 超导合金}`，不掺钢铁或玻璃钢），彻底闭环消化合金产出。打印台**只为省去买不到或稀缺的零部件渠道**（零部件本身是可交易的）：即便把合金按隐含矿物成本原价折算，产出价值也严格低于投入成本（分别为 44.4% 与 85.5%），再叠加 2,000 W 电费与工时，绝不可能成为印钞机。两条配方只挂在打印台 `<recipes>`，不加 `recipeUsers`，不改动原版装配台。

### 模块 08 · 深空信号监听站（`TiangongSignalListener`，v1.5 扩展）

| 项目 | 数值 |
| --- | --- |
| 类型与占地 | 自定义 `thingClass` `TiangongTech.TiangongSignalListenerBuilding`（继承普通 `Verse.Building`），**`1×1`**，「生产」分类（uiOrder 2640），不可打包、不可交易 |
| 造价（标准基础值） | **20 天宫合金 + 6 天宫超导合金**（工作量 2,600，建造技能 6） |
| 美观 / 防火 / EMP | 美观 **+50**、`Flammability = 0`、EMP 短暂眩晕、无日常故障维护（无 Breakdownable） |
| 耗电 | `CompPowerTrader` **持续耗电 1,000 W** + `Flickable` 开关；**只在通电且未关开关（`PowerOn && !Off`）时累计监听时长**（断电不积累） |
| 信号奖励 | 首次累计 **6 游戏小时**通电（15,000 tick）解码出第一段信号，之后每 **3 游戏天**通电（180,000 tick）再解码一次：发送一封「天宫窄带信号」剧情线索信件，并为**当前正在研究的项目**追加 **300 点研究进度**（若当前没有进行中的研究项目，则只发剧情线索信）。奖励只给「知识与剧情」，不给可卖物资；进度用 `Scribe_Values` 持久化保存 |
| 检查面板 | 检查面板实时显示距离下次解码还需要的**通电小时数**（断电停摆时倒计时不减少） |
| 解锁研究 | **深空信号监听**（`TiangongSignalListenerTech`）：前置 `TiangongArchiveTerminal`（档案终端），**1,200 研究点**，任意研究台可研究，正交网格坐标 `(2, 0.7)`（档案终端科技线向右下方的短分支，位于储能环右侧） |

### 通用难度设置（作用于八座可缩放合金设备）

在 **Options → Mod settings → 天宫科技**（英文界面为 `Tiangong Tech`；Mod 列表名称统一为英文 `Tiangong Tech`）中设置默认难度。各殖民地创建时锁定难度，中途修改全局设置不影响当前存档（老存档已锁定的材料倍率与返还比例沿用存档原值）。

**设置界面布局**：按用户要求，设置窗口内**不列出各建筑的具体材料用量表**（只显示百分比摘要与滑块；每座建筑的实际造价直接看游戏内建造预览或建筑信息面板）。窗口内只保留：顶部简介、存档内「当前殖民地生效设置」的**材料百分比 / 返还百分比摘要**、新殖民地全局预设单选（行右侧显示材料/返还百分比，带悬停提示）、自定义档的两条百分比滑块、计算说明与「恢复标准预设」按钮。滚动区域高度用 `listing.CurHeight` 按实际内容动态计算（常规高度下刚好一屏放下，不再出现过长的滚动条）。三档预设的返还统一固定为 **75%**。

| 预设 | 材料用量倍率 | 拆除返还 | 熔炉 / 电源 / 储能环 / 终端 / 保护器（合金） | 重构台（合金+超导） | 打印台（合金+超导） | 监听站（合金+超导） |
| --- | ---: | ---: | --- | --- | --- | --- |
| 轻松 | 50% | 75% | 5 / 15 / 15 / 20 / 10 | 20 + 5 | 15 + 8 | 10 + 3 |
| 标准（默认） | 100% | 75% | 10 / 30 / 30 / 40 / 20 | 40 + 10 | 30 + 15 | 20 + 6 |
| 硬核 | 200% | 75% | 20 / 60 / 60 / 80 / 40 | 80 + 20 | 60 + 30 | 40 + 12 |
| 自定义 | 10%–500%（默认 100%） | 0%–100%（默认 75%） | 向上取整且至少 1 | 每项独立向上取整且至少 1 | 每项独立向上取整且至少 1 | 每项独立向上取整且至少 1 |

- **造价计算**：`TiangongDefTuner` 缓存不可变的 XML 基础造价快照（支持多材料列表），按 `每项基础材料数 × 材料倍率` 独立向上取整（至少 1），反复切换难度不叠乘；下方表格为仓库数值参考，不直接写入设置界面。已验证八座设备（七座合金机器 + 欠压保护器，其中三台为双材料）在各档反复 `Apply` 下不叠乘、返还正确。四座单材料建筑基础合金值（10 / 30 / 30 / 40）均为偶数，50% 下正好整除；打印台 15 超导合金在 50% 下为 7.5 → 向上取整为 **8**，监听站 6 超导合金在自定义 75% 下为 4.5 → 向上取整为 **5**。
- **拆除返还**：三档预设统一固定 **75%**（自定义可调 0%–100%，默认 75%）。原版按 `当前造价 × 返还比例` 调用 `RoundRandom` 概率取整、封顶不超过造价；返还只影响拆建布局容错，因两种合金价值均为 0 且不可交易不会产生利润或影响产能平衡。
- **不变的部分**：建造工作量、熔炼与物质重构配方、聚能核心 5,000 W 发电/美观/不可燃、储能环 2,000 Wd 储能、终端研究加成、重构台 1,500 W 耗电均固定。
- **旧存档兼容**：早期锁定钢铁数的存档会换算为材料倍率；1.2.0 起的存档沿用 `lockedMaterialPercent` 与 `lockedRefundPercent`。旧存档首次载入新版时自动解锁「天宫合金冶炼」，开局赠送熔炉标记未置位时尝试补放一台。

---

## 研究页签与研究树

`Defs/ResearchProjectDefs/TiangongResearch.xml` 定义独立研究页签 `TiangongTechTab`（中文「天宫科技」，英文 `Tiangong Tech`）：

节点按原版 1.7 原生正交网格 **`dx = 1.0` × `dy = 0.7`** 排布。依据 1.7 `MainTabWindow_Research` 程序集核实：坐标转像素为 **X × 190、Y × 100**，按钮宽 **140px**、高 **50px**，因此 `dx = 1.0` 时按钮间净空 **50px**，`dy = 0.7` 时行间距 **70px**（与原版研究树完全一致）。所有页内前置连线均为纯水平或垂直线，零斜线穿字：

```text
y=0   :  天宫合金冶炼 (0,0) ──→ 天宫档案终端 (1,0) ──→ 天宫超导合金 (2,0) ──→ 天宫物质重构台 (3,0)
          │（纯垂直线）
y=0.7 :  天宫聚能核心 (0,0.7) ──→ 天宫超导储能环 (1,0.7)    深空信号监听 (2,0.7)    天宫组件打印 (3,0.7)
                                                              （档案终端分支）      （超导合金分支）

- 天宫合金冶炼：坐标 (0, 0)，baseCost 1,200（开局由 TiangongGameComponent 自动 FinishProject）；解锁熔炉「熔炼天宫合金」
- 天宫档案终端：前置 MicroelectronicsBasics + 天宫合金冶炼，坐标 (1, 0)，2,400 点（需高级研究台）；解锁建造档案终端
- 天宫聚能核心：前置 Electricity + 天宫合金冶炼，坐标 (0, 0.7)，1,600 点（任意研究台）；解锁建造聚能核心
- 天宫超导合金：前置天宫档案终端，坐标 (2, 0)，1,800 点（任意研究台）；解锁熔炉「精炼天宫超导合金」账单（配方 ID Make_TiangongSuperconductingAlloy，10 天宫合金 → 2 超导合金）
- 天宫超导储能环：前置天宫聚能核心，坐标 (1, 0.7)，1,100 点（任意研究台）；解锁建造储能环
- 天宫物质重构台：前置天宫超导合金，坐标 (3, 0)，2,400 点（任意研究台）；解锁建造物质重构台（「生产」分类）与 12 条矿物互转配方
- 天宫组件打印：前置天宫超导合金（与物质重构台并列的兄弟分支，避免连线横穿重构台方框），坐标 (3, 0.7)，2,600 点（任意研究台）；解锁建造 5×2 天宫组件打印台与 2 条零部件打印配方
- 深空信号监听：前置天宫档案终端，坐标 (2, 0.7)，1,200 点（任意研究台）；从档案终端向右下方引出短分支线（避开储能环与超导合金方框），解锁建造 1×1 深空信号监听站
```

校验器按真实像素矩形断言非重叠：任意两节点横向像素间距 **≥ 170px** 或纵向 **≥ 68px**，且同页签前置连线线段不与第三节点的方框/标签区域相交（并在 `run_checks.ps1` 原生测试中复验像素间距）。

补丁 `Patches/TiangongResearchBenchFacilities.xml` 通过 `PatchOperationAdd` 向 `HiTechResearchBench` 的 `linkableFacilities` 追加 `TiangongArchiveTerminal`，保留原有 `MultiAnalyzer`，不覆盖任何原版定义。

---

## 安装、游戏同步与上传创意工坊

### 开发版安装与同步（两目录模型）
仓库内只维护 **Git 跟踪的唯一源目录 `TiangongTech/`**。游戏运行与工坊上传共用游戏安装目录下的 `RimWorld/Mods/TiangongTech`：

```powershell
# 一键把 TiangongTech/ 的 6 个运行子目录同步到游戏 Mods\TiangongTech
# （不带 Source/ 和 Tools/，同步 PublishedFileId.txt 在内的 71 个运行文件，同步后自动跑离线校验并比对 SHA256）
python TiangongTech/Tools/sync_targets.py
```
1. 关闭 RimWorld，运行上面的同步命令。
2. 启动游戏，在 Mod 列表启用 **Tiangong Tech**（`packageId` 为 `muo.tiangong.tech`）。

### 玩家手动安装发布包
使用 `package.py` 生成的 `TiangongTech-1.5.0.zip`（只含运行文件与工具，不含 C# 源码），将压缩包内的 `TiangongTech` 文件夹解压到 `RimWorld/Mods/` 下，确保 `Mods/TiangongTech/About/About.xml` 存在，然后在 Mod 列表启用 **Tiangong Tech**。正常玩家也可直接从 Steam 创意工坊订阅安装。

### 上传 Steam 创意工坊
- RimWorld 内置工坊上传器只能从本地 `RimWorld/Mods/` 中选择 Mod 上传。上传前跑一次 `python TiangongTech/Tools/sync_targets.py`（会顺手清理 `Assets.zip*` 缓存并同步最新文件），然后在游戏工坊上传器里选择 **Tiangong Tech** 即可。`About/PublishedFileId.txt` **已纳入 Git 版本控制**，固定为本 Mod 的既有工坊物品 ID `3866459846`；`sync_targets.py` 以源码中的该文件为准同步到游戏目录。因此换电脑克隆仓库后运行同步脚本，上传目标仍是同一个既有物品，不会因缺少该文件而被 Steam 分配全新物品 ID。请勿把其他物品的 ID 写进该文件。
- 游戏内上传器只上传 `About/About.xml`、`About/Preview.png` 和运行文件，**不会自动读取仓库里的工坊文案**。工坊网页介绍需在 Steam 工坊网页端「编辑描述」中手动粘贴：
  - 英文版（单份独立文件）：`docs/workshop/SteamWorkshop_Description_EN.bbcode.txt`
  - 中文版（单份独立文件）：`docs/workshop/SteamWorkshop_Description_CN.bbcode.txt`
  - Steam 工坊介绍的 **8,000 上限按 UTF-8 字节计算**（一个汉字占 3 字节，因此中文约 2,400–3,100 汉字就会接近 8,000 字节，而不是 8,000 个汉字！）。两份文件顶部各用一条 GitHub Raw 外链嵌入 `docs/workshop/Modules_Overview.png` 图鉴大图；校验器按 **UTF-8（CRLF）字节数 ≤ 7,800 字节** 硬断言防超限。
  - `About.xml` 内置英文简介；独立中文 About 简介在 `docs/workshop/About_Description_CN.txt`。

---

## 仓库结构

- [TiangongTech](TiangongTech)：**Git 跟踪的唯一 Mod 源目录**。
  - `About/`：`About.xml`（英文名 `Tiangong Tech`、英文简介、`1.5.0`）、`Preview.png`（纯品牌深空主视觉横幅，1234×500 RGB，不含物品卡片）、`ModIcon.png`（简约科技风青色断口圆环 + 「天」字徽标，256×256 RGBA）。
  - `Assemblies/TiangongTech.dll`：编译后的唯一程序集（`FileVersion 1.5.0.0`）。
  - `Defs/`、`Patches/`、`Languages/`、`Textures/`：全部 XML 定义、补丁、中英双语本地化与贴图（贴图由 `Tools/generate_assets.py` 程序绘制，内置像素宽度断言）。
  - [Source/TiangongTech](TiangongTech/Source/TiangongTech)：C# 源码与 `TiangongTech.csproj`（含 `TiangongMod` 设置窗口与 `TiangongDefTuner` 多材料造价调整、`TiangongGameComponent` 开局解锁/赠炉、`TiangongAlloyValueGetter` 基础合金原料计量、`TiangongSuperconductingRingBuilding` 圆环充电动画与外圈充放电光环、`TiangongSignalListenerBuilding` 通电信号解码与剧情信件；`Source/` 不进游戏运行包）。
  - [Tools](TiangongTech/Tools)：素材生成 `generate_assets.py`、离线校验 `validate_mod.py`、打包 `package.py`、游戏目录同步 `sync_targets.py`、一键检查 `run_checks.ps1`。
- [docs/workshop](docs/workshop)：创意工坊展示物料（中英文工坊 bbcode、中文 About 简介、模块图鉴 `Modules_Overview.png`（8 座设备 + 2 种材料共 10 张卡片，**5 列 × 2 行网格、1920×1080 16:9** 由 `generate_assets.py` 生成）、10 个外链模块图标 `icons/`），不属于 Mod 运行目录。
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
- 不覆盖任何原版定义：全部 `defName` 与原版定义库比对无重名（`validate_mod.py` 每次全量扫描游戏 XML 断言）。
- 唯一原版 XML 改动是 `PatchOperationAdd` 向高级研究台设施列表追加终端；不修改原版电熔炉或装配台、不加 `recipeUsers` 补丁（物质重构、超导合金与打印台配方都只挂在自有工作台的 `<recipes>` 列表中）。
- C# 程序集不使用 Harmony，仅调整本 Mod 八座合金设备的 `costList` 与 `resourcesFractionWhenDeconstructed`、提供账单原料价值换算类，以及读取本 Mod 电池组件的电量绘制圆环。物质重构台的断电停工完全由原版 `Building_WorkTable` 原生机制处理。
- **平衡定位（1.5.0 物质循环）**：聚能核心定档 **5,000 W**、标准造价 **30 合金**、研究 **1,600 点**；电气建筑**免日常故障维护但会被 EMP 短暂眩晕**；七座建筑统一美观 **+50**；二级超导合金与物质重构台构成中期「耗电 + 约 10% 转化损耗 + 炉工工作量」换资源灵活性的物质循环，合金价值 0 带来的**低财富**仍是本 Mod 明确保留的闭环特色。
- 移除 Mod 前建议先拆除已建造的天宫建筑并处理库存中的两种合金。

---

## 验证范围与开发状态

**已通过的自动化验证**（可用 `run_checks.ps1` 一键复现）：
- Python 离线校验（`-X utf8 -W error`）：`About` 元数据与英文简介、独立中文简介与中英文工坊 bbcode、定义字段、禁交易/不可打包标记、两种合金价值 0 与 Archonexus 限制、纯合金/双合金造价、熔炉 0 W 无耗电组件与重构台 1,500 W `CompPowerTrader` 断电停工组件组合、超导合金纯单槽字面 10→2 过滤与产出、12 条固定互转配方的投入产出/转化效率（直接读取原版 XML 矿物 MarketValue 计算在 85%–93% 之间）与往返价值保留率（< 90%）硬断言、研究前置与坐标非负不重叠、补丁 XPath、中英双语键完整且无孤儿键、贴图尺寸与透明边距、打印台尺寸与原版装配台 `<size>` 相等断言、打印台配方防印钞隐含成本比值（< 90%）硬断言、超导回炉往返亏损硬断言、监听站 1×1 与通电累计源码断言、WorkGiver 对所有 `<recipes>` 工作台（熔炉 + 重构台 + 打印台）的硬覆盖断言、自定义建筑类源码断言。
- 游戏原生解析器与数值测试：把 `TiangongTech.dll` 注册进真实 `ModContentPack`/`GenTypes` 后，`DirectXmlToObjectNew.DefFromNodeNew` 反序列化全部 **42 个**自定义 Def 并通过 `DirectXmlCrossRefLoader` 解析跨引用；`CompPowerBattery` 原生解析为 2,000 Wd / 效率 0.95（实测 50% 储电 1,000 Wd、充入 1,000 电变为 1,950 Wd、放电 950 Wd）；储能环 `thingClass` 直接继承 `Building`、覆写 `DrawAt` 且无电池爆炸引信；`WorkGiverDef.Worker` 均实例化为 `WorkGiver_DoBill`；基础熔炼与批量熔炼（90→10）配方原生实例化 `TiangongAlloyValueGetter` 并断言熔炉 6 条配方顺序与重构台 12 条按原料分组顺序，超导合金配方为纯单槽字面数量（仅收 `TiangongAlloy`，实测 `CountFor` 返回字面 10 个、产出 2 个超导合金）；重构台原生解析出 1,500 W `CompPowerTrader`、开关、EMP `Stunnable` 与 12 条互转配方；八座设备（含重构台、打印台、监听站三种双材料造价与欠压保护器）在轻松、标准、硬核、自定义（75%/60%）及反复 `Apply` 下造价与返还防叠乘测试通过，并验证欠压保护器的 `TransmitsPowerNow` / `Tick` / `GetGizmos` 覆写与单阈值三档预设（20/30/45），监听站信号解码间隔常数与覆写方法声明类型通过原生反射核验，并断言三档预设返还恒为 75%。
- 源码到游戏目录同步的 71 个运行文件（含 `About/PublishedFileId.txt`，ID `3866459846`）SHA256 一致性已多次核对。

**人工实机确认情况**：储能环圆环充电动画已在早期版本实机查看并调整至内圈（半径 `0.28～0.42` 格）。v1.5 新增的熔炉超导合金双槽账单 UI 文本、新增研究连线与重构台/打印台断电/开关停工体验、打印台外环与监听站外观贴图比例、设置窗口纯百分比摘要排版，建议在正常游玩中实机留意（自动化原生反序列化与数值测试已全部覆盖）。

---

## RimWorld 1.7 开发硬性规则（避坑清单）

新增或修改内容前务必核对（多项已由 `validate_mod.py` 硬编码拦截）：

1. **工作台必须有 `WorkGiverDef`**：带 `<recipes>` 的 `Building_WorkTable` 必须被某个 `giverClass = WorkGiver_DoBill` 的 `WorkGiverDef` 在 `<fixedBillGiverDefs>` 中点名，否则报 `Can't find a WorkGiver for a BillGiver` 并提示「没有人能使用」。
2. **自定义 C# `Type` 的 XML 引用写完整命名空间限定名**：原版 `GenTypes.IgnoredNamespaceNames` 只含内置命名空间，写裸类名会解析为 null（例如 `TiangongTech.TiangongAlloyValueGetter`、`TiangongTech.TiangongSuperconductingRingBuilding`）。
3. **研究坐标 `researchViewX / researchViewY` 必须 ≥ 0 并按像素留间距**：1.7 中 X 乘 `190`、Y 乘 `100` 得像素坐标，按钮宽 `140px`、高 `50px`。原版标准网格是 **`dx = 1.0`、`dy = 0.7`**（横向净空 50px）；横向间距小于 `0.74` 会直接重叠按钮（`0.7` 横向仅 `133px < 140px`）。校验器按像素净空（横向 ≥ 170px 或纵向 ≥ 68px）及连线不穿框做硬断言。
4. **不可打包建筑三件套**：`<minifiedDef />` 配 `<thingCategories Inherit="false" />`；`passability` 用 `PassThroughOnly`（`fillPercent` 0.5）而非 `Impassable`；`graphicData/shadowData` 不与 `staticSunShadowHeight > 0` 同时出现。
5. **物品与配方描述保持原版式纯文字**：只写外观/原理/来历，不写「不可交易 / 不可打包 / 没有市场价值」等元机制词，也不写数值单位（禁交易由 XML 字段与原版 UI 承担）。
6. **1.7 类型位置**：储能组件是 `CompProperties_Battery` + `CompPowerBattery`（无 `CompPowerStorage`）；`Material` 等渲染类型在 `Waylith.dll`；`PowerNet` 充放不设单台功率上限。
7. **自定义开关类建筑若用 `CompFlickable` 驱动贴图，必须成对提供 `_Off` 贴图**（经验沉淀，当前欠压保护器用自研 `TransmitsPowerNow` + Gizmo 已不依赖它）：`CompFlickable.CurrentGraphic` 在开关开启时返回 `DefaultGraphic`，关闭时固定加载 `graphicData/texPath + "_Off"`（`Building_PowerSwitch.get_Graphic()` 直接转发给它）。少放 `xxx_Off.png` 会刷 `Could not load Texture2D at '..._Off'` 和 `MatFrom with null sourceTex`。
8. **做「自动断网/自动开关」不要用 Harmony 改 `PowerNet`**：让 `CompPowerTransmitter` 连接自建 `Building` 子类并覆写 `public override bool TransmitsPowerNow`（原版 `CompPowerTransmitter.TransmitsPowerNow` 就是直接调用 `parent.TransmitsPowerNow`），状态改变后调用原版公开方法 `Map.powerNetManager.Notfiy_TransmitterTransmitsPowerNowChanged(compPower)` 即可原生拆分/合并电网；读电量用 `PowerComp.PowerNet.batteryComps` 的 `StoredEnergy / storedEnergyMax`（无电池时按 100% 处理），用单阈值 + 最小驻留时间（或内置小幅缓冲）防抖动，避免给玩家暴露难懂的回差双阈值；类若带 `static Texture2D` 缓存字段需加 `[StaticConstructorOnStartup]` 消除启动警告。
9. **PowerShell 编码**：`run_checks.ps1` 含中文，修改后必须以 **UTF-8 with BOM** 写回，否则 WinPS 5.1 会按 GBK 解析乱码。

---

## 开发路线图

完整的版本规划、各模块数值建议与更多 1.7 避坑细节见 [ROADMAP.md](ROADMAP.md)。推荐推进顺序：

1. **v1.4 储能进阶（已完成）**：天宫超导储能环（含内圈圆环充电动画、2,000 Wd 容量）、专属熔炉 `WorkGiverDef` 覆盖硬断言、一键脚本与两目录同步已落地。
2. **v1.5 物质循环（当前版本 1.5.0）**：「天宫超导合金」（10→2 纯合金精炼与 2→6 有损回炉）与「天宫物质重构台」（1,500 W 持续耗电、12 条矿物互转配方）已落地；v1.5 扩展进一步加入「天宫组件打印台」（5×2 同原版装配台、2,000 W、工业/高级零部件打印）、「深空信号监听站」（1×1、1,000 W、通电累计解码剧情信件与研究进度）以及储能环外圈充/放电光环。
3. **v1.6 生命回响**：「天宫纳米监护阵列」与合成营养/生态模块；DLC 内容用 `MayRequire` 做可选联动，保持主包零 DLC 依赖。
4. **v2.0 深空回音（终局）**：信号碎片远征任务链 →「轨道回响信标」巨构 → 揭晓「蓝图只讲怎么做不讲为什么」的谜底，提供专属结局或永续庇护增益。
- **1.7 `tickerType` 与 tick 分发铁律**：反汇编 `Thing.DoTick` 证实 `TickerType.Normal`（枚举值 1）只调用 `protected Tick()`，绝不调用 `TickRare()`（仅 `TickerType.Rare` = 2 才调用 `TickRare`）；写自动周期检测时必须与 XML 的 `<tickerType>` 严格对应，并配原生反射断言。
