# TiangongTech · 天宫科技

为 **RimWorld 1.7** 开发的原创科技 Mod 系列仓库。当前包含能源科技模块 **天宫聚能电池**，后续计划沿「能源科技」「生物科技」等方向继续扩展。

## 当前模块 · 天宫聚能电池

「天宫」是一座早已沉默的轨道科研联合体。旧频段里反复播送的模块化技术档案，被边缘世界的殖民者称为「天宫科技」。天宫聚能电池是多数殖民地最先复原的能源模块。

![天宫聚能电池预览](AetherCellBattery/About/Preview.png)

- 占地 `1×1`，持续向电网输出 **8,000 W**，无需燃料，不储存多余电量。
- 可燃性为 `0`，不会被点燃。
- 精雕机壳的美观度固定为大师级巨型雕塑水准。
- 内置四档难度，并在每个殖民地创建时锁定该存档的难度。

| 难度 | 钢铁 | 工业零部件 | 高级零部件 | 建造工作量 | 拆除返还 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 轻松 | 30 | 4 | 0 | 600 | 100% |
| 标准（默认） | 80 | 12 | 0 | 2,400 | 75% |
| 硬核 | 180 | 24 | 6 | 6,000 | 50% |
| 自定义 | 1–500 | 0–50 | 0–20 | 200–10,000 | 0–100% |

全局难度设置只作为新殖民地的默认值。已有存档首次载入时锁定当前设置，之后修改全局设置不会改变该殖民地的造价与返还比例，避免通过切换难度套取材料。

## 仓库结构

- [AetherCellBattery_Workshop](AetherCellBattery_Workshop)：可直接复制到 `RimWorld/Mods` 或用于 Steam 创意工坊上传的纯运行目录。
- [AetherCellBattery](AetherCellBattery)：完整开发模块，包含相同的运行文件，以及 C# 源码、工具、开发文档与创意工坊文案。
  - [Source/Tiangong.AetherCellBattery](AetherCellBattery/Source/Tiangong.AetherCellBattery)：Mod 设置界面、四档难度、殖民地存档锁定与建筑定义调整逻辑。
  - [Assemblies/Tiangong.AetherCellBattery.dll](AetherCellBattery/Assemblies/Tiangong.AetherCellBattery.dll)：编译后的发布程序集；运行不需要单独安装 RimWorld 或 Unity 程序集。
  - [Tools](AetherCellBattery/Tools)：离线校验、打包与素材生成脚本。
  - [README.md](AetherCellBattery/README.md)：完整功能、数值依据、构建方式与开发说明。
  - [SteamWorkshop_Description.bbcode.txt](AetherCellBattery/SteamWorkshop_Description.bbcode.txt)：可直接粘贴到 Steam 创意工坊页面的 BBCode 描述。

## 构建与校验

重新编译设置程序集（需要 .NET 10 SDK，并安装 RimWorld 1.7）：

```powershell
dotnet build AetherCellBattery/Source/Tiangong.AetherCellBattery/Tiangong.AetherCellBattery.csproj -c Release
```

校验纯运行目录：

```powershell
python AetherCellBattery/Tools/validate_mod.py AetherCellBattery_Workshop --game "D:\Steam\steamapps\common\RimWorld"
```

## 开发状态

- 当前版本：`1.0.26`
- 作者：`muo`
- Mod 包标识：`muo.tiangong.aethercellbattery`
- 离线校验、资源检查、程序集编译与四档难度冒烟测试已通过。
- 实机界面与存档/读档轮次仍待人工确认；设置页、返还滑块与殖民地锁定逻辑已编译并安装到游戏 `Mods` 目录。
