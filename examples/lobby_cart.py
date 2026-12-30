"""Native Blender extension to the hotel, with a removable brass luggage trolley."""

import itertools
from math import cos, pi, sin

from examples.lobby import hotel


def build():
    return hotel()


def refine(bpy, objects, materials):
    # The frame is one mesh with separate material indices, centred on the floor.
    import bmesh
    from mathutils import Matrix, Vector

    mesh = bpy.data.meshes.new("Trolley")
    names = ["brass", "iron", "velvet", "oak", "dark", "edge", "cloth"]
    for name in names:
        mesh.materials.append(materials[name])
    bm = bmesh.new()

    def finish(vertices, name):
        for v in vertices:
            for face in v.link_faces:
                face.material_index = names.index(name)

    def block(name, center, size):
        matrix = Matrix.Translation(center) @ Matrix.Diagonal((*size, 1))
        finish(bmesh.ops.create_cube(bm, size=1, matrix=matrix)["verts"], name)

    def rod(name, a, b, radius):
        p, q = Vector(a), Vector(b)
        matrix = (
            Matrix.Translation((p + q) / 2) @ (q - p).to_track_quat("Z", "Y").to_matrix().to_4x4()
        )
        verts = bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            segments=10,
            radius1=radius,
            radius2=radius,
            depth=(q - p).length,
            matrix=matrix,
        )["verts"]
        finish(verts, name)

    for x in (-21, 21):
        for y in (-8, 8):
            rod("iron", (x, y - 2, 4), (x, y + 2, 4), 4)
            rod("brass", (x, y - 2.5, 4), (x, y + 2.5, 4), 1.5)
    block("dark", (0, 0, 10), (53, 24, 6))
    block("brass", (0, 0, 12), (54, 25, 2))
    for y in (-9, 9):
        arc = [(22 * cos(i * pi / 12), y, 41 + 18 * sin(i * pi / 12)) for i in range(13)]
        for a, b in itertools.pairwise(arc):
            rod("brass", a, b, 1.5)
        for x in (-22, 22):
            rod("brass", (x, y, 12), (x, y, 42), 1.45)
    rod("brass", (0, -9, 59), (0, 9, 59), 1.8)
    for x, z, w, h, mat in [(0, 20, 35, 14, "velvet"), (-3, 32, 26, 10, "cloth")]:
        block(mat, (x, 0, z), (w, 15, h))
        for u in (-w * 0.3, w * 0.3):
            block("oak", (x + u, 0, z), (3, 16, h + 0.4))
            block("edge", (x + u, -8.4, z), (3, 1, 2))
        block("dark", (x, 0, z + h / 2 + 1), (8, 3, 2))
    bm.to_mesh(mesh)
    bm.free()
    cart = bpy.data.objects.new("Brass luggage trolley", mesh)
    bpy.context.scene.collection.objects.link(cart)
    cart.location = (103, 28, 0.25)
    cart["part_id"] = "trolley"
    cart["group"] = "reception"
    cart["order"] = len(objects)
    for ob in (objects["table"], cart):
        bevel = ob.modifiers.new("Small edge break", "BEVEL")
        bevel.width = 0.52
        bevel.segments = 2
        bevel.limit_method = "ANGLE"
