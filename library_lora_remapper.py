"""
Library LoRA Remapper
======================
Scans all prompt library entries for broken LoRA references
(files that no longer exist at their stored path), then
auto-remaps them by scanning the LoRA root folder for a
filename match.

Useful after bulk-moving LoRA files to a new subfolder.
"""

import json
import shutil
import time
from pathlib import Path


def _find_prompts_file():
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


def _scan_lora_root(lora_root):
    """Build a filename -> relative path map from all safetensors in lora_root."""
    lora_map = {}
    for ext in ("*.safetensors", "*.pt", "*.ckpt"):
        for f in Path(lora_root).rglob(ext):
            rel = str(f.relative_to(lora_root))
            # Map filename (no ext) and full filename to relative path
            lora_map[f.name.lower()] = rel
            lora_map[f.stem.lower()]  = rel
    return lora_map


class RibbityLibraryLoRARemapper:
    """Scan library entries for broken LoRA paths and auto-remap by filename match."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "lora_root": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "Your ComfyUI LoRA root folder. Will be scanned to find moved files by filename."}),
                "dry_run": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "ON = preview only. OFF = apply remaps to library."}),
            }
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("report",)
    FUNCTION = "remap"
    CATEGORY = "🐸 Frog Utility Tools"
    OUTPUT_NODE = True

    def remap(self, lora_root, dry_run):
        lora_root = lora_root.strip().strip('"')

        if not lora_root:
            return ("ERROR: No LoRA root folder provided.",)

        lora_root_path = Path(lora_root)
        if not lora_root_path.is_dir():
            return (f"ERROR: LoRA root not found: {lora_root}",)

        prompts_file = _find_prompts_file()
        if prompts_file is None:
            return ("ERROR: Could not find prompts.json.",)

        prompts = _load(prompts_file)
        if not prompts:
            return ("Library is empty or could not be read.",)

        # Scan LoRA root for all files
        print("[🐸 Library LoRA Remapper] Scanning LoRA root...")
        lora_map = _scan_lora_root(lora_root_path)
        print(f"[🐸 Library LoRA Remapper] Found {len(lora_map)} LoRA file(s).")

        lines = [
            f"=== Library LoRA Remapper {'(DRY RUN)' if dry_run else '(LIVE)'} ===",
            f"LoRA root: {lora_root}",
            f"Files found: {len(lora_map) // 2}",
            "",
        ]

        remapped  = 0
        not_found = 0
        ok        = 0
        total_loras = 0

        for entry in prompts:
            loras = entry.get("loras") or []
            for lora in loras:
                total_loras += 1
                stored_path = lora.get("name", "")
                full_path   = lora_root_path / stored_path

                if full_path.exists():
                    ok += 1
                    continue

                # Try to find by filename
                stored_name    = Path(stored_path).name.lower()
                stored_stem    = Path(stored_path).stem.lower()
                new_rel        = lora_map.get(stored_name) or lora_map.get(stored_stem)

                if new_rel:
                    lines.append(
                        f"  ✔ REMAP  [{entry.get('name','?')}]\n"
                        f"      {stored_path}\n"
                        f"    → {new_rel}"
                    )
                    if not dry_run:
                        lora["name"] = new_rel
                    remapped += 1
                else:
                    lines.append(
                        f"  ✘ NOT FOUND  [{entry.get('name','?')}]\n"
                        f"      {stored_path}"
                    )
                    not_found += 1

        lines += [
            "",
            f"Total LoRA refs : {total_loras}",
            f"Already OK      : {ok}",
            f"Remapped        : {remapped}",
            f"Not found       : {not_found}",
        ]

        if not dry_run and remapped > 0:
            _backup(prompts_file)
            _save(prompts_file, prompts)
            lines.append("")
            lines.append(f"✔ Saved. Backup created in Patches/Backup/.")
            lines.append("Click Refresh in the Library node to update.")
            print(f"[🐸 Library LoRA Remapper] Remapped {remapped} LoRA ref(s).")
        elif dry_run:
            lines.append("")
            lines.append("DRY RUN — nothing saved. Set dry_run=OFF to apply.")

        return ("\n".join(lines),)


NODE_CLASS_MAPPINGS = {
    "FrogLibraryLoRARemapper": RibbityLibraryLoRARemapper,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "FrogLibraryLoRARemapper": "🐸 Library LoRA Remapper",
}
