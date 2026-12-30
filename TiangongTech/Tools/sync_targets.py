#!/usr/bin/env python3
"""Sync TiangongTech/ runtime directories to the RimWorld local Mods folder.

RimWorld's built-in Steam Workshop uploader selects local mods installed under
RimWorld/Mods/, so the game Mods folder serves both gameplay and Workshop uploads.
This script copies only the six runtime directories (never Source/ or Tools/)
from TiangongTech/ into Mods/TiangongTech. About/PublishedFileId.txt is tracked in Git
and synced from source as the authoritative Workshop item ID (falling back to the
target's existing file only if source has none).

Usage:
    python TiangongTech/Tools/sync_targets.py
    python TiangongTech/Tools/sync_targets.py --game "D:\\Steam\\steamapps\\common\\RimWorld"
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
MOD_SRC = TOOLS_DIR.parent
RUNTIME_SUBDIRS = ("About", "Assemblies", "Defs", "Languages", "Patches", "Textures")
DEFAULT_GAME_ROOT = Path(r"D:\Steam\steamapps\common\RimWorld")

sys.path.insert(0, str(TOOLS_DIR))
from validate_mod import ValidationError, validate  # noqa: E402


def _runtime_hashes(root: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for sub in RUNTIME_SUBDIRS:
        for item in (root / sub).rglob("*"):
            if not item.is_file():
                continue
            rel = item.relative_to(root).as_posix()
            hashes[rel] = hashlib.sha256(item.read_bytes()).hexdigest()
    return hashes


def sync_to_dir(src: Path, dst: Path, game_root: Path, label: str) -> None:
    src = src.resolve()
    dst = dst.resolve()
    if src == dst:
        raise ValidationError(f"Refusing to sync source directory onto itself: {src}")

    pub_path = dst / "About" / "PublishedFileId.txt"
    had_pub = pub_path.is_file()
    pub_bytes = pub_path.read_bytes() if had_pub else b""
    src_pub_path = src / "About" / "PublishedFileId.txt"
    has_src_pub = src_pub_path.is_file()

    dst.mkdir(parents=True, exist_ok=True)
    for sub in RUNTIME_SUBDIRS:
        src_sub = src / sub
        if not src_sub.is_dir():
            raise ValidationError(f"Missing runtime subdir in source: {src_sub}")
        dst_sub = dst / sub
        if dst_sub.exists():
            # Safety: only ever remove the exact six named runtime subdirs directly under dst.
            if dst_sub.resolve().parent != dst.resolve() or dst_sub.name != sub:
                raise ValidationError(f"Unsafe target path for cleanup: {dst_sub}")
            shutil.rmtree(dst_sub)
        shutil.copytree(src_sub, dst_sub)

    restored_pub = dst / "About" / "PublishedFileId.txt"
    if has_src_pub:
        effective_pub = src_pub_path.read_bytes()
    elif had_pub:
        restored_pub.write_bytes(pub_bytes)
        effective_pub = pub_bytes
    else:
        if restored_pub.exists():
            restored_pub.unlink()
        effective_pub = b""

    # Ignore/remove RimWorld auto-generated asset cache files where permitted (validator ignores them too).
    for cache in dst.glob("Assets.zip*"):
        try:
            cache.unlink()
        except OSError:
            pass

    summary = validate(dst, game_root)
    if _runtime_hashes(src) != _runtime_hashes(dst):
        raise ValidationError(f"SHA256 mismatch after syncing {label} ({dst})")

    count = len(_runtime_hashes(dst))
    pub_note = f", PublishedFileId={effective_pub.decode('utf-8').strip()}" if effective_pub else ""
    print(f"[OK] Synced {label}: {dst} ({count} runtime files identical, modVersion={summary['modVersion']}{pub_note})")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--game", default=str(DEFAULT_GAME_ROOT), help="RimWorld installation root")
    args = parser.parse_args()

    game_root = Path(args.game).resolve()
    game_mod_dir = game_root / "Mods" / "TiangongTech"
    try:
        validate(MOD_SRC, game_root)
        sync_to_dir(MOD_SRC, game_mod_dir, game_root, "Game Mods folder (play + Workshop upload)")
    except ValidationError as exc:
        print(f"SYNC FAILED: {exc}", file=sys.stderr)
        return 1

    print("Game Mods folder is byte-identical to TiangongTech/ runtime files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
