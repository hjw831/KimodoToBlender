"""Run with ``blender --background --python tests/blender_smoke.py``."""

import importlib.util
import os
import sys

import bpy


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGE = "kimodo_blender_bridge_smoke"
spec = importlib.util.spec_from_file_location(
    PACKAGE,
    os.path.join(ROOT, "__init__.py"),
    submodule_search_locations=[ROOT],
)
addon = importlib.util.module_from_spec(spec)
sys.modules[PACKAGE] = addon
spec.loader.exec_module(addon)

addon.register()
assert hasattr(bpy.types.Scene, "kimodo")
settings = bpy.context.scene.kimodo
assert settings.installation_mode == "EXTERNAL"
assert settings.kimodo_model == "Kimodo-SOMA-RP-v1.1"
assert settings.text_encoder_mode == "api"
assert settings.diffusion_steps == 50
addon.unregister()
assert not hasattr(bpy.types.Scene, "kimodo")
print("KIMODO_BRIDGE_BLENDER_SMOKE_OK")
