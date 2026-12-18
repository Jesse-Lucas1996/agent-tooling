"""Export one collection to a verified GLB. Runs inside Blender; never saves the source.

blender -b SCENE.blend --python export.py -- DEST.glb SUBJECT FRAME MAX_TRIANGLES MAX_MESH_TRIANGLES MAX_UV_SETS
MAX_TRIANGLES is the whole file, MAX_MESH_TRIANGLES each mesh; 0 means no limit. Writes DEST.glb and DEST.stats.json only if every check passes.
"""
import json
from pathlib import Path
import struct
import sys

import bpy


def verify(path: Path, max_tris: int, max_mesh: int, max_uv: int) -> dict:
    with path.open("rb") as f:
        magic, version, size = struct.unpack("<4sII", f.read(12))
        jlen, jtype = struct.unpack("<II", f.read(8))
        data = json.loads(f.read(jlen))
    if magic != b"glTF" or version != 2 or size != path.stat().st_size or jtype != 0x4E4F534A:
        raise ValueError("not a valid GLB 2.0 file")
    if data.get("asset", {}).get("version") != "2.0":
        raise ValueError("glTF asset version is not 2.0")
    skinned = {n["mesh"] for n in data.get("nodes", []) if "skin" in n and "mesh" in n}
    stats = {"meshes": len(data.get("meshes", [])), "primitives": 0, "triangles": 0, "vertices": 0,
             "materials": len(data.get("materials", [])), "images": len(data.get("images", [])),
             "skins": len(data.get("skins", [])), "animations": [a.get("name") for a in data.get("animations", [])],
             "extensions_required": data.get("extensionsRequired", []), "bytes": size, "warnings": []}
    if not stats["meshes"]:
        raise ValueError("no meshes exported")
    for i, mesh in enumerate(data["meshes"]):
        uv_sets = 0
        mesh_tris = 0
        for prim in mesh["primitives"]:
            attrs = prim["attributes"]
            need = {"POSITION", "NORMAL"} | ({"JOINTS_0", "WEIGHTS_0"} if i in skinned else set())
            if need - attrs.keys():
                raise ValueError(f"{mesh.get('name', i)} is missing {sorted(need - attrs.keys())}")
            uv_sets = max(uv_sets, sum(k.startswith("TEXCOORD_") for k in attrs))
            stats["vertices"] += data["accessors"][attrs["POSITION"]]["count"]
            idx = prim.get("indices")
            tris = (data["accessors"][idx]["count"] if idx is not None else data["accessors"][attrs["POSITION"]]["count"]) // 3
            stats["triangles"] += tris
            mesh_tris += tris
            stats["primitives"] += 1
        stats["largest_mesh_triangles"] = max(stats.get("largest_mesh_triangles", 0), mesh_tris)
        if max_mesh and mesh_tris > max_mesh:
            raise ValueError(f"{mesh.get('name', i)} has {mesh_tris} triangles; the target allows {max_mesh} per mesh")
        if uv_sets == 0:
            stats["warnings"].append(f"{mesh.get('name', i)} has no UVs")
        if max_uv and uv_sets > max_uv:
            raise ValueError(f"{mesh.get('name', i)} has {uv_sets} UV sets; the target allows {max_uv}")
    if max_tris and stats["triangles"] > max_tris:
        raise ValueError(f"{stats['triangles']} triangles; the target allows {max_tris}")
    return stats


def main():
    dest, subject, frame, max_tris, max_mesh, max_uv = sys.argv[sys.argv.index("--") + 1:]
    dest = Path(dest)
    scene = bpy.context.scene
    scene.frame_set(int(frame))
    coll = bpy.data.collections[subject] if subject else (bpy.data.collections.get("ASSET") or scene.collection)
    objs = [o for o in coll.all_objects if not o.hide_render and o.type in {"MESH", "ARMATURE", "EMPTY"}]
    if not any(o.type == "MESH" for o in objs):
        raise ValueError(f"no visible meshes in collection {coll.name!r}")
    layer = bpy.context.view_layer
    objs = [o for o in objs if layer.objects.get(o.name)]  # excluded collections can't be selected
    for o in objs:
        o.hide_set(False)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = next(o for o in objs if o.type == "MESH")
    tmp = dest.with_suffix(".candidate.glb")
    animated = any(o.animation_data and o.animation_data.action for o in objs)
    bpy.ops.export_scene.gltf(
        filepath=str(tmp), export_format="GLB", use_selection=True, export_cameras=False, export_lights=False,
        export_yup=True, export_apply=True, export_normals=True, export_texcoords=True, export_materials="EXPORT",
        export_morph=True, export_skins=True, export_influence_nb=4, export_animations=animated, export_extras=False)
    try:
        stats = verify(tmp, int(max_tris), int(max_mesh), int(max_uv))
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    stats.update(source=bpy.data.filepath, subject=coll.name, frame=int(frame))
    tmp.replace(dest)
    dest.with_suffix(".stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    print("export: verified", json.dumps({k: stats[k] for k in ("meshes", "triangles", "vertices", "materials", "images", "skins")}))


main()
