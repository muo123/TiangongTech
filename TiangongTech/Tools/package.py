#!/usr/bin/env python3
"""Validate the mod, then build a clean installable zip archive."""

from __future__ import annotations

import argparse
import hashlib
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_mod import ValidationError, validate  # noqa: E402


DEFAULT_GAME = r"D:\Steam\steamapps\common\RimWorld"
ARCHIVE_ROOT = "TiangongTech"
ALLOWED_TOP = {"About", "Assemblies", "Defs", "Languages", "Patches", "Textures", "Tools"}
EXCLUDED_PARTS = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache"}


def build(out_dir: Path, game_root: Path) -> tuple[Path, Path]:
    summary = validate(ROOT, game_root)
    version = str(summary["modVersion"])
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"{ARCHIVE_ROOT}-{version}.zip"

    files: list[Path] = []
    for item in sorted(ROOT.rglob("*")):
        if not item.is_file():
            continue
        relative = item.relative_to(ROOT)
        if any(part in EXCLUDED_PARTS for part in relative.parts):
            continue
        if relative.parts[0] not in ALLOWED_TOP:
            continue
        if item.suffix.lower() in {".pyc", ".pyo", ".zip", ".sha256"}:
            continue
        files.append(item)

    required = {
        "About/About.xml",
        "About/PublishedFileId.txt",
        "About/Preview.png",
        "About/ModIcon.png",
        "Defs/ThingDefs_Buildings/TiangongPowerSupply.xml",
        "Defs/ThingDefs_Buildings/TiangongArchiveTerminal.xml",
        "Defs/ThingDefs_Buildings/TiangongAlloyFurnace.xml",
        "Defs/ThingDefs_Buildings/TiangongSuperconductingRing.xml",
        "Defs/ThingDefs_Items/TiangongAlloy.xml",
        "Defs/ThingDefs_Items/TiangongSuperconductingAlloy.xml",
        "Defs/ThingDefs_Buildings/TiangongMatterReconstructor.xml",
        "Defs/ThingDefs_Buildings/TiangongComponentPrinter.xml",
        "Defs/ThingDefs_Buildings/TiangongSignalListener.xml",
        "Defs/ThingDefs_Buildings/TiangongPowerGuardian.xml",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongPowerGuardian.xml",
        "Languages/English/DefInjected/ThingDef/TiangongPowerGuardian.xml",
        "Languages/ChineseSimplified/Keyed/Tiangong_Guardian.xml",
        "Languages/English/Keyed/Tiangong_Guardian.xml",
        "Textures/Things/Building/TiangongPowerGuardian/TiangongPowerGuardian.png",
        "Defs/RecipeDefs/TiangongPrinterRecipes.xml",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongComponentPrinter.xml",
        "Languages/English/DefInjected/ThingDef/TiangongComponentPrinter.xml",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongSignalListener.xml",
        "Languages/English/DefInjected/ThingDef/TiangongSignalListener.xml",
        "Languages/ChineseSimplified/DefInjected/RecipeDef/TiangongPrinterRecipes.xml",
        "Languages/English/DefInjected/RecipeDef/TiangongPrinterRecipes.xml",
        "Languages/ChineseSimplified/Keyed/Tiangong_Listener.xml",
        "Languages/English/Keyed/Tiangong_Listener.xml",
        "Textures/Things/Building/Production/TiangongComponentPrinter/TiangongComponentPrinter.png",
        "Textures/Things/Building/TiangongSignalListener/TiangongSignalListener.png",
        "Defs/RecipeDefs/TiangongRecipes.xml",
        "Defs/RecipeDefs/TiangongReconstructorRecipes.xml",
        "Defs/WorkGiverDefs/TiangongWorkGivers.xml",
        "Languages/ChineseSimplified/DefInjected/WorkGiverDef/TiangongWorkGivers.xml",
        "Languages/English/DefInjected/WorkGiverDef/TiangongWorkGivers.xml",
        "Defs/ResearchProjectDefs/TiangongResearch.xml",
        "Patches/TiangongResearchBenchFacilities.xml",
        "Textures/Things/Building/TiangongPowerSupply/TiangongPowerSupply.png",
        "Textures/Things/Building/Research/TiangongArchiveTerminal/TiangongArchiveTerminal.png",
        "Textures/Things/Building/Production/TiangongAlloyFurnace/TiangongAlloyFurnace.png",
        "Textures/Things/Building/TiangongSuperconductingRing/TiangongSuperconductingRing.png",
        "Textures/Things/Item/Resource/TiangongSuperconductingAlloy/TiangongSuperconductingAlloy.png",
        "Textures/Things/Building/Production/TiangongMatterReconstructor/TiangongMatterReconstructor.png",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongSuperconductingRing.xml",
        "Languages/English/DefInjected/ThingDef/TiangongSuperconductingRing.xml",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongSuperconductingAlloy.xml",
        "Languages/English/DefInjected/ThingDef/TiangongSuperconductingAlloy.xml",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongMatterReconstructor.xml",
        "Languages/English/DefInjected/ThingDef/TiangongMatterReconstructor.xml",
        "Languages/ChineseSimplified/DefInjected/RecipeDef/TiangongReconstructorRecipes.xml",
        "Languages/English/DefInjected/RecipeDef/TiangongReconstructorRecipes.xml",
        "Textures/Things/Item/Resource/TiangongAlloy/TiangongAlloy.png",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongAlloyFurnace.xml",
        "Languages/English/DefInjected/ThingDef/TiangongAlloyFurnace.xml",
        "Languages/ChineseSimplified/Keyed/Tiangong_Recipe.xml",
        "Languages/English/Keyed/Tiangong_Recipe.xml",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongPowerSupply.xml",
        "Languages/English/DefInjected/ThingDef/TiangongPowerSupply.xml",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongAlloy.xml",
        "Languages/English/DefInjected/ThingDef/TiangongAlloy.xml",
        "Languages/ChineseSimplified/DefInjected/ThingDef/TiangongArchiveTerminal.xml",
        "Languages/English/DefInjected/ThingDef/TiangongArchiveTerminal.xml",
        "Languages/ChineseSimplified/DefInjected/RecipeDef/TiangongRecipes.xml",
        "Languages/English/DefInjected/RecipeDef/TiangongRecipes.xml",
        "Languages/ChineseSimplified/DefInjected/ResearchProjectDef/TiangongResearch.xml",
        "Languages/English/DefInjected/ResearchProjectDef/TiangongResearch.xml",
        "Languages/ChineseSimplified/DefInjected/ResearchTabDef/TiangongResearch.xml",
        "Languages/English/DefInjected/ResearchTabDef/TiangongResearch.xml",
        "Languages/ChineseSimplified/Keyed/Tiangong_Settings.xml",
        "Languages/English/Keyed/Tiangong_Settings.xml",
        "Assemblies/TiangongTech.dll",
    }
    present = {item.relative_to(ROOT).as_posix() for item in files}
    missing = required - present
    if missing:
        raise ValidationError(f"missing required package files: {sorted(missing)}")
    if not any(relative.startswith("Tools/") for relative in present):
        raise ValidationError("optional Tools scripts were not found beside the package script")

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for item in files:
            arcname = f"{ARCHIVE_ROOT}/{item.relative_to(ROOT).as_posix()}"
            archive.write(item, arcname)

    # Re-open the finished archive and check names, structure, CRC, and bytes.
    with zipfile.ZipFile(zip_path) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise ValidationError(f"corrupt archive member: {bad}")
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValidationError("duplicate archive members")
        if any(name.startswith("/") or ".." in name.split("/") or "\\" in name for name in names):
            raise ValidationError("unsafe archive member path")
        if not all(name.startswith(ARCHIVE_ROOT + "/") for name in names):
            raise ValidationError("archive must have one top-level mod folder")
        if any(not name.startswith(ARCHIVE_ROOT + "/") for name in names):
            raise ValidationError("unexpected archive root")
        dll_names = [name for name in names if name.lower().endswith(".dll")]
        if dll_names != [f"{ARCHIVE_ROOT}/Assemblies/TiangongTech.dll"]:
            raise ValidationError("archive must contain exactly the expected settings assembly")
        if any(name.lower().endswith((".exe", ".cs", ".pdb")) for name in names):
            raise ValidationError("unexpected executable, source, or debug file in archive")

    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    sha_path = zip_path.with_suffix(zip_path.suffix + ".sha256")
    sha_path.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8", newline="\n")
    print(f"Built {zip_path} ({zip_path.stat().st_size} bytes, {len(files)} files)")
    print(f"SHA256 {digest}")
    return zip_path, sha_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(ROOT.parent / "dist"), help="output directory for the zip and checksum")
    parser.add_argument("--game", default=DEFAULT_GAME, help="RimWorld installation root")
    args = parser.parse_args()
    try:
        build(Path(args.out).resolve(), Path(args.game))
    except ValidationError as exc:
        print(f"PACKAGE FAILED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
