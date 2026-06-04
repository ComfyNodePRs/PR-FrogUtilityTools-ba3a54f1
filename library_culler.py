"""
Library Culler
===============
Removes entries from the Ribbity prompt library by name pattern,
tag, or both. Supports dry-run mode to preview what would be deleted
before committing.

Finds prompts.json automatically from the Ribbity_Node_Suite pack.
"""

import json
import re
import shutil
import time
from pathlib import Path


def _find_prompts_file():
    """Locate prompts.json by searching sibling custom_nodes folders."""
    here = Path(__file__).parent
    custom_nodes = here.parent
    # Check known pack names first
    candidates = [
        custom_nodes / "FrogNodePack"       / "data" / "prompts.json",
        custom_nodes / "Ribbity_Node_Suite"  / "data" / "prompts.json",
        custom_nodes / "RibbityNodeSuite"    / "data" / "prompts.json",
    ]
    for c in candidates:
        if c.exists():
            return c
    # Generic fallback: any installed pack that has data/prompts.json
    try:
        for d in custom_nodes.iterdir():
            if d.is_dir():
                p = d / "data" / "prompts.json"
                if p.exists():
                    return p
    except OSError:
        pass
    return None


def _load(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save(path, prompts):
    tmp = path.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(prompts, f, indent=2, ensure_ascii=False)
    tmp.replace(path)


def _backup(path):
    backup_dir = path.parent.parent / "Patches" / "Backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    bak = backup_dir / "prompts_BackUp.json"
    shutil.copy2(path, bak)


def _matches(entry, name_pattern, tag_filter, match_mode):
    name = entry.get("name", "").lower()
    tags = [t.lower() for t in (entry.get("tags") or [])]

    name_hit = bool(name_pattern) and bool(re.search(name_pattern.lower(), name))
    tag_hit  = bool(tag_filter)   and any(tag_filter.lower() in t for t in tags)

    if match_mode == "Name only":
        return name_hit
    elif match_mode == "Tag only":
        return tag_hit
    elif match_mode == "Name OR Tag":
        return name_hit or tag_hit
    elif match_mode == "Name AND Tag":
        return name_hit and tag_hit
    return False


class RibbityLibraryCuller:
    """Remove prompt library entries by name pattern and/or tag."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "name_pattern": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Text to match against entry names (case-insensitive, supports regex). Leave blank to ignore."}),
                "tag_filter": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Tag to match against entry tags (case-insensitive partial match). Leave blank to ignore."}),
                "match_mode": (["Name only", "Tag only", "Name OR Tag", "Name AND Tag"], {
                    "default": "Name only",
                    "tooltip": "How to combine name and tag filters."}),
                "dry_run": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "When ON, shows what WOULD be deleted without actually deleting. Turn OFF to commit deletion."}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("report",)
    FUNCTION = "cull"
    CATEGORY = "Ribbity/Utility"
    OUTPUT_NODE = True

    def cull(self, name_pattern, tag_filter, match_mode, dry_run):
        prompts_file = _find_prompts_file()
        if prompts_file is None:
            return ("ERROR: Could not find prompts.json. Make sure Ribbity_Node_Suite is installed.",)

        if not name_pattern.strip() and not tag_filter.strip():
            return ("ERROR: Provide at least a name pattern or tag filter.",)

        prompts = _load(prompts_file)
        if not prompts:
            return ("Library is empty or could not be read.",)

        # Validate regex
        if name_pattern.strip():
            try:
                re.compile(name_pattern)
            except re.error as e:
                return (f"ERROR: Invalid name pattern regex: {e}",)

        matches   = [e for e in prompts if _matches(e, name_pattern, tag_filter, match_mode)]
        kept      = [e for e in prompts if not _matches(e, name_pattern, tag_filter, match_mode)]

        lines = [
            f"=== Library Culler {'(DRY RUN)' if dry_run else '(LIVE DELETE)'} ===",
            f"",
            f"Total entries : {len(prompts)}",
            f"Would remove  : {len(matches)}",
            f"Would keep    : {len(kept)}",
            f"",
            f"Matched entries:",
        ]

        for e in matches[:100]:
            tags_str = ", ".join(e.get("tags") or [])
            lines.append(f"  • {e.get('name', '(unnamed)')}  [{tags_str}]")

        if len(matches) > 100:
            lines.append(f"  ... and {len(matches) - 100} more.")

        if not matches:
            lines.append("  (none)")

        if dry_run:
            lines.append("")
            lines.append("DRY RUN — nothing deleted. Set dry_run=OFF to commit.")
        else:
            if matches:
                _backup(prompts_file)
                _save(prompts_file, kept)
                lines.append("")
                lines.append(f"✔ Deleted {len(matches)} entries. Backup saved to Patches/Backup/.")
                lines.append("Click Refresh in the Library node to update the gallery.")
                print(f"[LibraryCuller] Deleted {len(matches)} entries from {prompts_file}")
            else:
                lines.append("")
                lines.append("Nothing to delete.")

        return ("\n".join(lines),)


NODE_CLASS_MAPPINGS = {
    "RibbityLibraryCuller": RibbityLibraryCuller,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "RibbityLibraryCuller": "Library Culler",
}
