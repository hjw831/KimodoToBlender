"""
Kimodo Blender Bridge
=====================
Runs NVIDIA Kimodo in a managed subprocess for AI-powered human(oid)
motion generation directly inside Blender.

Features:
  • Generate motion from text prompts via a persistent bridge process
    (bridge_server.py, JSON over stdin/stdout — model loads once)
  • Automatic BVH import into Blender armature
  • Custom bone-mapping retargeting to any existing rig
  • Constraint-based retargeting with one-click bake
  • Save / load bone mapping presets
  • First-class support for an external NVIDIA Kimodo checkout/venv
  • External CPU text-encoder API support for low-VRAM GPUs

Requirements:
  • Blender 4.2+ (tested on 4.x and 5.x)
  • NVIDIA GPU (CUDA); point the add-on at an existing Kimodo environment
    or opt into the legacy managed installer
    See: https://github.com/nv-tlabs/kimodo

"""

bl_info = {
    "name":        "Kimodo Blender Bridge",
    "author":      "Lewdineer; Dershine (derivative maintainer)",
    "version":     (2, 0, 0),
    "blender":     (4, 2, 0),
    "location":    "View3D › Sidebar (N-Panel) › Kimodo",
    "description": "Generate, constrain and retarget motion with an external NVIDIA Kimodo environment.",
    "doc_url":     "https://github.com/Dershine/KimodoToBlender",
    "tracker_url": "https://github.com/Dershine/KimodoToBlender/issues",
    "category":    "Animation",
    "support":     "COMMUNITY",
}

import bpy

# Sub-modules (imported after bl_info for Blender's enable/disable system)
from . import properties, operators, ui_list, panels, constraints, timeline
from . import setup_operator
from . import subprocess_client as sc


def register():
    properties.register()
    operators.register()
    setup_operator.register()
    ui_list.register()
    panels.register()
    timeline.register()


def unregister():
    # Kill the bridge process so we don't leave orphaned GPU processes
    sc.stop()
    timeline.unregister()
    panels.unregister()
    ui_list.unregister()
    setup_operator.unregister()
    operators.unregister()
    properties.unregister()
