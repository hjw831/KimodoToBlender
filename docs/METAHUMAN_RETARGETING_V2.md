# Kimodo → MetaHuman Retargeting v2 (Experimental)

Branch: `feature/wsl-bridge`

## Purpose

Improve the first-pass retargeting from Kimodo SOMA T-pose motion to the MetaHuman A-pose rig without changing the existing WSL execution path or removing the previous retarget modes.

This is an experimental implementation. It has been checked against the Blender 5.2 Python API documentation and the repository's MetaHuman FBX bone names, but it has **not** yet been runtime-tested inside Blender 5.2.

## Verified skeleton facts

The official NVIDIA Kimodo SOMA skeleton hierarchy includes:

```text
Hips
└─ Spine1
   └─ Spine2
      └─ Chest
         └─ Neck1
            └─ Neck2
               └─ Head
```

The lower body uses `LeftLeg` / `RightLeg` as thighs, `LeftShin` / `RightShin` as calves, followed by feet and toe bases.

The MetaHuman FBX in `hjw831/Kimodo-Motion-Studio` contains the expected target names, including `pelvis`, `spine_01` through `spine_05`, `neck_01`, `neck_02`, `thigh_l/r`, `calf_l/r`, `foot_l/r`, and `ball_l/r`.

## Changes in this branch

1. Corrected the SOMA-to-MetaHuman spine mapping:
   - `Spine1 → spine_01`
   - `Spine2 → spine_03`
   - `Chest → spine_05`
   - `Neck1 → neck_01`
   - `Neck2 → neck_02`

   SOMA has three main torso joints in this chain while MetaHuman has five spine segments. The mapping spans the target chain; the intermediate MetaHuman segments remain part of the target hierarchy and inherit motion.

2. Added a `REST_POSE` retarget mode:
   - Copy Rotation owner space: `LOCAL`
   - Copy Rotation target space: `LOCAL_OWNER_ORIENT`
   - Pelvis additionally receives world-space Copy Location.
   - This uses Blender's rest-orientation correction instead of treating Child Of inverse as a rest-pose calibration system.

3. The `MetaHuman Match` operator now selects `REST_POSE` for generated pairs. Existing modes remain available and the default for manually created rows is unchanged.

## Blender 5.2 test checklist

- [ ] Install this branch ZIP without changing the existing WSL settings.
- [ ] Import a Kimodo BVH generated with standard T-pose rest pose.
- [ ] Set the Kimodo armature as Source and the MetaHuman armature as Target.
- [ ] Run MetaHuman Match and verify the spine pairs listed above.
- [ ] Apply Constraints.
- [ ] Scrub a frame with a clear knee bend and compare source vs target knee direction.
- [ ] Check foot lift, ankle pitch, toe direction, and pelvis translation.
- [ ] Check arms at the sides and overhead to evaluate T-pose/A-pose orientation correction.
- [ ] Bake only after the live constraint result is acceptable.

## Known limitations / next work

- `LOCAL_OWNER_ORIENT` corrects corresponding bone rest-orientation differences, but its documented equivalence assumes parent bones are in rest pose. A full production retargeter may still need parent-aware pose-delta conversion or a sampled bake solver.
- The spine mapping is a pragmatic three-to-five segment correspondence, not a physically exact distribution of torso bend.
- Foot contact, root trajectory scale, and end-effector placement are not yet solved by this change.
- Do not describe this implementation as fully validated until the checklist is run in Blender 5.2 on the user's actual Kimodo motion and MetaHuman rig.
