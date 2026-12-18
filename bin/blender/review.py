"""Technical inspection + orbit renders of one collection. Runs inside Blender; never saves the source.

blender -b SCENE.blend --python review.py -- OUT_DIR SUBJECT FRAME VIEWS SIZE SAMPLES CLAY(0|1)
Writes OUT_DIR/inspection.json and OUT_DIR/angle-XXX.png.
"""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

RENDERABLE = {"MESH", "CURVE", "SURFACE", "FONT", "META"}


def subject_collection(scene, name):
    if name:
        if name not in bpy.data.collections:
            raise ValueError(f"No collection named {name!r}; choose the subject with --subject")
        return bpy.data.collections[name]
    return bpy.data.collections.get("ASSET") or scene.collection


def inspect(scene, coll):
    graph = bpy.context.evaluated_depsgraph_get()
    rep = {"subject": coll.name, "frame": scene.frame_current, "objects": [], "triangles": 0,
           "vertices": 0, "errors": [], "warnings": [], "materials": {}}
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for o in coll.all_objects:
        if o.type not in RENDERABLE or o.hide_render:
            continue
        ev = o.evaluated_get(graph)
        mesh = ev.to_mesh()
        mesh.calc_loop_triangles()
        info = {"name": o.name, "vertices": len(mesh.vertices), "triangles": len(mesh.loop_triangles),
                "uv_maps": [uv.name for uv in mesh.uv_layers]}
        rep["objects"].append(info)
        rep["triangles"] += info["triangles"]
        rep["vertices"] += info["vertices"]

        def issue(msg, blocking=True):
            rep["errors" if blocking else "warnings"].append(f"{o.name}: {msg}")

        if not info["triangles"]:
            issue("no renderable triangles")
            ev.to_mesh_clear()
            continue
        m = np.array(ev.matrix_world)
        if np.linalg.det(m[:3, :3]) <= 0:
            issue("mirrored (negative scale) or collapsed transform; apply scale before export")
        v = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3).astype(float) @ m[:3, :3].T + m[:3, 3]
        if not np.isfinite(v).all():
            issue("non-finite vertex positions")
        lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0))
        t = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", t)
        a, b, c = v[t.reshape(-1, 3)].transpose(1, 0, 2)
        area2 = np.linalg.norm(np.cross(b - a, c - a), axis=1)
        info["surface_m2"] = float(area2.sum() / 2)
        if (n := int(np.count_nonzero(area2 <= 1e-12))):
            issue(f"{n} zero-area triangles")
        if not mesh.materials or any(s is None for s in mesh.materials):
            issue("missing material slot")
        if not mesh.uv_layers:
            issue("no UV map", False)
        elif len(mesh.uv_layers) > 1:
            issue(f"{len(mesh.uv_layers)} UV maps; some engines (e.g. Roblox) sample only one", False)
        arm = o.find_armature()
        if arm:
            bones = {b.name for b in arm.data.bones}
            groups = [g.name in bones for g in o.vertex_groups]
            bad = 0
            for vert in o.data.vertices:
                w = [g.weight for g in vert.groups if g.group < len(groups) and groups[g.group] and g.weight > 0]
                if len(w) > 4 or abs(sum(w) - 1) > 1e-3:
                    bad += 1
            if bad:
                issue(f"{bad} vertices with more than 4 influences or unnormalised weights")
        for poly in mesh.polygons:
            if poly.material_index < len(mesh.materials) and mesh.materials[poly.material_index]:
                k = mesh.materials[poly.material_index].name
                rep["materials"][k] = rep["materials"].get(k, 0) + len(poly.vertices) - 2
        ev.to_mesh_clear()
    if not rep["objects"]:
        rep["errors"].append("no visible meshes in the subject collection")
        return rep, None
    for img in bpy.data.images:
        if img.source == "FILE" and img.users and not img.packed_file and not Path(bpy.path.abspath(img.filepath)).is_file():
            rep["errors"].append(f"missing image file {img.filepath!r}")
    rep["bounds_m"] = [lo.tolist(), hi.tolist()]
    rep["dimensions_m"] = (hi - lo).tolist()
    if abs(lo[2]) > 0.01:
        rep["warnings"].append(f"lowest point is at z={lo[2]:.3f} m; standing subjects and props usually rest on z=0")
    return rep, (lo, hi)


def stage(scene, coll, bounds, size, samples, clay):
    """Temporary camera, lights and neutral world for review renders (the file is never saved)."""
    lo, hi = bounds
    centre = Vector(((lo + hi) / 2).tolist())
    radius = max(float(np.linalg.norm(hi - lo)) / 2, 1e-3)
    cam = bpy.data.objects.new("_review_cam", bpy.data.cameras.new("_review_cam"))
    cam.data.lens = 50
    cam.data.clip_end = radius * 100
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name, rot, energy in (("_key", (50, 0, 35), 2.2), ("_fill", (65, 0, -120), 0.5), ("_rim", (110, 0, 180), 1.0)):
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "SUN"))
        light.data.energy = energy
        light.rotation_euler = [math.radians(x) for x in rot]
        scene.collection.objects.link(light)
    world = bpy.data.worlds.new("_review_world")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.42, 0.44, 0.47, 1)
    bg.inputs[1].default_value = 0.35
    scene.world = world
    try:
        scene.render.engine = "CYCLES"
    except TypeError:
        pass
    if scene.render.engine == "CYCLES":
        scene.cycles.device = "CPU"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    if clay:
        mat = bpy.data.materials.new("_clay")
        mat.use_nodes = True
        p = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value = (0.62, 0.6, 0.57, 1)
        p.inputs["Roughness"].default_value = 0.6
        bpy.context.view_layer.material_override = mat
    # hide everything that is not the subject so the frame shows only the asset
    subject = set(coll.all_objects)
    for o in scene.objects:
        if o.type in RENDERABLE and o not in subject:
            o.hide_render = True
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else scene.view_settings.view_transform
    dist = radius / math.sin(cam.data.angle / 2) * 1.12  # whole bounding sphere inside the view cone
    return cam, centre, dist


def main():
    out, subject, frame, views, size, samples, clay = sys.argv[sys.argv.index("--") + 1:]
    out = Path(out)
    scene = bpy.context.scene
    scene.frame_set(int(frame))
    coll = subject_collection(scene, subject)
    rep, bounds = inspect(scene, coll)
    rep["source"] = bpy.data.filepath
    (out / "inspection.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n")
    print("review:", rep["triangles"], "triangles,", len(rep["errors"]), "errors,", len(rep["warnings"]), "warnings")
    if bounds is None or int(views) == 0:
        return
    cam, centre, dist = stage(scene, coll, bounds, int(size), int(samples), clay == "1")
    for j in range(int(views)):
        yaw = 2 * math.pi * j / int(views)
        elev = math.radians(12)
        cam.location = centre + Vector((math.sin(yaw) * math.cos(elev), -math.cos(yaw) * math.cos(elev), math.sin(elev))) * dist
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out / ("angle-%03d.png" % round(math.degrees(yaw))))
        bpy.ops.render.render(write_still=True)


main()
