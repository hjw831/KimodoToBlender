"""
Kimodo Blender Bridge — Retargeting
Constraint-based motion retargeting from Kimodo armature → user's rig.

Three modes per bone pair
--------------------------
COPY_ROTATION   Copy Rotation in WORLD space.
                Root bone additionally gets Copy Location.
                Good for rigs with the same rest pose as Kimodo.

COPY_TRANSFORMS Copy Transforms in LOCAL space (loc + rot + scale together).
                Simpler than the split loc/rot approach; useful when the
                target rig's bone lengths don't match the source.

CHILD_OF        Full parent-child relationship via a Child Of constraint.
                The inverse matrix is set to identity so the target bone
                snaps to the source; set it manually in the UI if you need
                a rest-pose offset.  Best for floating / weapon bones or
                when you want exact world-space tracking.

CHILD_OF_ROTATION  Same as CHILD_OF but with only the rotation channels
                enabled (location and scale are left off).  Useful when you
                want the parent-child rotation tracking without inheriting
                the source bone's position.

Baking
-------
Blender's NLA bake (visual_keying=True) is used to push the constraint-
driven animation into actual keyframes; the constraints are cleared
afterwards so the rig is fully self-contained.
"""

import bpy
import json
import mathutils
import re


CONSTRAINT_PREFIX = "KIMODO_"   # prefix for all constraints we add


# ---------------------------------------------------------------------------
# Bone name auto-matching
# ---------------------------------------------------------------------------

# Common bone name pairs: (kimodo/bvh_name, common_rig_names...)
# Kimodo SOMA skeleton uses these bone names (based on BVH output conventions).
# These are heuristic — the user can always override in the UI.
_SOMA_BONE_MAP_HINTS = [
    # Kimodo name        # common alternatives in user rigs
    ("Hips",            ["hips", "pelvis", "root", "Hip", "Pelvis", "mixamorig:Hips"]),
    ("Spine",           ["spine", "Spine1", "mixamorig:Spine"]),
    ("Spine1",          ["spine1", "spine_01", "mixamorig:Spine1"]),
    ("Spine2",          ["spine2", "chest", "mixamorig:Spine2"]),
    ("Neck",            ["neck", "Neck1", "mixamorig:Neck"]),
    ("Head",            ["head", "Head", "mixamorig:Head"]),
    ("LeftShoulder",    ["l_shoulder", "shoulder.L", "mixamorig:LeftShoulder", "LeftShoulder"]),
    ("LeftArm",         ["upper_arm.L", "l_arm", "mixamorig:LeftArm", "LeftUpArm"]),
    ("LeftForeArm",     ["forearm.L", "l_forearm", "mixamorig:LeftForeArm"]),
    ("LeftHand",        ["hand.L", "l_hand", "mixamorig:LeftHand"]),
    ("RightShoulder",   ["r_shoulder", "shoulder.R", "mixamorig:RightShoulder", "RightShoulder"]),
    ("RightArm",        ["upper_arm.R", "r_arm", "mixamorig:RightArm", "RightUpArm"]),
    ("RightForeArm",    ["forearm.R", "r_forearm", "mixamorig:RightForeArm"]),
    ("RightHand",       ["hand.R", "r_hand", "mixamorig:RightHand"]),
    ("LeftUpLeg",       ["thigh_l", "thigh.L", "l_thigh", "mixamorig:LeftUpLeg", "LeftThigh"]),
    ("LeftLeg",         ["calf_l", "shin.L", "l_shin", "mixamorig:LeftLeg", "LeftShin"]),
    ("LeftFoot",        ["foot.L", "l_foot", "mixamorig:LeftFoot"]),
    ("LeftToeBase",     ["toe.L", "l_toe", "mixamorig:LeftToeBase"]),
    ("RightUpLeg",      ["thigh_r", "thigh.R", "r_thigh", "mixamorig:RightUpLeg", "RightThigh"]),
    ("RightLeg",        ["calf_r", "shin.R", "r_shin", "mixamorig:RightLeg", "RightShin"]),
    ("RightFoot",       ["foot.R", "r_foot", "mixamorig:RightFoot"]),
    ("RightToeBase",    ["toe.R", "r_toe", "mixamorig:RightToeBase"]),
]

# SMPL-X / hand-finger hints. Included for every model selection; entries are
# added only when the source armature actually contains the corresponding bone.
_FINGER_BONE_MAP_HINTS = [
    ("LeftHandThumb1", ["thumb_01_l", "f_thumb.01.L", "mixamorig:LeftHandThumb1"]),
    ("LeftHandThumb2", ["thumb_02_l", "f_thumb.02.L", "mixamorig:LeftHandThumb2"]),
    ("LeftHandThumb3", ["thumb_03_l", "f_thumb.03.L", "mixamorig:LeftHandThumb3"]),
    ("RightHandThumb1", ["thumb_01_r", "f_thumb.01.R", "mixamorig:RightHandThumb1"]),
    ("RightHandThumb2", ["thumb_02_r", "f_thumb.02.R", "mixamorig:RightHandThumb2"]),
    ("RightHandThumb3", ["thumb_03_r", "f_thumb.03.R", "mixamorig:RightHandThumb3"]),
    ("LeftHandIndex1", ["index_01_l", "f_index.01.L", "mixamorig:LeftHandIndex1"]),
    ("LeftHandIndex2", ["index_02_l", "f_index.02.L", "mixamorig:LeftHandIndex2"]),
    ("LeftHandIndex3", ["index_03_l", "f_index.03.L", "mixamorig:LeftHandIndex3"]),
    ("RightHandIndex1", ["index_01_r", "f_index.01.R", "mixamorig:RightHandIndex1"]),
    ("RightHandIndex2", ["index_02_r", "f_index.02.R", "mixamorig:RightHandIndex2"]),
    ("RightHandIndex3", ["index_03_r", "f_index.03.R", "mixamorig:RightHandIndex3"]),
    ("LeftHandMiddle1", ["middle_01_l", "f_middle.01.L", "mixamorig:LeftHandMiddle1"]),
    ("LeftHandMiddle2", ["middle_02_l", "f_middle.02.L", "mixamorig:LeftHandMiddle2"]),
    ("LeftHandMiddle3", ["middle_03_l", "f_middle.03.L", "mixamorig:LeftHandMiddle3"]),
    ("RightHandMiddle1", ["middle_01_r", "f_middle.01.R", "mixamorig:RightHandMiddle1"]),
    ("RightHandMiddle2", ["middle_02_r", "f_middle.02.R", "mixamorig:RightHandMiddle2"]),
    ("RightHandMiddle3", ["middle_03_r", "f_middle.03.R", "mixamorig:RightHandMiddle3"]),
    ("LeftHandRing1", ["ring_01_l", "f_ring.01.L", "mixamorig:LeftHandRing1"]),
    ("LeftHandRing2", ["ring_02_l", "f_ring.02.L", "mixamorig:LeftHandRing2"]),
    ("LeftHandRing3", ["ring_03_l", "f_ring.03.L", "mixamorig:LeftHandRing3"]),
    ("RightHandRing1", ["ring_01_r", "f_ring.01.R", "mixamorig:RightHandRing1"]),
    ("RightHandRing2", ["ring_02_r", "f_ring.02.R", "mixamorig:RightHandRing2"]),
    ("RightHandRing3", ["ring_03_r", "f_ring.03.R", "mixamorig:RightHandRing3"]),
    ("LeftHandPinky1", ["pinky_01_l", "f_pinky.01.L", "mixamorig:LeftHandPinky1"]),
    ("LeftHandPinky2", ["pinky_02_l", "f_pinky.02.L", "mixamorig:LeftHandPinky2"]),
    ("LeftHandPinky3", ["pinky_03_l", "f_pinky.03.L", "mixamorig:LeftHandPinky3"]),
    ("RightHandPinky1", ["pinky_01_r", "f_pinky.01.R", "mixamorig:RightHandPinky1"]),
    ("RightHandPinky2", ["pinky_02_r", "f_pinky.02.R", "mixamorig:RightHandPinky2"]),
    ("RightHandPinky3", ["pinky_03_r", "f_pinky.03.R", "mixamorig:RightHandPinky3"]),

]

# Explicit Kimodo SOMA -> MetaHuman mapping rules. Each entry contains a label,
# ordered source aliases, and ordered target bone names. Missing bones are skipped.
_METAHUMAN_BONE_RULES = [
    ("Hips", ["Hips"], ["pelvis"]),
    # Official Kimodo SOMA hierarchy: Hips > Spine1 > Spine2 > Chest
    # > Neck1 > Neck2 > Head. MetaHuman has five spine segments, so
    # distribute the three SOMA torso joints across spine_01/03/05.
    ("Spine 1", ["Spine1"], ["spine_01"]),
    ("Spine 2", ["Spine2"], ["spine_03"]),
    ("Chest", ["Chest"], ["spine_05"]),
    ("Neck 1", ["Neck1"], ["neck_01"]),
    ("Neck 2", ["Neck2"], ["neck_02"]),
    ("Head", ["Head"], ["head"]),
    ("Left Clavicle", ["LeftShoulder", "LeftCollar"], ["clavicle_l"]),
    ("Left Upper Arm", ["LeftArm", "LeftUpArm"], ["upperarm_l"]),
    ("Left Lower Arm", ["LeftForeArm", "LeftForearm"], ["lowerarm_l"]),
    ("Left Hand", ["LeftHand"], ["hand_l"]),
    ("Right Clavicle", ["RightShoulder", "RightCollar"], ["clavicle_r"]),
    ("Right Upper Arm", ["RightArm", "RightUpArm"], ["upperarm_r"]),
    ("Right Lower Arm", ["RightForeArm", "RightForearm"], ["lowerarm_r"]),
    ("Right Hand", ["RightHand"], ["hand_r"]),
    # Kimodo SOMA commonly exports thigh as LeftLeg/RightLeg and shin as
    # LeftShin/RightShin. LeftUpLeg/RightUpLeg are accepted aliases.
    ("Left Thigh", ["LeftLeg", "LeftUpLeg", "LeftThigh"], ["thigh_l"]),
    ("Left Calf", ["LeftShin", "LeftLowerLeg"], ["calf_l"]),
    ("Left Foot", ["LeftFoot"], ["foot_l"]),
    ("Left Toe", ["LeftToeBase", "LeftToe", "LeftBall"], ["ball_l"]),
    ("Right Thigh", ["RightLeg", "RightUpLeg", "RightThigh"], ["thigh_r"]),
    ("Right Calf", ["RightShin", "RightLowerLeg"], ["calf_r"]),
    ("Right Foot", ["RightFoot"], ["foot_r"]),
    ("Right Toe", ["RightToeBase", "RightToe", "RightBall"], ["ball_r"]),
    # Finger chains: source and target segments must both exist.
    ("Left Thumb 1", ["LeftHandThumb1"], ["thumb_01_l"]),
    ("Left Thumb 2", ["LeftHandThumb2"], ["thumb_02_l"]),
    ("Left Thumb 3", ["LeftHandThumb3"], ["thumb_03_l"]),
    ("Right Thumb 1", ["RightHandThumb1"], ["thumb_01_r"]),
    ("Right Thumb 2", ["RightHandThumb2"], ["thumb_02_r"]),
    ("Right Thumb 3", ["RightHandThumb3"], ["thumb_03_r"]),
    ("Left Index 1", ["LeftHandIndex1"], ["index_01_l"]),
    ("Left Index 2", ["LeftHandIndex2"], ["index_02_l"]),
    ("Left Index 3", ["LeftHandIndex3"], ["index_03_l"]),
    ("Right Index 1", ["RightHandIndex1"], ["index_01_r"]),
    ("Right Index 2", ["RightHandIndex2"], ["index_02_r"]),
    ("Right Index 3", ["RightHandIndex3"], ["index_03_r"]),
    ("Left Middle 1", ["LeftHandMiddle1"], ["middle_01_l"]),
    ("Left Middle 2", ["LeftHandMiddle2"], ["middle_02_l"]),
    ("Left Middle 3", ["LeftHandMiddle3"], ["middle_03_l"]),
    ("Right Middle 1", ["RightHandMiddle1"], ["middle_01_r"]),
    ("Right Middle 2", ["RightHandMiddle2"], ["middle_02_r"]),
    ("Right Middle 3", ["RightHandMiddle3"], ["middle_03_r"]),
    ("Left Ring 1", ["LeftHandRing1"], ["ring_01_l"]),
    ("Left Ring 2", ["LeftHandRing2"], ["ring_02_l"]),
    ("Left Ring 3", ["LeftHandRing3"], ["ring_03_l"]),
    ("Right Ring 1", ["RightHandRing1"], ["ring_01_r"]),
    ("Right Ring 2", ["RightHandRing2"], ["ring_02_r"]),
    ("Right Ring 3", ["RightHandRing3"], ["ring_03_r"]),
    ("Left Pinky 1", ["LeftHandPinky1"], ["pinky_01_l"]),
    ("Left Pinky 2", ["LeftHandPinky2"], ["pinky_02_l"]),
    ("Left Pinky 3", ["LeftHandPinky3"], ["pinky_03_l"]),
    ("Right Pinky 1", ["RightHandPinky1"], ["pinky_01_r"]),
    ("Right Pinky 2", ["RightHandPinky2"], ["pinky_02_r"]),
    ("Right Pinky 3", ["RightHandPinky3"], ["pinky_03_r"]),
]


def _normalize(name: str) -> str:
    """Lowercase, strip prefix up to ':', remove non-alphanumeric."""
    name = name.lower()
    if ":" in name:
        name = name.split(":")[-1]
    return re.sub(r"[^a-z0-9]", "", name)


def auto_build_mapping(source_arm: bpy.types.Object,
                       target_arm: bpy.types.Object,
                       model: str = "smpl") -> list[tuple[str, str]]:
    """
    Attempt to auto-match bones between source (Kimodo) and target (user) armatures.
    Returns list of (source_bone_name, target_bone_name) pairs.
    """
    hints = _SOMA_BONE_MAP_HINTS[:] + _FINGER_BONE_MAP_HINTS

    src_bones = {b.name for b in source_arm.data.bones}
    tgt_bones = {b.name: _normalize(b.name) for b in target_arm.data.bones}

    result = []
    for src_name, alternatives in hints:
        if src_name not in src_bones:
            continue
        # Try exact match first
        matched = None
        for tgt_name in target_arm.data.bones.keys():
            if tgt_name == src_name:
                matched = tgt_name
                break
        # Try normalized match
        if not matched:
            src_norm = _normalize(src_name)
            for tgt_name, tgt_norm in tgt_bones.items():
                if src_norm == tgt_norm:
                    matched = tgt_name
                    break
        # Try alternatives
        if not matched:
            for alt in alternatives:
                if alt in tgt_bones:
                    matched = alt
                    break
                alt_norm = _normalize(alt)
                for tgt_name, tgt_norm in tgt_bones.items():
                    if alt_norm == tgt_norm:
                        matched = tgt_name
                        break
                if matched:
                    break
        if matched:
            result.append((src_name, matched))

    return result


def metahuman_build_mapping(source_arm: bpy.types.Object,
                            target_arm: bpy.types.Object) -> list[tuple[str, str]]:
    """Build explicit Kimodo SOMA -> MetaHuman pairs from bones that exist.

    Source aliases are resolved in priority order. Each source and target bone
    is used at most once, and absent optional bones are ignored.
    """
    if not source_arm or source_arm.type != "ARMATURE":
        return []
    if not target_arm or target_arm.type != "ARMATURE":
        return []

    source_names = set(source_arm.data.bones.keys())
    target_names = set(target_arm.data.bones.keys())
    used_sources = set()
    used_targets = set()
    result = []

    for _label, source_candidates, target_candidates in _METAHUMAN_BONE_RULES:
        src_name = next(
            (name for name in source_candidates
             if name in source_names and name not in used_sources),
            None,
        )
        tgt_name = next(
            (name for name in target_candidates
             if name in target_names and name not in used_targets),
            None,
        )
        if src_name and tgt_name:
            result.append((src_name, tgt_name))
            used_sources.add(src_name)
            used_targets.add(tgt_name)

    return result


# ---------------------------------------------------------------------------
# Constraint setup
# ---------------------------------------------------------------------------

def apply_retargeting_constraints(
    source_arm: bpy.types.Object,
    target_arm: bpy.types.Object,
    bone_pairs: "list[tuple]",  # (src, tgt, enabled, mode[, inherit_rotation])
    root_bone: str = "",
) -> "tuple[int, list[str]]":
    """
    Add retargeting constraints to each enabled bone pair.
    Returns (n_applied, [warning_messages]).

    bone_pairs tuples: (source_bone, target_bone, enabled, retarget_mode
                        [, inherit_rotation])
    retarget_mode:  'COPY_ROTATION' | 'COPY_TRANSFORMS' | 'CHILD_OF'
                    | 'CHILD_OF_ROTATION'
    inherit_rotation (optional bool): when provided, sets the target bone's
                    'Inherit Rotation' (use_inherit_rotation) property.
    """
    source_arm.hide_viewport = False
    target_arm.hide_viewport = False

    tgt_pose = target_arm.pose
    applied  = 0
    warnings = []

    for entry in bone_pairs:
        # Accept 3-tuples (legacy), 4-tuples (with mode) and 5-tuples
        # (with an inherit-rotation override).
        inherit_rotation = None
        if len(entry) == 5:
            src_name, tgt_name, enabled, mode, inherit_rotation = entry
        elif len(entry) == 4:
            src_name, tgt_name, enabled, mode = entry
        else:
            src_name, tgt_name, enabled = entry
            mode = "COPY_ROTATION"

        if not enabled:
            continue

        tgt_pbone = tgt_pose.bones.get(tgt_name)
        if not tgt_pbone:
            warnings.append(f"Target bone '{tgt_name}' not found — skipped.")
            continue
        if src_name not in source_arm.data.bones:
            warnings.append(f"Source bone '{src_name}' not in Kimodo armature — skipped.")
            continue

        # Apply the per-bone 'Inherit Rotation' override on the armature data.
        if inherit_rotation is not None:
            data_bone = target_arm.data.bones.get(tgt_name)
            if data_bone is not None:
                data_bone.use_inherit_rotation = inherit_rotation

        # Clear previous Kimodo constraints on this bone
        for c in list(tgt_pbone.constraints):
            if c.name.startswith(CONSTRAINT_PREFIX):
                tgt_pbone.constraints.remove(c)

        is_root = (tgt_name == root_bone) or (src_name.lower() in ("hips", "pelvis", "root"))

        if mode == "COPY_ROTATION":
            _add_copy_rotation(tgt_pbone, source_arm, src_name, is_root)

        elif mode == "COPY_TRANSFORMS":
            _add_copy_transforms(tgt_pbone, source_arm, src_name)

        elif mode == "CHILD_OF":
            _add_child_of(tgt_pbone, source_arm, src_name)

        elif mode == "CHILD_OF_ROTATION":
            _add_child_of(tgt_pbone, source_arm, src_name, rotation_only=True)

        elif mode == "REST_POSE":
            _add_rest_pose_rotation(tgt_pbone, source_arm, src_name, is_root)

        else:
            warnings.append(f"Unknown retarget mode '{mode}' for '{tgt_name}' — using Copy Rotation.")
            _add_copy_rotation(tgt_pbone, source_arm, src_name, is_root)

        applied += 1

    return applied, warnings


# ---------------------------------------------------------------------------
# Per-mode helpers
# ---------------------------------------------------------------------------

def _add_copy_rotation(pbone, source_arm, src_name: str, is_root: bool = False) -> None:
    """Copy Rotation in local space; root bone also gets Copy Location."""
    if is_root:
        loc = pbone.constraints.new("COPY_LOCATION")
        loc.name          = CONSTRAINT_PREFIX + "Location"
        loc.target        = source_arm
        loc.subtarget     = src_name
        loc.use_offset    = False

    rot = pbone.constraints.new("COPY_ROTATION")
    rot.name         = CONSTRAINT_PREFIX + "Rotation"
    rot.target       = source_arm
    rot.subtarget    = src_name
    rot.mix_mode     = 'REPLACE'
    rot.owner_space  = 'WORLD'
    rot.target_space = 'WORLD'


def _add_rest_pose_rotation(pbone, source_arm, src_name: str, is_root: bool = False) -> None:
    """Copy local bone motion while correcting source/owner rest-orientation differences.

    Blender's LOCAL_OWNER_ORIENT target space converts the source bone's local
    rotation into the owner's rest-pose orientation. This is intended for rigs
    whose corresponding bones have different rest orientations (for example
    Kimodo T-pose to MetaHuman A-pose). It avoids using a world-space Child Of
    inverse as a substitute for rest-pose retargeting.

    The pelvis also receives world-space root translation.
    """
    if is_root:
        loc = pbone.constraints.new("COPY_LOCATION")
        loc.name = CONSTRAINT_PREFIX + "RestPoseLocation"
        loc.target = source_arm
        loc.subtarget = src_name
        loc.owner_space = 'WORLD'
        loc.target_space = 'WORLD'
        loc.use_offset = False

    rot = pbone.constraints.new("COPY_ROTATION")
    rot.name = CONSTRAINT_PREFIX + "RestPoseRotation"
    rot.target = source_arm
    rot.subtarget = src_name
    rot.mix_mode = 'REPLACE'
    rot.owner_space = 'LOCAL'
    rot.target_space = 'LOCAL_OWNER_ORIENT'
    rot.use_x = True
    rot.use_y = True
    rot.use_z = True


def _add_copy_transforms(pbone, source_arm, src_name: str) -> None:
    """Copy Transforms in local space (location + rotation + scale)."""
    ct = pbone.constraints.new("COPY_TRANSFORMS")
    ct.name         = CONSTRAINT_PREFIX + "CopyTransforms"
    ct.target       = source_arm
    ct.subtarget    = src_name
    ct.mix_mode     = 'REPLACE'
    ct.owner_space  = 'LOCAL'
    ct.target_space = 'LOCAL'


def _add_child_of(pbone, source_arm, src_name: str, rotation_only: bool = False) -> None:
    """
    Child Of constraint with the inverse matrix set automatically.
    Equivalent to clicking 'Set Inverse' in the UI: stores the inverse of
    the source bone's current world matrix so the target bone doesn't jump
    when the constraint activates.

    When *rotation_only* is True, only the rotation channels are enabled —
    location and scale are left off so the target bone tracks the source
    bone's rotation without inheriting its position.
    """
    use_location = not rotation_only

    co = pbone.constraints.new("CHILD_OF")
    co.name           = CONSTRAINT_PREFIX + ("ChildOfRotation" if rotation_only else "ChildOf")
    co.target         = source_arm
    co.subtarget      = src_name
    co.use_location_x = use_location
    co.use_location_y = use_location
    co.use_location_z = use_location
    co.use_rotation_x = True
    co.use_rotation_y = True
    co.use_rotation_z = True
    co.use_scale_x    = False
    co.use_scale_y    = False
    co.use_scale_z    = False

    # Set Inverse: invert the source bone's current world matrix so the
    # target bone stays exactly where it is when the constraint first fires.
    src_pbone = source_arm.pose.bones.get(src_name)
    if src_pbone:
        co.inverse_matrix = (source_arm.matrix_world @ src_pbone.matrix).inverted()
    else:
        co.inverse_matrix = mathutils.Matrix.Identity(4)


def remove_retargeting_constraints(
    target_arm: bpy.types.Object,
    target_bones: set[str] | None = None,
) -> int:
    """Remove only KIMODO_ constraints from all or the named target bones."""
    removed = 0
    for pbone in target_arm.pose.bones:
        if target_bones is not None and pbone.name not in target_bones:
            continue
        for constraint in list(pbone.constraints):
            if constraint.name.startswith(CONSTRAINT_PREFIX):
                pbone.constraints.remove(constraint)
                removed += 1
    return removed


# ---------------------------------------------------------------------------
# Baking
# ---------------------------------------------------------------------------

def bake_retargeted_animation(
    target_arm: bpy.types.Object,
    frame_start: int,
    frame_end: int,
) -> bool:
    """
    Bakes the driven (constraint) animation into actual keyframes.
    Retargeting constraints are intentionally preserved for separate removal.
    Returns True on success.
    """
    try:
        # Select only target armature
        bpy.ops.object.select_all(action='DESELECT')
        target_arm.select_set(True)
        bpy.context.view_layer.objects.active = target_arm

        # Enter pose mode for baking
        bpy.ops.object.mode_set(mode='POSE')
        bpy.ops.pose.select_all(action='SELECT')

        bpy.ops.nla.bake(
            frame_start=frame_start,
            frame_end=frame_end,
            only_selected=False,
            visual_keying=True,
            clear_constraints=False,
            clear_parents=False,
            use_current_action=True,
            bake_types={'POSE'},
        )

        bpy.ops.object.mode_set(mode='OBJECT')
        return True

    except Exception as e:
        print(f"[Kimodo] Bake error: {e}")
        return False


# ---------------------------------------------------------------------------
# Preset save / load
# ---------------------------------------------------------------------------

def save_preset(prefs, preset_name: str, bone_pairs: list[dict]) -> None:
    """Save bone mapping to addon preferences."""
    import json
    try:
        presets = json.loads(prefs.saved_presets)
    except Exception:
        presets = {}
    presets[preset_name] = bone_pairs
    prefs.saved_presets = json.dumps(presets)


def load_preset(prefs, preset_name: str) -> list[dict] | None:
    """Load bone mapping from addon preferences. Returns None if not found."""
    import json
    try:
        presets = json.loads(prefs.saved_presets)
        return presets.get(preset_name)
    except Exception:
        return None


def list_presets(prefs) -> list[str]:
    """Returns list of saved preset names."""
    import json
    try:
        return list(json.loads(prefs.saved_presets).keys())
    except Exception:
        return []
