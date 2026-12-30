"""Run inside Blender in background mode. Only execute trusted scene recipes."""

import json
import math
import runpy
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pixelscene import Scene
from pixelscene.light import illuminate, load_rig
from pixelscene.project import camera_basis, project


def build(recipe):
    if recipe.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(recipe), load_ui=False, use_scripts=False)
        sc = bpy.context.scene
        if "pixelscene" not in sc:
            raise ValueError("Expected a PixelScene Blender project")
        return sc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sys.path.insert(1, str(recipe.parent))
    module = runpy.run_path(str(recipe))
    src = module["build"]()
    sc["pixelscene"] = json.dumps({"camera": src.camera, "materials": src.materials})
    mats = {}
    for key, spec in src.materials.items():
        mat = bpy.data.materials.new(key)
        mat["pixelscene"] = key
        mat.diffuse_color = [v / 255 for v in spec["rgb"]] + [1]
        mats[key] = mat
    objects = {}
    groups = {}
    for order, (key, part) in enumerate(src.parts.items()):
        mesh = bpy.data.meshes.new(key)
        verts = {}
        faces = []
        slots = {}
        indices = []
        for tri, mat in zip(part.triangles, part.materials):
            face = [verts.setdefault(tuple(p), len(verts)) for p in tri]
            if len(set(face)) < 3:
                continue
            faces.append(face)
            indices.append(slots.setdefault(mat, len(slots)))
        mesh.from_pydata(list(verts), [], faces)
        for name in slots:
            mesh.materials.append(mats[name])
        mesh.polygons.foreach_set("material_index", np.asarray(indices, dtype=np.int32))
        mesh.update()
        # Recipe prisms may have identically wound top and bottom caps.
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        ob = bpy.data.objects.new(key, mesh)
        if part.group not in groups:
            groups[part.group] = bpy.data.collections.new(part.group)
            sc.collection.children.link(groups[part.group])
        groups[part.group].objects.link(ob)
        ob.location = part.origin
        ob["part_id"], ob["group"], ob["order"] = key, part.group, order
        if part.decals:
            ob["decals"] = json.dumps(part.decals)
        objects[key] = ob
    bpy.context.view_layer.update()
    if "refine" in module:
        module["refine"](bpy, objects, mats)
    return sc


def extract(sc, omit):
    config = json.loads(sc["pixelscene"])
    result = Scene(**config["camera"])
    result.materials = config["materials"]
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in sorted(sc.objects, key=lambda v: v.get("order", 999999)):
        if obj.type != "MESH":
            continue
        if "part_id" not in obj:
            raise ValueError("Missing part_id for mesh " + obj.name)
        key = obj["part_id"]
        obj.hide_render = key in omit
        ev = obj.evaluated_get(graph)
        matrix = ev.matrix_world.copy()
        part = result.part(key, matrix.translation, obj.get("group", "scene"))
        for decal in json.loads(obj.get("decals", "[]")):
            decal["anchor"] = list(matrix.to_3x3() @ Vector(decal["anchor"]))
            part.decals.append(decal)
        mesh = ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            vertices = np.array([tuple(matrix.to_3x3() @ v.co) for v in mesh.vertices])
            for tri in mesh.loop_triangles:
                mat = mesh.materials[tri.material_index]
                name = mat.get("pixelscene", mat.name)
                if name not in result.materials:
                    raise ValueError(f"Unregistered material {name} on {key}")
                part.triangles.append(vertices[list(tri.vertices)])
                part.materials.append(name)
        finally:
            ev.to_mesh_clear()
    return result


def setup(sc, model, rig, omit, samples):
    for ob in list(sc.objects):
        if ob.get("studio_rig"):
            bpy.data.objects.remove(ob, do_unlink=True)

    def mount(data, position):
        ob = bpy.data.objects.new(data.name, data)
        ob["studio_rig"] = True
        sc.collection.objects.link(ob)
        ob.location = position
        return ob

    cam = model.camera
    w, h = cam["size"]
    basis = camera_basis(cam)
    distance = max(
        np.abs(np.asarray(p.triangles) + p.origin).max()
        for p in model.parts.values()
        if p.triangles
    )
    length = max(10, distance * 3 + 5)
    center = np.linalg.solve(basis, [w / 2 - cam["offset"], h / 2 - cam["base"], 0])
    data = bpy.data.cameras.new("PixelScene")
    data.type = "ORTHO"
    data.ortho_scale = max(w, h) / cam["scale"]
    data.clip_end = length * 2
    sc.camera = mount(data, center + basis[2] * length)
    sc.camera.rotation_euler = Vector(-basis[2]).to_track_quat("-Z", "Y").to_euler()
    key = bpy.data.lights.new("Key", "SUN")
    key.energy = 4.0 * sum(rig["direct"]) / 3
    key.angle = 0.025
    sun = Vector(rig["sun"]).normalized()
    mount(key, sun * length).rotation_euler = (-sun).to_track_quat("-Z", "Y").to_euler()
    fill = bpy.data.lights.new("Front fill", "AREA")
    fill.size = data.ortho_scale
    fill.energy = fill.size**2 * 0.6
    mount(fill, center + basis[2] * data.ortho_scale).rotation_euler = sc.camera.rotation_euler
    for lamp in rig.get("lamps", []):
        if lamp["part"] in omit:
            continue
        bulb = bpy.data.lights.new("Lamp", "POINT")
        bulb.energy = lamp["power"] * lamp["radius"] ** 2 * 0.92
        bulb.shadow_soft_size = lamp["radius"] * 0.023
        mount(bulb, Vector(model.parts[lamp["part"]].origin) + Vector(lamp["offset"]))
    if sc.world is None:
        sc.world = bpy.data.worlds.new("Sky")
    sc.world.use_nodes = False
    sc.world.color = [sum(rig["ambient"]) / 5] * 3
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = "//clay.png"
    clay = bpy.data.materials.get("PS_Clay") or bpy.data.materials.new("PS_Clay")
    clay.diffuse_color = (0.56, 0.56, 0.56, 1)
    bpy.context.view_layer.material_override = clay


def tracer(count, transport="studio"):
    if transport == "atelier":
        from pixelscene.atelier.transport import integrator

        def registered(tri, world, normal, sun, lamps):
            tree = BVHTree.FromPolygons(
                tri.reshape(-1, 3), np.arange(tri.size // 3).reshape(-1, 3), all_triangles=True
            )
            sources = [(Vector(p), r, k) for p, r, k in lamps]
            sample = integrator(tree.ray_cast, Vector(sun), sources, count)
            energy = np.empty((3, len(world)))
            for i, (p, n) in enumerate(zip(world, normal)):
                energy[:, i] = sample(Vector(p), Vector(n))
            return energy

        return registered
    # Fixed spherical spiral. Integrate the hemisphere facing each receiver.
    directions = []
    for k in range(count):
        z = (k + 0.5) * 2 / count - 1
        r = math.sqrt(1 - z * z)
        directions.append(Vector((r * math.cos(k * 2.399963), r * math.sin(k * 2.399963), z)))

    def trace(tri, world, normal, sun, lamps):
        tree = BVHTree.FromPolygons(
            tri.reshape(-1, 3), np.arange(tri.size // 3).reshape(-1, 3), all_triangles=True
        )
        ray = tree.ray_cast
        axis = Vector(sun)
        u = axis.orthogonal().normalized() * 0.009
        v = axis.cross(u)
        keys = [(axis + offset).normalized() for offset in (u, -u, v, -v)]
        lights = [(Vector(p), radius, power) for p, radius, power in lamps]
        out = np.zeros((3, len(world)), dtype=float)
        for i, (point, n) in enumerate(zip(world, normal)):
            n = Vector(n)
            start = Vector(point) + n * 0.015
            out[0, i] = sum(ray(start, d)[0] is None for d in keys) / len(keys)
            weight = occlusion = 0.0
            for d in directions:
                facing = n.dot(d)
                if facing <= 0:
                    continue
                weight += facing
                hit = ray(start, d, 18.0)[3]
                if hit is not None:
                    occlusion += facing * (1 - hit / 18.0) ** 1.5
            out[1, i] = max(0.20, 1 - occlusion / max(weight, 0.001))
            for pos, radius, power in lights:
                delta = pos - start
                dist = delta.length
                if dist >= radius or n.dot(delta) <= 0:
                    continue
                d = delta.normalized()
                if ray(start, d, dist)[0] is None:
                    out[2, i] += power * (1 - dist / radius) ** 2 * n.dot(d)
        return out

    return trace


def main():
    if sys.argv[sys.argv.index("--") + 1] == "--lighting":
        out = Path(sys.argv[sys.argv.index("--") + 2])
        settings = json.loads((out / "studio.json").read_text("utf8"))
        illuminate(
            out / "geometry.npz",
            out / "rig.json",
            out / "light.npz",
            trace=tracer(settings["rays"], settings.get("transport", "studio")),
        )
        return
    recipe, preset, dest, samples, rays, clay, transport, *omit = sys.argv[
        sys.argv.index("--") + 1 :
    ]
    out = Path(dest)
    start = time.perf_counter()
    sc = build(Path(recipe))
    model = extract(sc, omit)
    project(model, out / "geometry.npz", omit)
    meta = {
        "parts": [{"id": k, "origin": p.origin} for k, p in model.parts.items()],
        "omitted": omit,
    }
    rig, _ = load_rig(meta, preset)
    setup(sc, model, rig, omit, int(samples))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(out / "scene.blend"), check_existing=False, compress=True
    )
    built = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    done = time.perf_counter()
    if not int(clay):
        illuminate(
            out / "geometry.npz", preset, out / "light.npz", trace=tracer(int(rays), transport)
        )
    stats = {
        "blender": bpy.app.version_string,
        "samples": int(samples),
        "rays": int(rays),
        "transport": transport,
        "backend": "Cycles clay / Blender BVH / PixelScene raster",
        "camera": model.camera,
        "palette": model.materials,
        "parts": [k for k in model.parts if k not in omit],
        "omitted": omit,
        "rig": rig,
        "build_s": built - start,
        "clay_s": done - built,
        "light_s": time.perf_counter() - done,
    }
    (out / "studio.json").write_text(json.dumps(stats, indent=2) + "\n", "utf8")


if __name__ == "__main__":
    main()
