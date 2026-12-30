<#
.SYNOPSIS
    天宫科技（TiangongTech）本地一键检查脚本（RimWorld 1.7）。

.DESCRIPTION
    1. 自动定位（或用 -InstallSdk 下载）.NET 10 SDK，优先使用仓库 .build-tools/.dotnet；
    2. 隔离 DOTNET_ROOT / DOTNET_CLI_HOME / NUGET_PACKAGES / APPDATA / LOCALAPPDATA / TEMP / TMP，避免污染用户目录；
    3. 编译 C# 工程 TiangongTech.csproj（Release），确认 Assemblies 下只有 TiangongTech.dll；
    4. 用 Python（-X utf8 -W error）运行离线校验器 validate_mod.py；
    5. 编译并运行基于原生程序集（DirectXmlToObjectNew / DefDatabase / CompPowerBattery / TiangongDefTuner）
       的临时 C# 测试工程（放在 .build-tools/ 下，结束后自动删除临时测试工程，保留 SDK 与 NuGet 缓存）。

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1

.EXAMPLE
    # 先一键同步到游戏 Mods 目录（游戏运行与工坊上传共用），再一并校验：
    powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1 -SyncTargets -ValidateAllTargets

.EXAMPLE
    # 本机尚未准备 .build-tools/.dotnet 时，自动下载并解压官方 .NET 10 SDK：
    powershell -ExecutionPolicy Bypass -File TiangongTech/Tools/run_checks.ps1 -InstallSdk
#>
[CmdletBinding()]
param(
    [string]$GameRoot = 'D:\Steam\steamapps\common\RimWorld',
    [string]$PythonPath,
    [switch]$ValidateAllTargets,
    [switch]$SyncTargets,
    [string[]]$ExtraModRoots = @(),
    [switch]$SkipBuild,
    [switch]$SkipNativeTests,
    [switch]$InstallSdk
)

$ErrorActionPreference = 'Stop'

$toolsDir = $PSScriptRoot
$modRoot = (Resolve-Path (Join-Path $toolsDir '..')).Path
$repoRoot = (Resolve-Path (Join-Path $modRoot '..')).Path
$buildToolsDir = Join-Path $repoRoot '.build-tools'
$localDotnetDir = Join-Path $buildToolsDir '.dotnet'
$sdkZipUrl = 'https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.405/dotnet-sdk-10.0.405-win-x64.zip'

function Find-Python {
    param([string]$Preferred)
    $candidates = @()
    if ($Preferred) { $candidates += $Preferred }
    $candidates += 'C:\Users\mo\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { $candidates += $cmd.Source }
    foreach ($candidate in $candidates) {
        if (-not (Test-Path -LiteralPath $candidate)) { continue }
        & $candidate -X utf8 -c 'import PIL, numpy' 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { return $candidate }
    }
    throw "未找到装有 Pillow/numpy 的 Python。请用 -PythonPath 指定 Python 可执行文件路径。"
}

function Install-LocalDotnet {
    param([string]$PythonExe, [string]$DestDir)
    $zipPath = Join-Path $buildToolsDir 'dotnet-sdk-10.0.405-win-x64.zip'
    $installer = Join-Path $buildToolsDir 'install_dotnet_sdk.py'
    New-Item -ItemType Directory -Force -Path $DestDir | Out-Null
$pyInstaller = @"
import os, time, urllib.request, zipfile
url = "$sdkZipUrl"
zip_path = r"$zipPath"
dest = r"$DestDir"
for attempt in range(1, 4):
    try:
        print(f"Downloading .NET SDK (attempt {attempt})...", flush=True)
        urllib.request.urlretrieve(url, zip_path)
        break
    except Exception as exc:
        print(f"Attempt {attempt} failed: {exc}", flush=True)
        if attempt == 3:
            raise
        time.sleep(5)
with zipfile.ZipFile(zip_path) as zf:
    zf.extractall(dest)
os.remove(zip_path)
print("SDK extracted to", dest, flush=True)
"@
    $pyInstaller | Set-Content -Encoding UTF8 -LiteralPath $installer
    try {
        & $PythonExe -X utf8 $installer
        if ($LASTEXITCODE -ne 0) { throw "SDK 下载或解压失败（exit=$LASTEXITCODE）。" }
    } finally {
        Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue
    }
}

function Resolve-Dotnet {
    param([string]$PythonExe, [switch]$AllowInstall)
    $localExe = Join-Path $localDotnetDir 'dotnet.exe'
    if (Test-Path -LiteralPath $localExe) { return (Resolve-Path $localExe).Path }

    $altLocal = Join-Path $repoRoot '.dotnet\dotnet.exe'
    if (Test-Path -LiteralPath $altLocal) { return (Resolve-Path $altLocal).Path }

    $sysDotnet = Get-Command dotnet -ErrorAction SilentlyContinue
    if ($sysDotnet) {
        $sdks = & $sysDotnet.Source --list-sdks 2>$null
        if ($sdks -match '^10\.') { return $sysDotnet.Source }
    }

    if ($AllowInstall) {
        Install-LocalDotnet -PythonExe $PythonExe -DestDir $localDotnetDir
        if (Test-Path -LiteralPath $localExe) { return (Resolve-Path $localExe).Path }
    }

    throw @"
未找到可用的 .NET 10 SDK。
本机 C:\Program Files\dotnet 通常只有运行时没有 SDK。请任选其一：
  1) 运行本脚本并加 -InstallSdk 自动下载解压到 $localDotnetDir
  2) 手动下载 $sdkZipUrl 并解压到 $localDotnetDir（其中应包含 dotnet.exe）
"@
}

# 保存需要在退出时恢复的环境变量
$envBackup = @{}
foreach ($name in @('DOTNET_ROOT', 'DOTNET_CLI_HOME', 'NUGET_PACKAGES', 'APPDATA', 'LOCALAPPDATA', 'TEMP', 'TMP', 'DOTNET_CLI_TELEMETRY_OPTOUT', 'DOTNET_NOLOGO', 'PATH', 'TIANGONG_MOD_DIR', 'TIANGONG_GAME_DIR', 'TIANGONG_TEST_SAVE_DIR')) {
    $envBackup[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
}

$nativeWork = $null
try {
    if (-not (Test-Path -LiteralPath $GameRoot)) { throw "游戏目录不存在：$GameRoot（请用 -GameRoot 指定）。" }
    New-Item -ItemType Directory -Force -Path $buildToolsDir | Out-Null

    $pythonExe = Find-Python -Preferred $PythonPath
    $dotnetExe = Resolve-Dotnet -PythonExe $pythonExe -AllowInstall:$InstallSdk
    $dotnetHome = Split-Path -Parent $dotnetExe
    Write-Host "[1/4] 使用 SDK：$dotnetExe ($(& $dotnetExe --version))"
    Write-Host "      使用 Python：$pythonExe"

    # 隔离 .NET SDK 缓存与用户目录环境变量
    $env:DOTNET_ROOT = $dotnetHome
    $env:DOTNET_CLI_HOME = Join-Path $buildToolsDir 'cli-home'
    $env:NUGET_PACKAGES = Join-Path $buildToolsDir 'nuget'
    $env:APPDATA = Join-Path $buildToolsDir 'appdata'
    $env:LOCALAPPDATA = Join-Path $buildToolsDir 'localappdata'
    $env:TEMP = Join-Path $buildToolsDir 'tmp'
    $env:TMP = $env:TEMP
    $env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
    $env:DOTNET_NOLOGO = '1'
    foreach ($dir in @($env:DOTNET_CLI_HOME, $env:NUGET_PACKAGES, $env:APPDATA, $env:LOCALAPPDATA, $env:TEMP)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    $env:PATH = "$dotnetHome;$($envBackup['PATH'])"

    # 离线 NuGet 配置（Mod 只引用游戏自带 DLL，不需要外部 NuGet 包）
    $nugetConfig = Join-Path $buildToolsDir 'NuGet.Config'
    @'
<?xml version="1.0" encoding="utf-8"?>
<configuration><packageSources><clear /></packageSources></configuration>
'@ | Set-Content -Encoding UTF8 -LiteralPath $nugetConfig

    # Native command invocations: use Continue for ErrorActionPreference so PowerShell 5.1
    # never turns external stderr output into a terminating NativeCommandError; rely on $LASTEXITCODE.
    function Invoke-CheckedNative {
        param([string]$FilePath, [string[]]$Arguments, [string]$FailureMessage, [switch]$CaptureOutput)
        $prevEap = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            if ($CaptureOutput) {
                $script:nativeCaptured = @(& $FilePath @Arguments 2>&1)
            } else {
                & $FilePath @Arguments
            }
            $code = $LASTEXITCODE
        } finally {
            $ErrorActionPreference = $prevEap
        }
        if ($CaptureOutput) {
            foreach ($line in $script:nativeCaptured) { Write-Host "     $line" }
            Remove-Variable -Name nativeCaptured -Scope Script -ErrorAction SilentlyContinue
        }
        if ($code -ne 0) { throw "$FailureMessage（exit=$code）。" }
    }

    # 1. 编译 C# 程序集
    if (-not $SkipBuild) {
        Write-Host "[2/4] 编译 TiangongTech.dll (Release)..."
        $csproj = Join-Path $modRoot 'Source\TiangongTech\TiangongTech.csproj'
        Invoke-CheckedNative -FilePath $dotnetExe -Arguments @('build', $csproj, '-c', 'Release', '--nologo', '--configfile', $nugetConfig) -FailureMessage 'C# 编译失败'
    } else {
        Write-Host "[2/4] 已跳过 C# 编译 (-SkipBuild)。"
    }
    $asmDir = Join-Path $modRoot 'Assemblies'
    $dlls = @(Get-ChildItem -LiteralPath $asmDir -Filter '*.dll' -ErrorAction SilentlyContinue)
    if ($dlls.Count -ne 1 -or $dlls[0].Name -ne 'TiangongTech.dll') {
        throw "Assemblies 目录必须且只能包含 TiangongTech.dll，当前为：$($dlls.Name -join ', ')"
    }

    if ($SyncTargets) {
        Write-Host "[Sync] 从 TiangongTech/ 同步 6 个运行目录到游戏 Mods 目录..."
        $syncScript = Join-Path $toolsDir 'sync_targets.py'
        Invoke-CheckedNative -FilePath $pythonExe -Arguments @('-X', 'utf8', '-B', $syncScript, '--game', $GameRoot) -FailureMessage "运行目录同步失败（sync_targets.py）" -CaptureOutput
    }

    # 2. 离线校验器（不截断管道，保留完整输出与真实 exit code）
    Write-Host "[3/4] 运行离线校验器 validate_mod.py ..."
    $validator = Join-Path $toolsDir 'validate_mod.py'
    $targets = New-Object System.Collections.Generic.List[string]
    $targets.Add($modRoot)
    if ($ValidateAllTargets) {
        $gameModDir = Join-Path $GameRoot 'Mods\TiangongTech'
        if (Test-Path -LiteralPath $gameModDir) { $targets.Add($gameModDir) }
    }
    foreach ($extra in $ExtraModRoots) { $targets.Add((Resolve-Path $extra).Path) }

    foreach ($target in $targets) {
        if (-not (Test-Path -LiteralPath $target)) { throw "待校验目录不存在：$target" }
        Write-Host "  -> $target"
        Invoke-CheckedNative -FilePath $pythonExe -Arguments @('-X', 'utf8', '-W', 'error', $validator, $target, '--game', $GameRoot) -FailureMessage "离线校验失败：$target" -CaptureOutput
    }

    # 3. 原生反序列化、储能数值/研究前置与难度缩放测试
    if (-not $SkipNativeTests) {
        Write-Host "[4/4] 运行 RimWorld 1.7 原生反序列化与储能数值测试..."
        $nativeWork = Join-Path $buildToolsDir ("native-test-" + $PID)
        if (Test-Path -LiteralPath $nativeWork) { Remove-Item -LiteralPath $nativeWork -Recurse -Force }
        $saveDir = Join-Path $nativeWork 'save'
        New-Item -ItemType Directory -Force -Path $saveDir | Out-Null

        @'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net10.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>disable</Nullable>
    <NoWarn>$(NoWarn);CS8632</NoWarn>
    <LangVersion>latest</LangVersion>
    <AssemblyName>TiangongNativeTests</AssemblyName>
  </PropertyGroup>
  <ItemGroup>
    <Reference Include="RimWorld"><HintPath>__GAME_DIR__\RimWorld.dll</HintPath><Private>true</Private></Reference>
    <Reference Include="Assembly-CSharp"><HintPath>__GAME_DIR__\Assembly-CSharp.dll</HintPath><Private>true</Private></Reference>
    <Reference Include="UnityStubs"><HintPath>__GAME_DIR__\UnityStubs.dll</HintPath><Private>true</Private></Reference>
    <Reference Include="Waylith"><HintPath>__GAME_DIR__\Waylith.dll</HintPath><Private>true</Private></Reference>
    <Reference Include="TiangongTech"><HintPath>__MOD_DIR__\Assemblies\TiangongTech.dll</HintPath><Private>true</Private></Reference>
  </ItemGroup>
</Project>
'@.Replace('__GAME_DIR__', $GameRoot).Replace('__MOD_DIR__', $modRoot) | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $nativeWork 'NativeTests.csproj')

        @'
using System.Collections;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Xml;
using RimWorld;
using TiangongTech;
using Verse;

internal static class Program
{
    private const BindingFlags AllFlags = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;
    private static readonly List<string> Failures = new();

    private static void Check(bool condition, string message)
    {
        if (!condition) Failures.Add(message);
    }

    private static void CheckClose(float actual, float expected, string message)
    {
        if (Math.Abs(actual - expected) > 1e-4f) Failures.Add($"{message}: expected {expected}, got {actual}");
    }

    public static int Main()
    {
        string modDir = Environment.GetEnvironmentVariable("TIANGONG_MOD_DIR")!;
        string gameDir = Environment.GetEnvironmentVariable("TIANGONG_GAME_DIR")!;
        string saveDir = Environment.GetEnvironmentVariable("TIANGONG_TEST_SAVE_DIR")!;

        AppDomain.CurrentDomain.AssemblyResolve += (_, e) =>
        {
            string name = new AssemblyName(e.Name).Name + ".dll";
            foreach (string dir in new[] { gameDir, Path.Combine(modDir, "Assemblies") })
            {
                string candidate = Path.Combine(dir, name);
                if (File.Exists(candidate)) return Assembly.LoadFrom(candidate);
            }
            return null;
        };

        Assembly asm = Assembly.LoadFrom(Path.Combine(gameDir, "Assembly-CSharp.dll"));
        Assembly modAsm = Assembly.LoadFrom(Path.Combine(modDir, "Assemblies", "TiangongTech.dll"));

        Prefs.UseDefaultsWithoutFile();
        Type gfp = asm.GetType("Verse.GenFilePaths")!;
        gfp.GetField("modsFolderPath", AllFlags)!.SetValue(null, Path.Combine(gameDir, "Mods"));
        gfp.GetField("officialModsFolderPath", AllFlags)!.SetValue(null, Path.Combine(gameDir, "Data"));
        gfp.GetField("saveDataPath", AllFlags)!.SetValue(null, saveDir);

        // ModsConfig must be class-initialized before ModLister to satisfy their static init order.
        RuntimeHelpers.RunClassConstructor(asm.GetType("Verse.ModsConfig")!.TypeHandle);
        RuntimeHelpers.RunClassConstructor(asm.GetType("Verse.ModLister")!.TypeHandle);

        ModContentPack corePack = MakePack(asm, Path.Combine(gameDir, "Data", "Core"), "ludeon.rimworld", "Core", 0, true, new[] { asm });
        ModContentPack modPack = MakePack(asm, modDir, "muo.tiangong.tech", "Tiangong Tech", 10, false, new[] { modAsm });
        asm.GetType("Verse.LoadedModManager")!.GetField("runningMods", AllFlags)!
            .SetValue(null, new List<ModContentPack> { corePack, modPack });
        GenTypes.ClearCache();
        XmlInheritance.Clear();
        DirectXmlCrossRefLoader.Clear();

        var nodesToParse = new List<(XmlNode node, LoadableXmlAsset asset)>();
        RegisterXml(Path.Combine(gameDir, "Data", "Core", "Defs", "ThingDefs_Buildings", "Buildings_Base.xml"), corePack, false, nodesToParse);
        RegisterXml(Path.Combine(gameDir, "Data", "Core", "Defs", "ThingDefs_Items", "Items_Resource_Base.xml"), corePack, false, nodesToParse);
        foreach (string file in Directory.GetFiles(Path.Combine(modDir, "Defs"), "*.xml", SearchOption.AllDirectories).OrderBy(x => x, StringComparer.Ordinal))
        {
            RegisterXml(file, modPack, true, nodesToParse);
        }
        XmlInheritance.Resolve();

        var loadedDefs = new List<Def>();
        MethodInfo defFromNode = typeof(DirectXmlToObjectNew).GetMethod("DefFromNodeNew", BindingFlags.Public | BindingFlags.Static)!;
        foreach ((XmlNode node, LoadableXmlAsset asset) in nodesToParse)
        {
            var def = (Def?)defFromNode.Invoke(null, new object[] { node, asset });
            Check(def != null, $"Native DefFromNodeNew returned null for {node.Name}: {node.OuterXml[..Math.Min(100, node.OuterXml.Length)]}");
            if (def != null)
            {
                def.modContentPack = modPack;
                loadedDefs.Add(def);
            }
        }

        // Note: TiangongArchiveTerminal appears twice intentionally (ThingDef and ResearchProjectDef share that defName).
        var expectedDefNames = new[]
        {
            "TiangongAlloy", "TiangongAlloyFurnace", "TiangongPowerSupply", "TiangongArchiveTerminal",
            "TiangongSuperconductingRing", "Make_TiangongAlloy", "Destroy_TiangongAlloy", "DoBillsTiangongAlloyFurnace",
            "TiangongTechTab", "TiangongAlloySmelting", "TiangongPowerSupplyTech", "TiangongArchiveTerminal",
            "TiangongSuperconductingRingTech"
        };
        foreach (string expectedName in expectedDefNames)
        {
            Check(loadedDefs.Any(d => d.defName == expectedName), $"Native parse missing expected defName {expectedName}");
        }
        Check(loadedDefs.Count == expectedDefNames.Length, $"Expected {expectedDefNames.Length} mod Defs, got {loadedDefs.Count}");
        foreach (Def d in loadedDefs) AddDefToDb(d);

        // Resolve cross references. Vanilla cross-ref targets are pre-registered as minimal DefDatabase entries
        // so every reference resolves to a concrete, correctly typed DefDatabase instance without loading all 10k+ vanilla defs.
        Type dx = asm.GetType("Verse.DirectXmlCrossRefLoader")!;
        StubMissingCrossRefs(dx);
        dx.GetMethod("ResolveAllWantedCrossReferences", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic)!
            .Invoke(null, new object[] { FailMode.LogErrors });

        // Type resolution through GenTypes (namespace rules + custom namespace).
        Check(GenTypes.GetTypeInAnyAssembly("CompProperties_Battery", null) == typeof(CompProperties_Battery), "GenTypes failed to resolve CompProperties_Battery");
        Check(GenTypes.GetTypeInAnyAssembly("CompPowerBattery", null) == typeof(CompPowerBattery), "GenTypes failed to resolve CompPowerBattery");
        Check(GenTypes.GetTypeInAnyAssembly("TiangongTech.TiangongAlloyValueGetter", null) == typeof(TiangongAlloyValueGetter), "GenTypes failed to resolve custom alloy value getter");

        // Core ThingDef checks.
        ThingDef alloy = DefDatabase<ThingDef>.GetNamed("TiangongAlloy", false);
        ThingDef furnace = DefDatabase<ThingDef>.GetNamed("TiangongAlloyFurnace", false);
        ThingDef power = DefDatabase<ThingDef>.GetNamed("TiangongPowerSupply", false);
        ThingDef terminal = DefDatabase<ThingDef>.GetNamed("TiangongArchiveTerminal", false);
        ThingDef ring = DefDatabase<ThingDef>.GetNamed("TiangongSuperconductingRing", false);
        Check(alloy != null && furnace != null && power != null && terminal != null && ring != null, "Missing expected ThingDefs in DefDatabase after native parse");

        Check(ring.thingClass == typeof(TiangongSuperconductingRingBuilding), $"Ring thingClass must resolve to custom TiangongSuperconductingRingBuilding, got {ring.thingClass}");
        Check(ring.thingClass.BaseType == typeof(Building) && !typeof(Building_Battery).IsAssignableFrom(ring.thingClass), "Ring class must inherit plain Verse.Building directly, never Building_Battery");
        Check(ring.thingClass.GetMethod("DrawAt", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)?.DeclaringType == typeof(TiangongSuperconductingRingBuilding), "Ring class must override DrawAt to render the custom rotating ring charge animation");
        Check(ring.thingClass.GetMethod("PostApplyDamage", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)?.DeclaringType != typeof(Building_Battery), "Ring must not inherit Building_Battery.PostApplyDamage explosion wick logic");
        Check(ring.size.x == 2 && ring.size.z == 2, "Ring size must be 2x2");
        Check(ring.designationCategory?.defName == "Power", "Ring designationCategory must resolve to Power");
        Check(ring.tradeability.ToString() == "None", "Ring tradeability must resolve to None");
        Check(ring.minifiedDef == null, "Ring minifiedDef must resolve to null (non-minifiable)");
        Check(ring.costList != null && ring.costList.Count == 1 && ReferenceEquals(ring.costList[0].thingDef, alloy) && ring.costList[0].count == 30f, "Ring native costList must resolve to 30 TiangongAlloy");
        Check(ring.researchPrerequisites != null && ring.researchPrerequisites.Count == 1 && ring.researchPrerequisites[0].defName == "TiangongSuperconductingRingTech", "Ring researchPrerequisites resolution mismatch");
        CheckClose(ring.GetStatValueAbstract(DefDatabase<StatDef>.GetNamed("Beauty", false)), 50f, "Ring native Beauty");
        CheckClose(ring.GetStatValueAbstract(DefDatabase<StatDef>.GetNamed("Flammability", false)), 0f, "Ring native Flammability");
        CheckClose(ring.GetStatValueAbstract(DefDatabase<StatDef>.GetNamed("WorkToBuild", false)), 3000f, "Ring native WorkToBuild");
        Check(alloy.GetStatValueAbstract(DefDatabase<StatDef>.GetNamed("MarketValue", false)) == 0f, "Alloy MarketValue must remain 0");
        CheckClose(furnace.GetStatValueAbstract(DefDatabase<StatDef>.GetNamed("Beauty", false)), 50f, "Furnace native Beauty must be 50 (not 600)");
        CheckClose(terminal.GetStatValueAbstract(DefDatabase<StatDef>.GetNamed("Beauty", false)), 50f, "Terminal native Beauty must be 50 (not 600)");
        CompProperties_Power plantProps = power.comps.OfType<CompProperties_Power>().SingleOrDefault();
        CompProperties_Stunnable plantStun = power.comps.OfType<CompProperties_Stunnable>().SingleOrDefault();
        Check(plantProps != null && plantProps.compClass == typeof(CompPowerPlant) && plantStun != null, "Power supply must natively resolve CompPowerPlant and CompProperties_Stunnable");
        float plantBasePC = (float)typeof(CompProperties_Power).GetField("basePowerConsumption", BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic)!.GetValue(plantProps)!; CheckClose(plantBasePC, -4000f, "Power supply native basePowerConsumption must be -4000 (4,000 W)");
        Check(plantStun.affectedDamageDefs != null && plantStun.affectedDamageDefs.Contains(DefDatabase<DamageDef>.GetNamed("EMP", false)), "Power supply Stunnable must target EMP damage def");

        // Superconducting storage component values.
        Check(ring.comps != null && ring.comps.Count == 2, "Ring must have exactly 2 comps (battery + stunnable)");
        CompProperties_Battery cbProps = ring.comps.OfType<CompProperties_Battery>().SingleOrDefault();
        CompProperties_Stunnable ringStun = ring.comps.OfType<CompProperties_Stunnable>().SingleOrDefault();
        Check(cbProps != null && ringStun != null, "Ring must resolve native CompProperties_Battery and CompProperties_Stunnable");
        Check(ringStun.affectedDamageDefs != null && ringStun.affectedDamageDefs.Contains(DefDatabase<DamageDef>.GetNamed("EMP", false)), "Ring Stunnable must target EMP damage def");
        if (cbProps != null)
        {
            Check(cbProps.compClass == typeof(CompPowerBattery), $"Ring compClass must resolve to RimWorld.CompPowerBattery, got {cbProps.compClass}");
            CheckClose(cbProps.storedEnergyMax, 2000f, "Ring storedEnergyMax");
            CheckClose(cbProps.efficiency, 0.95f, "Ring efficiency");
            Check(!cbProps.shortCircuitInRain, "Ring shortCircuitInRain must be false");
            Check(cbProps.transmitsPower, "Ring transmitsPower must be true");
        }

        // Research project values and prerequisites.
        ResearchProjectDef ringResearch = DefDatabase<ResearchProjectDef>.GetNamed("TiangongSuperconductingRingTech", false);
        ResearchProjectDef powerResearch = DefDatabase<ResearchProjectDef>.GetNamed("TiangongPowerSupplyTech", false);
        Check(ringResearch != null && powerResearch != null, "Ring and power research projects must be in DefDatabase");
        if (ringResearch != null && powerResearch != null)
        {
            CheckClose(ringResearch.baseCost, 1100f, "Ring research baseCost");
            CheckClose(powerResearch.baseCost, 1600f, "Power research baseCost");
            Check(ringResearch.tab?.defName == "TiangongTechTab", "Ring research tab must be TiangongTechTab");
            Check(ringResearch.requiredResearchBuilding == null, "Ring research must not require a specific research bench");
            Check(ringResearch.prerequisites != null && ringResearch.prerequisites.Count == 1 && ReferenceEquals(ringResearch.prerequisites[0], powerResearch), "Ring research prerequisites must resolve to TiangongPowerSupplyTech");
            Check(ringResearch.researchViewX >= 0f && ringResearch.researchViewY >= 0f, "Ring research coordinates must be >= 0");
        }
        var coords = loadedDefs.OfType<ResearchProjectDef>().Select(r => (r.researchViewX, r.researchViewY)).ToList();
        Check(coords.Distinct().Count() == coords.Count, "Native researchView coordinates must not overlap");

        // WorkGiver native resolution (furnace covered by DoBillsTiangongAlloyFurnace).
        WorkGiverDef wgDef = DefDatabase<WorkGiverDef>.GetNamed("DoBillsTiangongAlloyFurnace", false);
        Check(wgDef != null && wgDef.fixedBillGiverDefs != null && wgDef.fixedBillGiverDefs.Contains(furnace), "WorkGiver fixedBillGiverDefs must resolve TiangongAlloyFurnace");
        Check(wgDef?.Worker is RimWorld.WorkGiver_DoBill, "WorkGiverDef.Worker must instantiate WorkGiver_DoBill");
        RecipeDef makeAlloy = DefDatabase<RecipeDef>.GetNamed("Make_TiangongAlloy", false);
        Check(makeAlloy?.IngredientValueGetter is TiangongAlloyValueGetter, "RecipeDef.IngredientValueGetter must instantiate TiangongAlloyValueGetter");
        Check(furnace.recipes != null && furnace.recipes.Select(r => r.defName).OrderBy(x => x).SequenceEqual(new[] { "Destroy_TiangongAlloy", "Make_TiangongAlloy" }), "Furnace recipes must resolve natively");

        // Exercise native CompPowerBattery behavior directly on a constructed instance (no Map/ThingID engine state needed).
        var plainBuilding = (Building)Activator.CreateInstance(ring.thingClass)!;
        var batComp = new CompPowerBattery();
        typeof(ThingComp).GetField("props", AllFlags)!.SetValue(batComp, cbProps);
        typeof(ThingComp).GetField("parent", AllFlags)!.SetValue(batComp, plainBuilding);
        Check(batComp.Props != null && batComp.Props.storedEnergyMax == 2000f, "Constructed CompPowerBattery Props resolution failed");
        batComp.SetStoredEnergyPct(0.5f);
        CheckClose(batComp.StoredEnergy, 1000f, "Ring 50% stored energy of 2000 Wd");
        batComp.AddEnergy(1000f);
        CheckClose(batComp.StoredEnergy, 1950f, "Ring AddEnergy applies 0.95 efficiency (1000 + 950)");
        batComp.DrawPower(950f);
        CheckClose(batComp.StoredEnergy, 1000f, "Ring DrawPower instant discharge 950 Wd");
        Check(batComp.AmountCanAccept > 0f, "Ring AmountCanAccept must be positive when not full");
        Check(batComp.GetType() != typeof(CompPowerPlant), "Ring must NOT be a power generator");

        // Difficulty tuner scaling on all four alloy-cost buildings (and non-compounding).
        TiangongMod.Settings = new TiangongModSettings();
        TiangongMod.Settings.Preset = DifficultyPreset.Standard;
        TiangongDefTuner.Apply();
        var allCosts = new[] { furnace, power, ring, terminal };
        AssertCostsAndRefund(allCosts, new[] { 10, 30, 30, 40 }, 0.75f, "Standard");

        TiangongMod.Settings.Preset = DifficultyPreset.Easy;
        TiangongDefTuner.Apply();
        AssertCostsAndRefund(allCosts, new[] { 5, 15, 15, 20 }, 0.75f, "Easy");

        TiangongMod.Settings.Preset = DifficultyPreset.Hardcore;
        TiangongDefTuner.Apply();
        AssertCostsAndRefund(allCosts, new[] { 20, 60, 60, 80 }, 0.75f, "Hardcore (fixed 75% refund)");
        Check(DifficultyProfiles.Easy.RefundPercent == 75 && DifficultyProfiles.Standard.RefundPercent == 75 && DifficultyProfiles.Hardcore.RefundPercent == 75, "All three presets must use fixed 75% refund");

        TiangongMod.Settings.Preset = DifficultyPreset.Custom;
        TiangongMod.Settings.CustomMaterialPercent = 75;
        TiangongMod.Settings.CustomRefundPercent = 60;
        TiangongDefTuner.Apply();
        AssertCostsAndRefund(allCosts, new[] { 8, 23, 23, 30 }, 0.6f, "Custom 75%/60%");

        TiangongMod.Settings.Preset = DifficultyPreset.Easy;
        TiangongDefTuner.Apply();
        TiangongDefTuner.Apply();
        AssertCostsAndRefund(allCosts, new[] { 5, 15, 15, 20 }, 0.75f, "Easy repeated no-compounding");

        TiangongMod.Settings.ResetToStandard();
        TiangongDefTuner.Apply();
        AssertCostsAndRefund(allCosts, new[] { 10, 30, 30, 40 }, 0.75f, "Restored Standard");

        if (Failures.Count > 0)
        {
            Console.Error.WriteLine("NATIVE TESTS FAILED (" + Failures.Count + "):");
            foreach (string failure in Failures) Console.Error.WriteLine("  - " + failure);
            return 1;
        }

        Console.WriteLine("NATIVE TESTS PASSED: native DefFromNodeNew deserialization, cross-refs, CompPowerBattery storage/efficiency, non-explosive plain Building class, research prerequisites/coords, WorkGiver, 4-building difficulty tuner & anti-compounding all verified.");
        return 0;
    }

    private static void AssertCostsAndRefund(ThingDef[] defs, int[] expected, float refund, string label)
    {
        for (int i = 0; i < defs.Length; i++)
        {
            int actual = (int)defs[i].costList[0].count;
            if (actual != expected[i]) Failures.Add($"{label}: {defs[i].defName} cost expected {expected[i]}, got {actual}");
            if (Math.Abs(defs[i].resourcesFractionWhenDeconstructed - refund) > 1e-5f) Failures.Add($"{label}: {defs[i].defName} refund expected {refund}, got {defs[i].resourcesFractionWhenDeconstructed}");
        }
    }

    private static void AddDefToDb(Def d)
    {
        Type dbType = typeof(DefDatabase<>).MakeGenericType(d.GetType());
        dbType.GetMethod("Add", new[] { d.GetType() })!.Invoke(null, new object[] { d });
    }

    private static void StubMissingCrossRefs(Type dx)
    {
        FieldInfo? f = dx.GetField("wantedRefs", AllFlags);
        if (f?.GetValue(null) is not IEnumerable items) return;
        var stubs = new HashSet<(Type, string)>();
        foreach (object item in items)
        {
            Type it = item.GetType();
            var names = new List<string>();
            var candidates = new List<Type>();
            foreach (FieldInfo fi in it.GetFields(AllFlags))
            {
                if (fi.Name == "defName" && fi.GetValue(item) is string s) names.Add(s);
                if (fi.Name == "defNames" && fi.GetValue(item) is IEnumerable ss) foreach (string s2 in ss) names.Add(s2);
                if (fi.Name == "overrideFieldType" && fi.GetValue(item) is Type ot) candidates.Add(ot);
                if (fi.Name == "fi" && fi.GetValue(item) is FieldInfo rfi) candidates.Add(rfi.FieldType);
            }
            if (candidates.Count == 0) foreach (Type ga in it.GetGenericArguments()) candidates.Add(ga);
            Type? defType = candidates.FirstOrDefault(t => t != null && typeof(Def).IsAssignableFrom(t));
            if (defType == null || defType.IsAbstract) continue;
            PropertyInfo? listProp = typeof(DefDatabase<>).MakeGenericType(defType).GetProperty("AllDefsListForReading");
            var existing = listProp?.GetValue(null) as IEnumerable;
            foreach (string nm in names)
            {
                if (existing != null && existing.Cast<Def>().Any(d => d.defName == nm)) continue;
                if (!stubs.Add((defType, nm))) continue;
                var stub = (Def)Activator.CreateInstance(defType)!;
                stub.defName = nm;
                AddDefToDb(stub);
            }
        }
    }

    private static void RegisterXml(string path, ModContentPack pack, bool collect, List<(XmlNode, LoadableXmlAsset)> nodesToParse)
    {
        var asset = new LoadableXmlAsset(new FileInfo(path), pack);
        XmlInheritance.TryRegisterAllFrom(asset, pack);
        if (!collect) return;
        FieldInfo docField = typeof(LoadableXmlAsset).GetField("xmlDoc", AllFlags)!;
        var doc = (XmlDocument?)docField.GetValue(asset);
        foreach (XmlNode node in doc!.DocumentElement!.ChildNodes)
        {
            if (node.NodeType != XmlNodeType.Element) continue;
            if (string.Equals(node.Attributes?["Abstract"]?.Value, "True", StringComparison.OrdinalIgnoreCase)) continue;
            if (node.SelectSingleNode("defName") == null) continue;
            nodesToParse.Add((node, asset));
        }
    }

    private static ModContentPack MakePack(Assembly asm, string root, string pkg, string name, int order, bool official, Assembly[] asms)
    {
        var p = (ModContentPack)RuntimeHelpers.GetUninitializedObject(typeof(ModContentPack));
        typeof(ModContentPack).GetField("rootDirInt", AllFlags)!.SetValue(p, new DirectoryInfo(root));
        typeof(ModContentPack).GetField("packageIdInt", AllFlags)!.SetValue(p, pkg);
        typeof(ModContentPack).GetField("packageIdPlayerFacingInt", AllFlags)!.SetValue(p, pkg);
        typeof(ModContentPack).GetField("loadOrder", AllFlags)!.SetValue(p, order);
        typeof(ModContentPack).GetField("nameInt", AllFlags)!.SetValue(p, name);
        typeof(ModContentPack).GetField("official", AllFlags)!.SetValue(p, official);
        typeof(ModContentPack).GetField("assetBundles", AllFlags)!.SetValue(p, Activator.CreateInstance(asm.GetType("Verse.ModAssetBundlesHandler")!, new object[] { p }));
        object handler = Activator.CreateInstance(asm.GetType("Verse.ModAssemblyHandler")!, new object[] { p })!;
        var loaded = (IList)handler.GetType().GetField("loadedAssemblies", AllFlags)!.GetValue(handler)!;
        foreach (Assembly a in asms) loaded.Add(a);
        typeof(ModContentPack).GetField("assemblies", AllFlags)!.SetValue(p, handler);
        typeof(ModContentPack).GetField("defs", AllFlags)!.SetValue(p, Activator.CreateInstance(typeof(List<Def>)));
        return p;
    }
}
'@ | Set-Content -Encoding UTF8 -LiteralPath (Join-Path $nativeWork 'Program.cs')

        $env:TIANGONG_MOD_DIR = $modRoot
        $env:TIANGONG_GAME_DIR = $GameRoot
        $env:TIANGONG_TEST_SAVE_DIR = $saveDir
        Invoke-CheckedNative -FilePath $dotnetExe -Arguments @('run', '--project', (Join-Path $nativeWork 'NativeTests.csproj'), '-c', 'Release', '--configfile', $nugetConfig) -FailureMessage '原生解析与数值测试失败'
    } else {
        Write-Host "[4/4] 已跳过原生测试 (-SkipNativeTests)。"
    }

    Write-Host ""
    Write-Host "ALL CHECKS PASSED（C# 编译、离线校验器、原生解析与数值测试全部通过）。" -ForegroundColor Green
    exit 0
}
catch {
    Write-Host ""
    Write-Host "CHECKS FAILED: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
finally {
    foreach ($kv in $envBackup.GetEnumerator()) {
        [Environment]::SetEnvironmentVariable($kv.Key, $kv.Value, 'Process')
    }
    if ($nativeWork -and (Test-Path -LiteralPath $nativeWork)) {
        Remove-Item -LiteralPath $nativeWork -Recurse -Force -ErrorAction SilentlyContinue
    }
}
