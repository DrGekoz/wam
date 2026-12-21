"""Convert one WAM glTF (skinned body + skeleton) into a Unity-ready FBX.

Run inside Blender headless:

    blender.exe --background --python scripts/gltf_to_fbx.py -- body.gltf body.fbx

The glTF importer builds the armature and the skinned mesh; the FBX exporter
writes them with Blender's default Y-up / -Z-forward axes so Unity's own
X-mirror maps WAM's +X (character left) onto Unity's -X (character left) and
+Z forward stays forward.
"""
import sys

import bpy


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    if len(argv) < 2:
        raise SystemExit("usage: gltf_to_fbx.py -- in.gltf out.fbx")
    src, dst = argv[0], argv[1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=src)
    # Blender's glTF importer adds an "Icosphere" as the armature's bone
    # display shape. It is not part of the model and must not reach Unity as
    # a giant sphere parented to the character.
    for obj in list(bpy.data.objects):
        if obj.type == "MESH" and (obj.parent is None or obj.parent.type != "ARMATURE"):
            bpy.data.objects.remove(obj, do_unlink=True)
    for arm in bpy.data.objects:
        if arm.type == "ARMATURE":
            for pb in arm.pose.bones:
                pb.custom_shape = None
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.fbx(
        filepath=dst,
        use_selection=False,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=False,
        use_mesh_modifiers=False,
        mesh_smooth_type="FACE",
        axis_forward="-Z",
        axis_up="Y",
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",
        global_scale=1.0,
        use_space_transform=True,
        bake_space_transform=True,
    )
    print("WROTE", dst)


main()
