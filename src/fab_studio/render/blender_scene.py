"""Blender Cycles studio lighting, auto-framing camera, and render helper.

Run inside Blender to render an exported GLB model from front-3/4 or rear-3/4 angles:
    blender --background --python -m fab_studio.render.blender_scene -- \
        out/model.glb out/preview_front.png front
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class MaterialPreset:
    """Principled BSDF material parameters for fabrication renders."""

    name: str
    base_color_rgba: tuple[float, float, float, float]
    metallic: float
    roughness: float


MATERIAL_PRESETS: dict[str, MaterialPreset] = {
    "aluminum_6063": MaterialPreset("Aluminum_6063", (0.72, 0.74, 0.76, 1.0), 0.92, 0.28),
    "black_anodized": MaterialPreset("Black_Anodized", (0.05, 0.05, 0.06, 1.0), 0.85, 0.32),
    "tin_cloth_tan": MaterialPreset("Tin_Cloth_Tan", (0.42, 0.31, 0.19, 1.0), 0.0, 0.78),
    "otter_green": MaterialPreset("Otter_Green", (0.16, 0.21, 0.15, 1.0), 0.0, 0.80),
    "bridle_java": MaterialPreset("Bridle_Java", (0.21, 0.11, 0.06, 1.0), 0.0, 0.45),
    "wool_felt_charcoal": MaterialPreset("Wool_Felt_Charcoal", (0.12, 0.12, 0.13, 1.0), 0.0, 0.92),
    "birch_ply": MaterialPreset("Birch_Ply", (0.76, 0.64, 0.48, 1.0), 0.0, 0.52),
    "walnut_butcher_block": MaterialPreset(
        "Walnut_Butcher_Block", (0.29, 0.16, 0.09, 1.0), 0.0, 0.44
    ),
}


def render_glb_in_blender(
    glb_path: Path,
    output_png: Path,
    *,
    view: str = "front",
    samples: int = 48,
) -> None:
    """Import a GLB into a studio scene, frame the model, and render with Cycles."""
    try:
        import bpy  # type: ignore[import-not-found]
        from mathutils import Vector  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "render_glb_in_blender must run inside Blender's embedded Python interpreter."
        ) from exc

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000
    scene.render.filepath = str(output_png.resolve())

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    if world.node_tree is not None:
        bg_node = world.node_tree.nodes.get("Background")
        if bg_node is not None:
            bg_node.inputs[0].default_value = (0.04, 0.04, 0.045, 1.0)
            bg_node.inputs[1].default_value = 0.6

    bpy.ops.import_scene.gltf(filepath=str(glb_path.resolve()))

    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"No meshes imported from {glb_path}")

    min_v = Vector((math.inf, math.inf, math.inf))
    max_v = Vector((-math.inf, -math.inf, -math.inf))
    for obj in meshes:
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            min_v.x = min(min_v.x, wc.x)
            min_v.y = min(min_v.y, wc.y)
            min_v.z = min(min_v.z, wc.z)
            max_v.x = max(max_v.x, wc.x)
            max_v.y = max(max_v.y, wc.y)
            max_v.z = max(max_v.z, wc.z)

    center = (min_v + max_v) * 0.5
    extent = max_v - min_v
    radius = max(extent.length * 0.5, 0.1)

    bpy.ops.mesh.primitive_plane_add(size=radius * 12.0, location=(center.x, center.y, min_v.z))
    floor = bpy.context.active_object
    floor_mat = bpy.data.materials.new("StudioFloor")
    if floor_mat.node_tree is not None:
        bsdf = floor_mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.08, 0.08, 0.085, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.85
    floor.data.materials.append(floor_mat)

    power_scale = (radius / 1.0) ** 2
    key_pos = Vector(
        (center.x + radius * 1.8, center.y - radius * 2.2, center.z + radius * 2.0)
    )
    fill_pos = Vector(
        (center.x - radius * 2.1, center.y - radius * 1.6, center.z + radius * 1.4)
    )
    rim_pos = Vector((center.x, center.y + radius * 2.4, center.z + radius * 1.8))
    lights = [
        ("Key_Light", key_pos, 320.0 * power_scale),
        ("Fill_Light", fill_pos, 160.0 * power_scale),
        ("Rim_Light", rim_pos, 220.0 * power_scale),
    ]
    for name, loc, energy in lights:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.size = radius * 1.4
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        lobj.location = loc
        direction = center - loc
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lobj)

    cam_data = bpy.data.cameras.new(name="Studio_Camera")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new(name="Studio_Camera", object_data=cam_data)
    if view == "rear":
        cam_loc = Vector(
            (center.x - radius * 1.75, center.y + radius * 2.05, center.z + radius * 1.05)
        )
    else:
        cam_loc = Vector(
            (center.x + radius * 1.75, center.y - radius * 2.15, center.z + radius * 1.05)
        )
    cam_obj.location = cam_loc
    cam_obj.rotation_euler = (center - cam_loc).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1 :]
        if len(args) >= 2:
            view_arg = args[2] if len(args) >= 3 else "front"
            render_glb_in_blender(Path(args[0]), Path(args[1]), view=view_arg)
