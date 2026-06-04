"""
🐸 Frog Utility Tools
======================
Maintenance utilities for the Frog Node Pack library.
Contains tools for library management, culling, and maintenance.

Drop this folder into ComfyUI/custom_nodes/
"""

NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}

_MODULES = [
    ("library_culler",        "🐸 Library Culler"),
    ("library_lora_remapper", "🐸 Library LoRA Remapper"),
]


def _try_import(mod_name, label):
    try:
        import importlib
        mod = importlib.import_module(f".{mod_name}", package=__name__)
        if hasattr(mod, "NODE_CLASS_MAPPINGS"):
            NODE_CLASS_MAPPINGS.update(mod.NODE_CLASS_MAPPINGS)
        if hasattr(mod, "NODE_DISPLAY_NAME_MAPPINGS"):
            NODE_DISPLAY_NAME_MAPPINGS.update(mod.NODE_DISPLAY_NAME_MAPPINGS)
        print(f"[🐸 Frog Utility Tools] loaded: {label}")
    except Exception as e:
        print(f"[🐸 Frog Utility Tools] skipped {label}: {e}")


for _mod, _label in _MODULES:
    _try_import(_mod, _label)

print(f"[🐸 Frog Utility Tools] {len(NODE_CLASS_MAPPINGS)} nodes registered.")

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
