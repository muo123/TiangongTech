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
RECIPE_DEF = "Make_TiangongAlloy"
DESTROY_RECIPE_DEF = "Destroy_TiangongAlloy"
TAB_DEF = "TiangongTechTab"
METALLURGY_RESEARCH = "TiangongAlloySmelting"
BATTERY_RESEARCH = "TiangongPowerSupplyTech"
MOD_NAME = "Tiangong Tech"
PACKAGE_ID = "muo.tiangong.tech"
AUTHOR = "muo"
MOD_VERSION = "1.4.0"
EXPECTED_POWER_WATTS = 4000.0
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
BENCH_PATCH_XPATH = '/Defs/ThingDef[defName="HiTechResearchBench"]/comps/li[@Class="CompProperties_AffectedByFacilities"]/linkableFacilities'

SETTINGS_KEYS = {
    "Tiangong_Settings.Category", "Tiangong_Settings.Title", "Tiangong_Settings.Intro",
    "Tiangong_Settings.ColonyLocked", "Tiangong_Settings.GlobalHeader", "Tiangong_Settings.PresetHeader",
    "Tiangong_Settings.Preset.Easy", "Tiangong_Settings.Preset.Easy.Tooltip", "Tiangong_Settings.Preset.Standard",
    "Tiangong_Settings.Preset.Standard.Tooltip", "Tiangong_Settings.Preset.Hardcore", "Tiangong_Settings.Preset.Hardcore.Tooltip",
    "Tiangong_Settings.Preset.Custom", "Tiangong_Settings.Preset.Custom.Tooltip", "Tiangong_Settings.Custom.Header",
    "Tiangong_Settings.Custom.Material", "Tiangong_Settings.Custom.Refund", "Tiangong_Settings.CurrentSummary",
    "Tiangong_Settings.RefundNone", "Tiangong_Settings.ApplyNote", "Tiangong_Settings.Reset",
    "Tiangong_Settings.LockedPanelHeader", "Tiangong_Settings.PresetMeta", "Tiangong_Settings.PresetMetaCustom",
    "Tiangong_Settings.ColTableName", "Tiangong_Settings.ColTableCost", "Tiangong_Settings.ColTableRefund",
    "Tiangong_Settings.LockedPreviewHeader", "Tiangong_Settings.GlobalPreviewHeader", "Tiangong_Settings.ResetTooltip",
}
RECIPE_KEYED_KEYS = {"Tiangong_Recipe.AlloyBillSummary", "Tiangong_Recipe.AlloyRatioLine"}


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

        # Vanilla-style prose: item and recipe descriptions use lore/appearance prose, not meta tradeability flags or numeric values.
        for prefix, loc in ((DEF_NAME, battery_loc), (ALLOY_DEF, alloy_loc), (TERMINAL_DEF, terminal_loc), (FURNACE_DEF, furnace_loc), (RING_DEF, ring_loc)):
            desc = text_of(loc, prefix + ".description")
            require_clean_prose(desc, f"{language} {prefix}.description")
        recipe_file_loc = parse_xml(def_root / "RecipeDef" / "TiangongRecipes.xml")
        for rkey in (RECIPE_DEF, DESTROY_RECIPE_DEF):
            require_clean_prose(text_of(recipe_file_loc, f"{rkey}.description"), f"{language} {rkey} description")

        if language == "ChineseSimplified":
            require(text_of(alloy_loc, f"{ALLOY_DEF}.label") == "天宫合金", "Chinese alloy label")
            require(text_of(ring_loc, f"{RING_DEF}.label") == "天宫超导储能环", "Chinese superconducting ring label")

        recipe_expected_tags = {f"{rk}{sfx}" for rk in (RECIPE_DEF, DESTROY_RECIPE_DEF) for sfx in (".label", ".description", ".jobString")}
        parse_language_file(def_root / "RecipeDef" / "TiangongRecipes.xml", recipe_expected_tags, f"{language} recipe")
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
            },
            f"{language} ResearchProjectDef",
        )
        if language == "ChineseSimplified":
            require(text_of(research_loc, f"{RING_RESEARCH}.label") == "天宫超导储能环", "Chinese ring research label must match building label")
        parse_language_file(def_root / "ResearchTabDef" / "TiangongResearch.xml", {f"{TAB_DEF}.label", f"{TAB_DEF}.generalTitle", f"{TAB_DEF}.generalDescription"}, f"{language} ResearchTabDef")

        parse_language_file(
            def_root / "WorkGiverDef" / "TiangongWorkGivers.xml",
            {"DoBillsTiangongAlloyFurnace.label", "DoBillsTiangongAlloyFurnace.verb", "DoBillsTiangongAlloyFurnace.gerund"},
            f"{language} WorkGiverDef",
        )
        settings_root = parse_xml(root / "Languages" / language / "Keyed" / "Tiangong_Settings.xml")
        require({c.tag for c in settings_root} == SETTINGS_KEYS and len(settings_root) == len(SETTINGS_KEYS), f"{language} settings keys mismatch")
        recipe_keyed = parse_xml(root / "Languages" / language / "Keyed" / "Tiangong_Recipe.xml")
        require({c.tag for c in recipe_keyed} == RECIPE_KEYED_KEYS and len(recipe_keyed) == len(RECIPE_KEYED_KEYS), f"{language} recipe keyed keys mismatch")
        for node in list(settings_root) + list(recipe_keyed):
            require((node.text or "").strip() != "", f"{language} empty Keyed text: {node.tag}")

        allowed_prefixes = {DEF_NAME, ALLOY_DEF, TERMINAL_DEF, FURNACE_DEF, RING_DEF}
        for thing_file in (def_root / "ThingDef").glob("*.xml"):
            for child in parse_xml(thing_file):
                prefix = child.tag.split(".")[0]
                require(prefix in allowed_prefixes, f"{language}: orphan ThingDef localisation key {child.tag}")

        counts[language] = {"thingKeys": 10, "settingsKeys": len(SETTINGS_KEYS), "recipeKeyedKeys": len(RECIPE_KEYED_KEYS)}
    return counts


def validate_battery(thing: ET.Element, root: Path) -> dict[str, object]:
    require(thing.attrib.get("ParentName") == "BuildingBase", "battery ParentName")
    text_of(thing, "description")
    require_nontradeable_unminified_thing(thing, "battery", True)
    require(text_of(thing, "thingClass") == "Building", "battery thingClass")
    require(text_of(thing, "designationCategory") == "Power", "battery category")
    require(text_of(thing, "tickerType") == "Normal", "battery ticker")
    require(parse_pair(text_of(thing, "size"), "battery size") == (1.0, 1.0), "battery 1x1")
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
    require(text_of(comp_power, "compClass") == "CompPowerPlant" and float(text_of(comp_power, "basePowerConsumption")) == -EXPECTED_POWER_WATTS, "power supply CompPowerPlant -4000 mismatch")
    stun = by_class["CompProperties_Stunnable"]
    require([li.text.strip() for li in stun.findall("affectedDamageDefs/li")] == ["EMP"], "power supply Stunnable must be vulnerable to EMP")
    tex = text_of(thing.find("graphicData"), "texPath")
    return check_rgba_texture(root / "Textures" / (tex + ".png"), (128, 128), "battery")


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
    require([li.text.strip() for li in thing.findall("recipes/li")] == [RECIPE_DEF, DESTROY_RECIPE_DEF], "furnace must own Make_TiangongAlloy and Destroy_TiangongAlloy recipes")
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
    for needle in ("closed-loop", "untradeable", "Tiangong Alloy Furnace", "10 Tiangong Alloy", "30 Tiangong Alloy", "40 Tiangong Alloy", "1,600", "2 Plasteel", "10 Steel", "3 Uranium", "18 Silver", "2 Gold", "4 Jade", "Starting package", "4,000 W", "2,000 Wd", "Tiangong Superconducting Ring", "clockwise", "Hi-tech research bench", "Easy", "Standard", "Hardcore", "Custom", "C#", "patch", "no external mod or DLC", "RimWorld 1.7", PACKAGE_ID):
        require(needle in desc, f"About English description missing {needle!r}")

    # Store-page copy lives outside the Mod source folder under docs/workshop/ alongside the
    # workshop icons and overview banner. Checked in the dev checkout only, never shipped in the mod.
    if (root / "Source").is_dir():
        ws_dir = root.parent / "docs" / "workshop"

        # Separate standalone CN About intro version (About.xml carries EN name and EN description).
        cn_about_path = ws_dir / "About_Description_CN.txt"
        require(cn_about_path.is_file(), "docs/workshop/About_Description_CN.txt missing")
        if cn_about_path.is_file():
            cn_desc = cn_about_path.read_text(encoding="utf-8")
            for cn_needle in ("纯闭环", "不可交易", "天宫合金熔炉", "10 天宫合金", "30 天宫合金", "40 天宫合金", "1,600", "2 玻璃钢", "10 钢铁", "3 铀", "18 白银", "2 黄金", "4 翡翠", "开局自带", "4,000 W", "2,000 Wd", "天宫超导储能环", "高级研究台", "轻松", "标准", "硬核", "自定义", "C# 程序集", "补丁", "无外部或 DLC 依赖", "RimWorld 1.7", PACKAGE_ID):
                require(cn_needle in cn_desc, f"Chinese About_Description_CN.txt missing {cn_needle!r}")

        # CN and EN Workshop bbcode pair in docs/workshop/.
        for fname, needles in (
            ("SteamWorkshop_Description_CN.bbcode.txt", ("天宫科技", "天宫合金", "4,000 W", "2,000 Wd", "顺时针", "1.4.0", "muo.tiangong.tech")),
            ("SteamWorkshop_Description_EN.bbcode.txt", ("Tiangong Tech", "Tiangong Alloy", "4,000 W", "2,000 Wd", "95%", "clockwise", "1.4.0", "muo.tiangong.tech")),
        ):
            bb_path = ws_dir / fname
            require(bb_path.is_file(), f"docs/workshop/{fname} missing")
            if bb_path.is_file():
                bb = bb_path.read_text(encoding="utf-8")
                require(bb.count("[img]") == 5 and bb.count("[/img]") == 5, f"{fname} must contain 5 balanced [img] tags")
                require(bb.count("[list]") == bb.count("[/list]") and bb.count("[b]") == bb.count("[/b]"), f"{fname} BBCode tags must be balanced")
                for needle in needles:
                    require(needle in bb, f"{fname} missing {needle!r}")

    with Image.open(root / "About" / "Preview.png") as p:
        require(p.format == "PNG" and p.size == (1234, 500) and p.mode == "RGB", "Preview must be 1234x500 RGB")
    with Image.open(root / "About" / "ModIcon.png") as m:
        require(m.format == "PNG" and m.size == (256, 256) and m.mode == "RGBA", "ModIcon must be 256x256 RGBA")

    things, recipes, tabs, projects, workgivers = {}, {}, {}, {}, {}
    for xml_file in sorted((root / "Defs").rglob("*.xml")):
        doc = parse_xml(xml_file)
        require(doc.tag == "Defs", f"{xml_file} root must be Defs")
        for node in doc:
            dn = text_of(node, "defName")
            target = {"ThingDef": things, "RecipeDef": recipes, "ResearchTabDef": tabs, "ResearchProjectDef": projects, "WorkGiverDef": workgivers}.get(node.tag)
            require(target is not None and dn not in target, f"unexpected or duplicate {node.tag} {dn}")
            target[dn] = node

    require(set(things) == {DEF_NAME, ALLOY_DEF, TERMINAL_DEF, FURNACE_DEF, RING_DEF}, f"ThingDefs mismatch: {sorted(things)}")
    require(set(recipes) == {RECIPE_DEF, DESTROY_RECIPE_DEF} and set(tabs) == {TAB_DEF} and set(projects) == {METALLURGY_RESEARCH, TERMINAL_DEF, BATTERY_RESEARCH, RING_RESEARCH}, "non-ThingDef sets mismatch")
    require(set(workgivers) == {"DoBillsTiangongAlloyFurnace"}, f"WorkGiverDefs mismatch: {sorted(workgivers)}")
    wg = workgivers["DoBillsTiangongAlloyFurnace"]
    require(text_of(wg, "giverClass") == "WorkGiver_DoBill" and text_of(wg, "workType") == "Crafting", "furnace WorkGiver must be WorkGiver_DoBill with Crafting workType")
    require([li.text.strip() for li in wg.findall("fixedBillGiverDefs/li")] == [FURNACE_DEF], "furnace WorkGiver fixedBillGiverDefs must list TiangongAlloyFurnace")
    require(text_of(wg.find("requiredCapacities"), "li") == "Manipulation", "furnace WorkGiver requires Manipulation")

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
    require(worktables_with_recipes, "expected at least one Building_WorkTable with <recipes> (the alloy furnace)")
    for wb_name in worktables_with_recipes:
        require(wb_name in fixed_bill_givers, f"Building_WorkTable {wb_name} has <recipes> but is NOT listed in any WorkGiverDef fixedBillGiverDefs")

    battery_tex = validate_battery(things[DEF_NAME], root)
    ring_tex = validate_ring(things[RING_DEF], root)
    for tname, tnode in things.items():
        require_clean_prose(text_of(tnode, "description"), f"XML ThingDef {tname} description")
    for rname, rnode in recipes.items():
        require_clean_prose(text_of(rnode, "description"), f"XML RecipeDef {rname} description")
    alloy_tex = validate_alloy(things[ALLOY_DEF], root)
    validate_recipe(recipes[RECIPE_DEF])
    validate_destroy_recipe(recipes[DESTROY_RECIPE_DEF])
    terminal_tex = validate_terminal(things[TERMINAL_DEF], root)
    furnace_tex = validate_furnace(things[FURNACE_DEF], root)
    validate_research_and_patch(root, tabs[TAB_DEF], projects)
    loc_counts = validate_localisation(root)

    # Source code consistency: TunedThingDefNames covers all four alloy-cost buildings.
    src = root / "Source" / "TiangongTech"
    if src.is_dir():
        tuner_code = (src / "TiangongDefTuner.cs").read_text(encoding="utf-8")
        for bname in (DEF_NAME, RING_DEF, TERMINAL_DEF, FURNACE_DEF):
            require(f'"{bname}"' in tuner_code, f"TiangongDefTuner.cs missing {bname} in TunedThingDefNames")
        require((src / "TiangongAlloyValueGetter.cs").is_file(), "TiangongAlloyValueGetter.cs missing")
        ring_src_path = src / "TiangongSuperconductingRingBuilding.cs"
        require(ring_src_path.is_file(), "TiangongSuperconductingRingBuilding.cs missing")
        ring_src_raw = ring_src_path.read_text(encoding="utf-8")
        ring_src = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", ring_src_raw, flags=re.S))
        require("class TiangongSuperconductingRingBuilding : Building" in ring_src, "ring building class must inherit plain Building, not Building_Battery")
        require("Graphics.DrawMesh" in ring_src and "BuildArcMesh" in ring_src, "ring building class must draw custom rotating ring charge animation via Graphics.DrawMesh")
        require("PostApplyDamage" not in ring_src and "Building_Battery" not in ring_src, "ring building class code must not reference Building_Battery or flame-wick PostApplyDamage logic")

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
    }
    missing = sorted(vanilla_refs - official_names)
    require(not missing, f"missing vanilla references: {missing}")

    # Vanilla ElectricSmelter recipes must NOT be patched by us.
    patch_files = list((root / "Patches").rglob("*.xml"))
    for pf in patch_files:
        require("ElectricSmelter" not in pf.read_text(encoding="utf-8"), f"{pf.name} must not patch ElectricSmelter")

    bench = core_thing(game_root / "Data", "Core/Defs/ThingDefs_Buildings/Buildings_Production.xml", "HiTechResearchBench")
    fac_lists = [li.find("linkableFacilities") for li in bench.findall("comps/li") if li.attrib.get("Class") == "CompProperties_AffectedByFacilities"]
    require(len(fac_lists) == 1 and [li.text.strip() for li in fac_lists[0].findall("li")] == ["MultiAnalyzer"], "vanilla HiTechResearchBench facility list changed unexpectedly")

    return {
        "name": name, "modVersion": mod_version, "packageId": package_id, "installedGame": installed,
        "closedLoop": "Pure TiangongAlloy costs (power 30, ring 30, terminal 40, furnace 10); untradeable, non-minifiable, value 0 alloy",
        "superconductingRing": f"2x2 CompProperties_Battery + CompPowerBattery ({EXPECTED_RING_CAPACITY:g} Wd, eff {EXPECTED_RING_EFFICIENCY}, shortCircuitInRain=false, Building subclass w/ rotating ring charge arc no-explosion, Beauty 50), research {RING_RESEARCH} (prereq {BATTERY_RESEARCH}, cost {EXPECTED_RING_RESEARCH_COST:g})",
        "workGiverCoverage": f"{len(worktables_with_recipes)} Building_WorkTable(s) with recipes covered by WorkGiver fixedBillGiverDefs",
        "alloyRecipe": "6 minerals by market value (target value 18 -> 2 alloy), only on TiangongAlloyFurnace, NOT ElectricSmelter",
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
