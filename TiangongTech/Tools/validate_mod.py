#!/usr/bin/env python3
"""Offline checks for Tiangong Tech (closed-loop alloy system + superconducting ring).

Validates metadata, XML values, non-trading flags, pure-alloy building costs,
the dedicated alloy furnace and value-ratio recipe, the superconducting storage
ring (vanilla 1.7 CompProperties_Battery + CompPowerBattery, non-explosive),
starting-tech and storage research setup, WorkGiver coverage of all worktables
with recipes, the research-bench facility patch, bilingual localisation, textures,
and defName/reference collisions against installed RimWorld 1.7.
"""

from __future__ import annotations

import argparse
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from PIL import Image


DEF_NAME = "TiangongPowerSupply"
ALLOY_DEF = "TiangongAlloy"
TERMINAL_DEF = "TiangongArchiveTerminal"
FURNACE_DEF = "TiangongAlloyFurnace"
RING_DEF = "TiangongSuperconductingRing"
RING_RESEARCH = "TiangongSuperconductingRingTech"
SC_ALLOY_DEF = "TiangongSuperconductingAlloy"
SC_ALLOY_RECIPE = "Make_TiangongSuperconductingAlloy"
SC_ALLOY_RESEARCH = "TiangongSuperconductingAlloyTech"
RECONSTRUCTOR_DEF = "TiangongMatterReconstructor"
RECONSTRUCTOR_RESEARCH = "TiangongMatterReconstructorTech"
RECONSTRUCTOR_WG = "DoBillsTiangongMatterReconstructor"
PRINTER_DEF = "TiangongComponentPrinter"
PRINTER_WG = "DoBillsTiangongComponentPrinter"
PRINTER_RESEARCH = "TiangongComponentPrintingTech"
PRINTER_RECIPES = ["Print_TiangongComponentIndustrial", "Print_TiangongComponentSpacer"]
PRINTER_RECIPE_SPECS = {
    "Print_TiangongComponentIndustrial": ({"TiangongAlloy": 8.0}, "ComponentIndustrial", 1.0, 2400.0, 8.0),
    "Print_TiangongComponentSpacer": ({"TiangongSuperconductingAlloy": 4.0, "TiangongAlloy": 6.0}, "ComponentSpacer", 1.0, 4800.0, 12.0),
}
LISTENER_DEF = "TiangongSignalListener"
LISTENER_RESEARCH = "TiangongSignalListenerTech"
RECLAIM_SC_RECIPE = "Reclaim_TiangongSuperconductingAlloy"
BATCH_SC_RECIPE = "Make_TiangongSuperconductingAlloyBatch"
BATCH_ALLOY_RECIPE = "Make_TiangongAlloyBatch"
GUARDIAN_DEF = "TiangongPowerGuardian"
GUARDIAN_KEYED_KEYS = {
    "Tiangong_Guardian.GizmoModeAuto", "Tiangong_Guardian.GizmoModeAutoDesc",
    "Tiangong_Guardian.GizmoModeForcedOn", "Tiangong_Guardian.GizmoModeForcedOnDesc",
    "Tiangong_Guardian.GizmoModeForcedOff", "Tiangong_Guardian.GizmoModeForcedOffDesc",
    "Tiangong_Guardian.ThresholdTitle", "Tiangong_Guardian.ThresholdBarLabel",
    "Tiangong_Guardian.ThresholdLow", "Tiangong_Guardian.ThresholdMedium", "Tiangong_Guardian.ThresholdHigh",
    "Tiangong_Guardian.GizmoThresholdDesc",
    "Tiangong_Guardian.InspectAutoClosed", "Tiangong_Guardian.InspectAutoOpen",
    "Tiangong_Guardian.InspectForcedOn", "Tiangong_Guardian.InspectForcedOff", "Tiangong_Guardian.InspectChargeLine",
}
RECIPE_DEF = "Make_TiangongAlloy"
DESTROY_RECIPE_DEF = "Destroy_TiangongAlloy"
TAB_DEF = "TiangongTechTab"
METALLURGY_RESEARCH = "TiangongAlloySmelting"
FURNACE_RECIPE_ORDER = [RECIPE_DEF, BATCH_ALLOY_RECIPE, SC_ALLOY_RECIPE, BATCH_SC_RECIPE, DESTROY_RECIPE_DEF, RECLAIM_SC_RECIPE]
BATTERY_RESEARCH = "TiangongPowerSupplyTech"
MOD_NAME = "Tiangong Tech"
PACKAGE_ID = "muo.tiangong.tech"
AUTHOR = "muo"
MOD_VERSION = "1.5.0"
EXPECTED_POWER_WATTS = 5000.0
EXPECTED_BEAUTY = 50.0
EXPECTED_WORK = 2400.0
EXPECTED_REFUND_FRACTION = 0.75
EXPECTED_ASSEMBLY = "Assemblies/TiangongTech.dll"
EXPECTED_MINERALS = ["Plasteel", "Steel", "Uranium", "Silver", "Gold", "Jade"]
EXPECTED_BATTERY_COST = {ALLOY_DEF: 30.0}
EXPECTED_TERMINAL_COST = {ALLOY_DEF: 40.0}
EXPECTED_FURNACE_COST = {ALLOY_DEF: 10.0}
EXPECTED_RING_COST = {ALLOY_DEF: 30.0}
EXPECTED_RING_CAPACITY = 2000.0
EXPECTED_RING_EFFICIENCY = 0.95
EXPECTED_RING_RESEARCH_COST = 1100.0
EXPECTED_RECONSTRUCTOR_COST = {ALLOY_DEF: 40.0, SC_ALLOY_DEF: 10.0}
EXPECTED_RECONSTRUCTOR_POWER = 1500.0
EXPECTED_SC_ALLOY_RESEARCH_COST = 1800.0
EXPECTED_RECONSTRUCTOR_RESEARCH_COST = 2400.0
# Vanilla 1.7 research UI: PosX = x * 190 px, PosY = y * 100 px; buttons are 140x50 px.
# Vanilla's native orthogonal grid uses dx = 1.0 (50 px button gap) and dy = 0.7 (20 px row gap).
EXPECTED_RESEARCH_COORDS = {
    "TiangongAlloySmelting": (0.0, 0.0),
    "TiangongArchiveTerminal": (1.0, 0.0),
    "TiangongPowerSupplyTech": (0.0, 0.7),
    SC_ALLOY_RESEARCH: (2.0, 0.0),
    RING_RESEARCH: (1.0, 0.7),
    RECONSTRUCTOR_RESEARCH: (3.0, 0.0),
    PRINTER_RESEARCH: (3.0, 0.7),
    LISTENER_RESEARCH: (2.0, 0.7),
}
RESEARCH_PX_PER_X = 190.0
RESEARCH_PX_PER_Y = 100.0
# Ordered pairs: (recipe defName, input def, input count, output def, output count).
RECONSTRUCTOR_CONVERSIONS = [
    ("Reconstruct_PlasteelFromSteel", "Steel", 100, "Plasteel", 19),
    ("Reconstruct_SteelFromPlasteel", "Plasteel", 20, "Steel", 85),
    ("Reconstruct_UraniumFromSteel", "Steel", 70, "Uranium", 20),
    ("Reconstruct_SteelFromUranium", "Uranium", 20, "Steel", 57),
    ("Reconstruct_GoldFromSilver", "Silver", 100, "Gold", 9),
    ("Reconstruct_SilverFromGold", "Gold", 10, "Silver", 90),
    ("Reconstruct_JadeFromSilver", "Silver", 100, "Jade", 18),
    ("Reconstruct_SilverFromJade", "Jade", 20, "Silver", 90),
    ("Reconstruct_UraniumFromPlasteel", "Plasteel", 20, "Uranium", 27),
    ("Reconstruct_PlasteelFromUranium", "Uranium", 20, "Plasteel", 12),
    ("Reconstruct_JadeFromPlasteel", "Plasteel", 20, "Jade", 32),
    ("Reconstruct_PlasteelFromJade", "Jade", 20, "Plasteel", 10),
]
# In-game Bills "Add bill" menu lists ThingDef.AllRecipes strictly in <recipes> order (verified via ITab_Bills IL).
# Group by source mineral in a consistent ladder, then target mineral in the same ladder.
RECON_MINERAL_LADDER = ["Steel", "Plasteel", "Uranium", "Silver", "Gold", "Jade"]
RECONSTRUCTOR_RECIPE_ORDER = [
    row[0] for row in sorted(RECONSTRUCTOR_CONVERSIONS, key=lambda r: (RECON_MINERAL_LADDER.index(r[1]), RECON_MINERAL_LADDER.index(r[3])))
]
assert sorted(RECONSTRUCTOR_RECIPE_ORDER) == sorted(row[0] for row in RECONSTRUCTOR_CONVERSIONS)
BENCH_PATCH_XPATH = '/Defs/ThingDef[defName="HiTechResearchBench"]/comps/li[@Class="CompProperties_AffectedByFacilities"]/linkableFacilities'

SETTINGS_KEYS = {
    "Tiangong_Settings.Category", "Tiangong_Settings.Title", "Tiangong_Settings.Intro",
    "Tiangong_Settings.ColonyLocked", "Tiangong_Settings.GlobalHeader", "Tiangong_Settings.PresetHeader",
    "Tiangong_Settings.Preset.Easy", "Tiangong_Settings.Preset.Easy.Tooltip", "Tiangong_Settings.Preset.Standard",
    "Tiangong_Settings.Preset.Standard.Tooltip", "Tiangong_Settings.Preset.Hardcore", "Tiangong_Settings.Preset.Hardcore.Tooltip",
    "Tiangong_Settings.Preset.Custom", "Tiangong_Settings.Preset.Custom.Tooltip", "Tiangong_Settings.Custom.Header",
    "Tiangong_Settings.Custom.Material", "Tiangong_Settings.Custom.Refund", "Tiangong_Settings.LockedTooltip",
    "Tiangong_Settings.ApplyNote", "Tiangong_Settings.Reset",
    "Tiangong_Settings.LockedPanelHeader", "Tiangong_Settings.LockedHint",
    "Tiangong_Settings.Custom.Hint", "Tiangong_Settings.ResetTooltip",
}
RECIPE_KEYED_KEYS = {
    "Tiangong_Recipe.AlloyBillSummary", "Tiangong_Recipe.AlloyRatioLine", "Tiangong_Recipe.AlloyBatchRatioLine",
    "Tiangong_Recipe.RingFlowCharging", "Tiangong_Recipe.RingFlowDischarging", "Tiangong_Recipe.RingFlowIdle",
}
LISTENER_KEYED_KEYS = {
    "Tiangong_Listener.LetterTitle", "Tiangong_Listener.Lore1", "Tiangong_Listener.Lore2", "Tiangong_Listener.Lore3",
    "Tiangong_Listener.ProgressLine", "Tiangong_Listener.NoActiveResearchLine", "Tiangong_Listener.InspectProgress",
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


def child_map(parent: ET.Element, tag: str) -> dict[str, float]:
    node = parent.find(tag)
    require(node is not None, f"missing <{tag}> in <{parent.tag}>")
    return {child.tag: float((child.text or "0").strip()) for child in node}


def require_clean_prose(text: str, label: str) -> None:
    require(re.search(r"\d", text) is None, f"{label} must not contain numeric values (vanilla style: qualitative prose only)")
    meta_terms = (
        "不可交易", "不可打包", "不能买卖", "无法买卖", "不能出售", "不可出售", "没有市场价值", "无市场价值", "不计入财富", "商人库存", "任务奖励",
        "untradeable", "non-tradeable", "nontradeable", "cannot be bought", "cannot be sold", "no market value", "cannot be traded", "cannot be minified",
    )
    low = text.lower()
    for term in meta_terms:
        require(term.lower() not in low, f"{label} must not embed meta mechanic text ({term!r}); keep tradeability/cost rules in XML fields and vanilla UI only")


def require_nontradeable_unminified_thing(thing: ET.Element, label: str, expect_minified_tag: bool) -> None:
    require(text_of(thing, "tradeability") == "None", f"{label}: tradeability must be None")
    if expect_minified_tag:
        node = thing.find("minifiedDef")
        require(node is not None and (node.text is None or node.text.strip() == ""), f"{label}: minifiedDef must be explicitly empty (<minifiedDef />) to prevent packing for sale")
        # Vanilla ThingDef.ConfigErrors(): non-minifiable thing must not have non-empty thingCategories.
        cats = thing.find("thingCategories")
        if cats is not None:
            require(len(list(cats)) == 0 and cats.attrib.get("Inherit") == "false", f"{label}: non-minifiable building must use empty <thingCategories Inherit=\"false\" /> (vanilla ConfigErrors rule)")
        # Vanilla ThingDef.ConfigErrors(): shadowInfo cannot coexist with staticSunShadowHeight > 0.
        shadow_data = thing.find("graphicData/shadowData")
        sun_height = thing.findtext("staticSunShadowHeight")
        if shadow_data is not None:
            require(sun_height is None or float(sun_height) == 0.0, f"{label}: graphicData shadowData conflicts with staticSunShadowHeight > 0")
        # Vanilla ThingDef.ConfigErrors(): impassable player-buildable buildings that can be shot/seen over error out.
        passability = thing.findtext("passability")
        require(passability != "Impassable", f"{label}: player-buildable workbench/facility must use PassThroughOnly, not Impassable")


def official_definition_names(game_root: Path) -> set[str]:
    names: set[str] = set()
    for xml_file in (game_root / "Data").glob("*/Defs/**/*.xml"):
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
    for thing in parse_xml(data_dir / relative).findall("ThingDef"):
        if (thing.findtext("defName") or "").strip() == def_name:
            return thing
    raise ValidationError(f"could not find core ThingDef {def_name} in {relative}")


def vanilla_market_values(game_root: Path, def_names: list[str]) -> dict[str, float]:
    found: dict[str, float] = {}
    wanted = set(def_names)
    for xml_file in (game_root / "Data" / "Core" / "Defs" / "ThingDefs_Items").rglob("*.xml"):
        for thing in parse_xml(xml_file).findall("ThingDef"):
            dn = (thing.findtext("defName") or "").strip()
            if dn in wanted and dn not in found:
                mv = thing.findtext("statBases/MarketValue")
                if mv is not None:
                    found[dn] = float(mv.strip())
    missing = sorted(wanted - set(found))
    require(not missing, f"could not read vanilla MarketValue for: {missing}")
    return found


def check_rgba_texture(path: Path, expected_size: tuple[int, int], label: str) -> dict[str, object]:
    require(path.is_file(), f"{label} texture not found at {path}")
    with Image.open(path) as image:
        require(image.format == "PNG" and image.mode == "RGBA" and image.size == expected_size, f"{label} texture must be {expected_size} RGBA PNG")
        alpha = image.getchannel("A")
        require(alpha.getextrema() == (0, 255), f"{label} texture must have transparent and opaque pixels")
        bbox = alpha.getbbox()
        w, h = expected_size
        require(bbox and bbox[0] > 0 and bbox[1] > 0 and bbox[2] < w and bbox[3] < h, f"{label} texture must keep a transparent border, bbox={bbox}")
        return {"size": list(image.size), "bbox": list(bbox)}


def parse_language_file(path: Path, expected_tags: set[str], label: str) -> ET.Element:
    lang_root = parse_xml(path)
    require(lang_root.tag == "LanguageData", f"{label}: root must be <LanguageData>")
    tags = [(child.tag or "").strip() for child in lang_root]
    require(not [t for t, c in Counter(tags).items() if c > 1], f"{label}: duplicate keys")
    require(set(tags) == expected_tags, f"{label}: keys differ: missing={sorted(expected_tags - set(tags))}, extra={sorted(set(tags) - expected_tags)}")
    for key in expected_tags:
        node = lang_root.find(key)
        if key.endswith("generalRules.rulesStrings"):
            items = [(li.text or "").strip() for li in node.findall("li")] if node is not None else []
            require(len(items) == 4 and all(items) and all("->" in i for i in items), f"{label}: bad rulesStrings for {key}")
        else:
            require(node is not None and (node.text or "").strip() != "", f"{label}: empty value for {key}")
    return lang_root


def validate_localisation(root: Path) -> dict[str, object]:
    counts: dict[str, object] = {}
    for language in ("ChineseSimplified", "English"):
        def_root = root / "Languages" / language / "DefInjected"
        battery_loc = parse_language_file(def_root / "ThingDef" / "TiangongPowerSupply.xml", {DEF_NAME + s for s in (".label", ".description")}, f"{language} battery")
        alloy_loc = parse_language_file(def_root / "ThingDef" / "TiangongAlloy.xml", {ALLOY_DEF + s for s in (".label", ".description")}, f"{language} alloy")
        terminal_loc = parse_language_file(def_root / "ThingDef" / "TiangongArchiveTerminal.xml", {TERMINAL_DEF + s for s in (".label", ".description")}, f"{language} terminal")
        furnace_loc = parse_language_file(def_root / "ThingDef" / "TiangongAlloyFurnace.xml", {FURNACE_DEF + s for s in (".label", ".description")}, f"{language} furnace")
        ring_loc = parse_language_file(def_root / "ThingDef" / "TiangongSuperconductingRing.xml", {RING_DEF + s for s in (".label", ".description")}, f"{language} superconducting ring")
        sc_alloy_loc = parse_language_file(def_root / "ThingDef" / "TiangongSuperconductingAlloy.xml", {SC_ALLOY_DEF + s for s in (".label", ".description")}, f"{language} superconducting alloy")
        recon_loc = parse_language_file(def_root / "ThingDef" / "TiangongMatterReconstructor.xml", {RECONSTRUCTOR_DEF + s for s in (".label", ".description")}, f"{language} matter reconstructor")
        printer_loc = parse_language_file(def_root / "ThingDef" / "TiangongComponentPrinter.xml", {PRINTER_DEF + s for s in (".label", ".description")}, f"{language} component printer")
        listener_loc = parse_language_file(def_root / "ThingDef" / "TiangongSignalListener.xml", {LISTENER_DEF + s for s in (".label", ".description")}, f"{language} signal listener")
        guardian_loc = parse_language_file(def_root / "ThingDef" / "TiangongPowerGuardian.xml", {GUARDIAN_DEF + s for s in (".label", ".description")}, f"{language} power guardian")

        # Vanilla-style prose: item and recipe descriptions use lore/appearance prose, not meta tradeability flags or numeric values.
        for prefix, loc in ((DEF_NAME, battery_loc), (ALLOY_DEF, alloy_loc), (TERMINAL_DEF, terminal_loc), (FURNACE_DEF, furnace_loc), (RING_DEF, ring_loc), (SC_ALLOY_DEF, sc_alloy_loc), (RECONSTRUCTOR_DEF, recon_loc), (PRINTER_DEF, printer_loc), (LISTENER_DEF, listener_loc), (GUARDIAN_DEF, guardian_loc)):
            desc = text_of(loc, prefix + ".description")
            require_clean_prose(desc, f"{language} {prefix}.description")
        recipe_file_loc = parse_xml(def_root / "RecipeDef" / "TiangongRecipes.xml")
        for rkey in FURNACE_RECIPE_ORDER:
            require_clean_prose(text_of(recipe_file_loc, f"{rkey}.description"), f"{language} {rkey} description")
        printer_recipe_loc = parse_xml(def_root / "RecipeDef" / "TiangongPrinterRecipes.xml")
        for rkey in PRINTER_RECIPES:
            require_clean_prose(text_of(printer_recipe_loc, f"{rkey}.description"), f"{language} {rkey} description")
        recon_recipe_loc = parse_xml(def_root / "RecipeDef" / "TiangongReconstructorRecipes.xml")
        for rkey in RECONSTRUCTOR_RECIPE_ORDER:
            require_clean_prose(text_of(recon_recipe_loc, f"{rkey}.description"), f"{language} {rkey} description")

        if language == "ChineseSimplified":
            require(text_of(alloy_loc, f"{ALLOY_DEF}.label") == "天宫合金", "Chinese alloy label")
            require(text_of(ring_loc, f"{RING_DEF}.label") == "天宫超导储能环", "Chinese superconducting ring label")
            require(text_of(sc_alloy_loc, f"{SC_ALLOY_DEF}.label") == "天宫超导合金", "Chinese superconducting alloy label")
            require(text_of(recon_loc, f"{RECONSTRUCTOR_DEF}.label") == "天宫物质重构台", "Chinese reconstructor label")
            require(text_of(printer_loc, f"{PRINTER_DEF}.label") == "天宫组件打印台", "Chinese printer label")
            require(text_of(listener_loc, f"{LISTENER_DEF}.label") == "深空信号监听站", "Chinese listener label")
            require(text_of(guardian_loc, f"{GUARDIAN_DEF}.label") == "天宫欠压保护器", "Chinese power guardian label")

        recipe_expected_tags = {f"{rk}{sfx}" for rk in FURNACE_RECIPE_ORDER for sfx in (".label", ".description", ".jobString")}
        parse_language_file(def_root / "RecipeDef" / "TiangongRecipes.xml", recipe_expected_tags, f"{language} recipe")
        parse_language_file(
            def_root / "RecipeDef" / "TiangongPrinterRecipes.xml",
            {f"{rk}{sfx}" for rk in PRINTER_RECIPES for sfx in (".label", ".description", ".jobString")},
            f"{language} printer recipes",
        )
        parse_language_file(
            def_root / "RecipeDef" / "TiangongReconstructorRecipes.xml",
            {f"{rk}{sfx}" for rk in RECONSTRUCTOR_RECIPE_ORDER for sfx in (".label", ".description", ".jobString")},
            f"{language} reconstructor recipes",
        )
        research_loc = parse_language_file(
            def_root / "ResearchProjectDef" / "TiangongResearch.xml",
            {
                f"{METALLURGY_RESEARCH}.label", f"{METALLURGY_RESEARCH}.description", f"{METALLURGY_RESEARCH}.generalRules.rulesStrings",
                f"{TERMINAL_DEF}.label", f"{TERMINAL_DEF}.description", f"{TERMINAL_DEF}.generalRules.rulesStrings",
                f"{TERMINAL_DEF}.discoveredLetterTitle", f"{TERMINAL_DEF}.discoveredLetterText",
                f"{BATTERY_RESEARCH}.label", f"{BATTERY_RESEARCH}.description", f"{BATTERY_RESEARCH}.generalRules.rulesStrings",
                f"{BATTERY_RESEARCH}.discoveredLetterTitle", f"{BATTERY_RESEARCH}.discoveredLetterText",
                f"{RING_RESEARCH}.label", f"{RING_RESEARCH}.description", f"{RING_RESEARCH}.generalRules.rulesStrings",
                f"{RING_RESEARCH}.discoveredLetterTitle", f"{RING_RESEARCH}.discoveredLetterText",
                f"{SC_ALLOY_RESEARCH}.label", f"{SC_ALLOY_RESEARCH}.description", f"{SC_ALLOY_RESEARCH}.generalRules.rulesStrings",
                f"{SC_ALLOY_RESEARCH}.discoveredLetterTitle", f"{SC_ALLOY_RESEARCH}.discoveredLetterText",
                f"{RECONSTRUCTOR_RESEARCH}.label", f"{RECONSTRUCTOR_RESEARCH}.description", f"{RECONSTRUCTOR_RESEARCH}.generalRules.rulesStrings",
                f"{RECONSTRUCTOR_RESEARCH}.discoveredLetterTitle", f"{RECONSTRUCTOR_RESEARCH}.discoveredLetterText",
                f"{PRINTER_RESEARCH}.label", f"{PRINTER_RESEARCH}.description", f"{PRINTER_RESEARCH}.generalRules.rulesStrings",
                f"{PRINTER_RESEARCH}.discoveredLetterTitle", f"{PRINTER_RESEARCH}.discoveredLetterText",
                f"{LISTENER_RESEARCH}.label", f"{LISTENER_RESEARCH}.description", f"{LISTENER_RESEARCH}.generalRules.rulesStrings",
                f"{LISTENER_RESEARCH}.discoveredLetterTitle", f"{LISTENER_RESEARCH}.discoveredLetterText",
            },
            f"{language} ResearchProjectDef",
        )
        if language == "English":
            power_letter_title = text_of(research_loc, f"{BATTERY_RESEARCH}.discoveredLetterTitle").lower()
            power_letter_text = text_of(research_loc, f"{BATTERY_RESEARCH}.discoveredLetterText").lower()
            require("power supply" not in power_letter_title and "power supply" not in power_letter_text and "power core" in power_letter_title, "English power core letter must use 'power core', not legacy 'power supply'")
            power_rules = [li.text or "" for li in research_loc.find(f"{BATTERY_RESEARCH}.generalRules.rulesStrings").findall("li")]
            require(all("power supply" not in r.lower() for r in power_rules), "English power core grammar rules must use 'power core'")
        if language == "ChineseSimplified":
            require(text_of(research_loc, f"{RING_RESEARCH}.label") == "天宫超导储能环", "Chinese ring research label must match building label")
            require(text_of(research_loc, f"{SC_ALLOY_RESEARCH}.label") == "天宫超导合金", "Chinese SC alloy research label must match item label")
            require(text_of(research_loc, f"{RECONSTRUCTOR_RESEARCH}.label") == "天宫物质重构台", "Chinese reconstructor research label must match building label")
            require(text_of(research_loc, f"{PRINTER_RESEARCH}.label") == "天宫组件打印台", "Chinese printer research label must match building label")
            require(text_of(research_loc, f"{LISTENER_RESEARCH}.label") == "深空信号监听站", "Chinese listener research label must match building label")
        parse_language_file(def_root / "ResearchTabDef" / "TiangongResearch.xml", {f"{TAB_DEF}.label", f"{TAB_DEF}.generalTitle", f"{TAB_DEF}.generalDescription"}, f"{language} ResearchTabDef")

        parse_language_file(
            def_root / "WorkGiverDef" / "TiangongWorkGivers.xml",
            {
                "DoBillsTiangongAlloyFurnace.label", "DoBillsTiangongAlloyFurnace.verb", "DoBillsTiangongAlloyFurnace.gerund",
                f"{RECONSTRUCTOR_WG}.label", f"{RECONSTRUCTOR_WG}.verb", f"{RECONSTRUCTOR_WG}.gerund",
                f"{PRINTER_WG}.label", f"{PRINTER_WG}.verb", f"{PRINTER_WG}.gerund",
            },
            f"{language} WorkGiverDef",
        )
        settings_root = parse_xml(root / "Languages" / language / "Keyed" / "Tiangong_Settings.xml")
        require({c.tag for c in settings_root} == SETTINGS_KEYS and len(settings_root) == len(SETTINGS_KEYS), f"{language} settings keys mismatch")
        recipe_keyed = parse_xml(root / "Languages" / language / "Keyed" / "Tiangong_Recipe.xml")
        require({c.tag for c in recipe_keyed} == RECIPE_KEYED_KEYS and len(recipe_keyed) == len(RECIPE_KEYED_KEYS), f"{language} recipe keyed keys mismatch")
        listener_keyed = parse_xml(root / "Languages" / language / "Keyed" / "Tiangong_Listener.xml")
        require({c.tag for c in listener_keyed} == LISTENER_KEYED_KEYS and len(listener_keyed) == len(LISTENER_KEYED_KEYS), f"{language} listener keyed keys mismatch")
        guardian_keyed = parse_xml(root / "Languages" / language / "Keyed" / "Tiangong_Guardian.xml")
        require({c.tag for c in guardian_keyed} == GUARDIAN_KEYED_KEYS and len(guardian_keyed) == len(GUARDIAN_KEYED_KEYS), f"{language} guardian keyed keys mismatch")
        for node in list(settings_root) + list(recipe_keyed) + list(listener_keyed) + list(guardian_keyed):
            txt = (node.text or "").strip()
            require(txt != "", f"{language} empty Keyed text: {node.tag}")
            require(re.search(r"\d\s+(?:W\b|Wd\b|%|研究点|小时|点研究)", txt) is None, f"{language} Keyed text breaks between number and unit (use no space): {node.tag}")

        allowed_prefixes = {DEF_NAME, ALLOY_DEF, TERMINAL_DEF, FURNACE_DEF, RING_DEF, SC_ALLOY_DEF, RECONSTRUCTOR_DEF, PRINTER_DEF, LISTENER_DEF, GUARDIAN_DEF}
        for thing_file in (def_root / "ThingDef").glob("*.xml"):
            for child in parse_xml(thing_file):
                prefix = child.tag.split(".")[0]
                require(prefix in allowed_prefixes, f"{language}: orphan ThingDef localisation key {child.tag}")

        allowed_recipe_prefixes = {RECIPE_DEF, BATCH_ALLOY_RECIPE, DESTROY_RECIPE_DEF, SC_ALLOY_RECIPE, RECLAIM_SC_RECIPE, BATCH_SC_RECIPE, *RECONSTRUCTOR_RECIPE_ORDER, *PRINTER_RECIPES}
        for recipe_loc_file in (def_root / "RecipeDef").glob("*.xml"):
            for child in parse_xml(recipe_loc_file):
                prefix = child.tag.split(".")[0]
                require(prefix in allowed_recipe_prefixes, f"{language}: orphan RecipeDef localisation key {child.tag}")

        counts[language] = {"thingKeys": 20, "recipeKeys": 57, "settingsKeys": len(SETTINGS_KEYS), "recipeKeyedKeys": len(RECIPE_KEYED_KEYS)}
    return counts


def validate_battery(thing: ET.Element, root: Path) -> dict[str, object]:
    require(thing.attrib.get("ParentName") == "BuildingBase", "battery ParentName")
    text_of(thing, "description")
    require_nontradeable_unminified_thing(thing, "battery", True)
    require(text_of(thing, "thingClass") == "Building", "battery thingClass")
    require(text_of(thing, "designationCategory") == "Power", "battery category")
    require(text_of(thing, "tickerType") == "Normal", "battery ticker")
    require(parse_pair(text_of(thing, "size"), "battery size") == (2.0, 2.0), "power supply must be 2x2")
    require(parse_pair(text_of(thing.find("graphicData"), "drawSize"), "drawSize") == (2.2, 2.2), "power supply drawSize must be 2.2x2.2 for 2x2 footprint")
    stat_bases = thing.find("statBases")
    require(float(text_of(stat_bases, "WorkToBuild")) == EXPECTED_WORK and float(text_of(stat_bases, "Beauty")) == EXPECTED_BEAUTY and float(text_of(stat_bases, "Flammability")) == 0.0, "battery fixed stats mismatch")
    require(float(text_of(thing, "resourcesFractionWhenDeconstructed")) == EXPECTED_REFUND_FRACTION, "battery XML refund 0.75")
    require(int(text_of(thing, "constructionSkillPrerequisite")) == 0, "battery skill 0")
    require([li.text.strip() for li in thing.findall("researchPrerequisites/li")] == [BATTERY_RESEARCH], "battery researchPrerequisite must be TiangongPowerSupplyTech")
    costs = child_map(thing, "costList")
    require(costs == EXPECTED_BATTERY_COST, f"power supply must cost only TiangongAlloy 30, got {costs}")
    by_class = {c.attrib.get("Class"): c for c in thing.findall("comps/li")}
    require(set(by_class) == {"CompProperties_Power", "CompProperties_Stunnable"}, "power supply must have CompProperties_Power and CompProperties_Stunnable")
    comp_power = by_class["CompProperties_Power"]
    require(text_of(comp_power, "compClass") == "CompPowerPlant" and float(text_of(comp_power, "basePowerConsumption")) == -EXPECTED_POWER_WATTS, "power supply CompPowerPlant -5000 mismatch")
    stun = by_class["CompProperties_Stunnable"]
    require([li.text.strip() for li in stun.findall("affectedDamageDefs/li")] == ["EMP"], "power supply Stunnable must be vulnerable to EMP")
    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (256, 256), "power supply")


def validate_alloy(thing: ET.Element, root: Path) -> dict[str, object]:
    require(thing.attrib.get("ParentName") == "ResourceBase", "alloy ParentName")
    text_of(thing, "description")
    require_nontradeable_unminified_thing(thing, "alloy", False)
    trade_tags = thing.find("tradeTags")
    require(trade_tags is None or len(list(trade_tags)) == 0, "alloy must not carry tradeTags")
    require(int(text_of(thing, "allowedArchonexusCount")) == 0, "alloy allowedArchonexusCount must be 0")
    stat_bases = thing.find("statBases")
    require(float(text_of(stat_bases, "MarketValue")) == 0.0 and float(text_of(stat_bases, "Flammability")) == 0.0, "alloy MarketValue 0 and Flammability 0 required")
    require(int(text_of(thing, "stackLimit")) == 75, "alloy stackLimit 75")
    require(text_of(thing, "smeltable").lower() == "false" and thing.find("stuffProps") is None, "alloy smeltable=false and no stuffProps")
    graphic = thing.find("graphicData")
    require(text_of(graphic, "graphicClass") == "Graphic_Single", "alloy Graphic_Single")
    return check_rgba_texture(root / "Textures" / (text_of(graphic, "texPath") + ".png"), (128, 128), "alloy")


def validate_recipe(recipe: ET.Element) -> None:
    require(
        text_of(recipe, "ingredientValueGetterClass") == "TiangongTech.TiangongAlloyValueGetter",
        "recipe must use full type name TiangongTech.TiangongAlloyValueGetter (custom namespaces are not in GenTypes.IgnoredNamespaceNames)",
    )
    require(text_of(recipe, "allowMixingIngredients").lower() == "true", "alloy recipe should allow mixing minerals")
    require(float(text_of(recipe, "workAmount")) == 1200.0 and text_of(recipe, "workSpeedStat") == "SmeltingSpeed", "recipe workAmount/workSpeedStat mismatch")
    require(recipe.find("skillRequirements") is None, "alloy recipe must not require a crafting skill level")
    require(recipe.find("recipeUsers") is None, "alloy recipe must NOT list recipeUsers (ElectricSmelter)")
    require("ElectricSmelter" not in ET.tostring(recipe, encoding="unicode"), "alloy recipe must not reference ElectricSmelter")
    require(text_of(recipe, "researchPrerequisite") == METALLURGY_RESEARCH, "recipe researchPrerequisite must be TiangongAlloySmelting")
    items = recipe.findall("ingredients/li")
    require(len(items) == 1, "alloy recipe must use a single mineral ingredient slot")
    defs = [li.text.strip() for li in items[0].findall("filter/thingDefs/li")]
    require(defs == EXPECTED_MINERALS, f"alloy ingredient filter must list the 6 minerals {EXPECTED_MINERALS}, got {defs}")
    require(float(items[0].findtext("count")) == 18.0, "alloy ingredient target value count must be 18")
    fixed = [li.text.strip() for li in recipe.findall("fixedIngredientFilter/thingDefs/li")]
    require(fixed == EXPECTED_MINERALS, "alloy fixedIngredientFilter must restrict to the 6 minerals")
    require(child_map(recipe, "products") == {ALLOY_DEF: 2.0}, "alloy recipe must produce 2 TiangongAlloy")


def validate_destroy_recipe(recipe: ET.Element) -> None:
    # Pure disposal recipe: must yield NOTHING and only accept TiangongAlloy (literal counts, no value getter).
    products = recipe.find("products")
    require(products is None or len(list(products)) == 0, "Destroy_TiangongAlloy must have no <products> (pure disposal, zero yield)")
    require("specialProducts" not in [c.tag for c in recipe], "Destroy_TiangongAlloy must not produce specialProducts")
    require(recipe.find("ingredientValueGetterClass") is None, "Destroy_TiangongAlloy must use plain item counts (no IngredientValueGetter)")
    require(recipe.find("recipeUsers") is None, "Destroy_TiangongAlloy must not list recipeUsers (dedicated furnace only)")
    require("ElectricSmelter" not in ET.tostring(recipe, encoding="unicode"), "Destroy_TiangongAlloy must not reference ElectricSmelter")
    require(float(text_of(recipe, "workAmount")) == 300.0 and text_of(recipe, "workSpeedStat") == "SmeltingSpeed", "destroy recipe workAmount/workSpeedStat mismatch")
    require(recipe.find("skillRequirements") is None, "destroy recipe must not require a skill level")
    require(text_of(recipe, "researchPrerequisite") == METALLURGY_RESEARCH, "destroy recipe researchPrerequisite must be TiangongAlloySmelting")
    items = recipe.findall("ingredients/li")
    require(len(items) == 1, "destroy recipe must have exactly one ingredient slot")
    defs = [li.text.strip() for li in items[0].findall("filter/thingDefs/li")]
    require(defs == [ALLOY_DEF] and float(items[0].findtext("count")) == 10.0, "destroy recipe must consume exactly 10 TiangongAlloy per batch")
    fixed = [li.text.strip() for li in recipe.findall("fixedIngredientFilter/thingDefs/li")]
    require(fixed == [ALLOY_DEF], "destroy recipe fixedIngredientFilter must only allow TiangongAlloy")


def validate_terminal(thing: ET.Element, root: Path) -> dict[str, object]:
    require_nontradeable_unminified_thing(thing, "terminal", True)
    require(parse_pair(text_of(thing, "size"), "terminal size") == (2.0, 2.0), "terminal 2x2")
    require(child_map(thing, "costList") == EXPECTED_TERMINAL_COST, f"terminal must cost only TiangongAlloy 40, got {child_map(thing, 'costList')}")
    require(float(text_of(thing, "resourcesFractionWhenDeconstructed")) == 0.75, "terminal XML refund 0.75")
    require(int(text_of(thing, "constructionSkillPrerequisite")) == 6, "terminal skill 6")
    require([li.text.strip() for li in thing.findall("researchPrerequisites/li")] == [TERMINAL_DEF], "terminal researchPrerequisite mismatch")
    by_class = {c.attrib.get("Class"): c for c in thing.findall("comps/li")}
    require(text_of(by_class["CompProperties_Power"], "basePowerConsumption") == "500", "terminal power 500 W")
    require(float(text_of(by_class["CompProperties_Facility"].find("statOffsets"), "ResearchSpeedFactor")) == 0.15, "terminal facility 0.15")
    require(float(text_of(thing.find("statBases"), "Beauty")) == 50.0, "terminal Beauty must be 50")
    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (256, 256), "terminal")


def validate_furnace(thing: ET.Element, root: Path) -> dict[str, object]:
    require_nontradeable_unminified_thing(thing, "furnace", True)
    require(text_of(thing, "thingClass") == "Building_WorkTable", "furnace thingClass must be Building_WorkTable")
    require(parse_pair(text_of(thing, "size"), "furnace size") == (2.0, 2.0), "furnace 2x2")
    require(text_of(thing, "hasInteractionCell").lower() == "true", "furnace needs interaction cell")
    require(child_map(thing, "costList") == EXPECTED_FURNACE_COST, f"furnace must cost only TiangongAlloy 10, got {child_map(thing, 'costList')}")
    require(float(text_of(thing.find("statBases"), "WorkToBuild")) == 2000.0, "furnace WorkToBuild 2000")
    require(float(text_of(thing.find("statBases"), "Beauty")) == 50.0, "furnace Beauty must be 50")
    require(float(text_of(thing, "resourcesFractionWhenDeconstructed")) == 0.75, "furnace XML refund 0.75")
    req = thing.find("researchPrerequisites")
    require(req is None or len(list(req)) == 0, "furnace must be buildable at game start without research")
    require([li.text.strip() for li in thing.findall("recipes/li")] == FURNACE_RECIPE_ORDER, "furnace must own its 6 recipes in order (smelt, batch smelt, SC smelt, batch SC smelt, destroy, reclaim)")
    require(thing.find("inspectorTabs/li") is not None and text_of(thing, "inspectorTabs/li") == "ITab_Bills", "furnace must have ITab_Bills")
    require(not thing.findall("comps/li"), "furnace should be self-powered (no power comp, 0 W)")
    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (256, 256), "furnace")


def validate_ring(thing: ET.Element, root: Path) -> dict[str, object]:
    require(thing.attrib.get("ParentName") == "BuildingBase", "ring ParentName must be BuildingBase")
    require_nontradeable_unminified_thing(thing, "ring", True)
    # Custom subclass of plain Verse.Building (not Building_Battery): draws custom rotating ring charge arc, zero explosion code.
    require(text_of(thing, "thingClass") == "TiangongTech.TiangongSuperconductingRingBuilding", "ring thingClass must be TiangongTech.TiangongSuperconductingRingBuilding (plain Building subclass with ring charge animation, no Building_Battery)")
    require(text_of(thing, "designationCategory") == "Power", "ring designationCategory must be Power")
    require(text_of(thing, "tickerType") == "Normal", "ring tickerType must be Normal (CompPowerBattery ticks self-discharge)")
    require(int(text_of(thing, "uiOrder")) == 2026, "ring uiOrder 2026 (next to TiangongPowerSupply 2025)")
    require(parse_pair(text_of(thing, "size"), "ring size") == (2.0, 2.0), "ring must be 2x2")
    require(thing.find("recipes") is None, "ring is a storage building, not a workbench with recipes")

    stat_bases = thing.find("statBases")
    require(float(text_of(stat_bases, "Beauty")) == EXPECTED_BEAUTY, f"ring Beauty must be {EXPECTED_BEAUTY:g} (restrained, matches TiangongPowerSupply)")
    require(float(text_of(stat_bases, "Flammability")) == 0.0, "ring Flammability must be 0 (non-flammable)")
    require(float(text_of(stat_bases, "WorkToBuild")) == 3000.0, "ring WorkToBuild 3000")
    require(float(text_of(thing, "resourcesFractionWhenDeconstructed")) == EXPECTED_REFUND_FRACTION, "ring XML refund 0.75")
    require(int(text_of(thing, "constructionSkillPrerequisite")) == 4, "ring constructionSkillPrerequisite 4")
    require([li.text.strip() for li in thing.findall("researchPrerequisites/li")] == [RING_RESEARCH], "ring researchPrerequisite must be TiangongSuperconductingRingTech")
    costs = child_map(thing, "costList")
    require(costs == EXPECTED_RING_COST, f"ring must cost only TiangongAlloy 30, got {costs}")

    # Vanilla 1.7 storage: CompProperties_Battery + RimWorld.CompPowerBattery (CompPowerStorage does not exist in 1.7).
    by_class = {c.attrib.get("Class"): c for c in thing.findall("comps/li")}
    require(set(by_class) == {"CompProperties_Battery", "CompProperties_Stunnable"}, "ring must have CompProperties_Battery and CompProperties_Stunnable")
    comp = by_class["CompProperties_Battery"]
    require([li.text.strip() for li in by_class["CompProperties_Stunnable"].findall("affectedDamageDefs/li")] == ["EMP"], "ring Stunnable must be vulnerable to EMP")
    require(text_of(comp, "compClass") == "CompPowerBattery", "ring compClass must be vanilla 1.7 CompPowerBattery")
    require(float(text_of(comp, "storedEnergyMax")) == EXPECTED_RING_CAPACITY, f"ring storedEnergyMax must be {EXPECTED_RING_CAPACITY:g} Wd")
    require(float(text_of(comp, "efficiency")) == EXPECTED_RING_EFFICIENCY, f"ring efficiency must be {EXPECTED_RING_EFFICIENCY}")
    require(text_of(comp, "shortCircuitInRain").lower() == "false", "ring shortCircuitInRain must be false (no rain short-circuit)")
    require(text_of(comp, "transmitsPower").lower() == "true", "ring transmitsPower must be true (matches vanilla Battery)")

    serialized = ET.tostring(thing, encoding="unicode")
    for forbidden in ("Building_Battery", "Explosion", "CompProperties_Breakdownable", "CompProperties_Power"):
        require(forbidden not in serialized, f"ring XML must not contain {forbidden} (no explosion/breakdown/plant trader risk)")

    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (256, 256), "superconducting ring")


def validate_superconducting_recipe(recipe: ET.Element) -> None:
    # Pure base-alloy refinement: single slot of literal TiangongAlloy counts (10 -> 2), no ValueGetter or minerals.
    require(recipe.find("ingredientValueGetterClass") is None, "superconducting recipe must use plain literal counts (no ingredientValueGetterClass)")
    require(recipe.find("allowMixingIngredients") is None, "superconducting single-ingredient recipe should omit allowMixingIngredients")
    require(float(text_of(recipe, "workAmount")) == 1800.0 and text_of(recipe, "workSpeedStat") == "SmeltingSpeed", "superconducting recipe workAmount 1800 / SmeltingSpeed mismatch")
    require(recipe.find("skillRequirements") is None, "superconducting recipe must not require a crafting skill level")
    require(recipe.find("recipeUsers") is None and "ElectricSmelter" not in ET.tostring(recipe, encoding="unicode"), "superconducting recipe must not set recipeUsers or touch ElectricSmelter")
    require(text_of(recipe, "researchPrerequisite") == SC_ALLOY_RESEARCH, "superconducting recipe researchPrerequisite must be TiangongSuperconductingAlloyTech")
    items = recipe.findall("ingredients/li")
    require(len(items) == 1, "superconducting recipe raw material must be ONLY TiangongAlloy (exactly 1 ingredient slot)")
    slot0 = items[0]
    require([li.text.strip() for li in slot0.findall("filter/thingDefs/li")] == [ALLOY_DEF] and float(slot0.findtext("count")) == 10.0, "superconducting recipe slot must be exactly 10 TiangongAlloy")
    fixed = [li.text.strip() for li in recipe.findall("fixedIngredientFilter/thingDefs/li")]
    require(fixed == [ALLOY_DEF], f"superconducting fixedIngredientFilter must be only [{ALLOY_DEF}], got {fixed}")
    default_f = [li.text.strip() for li in recipe.findall("defaultIngredientFilter/thingDefs/li")]
    require(default_f == [ALLOY_DEF], "superconducting defaultIngredientFilter must be only [TiangongAlloy]")
    require(child_map(recipe, "products") == {SC_ALLOY_DEF: 2.0}, "superconducting recipe must produce exactly 2 TiangongSuperconductingAlloy")


def validate_reconstructor(thing: ET.Element, root: Path) -> dict[str, object]:
    require_nontradeable_unminified_thing(thing, "matter reconstructor", True)
    require(text_of(thing, "thingClass") == "Building_WorkTable", "reconstructor thingClass must be Building_WorkTable")
    require(parse_pair(text_of(thing, "size"), "reconstructor size") == (2.0, 2.0), "reconstructor must be 2x2")
    require(text_of(thing, "hasInteractionCell").lower() == "true" and text_of(thing, "designationCategory") == "Production", "reconstructor interaction cell/category mismatch")
    require(int(text_of(thing, "uiOrder")) == 2625, "reconstructor uiOrder must be 2625")
    require(child_map(thing, "costList") == EXPECTED_RECONSTRUCTOR_COST, f"reconstructor costList must be 40 TiangongAlloy + 10 TiangongSuperconductingAlloy, got {child_map(thing, 'costList')}")
    stat_bases = thing.find("statBases")
    require(float(text_of(stat_bases, "WorkToBuild")) == 4000.0 and float(text_of(stat_bases, "Beauty")) == 50.0, "reconstructor WorkToBuild 4000 / Beauty 50 mismatch")
    require(float(text_of(thing, "resourcesFractionWhenDeconstructed")) == EXPECTED_REFUND_FRACTION, "reconstructor XML refund 0.75")
    require(int(text_of(thing, "constructionSkillPrerequisite")) == 6, "reconstructor constructionSkillPrerequisite 6")
    require([li.text.strip() for li in thing.findall("researchPrerequisites/li")] == [RECONSTRUCTOR_RESEARCH], "reconstructor researchPrerequisite must be TiangongMatterReconstructorTech")
    require([li.text.strip() for li in thing.findall("recipes/li")] == RECONSTRUCTOR_RECIPE_ORDER, "reconstructor <recipes> must list the exact 12 conversion recipes in order")
    require(thing.find("inspectorTabs/li") is not None and text_of(thing, "inspectorTabs/li") == "ITab_Bills", "reconstructor must have ITab_Bills")
    by_class = {c.attrib.get("Class"): c for c in thing.findall("comps/li")}
    require(set(by_class) == {"CompProperties_Power", "CompProperties_Flickable", "CompProperties_Stunnable", "CompProperties_Glower"}, f"reconstructor comps mismatch: {sorted(by_class)}")
    pcomp = by_class["CompProperties_Power"]
    require(text_of(pcomp, "compClass") == "CompPowerTrader" and float(text_of(pcomp, "basePowerConsumption")) == EXPECTED_RECONSTRUCTOR_POWER, "reconstructor power must be vanilla CompPowerTrader at 1,500 W (native Building_WorkTable pauses bills when PowerOn is false)")
    require([li.text.strip() for li in by_class["CompProperties_Stunnable"].findall("affectedDamageDefs/li")] == ["EMP"], "reconstructor Stunnable must target EMP")
    serialized = ET.tostring(thing, encoding="unicode")
    for forbidden in ("Breakdownable", "ElectricSmelter"):
        require(forbidden not in serialized, f"reconstructor XML must not contain {forbidden}")
    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (256, 256), "matter reconstructor")


def validate_reconstructor_recipes(recipes: dict[str, ET.Element], game_root: Path) -> dict[str, float]:
    mineral_names = sorted({m for _, s, _, d, _ in RECONSTRUCTOR_CONVERSIONS for m in (s, d)})
    mvs = vanilla_market_values(game_root, mineral_names)
    efficiencies: dict[str, float] = {}
    for rname, src, in_count, dst, out_count in RECONSTRUCTOR_CONVERSIONS:
        recipe = recipes[rname]
        require(recipe.find("ingredientValueGetterClass") is None, f"{rname} must use literal item counts (no IngredientValueGetter)")
        require(recipe.find("recipeUsers") is None and "ElectricSmelter" not in ET.tostring(recipe, encoding="unicode"), f"{rname} must not set recipeUsers or reference ElectricSmelter")
        require(float(text_of(recipe, "workAmount")) == 1000.0 and text_of(recipe, "workSpeedStat") == "SmeltingSpeed", f"{rname} workAmount/SmeltingSpeed mismatch")
        require(recipe.find("skillRequirements") is None, f"{rname} must not require a crafting skill level")
        require(text_of(recipe, "researchPrerequisite") == RECONSTRUCTOR_RESEARCH, f"{rname} researchPrerequisite must be {RECONSTRUCTOR_RESEARCH}")
        require(int(text_of(recipe, "displayPriority")) == (RECONSTRUCTOR_RECIPE_ORDER.index(rname) + 1) * 10, f"{rname} displayPriority must match grouped recipe order")
        items = recipe.findall("ingredients/li")
        require(len(items) == 1, f"{rname} must have exactly one ingredient slot")
        defs = [li.text.strip() for li in items[0].findall("filter/thingDefs/li")]
        require(defs == [src] and float(items[0].findtext("count")) == in_count, f"{rname} ingredient mismatch: expected {in_count} {src}, got {defs} x {items[0].findtext('count')}")
        fixed = [li.text.strip() for li in recipe.findall("fixedIngredientFilter/thingDefs/li")]
        require(fixed == [src], f"{rname} fixedIngredientFilter must be [{src}]")
        require(child_map(recipe, "products") == {dst: float(out_count)}, f"{rname} products must be {{{dst}: {out_count}}}")
        eff = (out_count * mvs[dst]) / (in_count * mvs[src])
        require(0.85 <= eff <= 0.93, f"{rname} market-value efficiency {eff:.4f} outside allowed 85%-93% band")
        efficiencies[rname] = eff
    # Bidirectional round-trip check: value of cycling A -> B -> A must strictly shrink.
    for i in range(0, len(RECONSTRUCTOR_CONVERSIONS), 2):
        r1, r2 = RECONSTRUCTOR_CONVERSIONS[i][0], RECONSTRUCTOR_CONVERSIONS[i + 1][0]
        rt = efficiencies[r1] * efficiencies[r2]
        require(0.75 < rt < 0.85, f"round-trip {RECONSTRUCTOR_CONVERSIONS[i][2]}->{RECONSTRUCTOR_CONVERSIONS[i][4]}->{RECONSTRUCTOR_CONVERSIONS[i][2]} retention {rt:.4f} must stay in (0.75, 0.85)")
    return efficiencies


def validate_batch_alloy_recipe(recipe: ET.Element, single_recipe: ET.Element) -> None:
    require(text_of(recipe, "ingredientValueGetterClass") == "TiangongTech.TiangongAlloyValueGetter", "batch alloy recipe must use TiangongAlloyValueGetter")
    require(text_of(recipe, "allowMixingIngredients").lower() == "true", "batch alloy recipe must allow mixing minerals")
    require(recipe.find("skillRequirements") is None and recipe.find("recipeUsers") is None, "batch alloy recipe must have no skill gate or recipeUsers")
    require("ElectricSmelter" not in ET.tostring(recipe, encoding="unicode"), "batch alloy recipe must not reference ElectricSmelter")
    require(text_of(recipe, "researchPrerequisite") == METALLURGY_RESEARCH, "batch alloy researchPrerequisite must be TiangongAlloySmelting (available from start)")
    items = recipe.findall("ingredients/li")
    require(len(items) == 1 and [li.text.strip() for li in items[0].findall("filter/thingDefs/li")] == EXPECTED_MINERALS and float(items[0].findtext("count")) == 90.0, "batch alloy must target 90 mineral value across the 6 minerals")
    require([li.text.strip() for li in recipe.findall("fixedIngredientFilter/thingDefs/li")] == EXPECTED_MINERALS, "batch alloy fixed filter must be the 6 minerals")
    require(child_map(recipe, "products") == {ALLOY_DEF: 10.0}, "batch alloy must produce exactly 10 TiangongAlloy")
    require(float(text_of(recipe, "targetCountAdjustment")) == 10.0, "batch alloy targetCountAdjustment must be 10")
    work = float(text_of(recipe, "workAmount"))
    require(text_of(recipe, "workSpeedStat") == "SmeltingSpeed" and work == 5400.0, "batch alloy workAmount/SmeltingSpeed mismatch")
    single_in = float(single_recipe.findall("ingredients/li")[0].findtext("count"))
    single_out = float(text_of(single_recipe.find("products"), ALLOY_DEF))
    single_work = float(text_of(single_recipe, "workAmount"))
    require(abs((90.0 / 10.0) - (single_in / single_out)) < 1e-9, "batch alloy must keep exact target-value-to-alloy ratio (no material bonus)")
    unit_work_ratio = (work / 10.0) / (single_work / single_out)
    require(0.90 <= unit_work_ratio <= 1.0, f"batch alloy unit labor saving must stay in 0.90-1.0, got {unit_work_ratio:.3f}")


def validate_reclaim_recipe(recipe: ET.Element, make_sc_recipe: ET.Element) -> None:
    require(recipe.find("ingredientValueGetterClass") is None, "reclaim recipe must use literal counts")
    require(float(text_of(recipe, "workAmount")) == 600.0 and text_of(recipe, "workSpeedStat") == "SmeltingSpeed", "reclaim workAmount/SmeltingSpeed mismatch")
    require(recipe.find("skillRequirements") is None and recipe.find("recipeUsers") is None, "reclaim must have no skill gate or recipeUsers")
    require(text_of(recipe, "researchPrerequisite") == SC_ALLOY_RESEARCH, "reclaim researchPrerequisite must be TiangongSuperconductingAlloyTech")
    items = recipe.findall("ingredients/li")
    require(len(items) == 1 and [li.text.strip() for li in items[0].findall("filter/thingDefs/li")] == [SC_ALLOY_DEF] and float(items[0].findtext("count")) == 2.0, "reclaim must consume exactly 2 SC alloy")
    require([li.text.strip() for li in recipe.findall("fixedIngredientFilter/thingDefs/li")] == [SC_ALLOY_DEF], "reclaim fixed filter mismatch")
    require(child_map(recipe, "products") == {ALLOY_DEF: 6.0}, "reclaim must yield exactly 6 TiangongAlloy")
    # Round-trip loss proof from XML numbers: base alloy cost to forge 1 SC vs base alloy returned per SC.
    sc_slot = make_sc_recipe.findall("ingredients/li")[0]
    base_cost_per_sc = float(sc_slot.findtext("count")) / float(text_of(make_sc_recipe.find("products"), SC_ALLOY_DEF))
    base_returned_per_sc = 6.0 / 2.0
    require(0 < base_returned_per_sc < base_cost_per_sc, f"SC reclaim round-trip must lose base alloy ({base_returned_per_sc} returned vs {base_cost_per_sc} cost)")


def validate_printer(thing: ET.Element, root: Path, game_root: Path) -> dict[str, object]:
    require_nontradeable_unminified_thing(thing, "component printer", True)
    require(text_of(thing, "thingClass") == "Building_WorkTable", "printer thingClass must be Building_WorkTable")
    # Footprint must literally match vanilla FabricationBench (5x2 in RimWorld 1.7).
    vanilla_bench = core_thing(game_root / "Data", "Core/Defs/ThingDefs_Buildings/Buildings_Production.xml", "FabricationBench")
    require(text_of(thing, "size") == text_of(vanilla_bench, "size"), f"printer size must match vanilla FabricationBench {text_of(vanilla_bench, 'size')}, got {text_of(thing, 'size')}")
    require(parse_pair(text_of(thing, "size"), "printer size") == (5.0, 2.0), "printer must be 5x2")
    require(text_of(thing, "hasInteractionCell").lower() == "true" and text_of(thing, "designationCategory") == "Production", "printer category/interaction cell mismatch")
    require(int(text_of(thing, "uiOrder")) == 2630, "printer uiOrder 2630")
    require(child_map(thing, "costList") == {ALLOY_DEF: 30.0, SC_ALLOY_DEF: 15.0}, "printer costList must be 30 TiangongAlloy + 15 TiangongSuperconductingAlloy")
    stat_bases = thing.find("statBases")
    require(float(text_of(stat_bases, "WorkToBuild")) == 5000.0 and float(text_of(stat_bases, "Beauty")) == 50.0, "printer WorkToBuild 5000 / Beauty 50")
    require(float(text_of(thing, "resourcesFractionWhenDeconstructed")) == EXPECTED_REFUND_FRACTION and int(text_of(thing, "constructionSkillPrerequisite")) == 6, "printer refund/skill mismatch")
    require([li.text.strip() for li in thing.findall("researchPrerequisites/li")] == [PRINTER_RESEARCH], "printer researchPrerequisite mismatch")
    require([li.text.strip() for li in thing.findall("recipes/li")] == PRINTER_RECIPES, "printer <recipes> must be the 2 printer recipes in order")
    require(thing.find("inspectorTabs/li") is not None and text_of(thing, "inspectorTabs/li") == "ITab_Bills", "printer needs ITab_Bills")
    by_class = {c.attrib.get("Class"): c for c in thing.findall("comps/li")}
    require(set(by_class) == {"CompProperties_Power", "CompProperties_Flickable", "CompProperties_Stunnable", "CompProperties_Glower"}, f"printer comps mismatch: {sorted(by_class)}")
    require(text_of(by_class["CompProperties_Power"], "compClass") == "CompPowerTrader" and float(text_of(by_class["CompProperties_Power"], "basePowerConsumption")) == 2000.0, "printer must draw 2,000 W via CompPowerTrader")
    require([li.text.strip() for li in by_class["CompProperties_Stunnable"].findall("affectedDamageDefs/li")] == ["EMP"], "printer Stunnable must target EMP")
    require("Breakdownable" not in ET.tostring(thing, encoding="unicode"), "printer must have no Breakdownable comp")
    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (640, 256), "component printer")


def validate_printer_recipes(recipes: dict[str, ET.Element], game_root: Path, make_alloy_recipe: ET.Element, make_sc_recipe: ET.Element) -> dict[str, float]:
    # Derive implicit mineral-equivalent cost of alloys from our own smelting recipes (not hardcoded guesses).
    alloy_slot = make_alloy_recipe.findall("ingredients/li")[0]
    target_mineral_value = float(alloy_slot.findtext("count"))
    alloy_per_batch = float(text_of(make_alloy_recipe.find("products"), ALLOY_DEF))
    implicit_value_per_alloy = target_mineral_value / alloy_per_batch
    sc_base_alloy_count = float(make_sc_recipe.findall("ingredients/li")[0].findtext("count"))
    sc_per_batch = float(text_of(make_sc_recipe.find("products"), SC_ALLOY_DEF))
    implicit_value_per_sc = (sc_base_alloy_count / sc_per_batch) * implicit_value_per_alloy
    require(abs(implicit_value_per_alloy - 9.0) < 1e-6 and abs(implicit_value_per_sc - 45.0) < 1e-6, "unexpected implicit alloy costs (expected 9 and 45)")

    vanilla_items = ["Steel", "Plasteel", "ComponentIndustrial", "ComponentSpacer"]
    mvs = vanilla_market_values(game_root, vanilla_items)
    ratios: dict[str, float] = {}
    for rname, (exp_ing, out_def, out_count, work_amount, skill_level) in PRINTER_RECIPE_SPECS.items():
        recipe = recipes[rname]
        require(recipe.find("ingredientValueGetterClass") is None, f"{rname} must use literal counts (no value getter)")
        require(recipe.find("recipeUsers") is None and "ElectricSmelter" not in ET.tostring(recipe, encoding="unicode") and "FabricationBench" not in ET.tostring(recipe, encoding="unicode"), f"{rname} must only be on printer (no recipeUsers)")
        require(float(text_of(recipe, "workAmount")) == work_amount and text_of(recipe, "workSpeedStat") == "GeneralLaborSpeed", f"{rname} workAmount/workSpeedStat mismatch")
        require(float(text_of(recipe, "skillRequirements/Crafting")) == skill_level and recipe.find("skillRequirements") is not None and len(list(recipe.find("skillRequirements"))) == 1, f"{rname} Crafting skill requirement must be {skill_level:g}")
        require(text_of(recipe, "workSkill") == "Crafting" and text_of(recipe, "researchPrerequisite") == PRINTER_RESEARCH, f"{rname} workSkill/researchPrerequisite mismatch")
        items = recipe.findall("ingredients/li")
        actual_ing = {}
        for slot in items:
            defs = [li.text.strip() for li in slot.findall("filter/thingDefs/li")]
            require(len(defs) == 1, f"{rname} each slot must have a single def")
            actual_ing[defs[0]] = float(slot.findtext("count"))
        require(actual_ing == exp_ing, f"{rname} ingredient map mismatch: {actual_ing} != {exp_ing}")
        require(set(actual_ing).issubset({ALLOY_DEF, SC_ALLOY_DEF}), f"{rname} raw materials must be pure Tiangong alloy family only (no vanilla minerals), got {sorted(actual_ing)}")
        fixed = {li.text.strip() for li in recipe.findall("fixedIngredientFilter/thingDefs/li")}
        require(fixed == set(exp_ing), f"{rname} fixedIngredientFilter must cover all slot defs")
        require(child_map(recipe, "products") == {out_def: out_count}, f"{rname} products mismatch")

        input_implied_value = 0.0
        for dname, cnt in exp_ing.items():
            unit_cost = implicit_value_per_alloy if dname == ALLOY_DEF else (implicit_value_per_sc if dname == SC_ALLOY_DEF else mvs[dname])
            input_implied_value += cnt * unit_cost
        output_value = out_count * mvs[out_def]
        ratio = output_value / input_implied_value
        require(ratio < 0.90, f"{rname} output market value {output_value} must stay well below implicit mineral cost {input_implied_value} (ratio {ratio:.3f} >= 0.90) to prevent money-printing arbitrage")
        ratios[rname] = ratio
    return ratios


def validate_listener(thing: ET.Element, root: Path) -> dict[str, object]:
    require(thing.attrib.get("ParentName") == "BuildingBase", "listener ParentName must be BuildingBase")
    require_nontradeable_unminified_thing(thing, "signal listener", True)
    require(text_of(thing, "thingClass") == "TiangongTech.TiangongSignalListenerBuilding", "listener thingClass must be TiangongTech.TiangongSignalListenerBuilding (full namespace)")
    require(parse_pair(text_of(thing, "size"), "listener size") == (1.0, 1.0), "listener must be 1x1 footprint")
    require(text_of(thing, "tickerType") == "Normal", "listener tickerType must be Normal")
    require(int(text_of(thing, "uiOrder")) == 2640 and text_of(thing, "designationCategory") == "Production", "listener uiOrder/category mismatch")
    require(child_map(thing, "costList") == {ALLOY_DEF: 20.0, SC_ALLOY_DEF: 6.0}, "listener costList must be 20 TiangongAlloy + 6 TiangongSuperconductingAlloy")
    stat_bases = thing.find("statBases")
    require(float(text_of(stat_bases, "Beauty")) == 50.0 and float(text_of(stat_bases, "Flammability")) == 0.0 and float(text_of(stat_bases, "WorkToBuild")) == 2600.0, "listener statBases mismatch")
    require(float(text_of(thing, "resourcesFractionWhenDeconstructed")) == EXPECTED_REFUND_FRACTION and int(text_of(thing, "constructionSkillPrerequisite")) == 6, "listener refund/skill mismatch")
    require([li.text.strip() for li in thing.findall("researchPrerequisites/li")] == [LISTENER_RESEARCH], "listener researchPrerequisite mismatch")
    require(thing.find("recipes") is None, "listener must not have <recipes> (non-workbench)")
    by_class = {c.attrib.get("Class"): c for c in thing.findall("comps/li")}
    require(set(by_class) == {"CompProperties_Power", "CompProperties_Flickable", "CompProperties_Stunnable", "CompProperties_Glower"}, f"listener comps mismatch: {sorted(by_class)}")
    require(text_of(by_class["CompProperties_Power"], "compClass") == "CompPowerTrader" and float(text_of(by_class["CompProperties_Power"], "basePowerConsumption")) == 1000.0, "listener must draw 1,000 W via CompPowerTrader")
    require([li.text.strip() for li in by_class["CompProperties_Stunnable"].findall("affectedDamageDefs/li")] == ["EMP"], "listener Stunnable must target EMP")
    require("Breakdownable" not in ET.tostring(thing, encoding="unicode"), "listener must have no Breakdownable comp")
    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (128, 128), "signal listener")


def validate_batch_sc_recipe(recipe: ET.Element, single_recipe: ET.Element) -> None:
    require(recipe.find("ingredientValueGetterClass") is None, "batch SC recipe must use literal counts")
    require(recipe.find("skillRequirements") is None and recipe.find("recipeUsers") is None, "batch SC recipe must have no skill gate or recipeUsers")
    require(text_of(recipe, "researchPrerequisite") == SC_ALLOY_RESEARCH, "batch SC recipe researchPrerequisite must be TiangongSuperconductingAlloyTech")
    items = recipe.findall("ingredients/li")
    require(len(items) == 1 and [li.text.strip() for li in items[0].findall("filter/thingDefs/li")] == [ALLOY_DEF] and float(items[0].findtext("count")) == 25.0, "batch SC must consume 25 TiangongAlloy")
    require([li.text.strip() for li in recipe.findall("fixedIngredientFilter/thingDefs/li")] == [ALLOY_DEF], "batch SC fixed filter must be TiangongAlloy only")
    require(child_map(recipe, "products") == {SC_ALLOY_DEF: 5.0}, "batch SC must produce exactly 5 SC alloy")
    work = float(text_of(recipe, "workAmount"))
    require(text_of(recipe, "workSpeedStat") == "SmeltingSpeed" and work == 4200.0, "batch SC workAmount/SmeltingSpeed mismatch")
    single_in = float(single_recipe.findall("ingredients/li")[0].findtext("count"))
    single_out = float(text_of(single_recipe.find("products"), SC_ALLOY_DEF))
    single_work = float(text_of(single_recipe, "workAmount"))
    require(abs((25.0 / 5.0) - (single_in / single_out)) < 1e-9, "batch SC must keep exact 5:1 material ratio (no material bonus)")
    unit_work_ratio = (work / 5.0) / (single_work / single_out)
    require(0.90 <= unit_work_ratio <= 1.0, f"batch SC unit labor saving must be modest QoL (0.90-1.0), got {unit_work_ratio:.3f}")


def validate_power_guardian(thing: ET.Element, root: Path) -> dict[str, object]:
    require_nontradeable_unminified_thing(thing, "power guardian", True)
    require(text_of(thing, "thingClass") == "TiangongTech.TiangongPowerGuardianBuilding", "power guardian thingClass must be full-namespace TiangongTech.TiangongPowerGuardianBuilding")
    require(parse_pair(text_of(thing, "size"), "guardian size") == (1.0, 1.0), "guardian must be 1x1")
    require(text_of(thing, "passability") == "Standable" and text_of(thing, "designationCategory") == "Power", "guardian passability/category mismatch")
    require(int(text_of(thing, "uiOrder")) == 2027 and text_of(thing, "tickerType") == "Normal", "guardian uiOrder/tickerType mismatch")
    require(text_of(thing, "rotatable") == "false", "guardian rotatable must be false")
    require(child_map(thing, "costList") == {ALLOY_DEF: 20.0}, "guardian costList must be 20 TiangongAlloy")
    stat_bases = thing.find("statBases")
    require(float(text_of(stat_bases, "Beauty")) == 50.0 and float(text_of(stat_bases, "Flammability")) == 0.0 and float(text_of(stat_bases, "WorkToBuild")) == 1600.0, "guardian statBases mismatch")
    require(float(text_of(thing, "resourcesFractionWhenDeconstructed")) == EXPECTED_REFUND_FRACTION and int(text_of(thing, "constructionSkillPrerequisite")) == 4, "guardian refund/skill mismatch")
    require([li.text.strip() for li in thing.findall("researchPrerequisites/li")] == [RING_RESEARCH], "guardian researchPrerequisite must be TiangongSuperconductingRingTech (superconducting ring)")
    by_class = {c.attrib.get("Class"): c for c in thing.findall("comps/li")}
    require(set(by_class) == {"CompProperties_Power"}, f"guardian must only have CompPowerTransmitter comp (uses custom Gizmos, no Flickable), got {sorted(by_class)}")
    require(text_of(by_class["CompProperties_Power"], "compClass") == "CompPowerTransmitter" and text_of(by_class["CompProperties_Power"], "transmitsPower") == "true", "guardian power comp must be CompPowerTransmitter transmitting power")
    require(by_class["CompProperties_Power"].find("basePowerConsumption") is None, "guardian must have no basePowerConsumption (0 W self draw)")
    require(thing.find("recipes") is None, "guardian must not have <recipes>")
    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (128, 128), "power guardian")


def validate_research_and_patch(root: Path, tab: ET.Element, projects: dict[str, ET.Element]) -> None:
    text_of(tab, "label"); text_of(tab, "generalTitle"); text_of(tab, "generalDescription")
    # Vanilla ResearchProjectDef.ConfigErrors rejects researchViewX/researchViewY < 0 (default -1 = unset).
    seen_coords: dict[tuple[float, float], str] = {}
    for pname, pnode in projects.items():
        rx, ry = pnode.find("researchViewX"), pnode.find("researchViewY")
        require(rx is not None and ry is not None and float(rx.text) >= 0 and float(ry.text) >= 0, f"research {pname} researchViewX/Y must be set and >= 0")
        coords = (float(rx.text), float(ry.text))
        require(coords not in seen_coords, f"research {pname} overlaps researchView coordinate {coords} of {seen_coords.get(coords)}")
        seen_coords[coords] = pname
    # Pixel-rectangle non-overlap: 140x50 px buttons must retain >= 30 px horizontal or >= 18 px vertical gap.
    for pname, expected_xy in EXPECTED_RESEARCH_COORDS.items():
        rx = float(text_of(projects[pname], "researchViewX"))
        ry = float(text_of(projects[pname], "researchViewY"))
        require((rx, ry) == expected_xy, f"research {pname} expected grid coordinate {expected_xy}, got {(rx, ry)}")
    names = list(projects)
    px_pos = {n: (float(text_of(projects[n], "researchViewX")) * RESEARCH_PX_PER_X, float(text_of(projects[n], "researchViewY")) * RESEARCH_PX_PER_Y) for n in names}
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            x1, y1 = px_pos[names[i]]
            x2, y2 = px_pos[names[j]]
            h_sep = abs(x1 - x2)
            v_sep = abs(y1 - y2)
            require(h_sep >= 170.0 - 1e-6 or v_sep >= 68.0 - 1e-6, f"research nodes {names[i]} and {names[j]} overlap/touch buttons (pixel dx={h_sep:.1f}, dy={v_sep:.1f}; need dx>=170 or dy>=68)")

    # Intra-tab prerequisite lines must not cross a third node's box/label zone (checked in pixel space).
    def seg_hits_rect(ax, ay, bx, by, cx, cy, hw, hh):
        t0, t1 = 0.0, 1.0
        dx, dy = bx - ax, by - ay
        for p, q in ((-dx, ax - (cx - hw)), (dx, (cx + hw) - ax), (-dy, ay - (cy - hh)), (dy, (cy + hh) - ay)):
            if abs(p) < 1e-12:
                if q < 0:
                    return False
                continue
            r = q / p
            if p < 0:
                if r > t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return False
                if r < t1:
                    t1 = r
        return t0 <= t1

    for pname, pnode in projects.items():
        for prereq_li in pnode.findall("prerequisites/li"):
            prereq_name = (prereq_li.text or "").strip()
            if prereq_name not in projects:
                continue  # cross-tab vanilla prerequisites are laid out by vanilla UI
            ax, ay = px_pos[pname]
            bx, by = px_pos[prereq_name]
            for other in names:
                if other in (pname, prereq_name):
                    continue
                ox, oy = px_pos[other]
                require(not seg_hits_rect(ax, ay, bx, by, ox, oy, 80.0, 32.0), f"prerequisite line {prereq_name} -> {pname} crosses third-party node {other} box/label zone")
    met = projects[METALLURGY_RESEARCH]
    require(float(text_of(met, "baseCost")) == 1200.0, "metallurgy baseCost 1200")
    prereq = met.find("prerequisites")
    require(prereq is None or len(list(prereq)) == 0, "metallurgy research must have no prerequisites (granted at start)")
    require(text_of(met, "tab") == TAB_DEF, "metallurgy tab mismatch")

    bat = projects[BATTERY_RESEARCH]
    require(float(text_of(bat, "baseCost")) == 1600.0, "power research baseCost 1600")
    require([li.text.strip() for li in bat.findall("prerequisites/li")] == ["Electricity", METALLURGY_RESEARCH], "battery research prerequisites must be Electricity and TiangongAlloySmelting")
    require(text_of(bat, "tab") == TAB_DEF, "battery research tab mismatch")
    require(bat.find("requiredResearchBuilding") is None, "battery research must be available at any research bench")
    require(bat.find("tags") is None, "battery research must NOT have starting tags")

    term = projects[TERMINAL_DEF]
    require(float(text_of(term, "baseCost")) == 2400.0, "terminal research baseCost 2400")
    require([li.text.strip() for li in term.findall("prerequisites/li")] == ["MicroelectronicsBasics", METALLURGY_RESEARCH], "terminal research prerequisites")
    require(text_of(term, "requiredResearchBuilding") == "HiTechResearchBench" and text_of(term, "tab") == TAB_DEF, "terminal research building/tab")

    ring_r = projects[RING_RESEARCH]
    require(float(text_of(ring_r, "baseCost")) == EXPECTED_RING_RESEARCH_COST, "superconducting ring research baseCost 1100")
    require([li.text.strip() for li in ring_r.findall("prerequisites/li")] == [BATTERY_RESEARCH], "ring research prerequisites must be TiangongPowerSupplyTech")
    require(text_of(ring_r, "tab") == TAB_DEF, "ring research tab must be TiangongTechTab")
    require(ring_r.find("requiredResearchBuilding") is None, "ring research must be available at any research bench")
    require(ring_r.find("tags") is None, "ring research must NOT have starting tags")

    pr_r = projects[PRINTER_RESEARCH]
    require(float(text_of(pr_r, "baseCost")) == 2600.0 and [li.text.strip() for li in pr_r.findall("prerequisites/li")] == [SC_ALLOY_RESEARCH], "printer research must require TiangongSuperconductingAlloyTech (cost 2600)")
    require(text_of(pr_r, "tab") == TAB_DEF and pr_r.find("requiredResearchBuilding") is None and pr_r.find("tags") is None, "printer research tab/bench/tags mismatch")

    ls_r = projects[LISTENER_RESEARCH]
    require(float(text_of(ls_r, "baseCost")) == 1200.0 and [li.text.strip() for li in ls_r.findall("prerequisites/li")] == [TERMINAL_DEF], "listener research must require TiangongArchiveTerminal (cost 1200)")
    require(text_of(ls_r, "tab") == TAB_DEF and ls_r.find("requiredResearchBuilding") is None and ls_r.find("tags") is None, "listener research tab/bench/tags mismatch")

    sc_r = projects[SC_ALLOY_RESEARCH]
    require(float(text_of(sc_r, "baseCost")) == EXPECTED_SC_ALLOY_RESEARCH_COST, "superconducting alloy research baseCost 1800")
    require([li.text.strip() for li in sc_r.findall("prerequisites/li")] == [TERMINAL_DEF], "superconducting alloy research prerequisite must be TiangongArchiveTerminal (research chain, not power supply)")
    require(text_of(sc_r, "tab") == TAB_DEF and sc_r.find("requiredResearchBuilding") is None and sc_r.find("tags") is None, "superconducting alloy research tab/bench/tags mismatch")

    rec_r = projects[RECONSTRUCTOR_RESEARCH]
    require(float(text_of(rec_r, "baseCost")) == EXPECTED_RECONSTRUCTOR_RESEARCH_COST, "matter reconstructor research baseCost 2400")
    require([li.text.strip() for li in rec_r.findall("prerequisites/li")] == [SC_ALLOY_RESEARCH], "matter reconstructor research prerequisite must be TiangongSuperconductingAlloyTech")
    require(text_of(rec_r, "tab") == TAB_DEF and rec_r.find("requiredResearchBuilding") is None and rec_r.find("tags") is None, "matter reconstructor research tab/bench/tags mismatch")

    patch_root = parse_xml(root / "Patches" / "TiangongResearchBenchFacilities.xml")
    ops = patch_root.findall("Operation")
    require(patch_root.tag == "Patch" and len(ops) == 1 and ops[0].attrib.get("Class") == "PatchOperationAdd", "expected single PatchOperationAdd")
    require(text_of(ops[0], "xpath") == BENCH_PATCH_XPATH and "@Class=" in BENCH_PATCH_XPATH, "patch xpath mismatch")
    require([li.text.strip() for li in ops[0].findall("value/li")] == [TERMINAL_DEF], "patch must only add terminal facility")


def validate(root: Path, game_root: Path) -> dict[str, object]:
    require(root.is_dir(), f"mod root does not exist: {root}")
    about = parse_xml(root / "About" / "About.xml")
    name, author, package_id, mod_version = text_of(about, "name"), text_of(about, "author"), text_of(about, "packageId"), text_of(about, "modVersion")
    require(name == MOD_NAME and author == AUTHOR and package_id == PACKAGE_ID and mod_version == MOD_VERSION, f"About metadata mismatch: {name} {author} {package_id} {mod_version}")
    require([(li.text or "").strip() for li in about.findall("supportedVersions/li")] == ["1.7"], "supportedVersions must be ['1.7']")
    desc = text_of(about, "description")
    # About descriptions only cover core concept, closed-loop economy, research tab, difficulty and dependencies
    # (never individual building names or stats, so adding new modules does not require editing About).
    require(200 <= len(desc) <= 800, f"About English description should be concise and concept-only (200-800 chars), got {len(desc)}")
    for needle in ("closed-loop", "Tiangong Alloy", "research tab", "difficulty", "no external mod or DLC", "RimWorld 1.7", PACKAGE_ID):
        require(needle.lower() in desc.lower(), f"About English description missing {needle!r}")

    # Store-page copy lives outside the Mod source folder under docs/workshop/ alongside the
    # workshop icons and overview banner. Checked in the dev checkout only, never shipped in the mod.
    if (root / "Source").is_dir():
        ws_dir = root.parent / "docs" / "workshop"

        # Separate standalone CN About intro version (About.xml carries EN name and EN description).
        cn_about_path = ws_dir / "About_Description_CN.txt"
        require(cn_about_path.is_file(), "docs/workshop/About_Description_CN.txt missing")
        if cn_about_path.is_file():
            cn_desc = cn_about_path.read_text(encoding="utf-8")
            require(100 <= len(cn_desc) <= 600, f"Chinese About_Description_CN.txt should be concise and concept-only (100-600 chars), got {len(cn_desc)}")
            for cn_needle in ("纯闭环", "天宫合金", "天宫科技", "难度", "无外部或 DLC 依赖", "RimWorld 1.7", PACKAGE_ID):
                require(cn_needle in cn_desc, f"Chinese About_Description_CN.txt missing {cn_needle!r}")

        ov_path = ws_dir / "Modules_Overview.png"
        require(ov_path.is_file(), "docs/workshop/Modules_Overview.png missing")
        if ov_path.is_file():
            with Image.open(ov_path) as ov_img:
                require(ov_img.size == (1920, 1080), f"Modules_Overview.png must be 1920x1080 (5x2 grid 16:9 layout), got {ov_img.size}")
        # Separate CN and EN Workshop bbcode files. Steam Workshop's 8,000 limit is measured in BYTES (UTF-8:
        # one Chinese char = 3 bytes), NOT Unicode code points. Enforce <= 7,800 UTF-8 bytes with CRLF endings.
        ov_banner_url = "https://raw.githubusercontent.com/muo123/TiangongTech/main/docs/workshop/Modules_Overview.png"
        for icon_name in ("TiangongAlloy", "TiangongPowerSupply", "TiangongSuperconductingRing", "TiangongPowerGuardian"):
            require((ws_dir / "icons" / f"{icon_name}.png").is_file(), f"docs/workshop icon missing: {icon_name}.png")
        for fname, needles, forbidden in (
            (
                "SteamWorkshop_Description_CN.bbcode.txt",
                ("天宫科技", "天宫合金", mod_version, PACKAGE_ID, "天宫聚能核心", "精炼天宫超导合金", "批量熔炼天宫合金", "单阈值"),
                ("恢复阈值", "熔炼天宫超导合金", "不可回炉成普通金属", "熔炉、电源、"),
            ),
            (
                "SteamWorkshop_Description_EN.bbcode.txt",
                ("Tiangong Tech", "Tiangong Alloy", mod_version, PACKAGE_ID, "Tiangong power core", "Power Core", "batch smelt tiangong alloy"),
                ("recovery threshold", "Power Supply"),
            ),
        ):
            bb_path = ws_dir / fname
            require(bb_path.is_file(), f"docs/workshop/{fname} missing")
            if bb_path.is_file():
                bb = bb_path.read_text(encoding="utf-8")
                crlf_utf8_bytes = len(bb.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))
                require(crlf_utf8_bytes <= 7800, f"{fname} is {crlf_utf8_bytes} UTF-8 bytes (CRLF), must stay <= 7,800 bytes (Steam limit is 8,000 bytes)")
                require(bb.count("[img]") == 1 and bb.count("[/img]") == 1 and ov_banner_url in bb, f"{fname} must embed exactly one Modules_Overview.png banner via GitHub Raw URL")
                require(bb.count("[list]") == bb.count("[/list]") and bb.count("[b]") == bb.count("[/b]") and bb.count("[h2]") == bb.count("[/h2]"), f"{fname} BBCode tags must be balanced")
                for needle in needles:
                    require(needle in bb, f"{fname} missing {needle!r}")
                for bad in forbidden:
                    require(bad not in bb, f"{fname} contains stale text {bad!r}")

    with Image.open(root / "About" / "Preview.png") as p:
        require(p.format == "PNG" and p.size == (1234, 500) and p.mode == "RGB", "Preview must be 1234x500 RGB")
    with Image.open(root / "About" / "ModIcon.png") as m:
        require(m.format == "PNG" and m.size == (256, 256) and m.mode == "RGBA", "ModIcon must be 256x256 RGBA")

    pub_id_file = root / "About" / "PublishedFileId.txt"
    base_res_xml = (root / "Defs" / "ResearchProjectDefs" / "TiangongResearch.xml").read_text(encoding="utf-8")
    require("power supply" not in base_res_xml.lower(), "Base research XML must not contain legacy 'power supply' letter/rules text (use power core)")
    require(pub_id_file.is_file() and pub_id_file.read_bytes() == b"3866459846", "About/PublishedFileId.txt must exist and be exact 10-byte ASCII 3866459846 (tracked Workshop item ID)")
    things, recipes, tabs, projects, workgivers = {}, {}, {}, {}, {}
    for xml_file in sorted((root / "Defs").rglob("*.xml")):
        doc = parse_xml(xml_file)
        require(doc.tag == "Defs", f"{xml_file} root must be Defs")
        for node in doc:
            dn = text_of(node, "defName")
            target = {"ThingDef": things, "RecipeDef": recipes, "ResearchTabDef": tabs, "ResearchProjectDef": projects, "WorkGiverDef": workgivers}.get(node.tag)
            require(target is not None and dn not in target, f"unexpected or duplicate {node.tag} {dn}")
            target[dn] = node

    require(set(things) == {DEF_NAME, ALLOY_DEF, TERMINAL_DEF, FURNACE_DEF, RING_DEF, SC_ALLOY_DEF, RECONSTRUCTOR_DEF, PRINTER_DEF, LISTENER_DEF, GUARDIAN_DEF}, f"ThingDefs mismatch: {sorted(things)}")
    require(set(recipes) == {RECIPE_DEF, BATCH_ALLOY_RECIPE, DESTROY_RECIPE_DEF, SC_ALLOY_RECIPE, RECLAIM_SC_RECIPE, BATCH_SC_RECIPE, *RECONSTRUCTOR_RECIPE_ORDER, *PRINTER_RECIPES} and set(tabs) == {TAB_DEF} and set(projects) == {METALLURGY_RESEARCH, TERMINAL_DEF, BATTERY_RESEARCH, RING_RESEARCH, SC_ALLOY_RESEARCH, RECONSTRUCTOR_RESEARCH, PRINTER_RESEARCH, LISTENER_RESEARCH}, "non-ThingDef sets mismatch")
    require(set(workgivers) == {"DoBillsTiangongAlloyFurnace", RECONSTRUCTOR_WG, PRINTER_WG}, f"WorkGiverDefs mismatch: {sorted(workgivers)}")
    for wg_name, expected_bench in (("DoBillsTiangongAlloyFurnace", FURNACE_DEF), (RECONSTRUCTOR_WG, RECONSTRUCTOR_DEF), (PRINTER_WG, PRINTER_DEF)):
        wg = workgivers[wg_name]
        require(text_of(wg, "giverClass") == "WorkGiver_DoBill" and text_of(wg, "workType") == "Crafting", f"{wg_name} must be WorkGiver_DoBill with Crafting workType")
        require([li.text.strip() for li in wg.findall("fixedBillGiverDefs/li")] == [expected_bench], f"{wg_name} fixedBillGiverDefs must list only {expected_bench}")
        require(text_of(wg.find("requiredCapacities"), "li") == "Manipulation", f"{wg_name} requires Manipulation")

    # HARD RULE: every Building_WorkTable with <recipes> must appear in some WorkGiverDef's <fixedBillGiverDefs>
    # (prevents the "Can't find a WorkGiver for a BillGiver" / nobody-can-use-the-worktable failure).
    fixed_bill_givers: set[str] = set()
    for wg_name, wg_node in workgivers.items():
        gc = text_of(wg_node, "giverClass")
        if gc in ("WorkGiver_DoBill", "RimWorld.WorkGiver_DoBill"):
            for li in wg_node.findall("fixedBillGiverDefs/li"):
                if (li.text or "").strip():
                    fixed_bill_givers.add((li.text or "").strip())
    worktables_with_recipes = [
        name for name, node in things.items()
        if (node.findtext("thingClass") or "").strip() == "Building_WorkTable"
        and node.find("recipes") is not None and len(node.findall("recipes/li")) > 0
    ]
    require(sorted(worktables_with_recipes) == sorted([FURNACE_DEF, RECONSTRUCTOR_DEF, PRINTER_DEF]), f"expected furnace, reconstructor and printer worktables with recipes, got {worktables_with_recipes}")
    for wb_name in worktables_with_recipes:
        require(wb_name in fixed_bill_givers, f"Building_WorkTable {wb_name} has <recipes> but is NOT listed in any WorkGiverDef fixedBillGiverDefs")

    battery_tex = validate_battery(things[DEF_NAME], root)
    ring_tex = validate_ring(things[RING_DEF], root)
    for tname, tnode in things.items():
        require_clean_prose(text_of(tnode, "description"), f"XML ThingDef {tname} description")
    for rname, rnode in recipes.items():
        require_clean_prose(text_of(rnode, "description"), f"XML RecipeDef {rname} description")
    alloy_tex = validate_alloy(things[ALLOY_DEF], root)
    sc_alloy_tex = validate_alloy(things[SC_ALLOY_DEF], root)
    validate_recipe(recipes[RECIPE_DEF])
    validate_batch_alloy_recipe(recipes[BATCH_ALLOY_RECIPE], recipes[RECIPE_DEF])
    validate_destroy_recipe(recipes[DESTROY_RECIPE_DEF])
    validate_superconducting_recipe(recipes[SC_ALLOY_RECIPE])
    validate_reclaim_recipe(recipes[RECLAIM_SC_RECIPE], recipes[SC_ALLOY_RECIPE])
    validate_batch_sc_recipe(recipes[BATCH_SC_RECIPE], recipes[SC_ALLOY_RECIPE])
    terminal_tex = validate_terminal(things[TERMINAL_DEF], root)
    furnace_tex = validate_furnace(things[FURNACE_DEF], root)
    reconstructor_tex = validate_reconstructor(things[RECONSTRUCTOR_DEF], root)
    recon_efficiencies = validate_reconstructor_recipes(recipes, game_root)
    printer_tex = validate_printer(things[PRINTER_DEF], root, game_root)
    printer_ratios = validate_printer_recipes(recipes, game_root, recipes[RECIPE_DEF], recipes[SC_ALLOY_RECIPE])
    listener_tex = validate_listener(things[LISTENER_DEF], root)
    guardian_tex = validate_power_guardian(things[GUARDIAN_DEF], root)
    validate_research_and_patch(root, tabs[TAB_DEF], projects)
    loc_counts = validate_localisation(root)

    # Source code consistency: TunedThingDefNames covers all five Tiangong-cost buildings.
    src = root / "Source" / "TiangongTech"
    if src.is_dir():
        tuner_code = (src / "TiangongDefTuner.cs").read_text(encoding="utf-8")
        for bname in (DEF_NAME, RING_DEF, TERMINAL_DEF, FURNACE_DEF, RECONSTRUCTOR_DEF, PRINTER_DEF, LISTENER_DEF, GUARDIAN_DEF):
            require(f'"{bname}"' in tuner_code, f"TiangongDefTuner.cs missing {bname} in TunedThingDefNames")
        mod_code = (src / "TiangongMod.cs").read_text(encoding="utf-8")
        require("DrawCostTable" not in mod_code and "BuildingDisplayOrder" not in mod_code, "Mod settings window must NOT list per-building material cost tables (user preference: percentage summary and sliders only)")
        require('listing.Label("Tiangong_Settings.ApplyNote"' not in mod_code, "Mod settings body must show one concise Intro plus short hints, while detailed ApplyNote stays in hover tooltips only")
        require('listing.Label("Tiangong_Settings.Intro"' in mod_code and '"Tiangong_Settings.LockedHint"' in mod_code and '"Tiangong_Settings.Custom.Hint"' in mod_code, "Mod settings body must keep concise guidance hints for players")
        require("PresetMeta" not in mod_code, "Preset rows must show clean labels with meta values in hover tooltips, not a duplicated right-hand column")
        require('"TiangongPowerConduit"' not in (src / "TiangongDefTuner.cs").read_text(encoding="utf-8"), "TiangongPowerConduit must NOT be in TiangongDefTuner (fixed 1-alloy per-tile cost)")
        require((src / "TiangongAlloyValueGetter.cs").is_file(), "TiangongAlloyValueGetter.cs missing")
        ga_path = root / "Tools" / "generate_assets.py"
        if ga_path.is_file():
            ga_src = ga_path.read_text(encoding="utf-8")
            require("矿物价值 30" not in ga_src and "天宫欠压保护器" in ga_src and "make_preview(" not in ga_src, "generate_assets.py must use real SC recipe ratio, include Guardian card and have no stale dead make_preview")
        vg_src = (src / "TiangongAlloyValueGetter.cs").read_text(encoding="utf-8")
        require("AlloyBatchRatioLine" in vg_src and "AlloyRatioLine" in vg_src, "TiangongAlloyValueGetter must switch ExtraDescriptionLine between batch and single ratio lines")
        require(not (src / "TiangongSuperconductingAlloyValueGetter.cs").exists(), "obsolete TiangongSuperconductingAlloyValueGetter.cs must be removed now that recipe uses literal alloy counts")
        ring_src_path = src / "TiangongSuperconductingRingBuilding.cs"
        require(ring_src_path.is_file(), "TiangongSuperconductingRingBuilding.cs missing")
        ring_src_raw = ring_src_path.read_text(encoding="utf-8")
        ring_src = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", ring_src_raw, flags=re.S))
        require("class TiangongSuperconductingRingBuilding : Building" in ring_src, "ring building class must inherit plain Building, not Building_Battery")
        require("Graphics.DrawMesh" in ring_src and "BuildArcMesh" in ring_src, "ring building class must draw custom rotating ring charge animation via Graphics.DrawMesh")
        require("PostApplyDamage" not in ring_src and "Building_Battery" not in ring_src, "ring building class code must not reference Building_Battery or flame-wick PostApplyDamage logic")
        require("smoothedFlowWatts" in ring_src and "GetInspectString" in ring_src, "ring class must render outer charge/discharge flow halo and inspect flow line")
        listener_src_path = src / "TiangongSignalListenerBuilding.cs"
        require(listener_src_path.is_file(), "TiangongSignalListenerBuilding.cs missing")
        listener_src = listener_src_path.read_text(encoding="utf-8")
        require("class TiangongSignalListenerBuilding : Building" in listener_src and "Scribe_Values" in listener_src and "power.PowerOn" in listener_src and "GetInspectString" in listener_src, "listener building class must inherit Building, persist progress, check PowerOn and show inspect progress")
        for cs_file in src.glob("*.cs"):
            require("Harmony" not in cs_file.read_text(encoding="utf-8"), f"{cs_file.name} must not use Harmony")
        guardian_src = (src / "TiangongPowerGuardianBuilding.cs").read_text(encoding="utf-8")
        require("yield return thresholdGizmo;" in guardian_src, "Guardian must yield the cached TiangongGuardianThresholdGizmo fuel-bar widget in GetGizmos")
        require("InspectThresholds" not in guardian_src and "base.GetInspectString()" not in guardian_src, "Guardian GetInspectString must skip duplicate vanilla CompPowerTransmitter summary and duplicate fuel-bar threshold numbers")
        require("ReconnectPresets" not in guardian_src and "CurrentReconnectPercent" not in guardian_src, "Guardian must use a single user-facing cutoff threshold per tier, not separate restore presets")
        require("protected override void Tick()" in guardian_src and "void TickRare()" not in guardian_src, "Guardian has tickerType Normal so engine ONLY calls Tick() (never TickRare); auto cut must run from overridden Tick()")
        require("ApplyCutoffRuleImmediately();" in guardian_src and "pct >= CurrentCutoffPercent" in guardian_src, "Switching threshold tier or entering Auto must immediately reconnect when charge >= new cutoff (no hysteresis stranding on manual tier change)")
        gizmo_path = src / "TiangongGuardianThresholdGizmo.cs"
        require(gizmo_path.is_file(), "TiangongGuardianThresholdGizmo.cs missing")
        gizmo_src = gizmo_path.read_text(encoding="utf-8")
        require("[StaticConstructorOnStartup]" in gizmo_src, "TiangongGuardianThresholdGizmo must have [StaticConstructorOnStartup] for static Texture2D fields")
        require("public sealed class TiangongGuardianThresholdGizmo : Gizmo" in gizmo_src and "guardian.CurrentCutoffPercent / 100f" in gizmo_src and "NearestPresetFromFraction" in gizmo_src, "Threshold fuel gauge must draw marker at real cutoff fraction and snap to nearest preset position")
        require("TransmittedPowerNetAt" in guardian_src and "lastObservedChargePercent" in guardian_src, "Guardian must sample adjacent power nets via Map.powerNetGrid.TransmittedPowerNetAt so battery charge remains readable while its own switch is open (PowerComp.PowerNet is null when open)")

    runtime_files = []
    for item in root.rglob("*"):
        if not item.is_file():
            continue
        rel = item.relative_to(root)
        # Ignore RimWorld's own auto-generated root-level asset cache files (Assets.zip*),
        # which the game creates inside Mods/<mod> on launch when the user has the game open.
        if rel.name.startswith("Assets.zip"):
            continue
        if rel.parts[0] in {"Tools", "Source"}:
            continue
        runtime_files.append(item)
    require(not any(i.suffix.lower() in {".exe", ".cs", ".pdb"} for i in runtime_files), "no exe/cs/pdb in runtime")
    dlls = [i for i in runtime_files if i.suffix.lower() == ".dll"]
    require(len(dlls) == 1 and dlls[0].relative_to(root).as_posix() == EXPECTED_ASSEMBLY, f"single expected DLL required at {EXPECTED_ASSEMBLY} (old TiangongTech.dll must be removed)")
    # Assembly name embedded in csproj must match the DLL filename.
    csproj_path = src / "TiangongTech.csproj" if src.is_dir() else None
    if csproj_path is not None and csproj_path.is_file():
        csproj_text = csproj_path.read_text(encoding="utf-8")
        require("<AssemblyName>TiangongTech</AssemblyName>" in csproj_text, "csproj AssemblyName must be TiangongTech")
        require(f"<Version>{MOD_VERSION}</Version>" in csproj_text and f"<AssemblyVersion>{MOD_VERSION}.0</AssemblyVersion>" in csproj_text, f"csproj Version/AssemblyVersion must match About/validator MOD_VERSION {MOD_VERSION}")
    require({i.relative_to(root).parts[0] for i in runtime_files} == {"About", "Defs", "Languages", "Textures", "Assemblies", "Patches"}, "unexpected top-level runtime dirs")

    installed = (game_root / "Version.txt").read_text(encoding="utf-8-sig").strip()
    require(installed.startswith("1.7"), f"game version 1.7 required, got {installed}")
    official_names = official_definition_names(game_root)
    our_defnames = set(things) | set(recipes) | set(tabs) | set(projects) | set(workgivers)
    require(all(dn not in official_names for dn in our_defnames), "defName collision with official definitions")
    for tname, tnode in things.items():
        for rli in tnode.findall("recipes/li"):
            rref = (rli.text or "").strip()
            require(rref in recipes or rref in official_names, f"ThingDef {tname} references unknown recipe {rref}")

    vanilla_refs = {
        "Steel", "Plasteel", "Uranium", "Silver", "Gold", "Jade", "SmeltingSpeed", "Smelt", "Recipe_Smelt", "Metal_Drop",
        "BuildingDestroyed_Metal_Medium", "Production", "Power", "Manufactured", "BuildingsProduction", "ResearchSpeedFactor",
        "Electricity", "Machining", "MicroelectronicsBasics", "MultiAnalyzer", "HiTechResearchBench", "Crafting", "Manipulation",
        "EMP", "ComponentIndustrial", "ComponentSpacer", "GeneralLaborSpeed", "FabricationBench",
    }
    missing = sorted(vanilla_refs - official_names)
    require(not missing, f"missing vanilla references: {missing}")

    # Vanilla ElectricSmelter recipes must NOT be patched by us.
    patch_files = list((root / "Patches").rglob("*.xml"))
    for pf in patch_files:
        require("ElectricSmelter" not in pf.read_text(encoding="utf-8") and "FabricationBench" not in pf.read_text(encoding="utf-8"), f"{pf.name} must not patch ElectricSmelter or FabricationBench")

    bench = core_thing(game_root / "Data", "Core/Defs/ThingDefs_Buildings/Buildings_Production.xml", "HiTechResearchBench")
    fac_lists = [li.find("linkableFacilities") for li in bench.findall("comps/li") if li.attrib.get("Class") == "CompProperties_AffectedByFacilities"]
    require(len(fac_lists) == 1 and [li.text.strip() for li in fac_lists[0].findall("li")] == ["MultiAnalyzer"], "vanilla HiTechResearchBench facility list changed unexpectedly")

    return {
        "name": name, "modVersion": mod_version, "packageId": package_id, "installedGame": installed,
        "closedLoop": "TiangongAlloy costs (power 30, ring 30, terminal 40, furnace 10) + dual-alloy reconstructor (40 alloy + 10 SC alloy); both alloys untradeable, value 0",
        "superconductingAlloy": f"{SC_ALLOY_DEF} (value 0, stack 75, torus coil icon), recipe {SC_ALLOY_RECIPE}: pure 10 TiangongAlloy -> 2 SC alloy literal counts (work 1800), research {SC_ALLOY_RESEARCH} (prereq {TERMINAL_DEF}, cost {EXPECTED_SC_ALLOY_RESEARCH_COST:g}, compact coords)",
        "componentPrinter": f"{PRINTER_DEF} 5x2 (matches vanilla FabricationBench), 2,000 W, outputs cost ratio vs implicit mineral cost {printer_ratios}",
        "gridSafetyAndMatterBatch": "TiangongPowerGuardian 1x1 auto low-battery load-shedding switch (custom TransmitsPowerNow, single-threshold presets 20%, 30%, 45%, manual override modes, 20 alloy, Ring research) + Make_TiangongSuperconductingAlloyBatch (25 alloy -> 5 SC, work 4200, exact 5:1 ratio)",
        "signalListener": f"{LISTENER_DEF} 1x1, 1,000 W continuous (switchable), lore letters + modest research progress on powered ticks, research {LISTENER_RESEARCH} (cost 1200)",
        "matterReconstructor": f"{RECONSTRUCTOR_DEF} 2x2 Building_WorkTable, CompPowerTrader {EXPECTED_RECONSTRUCTOR_POWER:g} W + Flickable + Stunnable(EMP), 12 fixed mineral conversions (eff min {min(recon_efficiencies.values()):.4f}, max {max(recon_efficiencies.values()):.4f}, round-trip <0.85), WorkGiver {RECONSTRUCTOR_WG}, research {RECONSTRUCTOR_RESEARCH} ({EXPECTED_RECONSTRUCTOR_RESEARCH_COST:g})",
        "superconductingRing": f"2x2 CompProperties_Battery + CompPowerBattery ({EXPECTED_RING_CAPACITY:g} Wd, eff {EXPECTED_RING_EFFICIENCY}, shortCircuitInRain=false, Building subclass w/ rotating ring charge arc no-explosion, Beauty 50), research {RING_RESEARCH} (prereq {BATTERY_RESEARCH}, cost {EXPECTED_RING_RESEARCH_COST:g})",
        "workGiverCoverage": f"{len(worktables_with_recipes)} Building_WorkTable(s) with recipes covered by WorkGiver fixedBillGiverDefs",
        "alloyRecipe": "6 minerals by market value (target value 18 -> 2 alloy, plus batch target 90 -> 10 alloy at 5400 work), only on TiangongAlloyFurnace, NOT ElectricSmelter",
        "startingSetup": "TiangongAlloySmelting auto-completed + 1 free TiangongAlloyFurnace spawned near PlayerStartSpot (saved flags)",
        "facilityLink": "HiTechResearchBench linkableFacilities += TiangongArchiveTerminal",
        "localisation": loc_counts, "assembly": EXPECTED_ASSEMBLY,
        "collisionCheck": f"{len(our_defnames)} mod defNames & {len(vanilla_refs)} vanilla refs checked vs {len(official_names)} official",
        "beauty": f"TiangongPowerSupply Beauty = {EXPECTED_BEAUTY:g} (vanilla Battery=-15, small sculpture base=50)",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--game", default=r"D:\Steam\steamapps\common\RimWorld")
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
