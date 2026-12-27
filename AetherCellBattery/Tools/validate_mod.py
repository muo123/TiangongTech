#!/usr/bin/env python3
"""Offline checks for the Tiangong Aether Cell Battery mod.

The validator checks package layout, XML, localisation, artwork, every requested
gameplay value, and defName collisions against the installed RimWorld 1.7 data.
It also derives the expected masterwork sculpture beauty from the game's own
XML rather than hard-coding the value without evidence.
"""

from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from PIL import Image


DEF_NAME = "AetherCellBattery"
NAME = "天宫聚能电池"
PACKAGE_ID = "muo.tiangong.aethercellbattery"
AUTHOR = "muo"
MOD_VERSION = "1.0.26"
POWER_TEXT = "8,000\u00a0W"
EXPECTED_POWER_WATTS = 8000.0
EXPECTED_BEAUTY = 2000.0
EXPECTED_COST = {"Steel": 80.0, "ComponentIndustrial": 12.0}
EXPECTED_WORK = 2400.0
EXPECTED_REFUND_FRACTION = 0.75
EXPECTED_ASSEMBLY = "Assemblies/Tiangong.AetherCellBattery.dll"
SETTINGS_KEYS = {
    "Tiangong_Settings.Category",
    "Tiangong_Settings.Title",
    "Tiangong_Settings.Intro",
    "Tiangong_Settings.ColonyLocked",
    "Tiangong_Settings.GlobalHeader",
    "Tiangong_Settings.PresetHeader",
    "Tiangong_Settings.Preset.Easy",
    "Tiangong_Settings.Preset.Easy.Tooltip",
    "Tiangong_Settings.Preset.Standard",
    "Tiangong_Settings.Preset.Standard.Tooltip",
    "Tiangong_Settings.Preset.Hardcore",
    "Tiangong_Settings.Preset.Hardcore.Tooltip",
    "Tiangong_Settings.Preset.Custom",
    "Tiangong_Settings.Preset.Custom.Tooltip",
    "Tiangong_Settings.Custom.Header",
    "Tiangong_Settings.Custom.Steel",
    "Tiangong_Settings.Custom.Industrial",
    "Tiangong_Settings.Custom.Advanced",
    "Tiangong_Settings.Custom.Work",
    "Tiangong_Settings.Custom.Refund",
    "Tiangong_Settings.CostSummary",
    "Tiangong_Settings.RefundSummary",
    "Tiangong_Settings.FixedCore",
    "Tiangong_Settings.ApplyNote",
    "Tiangong_Settings.Reset",
}


class ValidationError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def parse_xml(path: Path) -> ET.Element:
    require(path.is_file(), f"missing XML file: {path}")
    try:
        return ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValidationError(f"invalid XML in {path}: {exc}") from exc


def text_of(element: ET.Element, tag: str) -> str:
    child = element.find(tag)
    require(child is not None and (child.text or "").strip() != "", f"missing or empty <{tag}> in <{element.tag}>")
    return (child.text or "").strip()


def parse_pair(value: str, what: str) -> tuple[float, float]:
    parts = value.strip().strip("()").split(",")
    require(len(parts) == 2, f"{what}: expected a numeric pair, got {value!r}")
    try:
        return float(parts[0].strip()), float(parts[1].strip())
    except ValueError as exc:
        raise ValidationError(f"{what}: expected a numeric pair, got {value!r}") from exc


def official_definition_names(game_root: Path) -> set[str]:
    names: set[str] = set()
    data_dir = game_root / "Data"
    require(data_dir.is_dir(), f"game data directory not found: {data_dir}")
    for xml_file in data_dir.glob("*/Defs/**/*.xml"):
        try:
            root = ET.parse(xml_file).getroot()
        except (ET.ParseError, OSError):
            continue
        for element in root.iter():
            name = (element.findtext("defName") or "").strip()
            if name:
                names.add(name)
    return names


def core_thing(data_dir: Path, relative: str, def_name: str) -> ET.Element:
    root = parse_xml(data_dir / relative)
    for thing in root.findall("ThingDef"):
        if (thing.findtext("defName") or "").strip() == def_name:
            return thing
    raise ValidationError(f"could not find core ThingDef {def_name} in {relative}")


def derive_masterwork_beauty(game_root: Path) -> tuple[float, dict[str, object]]:
    """Compute masterwork grand-sculpture beauty from the installed core Defs."""
    data_dir = game_root / "Data"
    stats_root = parse_xml(data_dir / "Core" / "Defs" / "Stats" / "Stats_Basics_General.xml")
    beauty_stat = next(
        (stat for stat in stats_root.findall("StatDef") if (stat.findtext("defName") or "").strip() == "Beauty"),
        None,
    )
    require(beauty_stat is not None, "core Beauty StatDef not found")
    quality_part = beauty_stat.find("parts/li[@Class='StatPart_Quality']")
    require(quality_part is not None, "core Beauty quality stat part not found")
    masterwork_factor = float(text_of(quality_part, "factorMasterwork"))

    base_beauty = float(
        text_of(core_thing(data_dir, "Core/Defs/ThingDefs_Buildings/Buildings_Art.xml", "SculptureGrand"), "statBases/Beauty")
    )
    stuff_root = parse_xml(data_dir / "Core" / "Defs" / "ThingDefs_Items" / "Items_Resource_Stuff.xml")
    stuffs: dict[str, ET.Element] = {}
    for thing in stuff_root.findall("ThingDef"):
        name = (thing.findtext("defName") or "").strip()
        if name in {"Steel", "WoodLog"}:
            stuffs[name] = thing
    require(set(stuffs) == {"Steel", "WoodLog"}, "core WoodLog/Steel definitions not found")

    neutral_values: dict[str, float] = {}
    for name, thing in stuffs.items():
        factor = float(thing.findtext("stuffProps/statFactors/Beauty") or "1")
        offset = float(thing.findtext("stuffProps/statOffsets/Beauty") or "0")
        neutral_values[name] = (base_beauty * factor + offset) * masterwork_factor
    require(
        all(abs(value - EXPECTED_BEAUTY) < 1e-6 for value in neutral_values.values()),
        f"core masterwork grand-sculpture values changed: {neutral_values}",
    )
    return masterwork_factor, {
        "sculpture": "SculptureGrand",
        "baseBeauty": base_beauty,
        "masterworkFactor": masterwork_factor,
        "neutralStuffValues": neutral_values,
    }


def validate_localisation(root: Path) -> dict[str, int]:
    expected_keys = {
        f"{DEF_NAME}.label",
        f"{DEF_NAME}.description",
        f"{DEF_NAME}_Blueprint.label",
        f"{DEF_NAME}_Blueprint.description",
        f"{DEF_NAME}_Blueprint_Install.label",
        f"{DEF_NAME}_Blueprint_Install.description",
        f"{DEF_NAME}_Frame.label",
        f"{DEF_NAME}_Frame.description",
    }
    counts: dict[str, int] = {}
    for language in ("ChineseSimplified", "English"):
        lang_dir = root / "Languages" / language / "DefInjected" / "ThingDef"
        files = sorted(lang_dir.glob("*.xml"))
        require(len(files) == 1, f"{language}: expected one ThingDef localisation file, found {len(files)}")
        lang_root = parse_xml(files[0])
        require(lang_root.tag == "LanguageData", f"{language}: root must be <LanguageData>")
        tags = [(child.tag or "").strip() for child in lang_root]
        duplicates = [tag for tag, count in Counter(tags).items() if count > 1]
        require(not duplicates, f"{language}: duplicate localisation keys: {duplicates}")
        require(set(tags) == expected_keys, f"{language}: localisation keys differ: missing={sorted(expected_keys - set(tags))}, extra={sorted(set(tags) - expected_keys)}")
        for key in expected_keys:
            node = lang_root.find(key)
            require(node is not None and (node.text or "").strip() != "", f"{language}: empty value for {key}")
        counts[language] = len(tags)

    chinese = parse_xml(root / "Languages" / "ChineseSimplified" / "DefInjected" / "ThingDef" / f"{DEF_NAME}.xml")
    chinese_label = text_of(chinese, f"{DEF_NAME}.label")
    chinese_description = text_of(chinese, f"{DEF_NAME}.description")
    require(chinese_label == NAME, f"Chinese label should be {NAME}")
    for needle in (POWER_TEXT, "大师级巨型雕塑", "不会被点燃", "难度预设"):
        require(needle in chinese_description, f"Chinese description should mention {needle!r}")
    english = parse_xml(root / "Languages" / "English" / "DefInjected" / "ThingDef" / f"{DEF_NAME}.xml")
    description_en = text_of(english, f"{DEF_NAME}.description")
    for needle in (POWER_TEXT, "masterwork grand sculpture", "difficulty preset", "never ignite"):
        require(needle in description_en, f"English description should mention {needle!r}")
    for language, document in (("ChineseSimplified", chinese), ("English", english)):
        localised_text = "\n".join((node.text or "") for node in document)
        require("+2,000" not in localised_text and "+2000" not in localised_text, f"{language}: descriptions should keep beauty qualitative, not quote a numeric bonus")
    return counts


def validate_settings_localisation(root: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for language in ("ChineseSimplified", "English"):
        path = root / "Languages" / language / "Keyed" / "Tiangong_Settings.xml"
        rules = parse_xml(path)
        require(rules.tag == "LanguageData", f"{language}: settings localization root must be <LanguageData>")
        tags = [(child.tag or "").strip() for child in rules]
        require(set(tags) == SETTINGS_KEYS, f"{language}: settings keys differ: missing={sorted(SETTINGS_KEYS - set(tags))}, extra={sorted(set(tags) - SETTINGS_KEYS)}")
        require(not [tag for tag, count in Counter(tags).items() if count > 1], f"{language}: duplicate settings keys")
        for key in SETTINGS_KEYS:
            require(text_of(rules, key) != "", f"{language}: empty setting text for {key}")
        counts[language] = len(tags)
    return counts


def validate(root: Path, game_root: Path) -> dict[str, object]:
    require(root.is_dir(), f"mod root does not exist: {root}")

    # ---- About / package metadata ----
    about = parse_xml(root / "About" / "About.xml")
    require(about.tag == "ModMetaData", "About.xml root must be <ModMetaData>")
    name = text_of(about, "name")
    author = text_of(about, "author")
    package_id = text_of(about, "packageId")
    mod_version = text_of(about, "modVersion")
    require(author == AUTHOR, f"unexpected author: {author}")
    require(name == NAME, f"unexpected mod name: {name}")
    require(package_id == PACKAGE_ID, f"unexpected packageId: {package_id}")
    require(mod_version == MOD_VERSION, f"unexpected modVersion: {mod_version}")
    versions = [(li.text or "").strip() for li in about.findall("supportedVersions/li")]
    require(versions == ["1.7"], f"supportedVersions must be exactly ['1.7'], got {versions}")
    about_description = text_of(about, "description")
    for needle in ("天宫科技", "蓝色能量芯", "8,000 W", "大师级巨型雕塑", "轻松", "标准", "硬核", "自定义", "拆除返还 100%", "返还 75%", "返还 50%", "新殖民地创建时会锁定难度", "C# 设置程序集", "无外部依赖", "不会储存多余电量", "不会被点燃", "RimWorld 1.7"):
        require(needle in about_description, f"About description should mention {needle!r}")
    require("+2,000" not in about_description and "+2000" not in about_description, "About description should keep beauty qualitative, not quote a numeric bonus")

    preview_path = root / "About" / "Preview.png"
    require(preview_path.is_file(), "missing About/Preview.png")
    with Image.open(preview_path) as preview:
        require(preview.format == "PNG", "Preview.png must be PNG")
        require(preview.size == (1234, 500), f"Preview.png should be 1234x500, got {preview.size}")
        require(preview.mode == "RGB", f"Preview.png should be RGB, got {preview.mode}")

    mod_icon_path = root / "About" / "ModIcon.png"
    require(mod_icon_path.is_file(), "missing About/ModIcon.png")
    with Image.open(mod_icon_path) as mod_icon:
        require(mod_icon.format == "PNG", "ModIcon.png must be PNG")
        require(mod_icon.size == (256, 256), f"ModIcon.png should be 256x256, got {mod_icon.size}")
        require(mod_icon.mode == "RGBA", f"ModIcon.png should be RGBA, got {mod_icon.mode}")

    # ---- One self-contained ThingDef ----
    def_files = sorted((root / "Defs").rglob("*.xml"))
    require(len(def_files) == 1, f"expected exactly one Defs XML file, found {len(def_files)}")
    defs = parse_xml(def_files[0])
    require(defs.tag == "Defs", "def file root must be <Defs>")
    require([child.tag for child in defs] == ["ThingDef"], "def file must contain exactly one ThingDef and nothing else")
    thing = defs.find("ThingDef")
    require(thing is not None, "missing ThingDef")
    require(thing.attrib.get("ParentName") == "BuildingBase", "ThingDef must inherit BuildingBase")
    require(text_of(thing, "defName") == DEF_NAME, f"unexpected defName: {text_of(thing, 'defName')}")
    text_of(thing, "label")
    text_of(thing, "description")
    require(text_of(thing, "thingClass") == "Building", "thingClass should be Building")
    require(text_of(thing, "designationCategory") == "Power", "building must appear in the Power category")
    require(text_of(thing, "tickerType") == "Normal", "CompPowerPlant needs a Normal ticker")
    require(text_of(thing, "terrainAffordanceNeeded") == "Light", "battery should only require Light terrain affordance")
    require(text_of(thing, "drawerType") == "MapMeshAndRealTime", "drawerType should match powered buildings")
    require(text_of(thing, "rotatable").lower() == "false", "unexpected rotatable setting")
    require(text_of(thing, "canOverlapZones").lower() == "false", "building must not overlap zones")
    require(float(text_of(thing, "fillPercent")) == 1.0, "unexpected fillPercent")

    require(parse_pair(text_of(thing, "size"), "size") == (1.0, 1.0), "building must be exactly 1x1")
    graphic = thing.find("graphicData")
    require(graphic is not None, "missing <graphicData>")
    require(parse_pair(text_of(graphic, "drawSize"), "drawSize") == (1.0, 1.0), "drawSize must be exactly (1,1)")
    require(text_of(graphic, "graphicClass") == "Graphic_Single", "graphicClass must be Graphic_Single")

    stat_bases = thing.find("statBases")
    require(stat_bases is not None, "missing <statBases>")
    require(float(text_of(stat_bases, "WorkToBuild")) == EXPECTED_WORK, f"WorkToBuild should be {EXPECTED_WORK:.0f}")
    require(float(text_of(stat_bases, "MaxHitPoints")) == 300.0, "MaxHitPoints should be 300")
    require(float(text_of(stat_bases, "Mass")) == 25.0, "Mass should be 25")
    flammability = float(text_of(stat_bases, "Flammability"))
    require(flammability == 0.0, f"Flammability must be 0, got {flammability}")
    beauty = float(text_of(stat_bases, "Beauty"))
    require(beauty == EXPECTED_BEAUTY, f"Beauty should be +{EXPECTED_BEAUTY:.0f}, got {beauty}")
    refund_fraction = float(text_of(thing, "resourcesFractionWhenDeconstructed"))
    require(refund_fraction == EXPECTED_REFUND_FRACTION, f"Standard deconstruction refund should be 75%, got {refund_fraction}")

    skill_text = text_of(thing, "constructionSkillPrerequisite")
    require(int(skill_text) == 0, f"constructionSkillPrerequisite must be 0, got {skill_text}")
    research = thing.find("researchPrerequisites")
    require(research is None or len(list(research)) == 0, "researchPrerequisites must be absent or empty")

    cost_list = thing.find("costList")
    require(cost_list is not None, "missing <costList>")
    costs = {child.tag: float((child.text or "0").strip()) for child in cost_list}
    require(costs == EXPECTED_COST, f"default costList must be exactly 80 Steel + 12 ComponentIndustrial, got {costs}")
    require([child.tag for child in cost_list] == ["Steel", "ComponentIndustrial"], "costList order/content mismatch")

    # ---- Power component: generator, not storage, and no extra mechanics ----
    comps = thing.findall("comps/li")
    require(len(comps) == 1, f"expected exactly one comp (the power plant), found {len(comps)}")
    power = comps[0]
    require(power.attrib.get("Class") == "CompProperties_Power", "the only comp must be CompProperties_Power")
    require(text_of(power, "compClass") == "CompPowerPlant", "power comp must be CompPowerPlant")
    consumption = float(text_of(power, "basePowerConsumption"))
    require(consumption == -EXPECTED_POWER_WATTS, f"basePowerConsumption must be -8000, got {consumption}")
    require(text_of(power, "transmitsPower").lower() == "true", "power must be transmitted to the grid")
    serialized_thing = ET.tostring(thing, encoding="unicode")
    for forbidden in (
        "CompQuality",
        "CompProperties_Battery",
        "CompProperties_Refuelable",
        "CompProperties_Explosive",
        "CompProperties_Breakdownable",
        "CompProperties_Flickable",
        "CompProperties_Stunnable",
    ):
        require(forbidden not in serialized_thing, f"unexpected extra mechanic: {forbidden}")

    # ---- Texture ----
    tex_path = text_of(graphic, "texPath")
    require(tex_path == "Things/Building/AetherCellBattery/AetherCellBattery", f"unexpected texPath: {tex_path}")
    texture_path = root / "Textures" / (tex_path + ".png")
    require(texture_path.is_file(), f"texture not found at {texture_path}")
    with Image.open(texture_path) as texture:
        require(texture.format == "PNG", "building texture must be PNG")
        require(texture.mode == "RGBA", f"building texture must be RGBA, got {texture.mode}")
        require(texture.size == (128, 128), f"building texture should be 128x128, got {texture.size}")
        alpha = texture.getchannel("A")
        require(alpha.getextrema() == (0, 255), f"texture should use both transparent and opaque pixels, got {alpha.getextrema()}")
        bbox = alpha.getbbox()
        require(bbox is not None, "texture is fully transparent")
        require(bbox[0] > 0 and bbox[1] > 0 and bbox[2] < 128 and bbox[3] < 128, f"texture should keep a transparent border, alpha bbox is {bbox}")

    localisation_counts = validate_localisation(root)
    settings_counts = validate_settings_localisation(root)

    # One small settings assembly, no patches or other compiled files.
    runtime_files: list[Path] = []
    for item in root.rglob("*"):
        if not item.is_file():
            continue
        relative = item.relative_to(root)
        if relative.parts[0] in {"Tools", "Source"} or relative.as_posix() in {
            "README.md",
            "SteamWorkshop_Description.bbcode.txt",
        }:
            continue
        runtime_files.append(item)
    require(not any(item.suffix.lower() in {".exe", ".cs", ".pdb"} for item in runtime_files), "unexpected executable, source or debug file in runtime files")
    dll_files = [item for item in runtime_files if item.suffix.lower() == ".dll"]
    require(len(dll_files) == 1, f"expected exactly one settings assembly, found {dll_files}")
    require(dll_files[0].relative_to(root).as_posix() == EXPECTED_ASSEMBLY, f"unexpected assembly path: {dll_files[0]}")
    require({item.relative_to(root).parts[0] for item in runtime_files} == {"About", "Defs", "Languages", "Textures", "Assemblies"}, "runtime files contain an unexpected top-level directory")
    require(not (root / "Patches").exists(), "mod must not contain a Patches directory")

    # ---- Cross-check against installed RimWorld 1.7 data ----
    require((game_root / "Version.txt").is_file(), f"Version.txt not found under {game_root}")
    installed = (game_root / "Version.txt").read_text(encoding="utf-8-sig").strip()
    require(installed.startswith("1.7"), f"installed RimWorld version must be 1.7.x, got {installed}")
    official_names = official_definition_names(game_root)
    require(official_names, f"could not read official definitions under {game_root}")
    require(DEF_NAME not in official_names, f"defName collision with an official definition: {DEF_NAME}")
    masterwork_factor, beauty_reference = derive_masterwork_beauty(game_root)

    return {
        "name": name,
        "author": author,
        "packageId": package_id,
        "modVersion": mod_version,
        "supportedVersions": versions,
        "installedGame": installed,
        "defName": DEF_NAME,
        "size": "1x1",
        "powerOutputWatts": -consumption,
        "beauty": int(beauty),
        "flammability": flammability,
        "cost": "Steel x80 + ComponentIndustrial x12",
        "constructionSkillPrerequisite": int(skill_text),
        "researchPrerequisites": "none",
        "workToBuild": int(float(text_of(stat_bases, "WorkToBuild"))),
        "standardRefund": f"{refund_fraction:.0%}",
        "maxHitPoints": int(float(text_of(stat_bases, "MaxHitPoints"))),
        "texture": f"{texture_path.relative_to(root)} ({texture_path.stat().st_size} bytes)",
        "localisationKeys": localisation_counts,
        "settingsKeys": settings_counts,
        "assembly": EXPECTED_ASSEMBLY,
        "defaultPreset": "Standard: 80 Steel + 12 ComponentIndustrial / 2400 work / 75% refund",
        "presets": "Easy 30/4/0/600/100%; Standard 80/12/0/2400/75%; Hardcore 180/24/6/6000/50%; Custom",
        "componentCount": len(comps),
        "masterworkFactor": masterwork_factor,
        "beautyReference": beauty_reference,
        "collisionCheck": f"checked against {len(official_names)} official definitions",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=str(Path(__file__).resolve().parents[1]), help="mod root folder")
    parser.add_argument(
        "--game",
        default=r"D:\Steam\steamapps\common\RimWorld",
        help="RimWorld installation root, used for version, reference-value checks and defName collision checks",
    )
    args = parser.parse_args()
    try:
        summary = validate(Path(args.root).resolve(), Path(args.game))
    except ValidationError as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        return 1
    print("VALIDATION PASSED")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
