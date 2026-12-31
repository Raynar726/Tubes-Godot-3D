import bpy
import bmesh
import math
import os


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def set_face_mat(faces, mat_index):
    for f in faces:
        f.material_index = mat_index


def add_box(bm, x0, x1, y0, y1, z0, z1, mat_index=0):
    v = [
        bm.verts.new((x0, y0, z0)),
        bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)),
        bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)),
        bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)),
        bm.verts.new((x0, y1, z1)),
    ]
    faces = [
        bm.faces.new((v[0], v[3], v[2], v[1])),
        bm.faces.new((v[4], v[5], v[6], v[7])),
        bm.faces.new((v[0], v[1], v[5], v[4])),
        bm.faces.new((v[2], v[3], v[7], v[6])),
        bm.faces.new((v[0], v[4], v[7], v[3])),
        bm.faces.new((v[1], v[2], v[6], v[5])),
    ]
    set_face_mat(faces, mat_index)


def add_cylinder_z(bm, cx, cy, z0, r0, z1, r1, segments=16, mat_index=0):
    bottom, top = [], []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        bottom.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0)))
        top.append(bm.verts.new((cx + r1 * ca, cy + r1 * sa, z1)))
    created = []
    for i in range(segments):
        ni = (i + 1) % segments
        created.append(bm.faces.new((bottom[i], bottom[ni], top[ni], top[i])))
    created.append(bm.faces.new(list(reversed(bottom))))
    created.append(bm.faces.new(top))
    set_face_mat(created, mat_index)


def add_cylinder_y(bm, cx, cz, y0, r0, y1, r1, segments=16, mat_index=0):
    # Buat silinder mendatar sepanjang sumbu Y untuk poros dan bantalan
    front, back = [], []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        front.append(bm.verts.new((cx + r0 * ca, y0, cz + r0 * sa)))
        back.append(bm.verts.new((cx + r1 * ca, y1, cz + r1 * sa)))
    created = []
    for i in range(segments):
        ni = (i + 1) % segments
        created.append(bm.faces.new((front[ni], front[i], back[i], back[ni])))
    created.append(bm.faces.new(front))
    created.append(bm.faces.new(list(reversed(back))))
    set_face_mat(created, mat_index)


def create_material(name, base_color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_poros_mesin():
    clear_scene()

    mat_batu = create_material("Mat_BatuAlas", (0.28, 0.28, 0.30, 1.0), roughness=0.88)
    mat_besi = create_material("Mat_BesiPoros", (0.18, 0.17, 0.16, 1.0), metallic=0.85, roughness=0.45)
    mat_kuningan = create_material("Mat_KuninganPoros", (0.76, 0.56, 0.22, 1.0), metallic=0.90, roughness=0.30)

    bm = bmesh.new()

    # Pedestal batu bertingkat dengan alas tepat di z = 0
    add_box(bm, -0.92, 0.92, -0.46, 0.46, 0.0, 0.16, mat_index=0)
    add_box(bm, -0.80, 0.80, -0.36, 0.36, 0.16, 0.32, mat_index=0)

    # Dua tiang penopang rangka logam kiri & kanan beserta flensa dan baut
    for side in (-1.0, 1.0):
        cx = side * 0.68
        add_box(bm, cx - 0.105, cx + 0.105, -0.26, 0.26, 0.32, 0.39, mat_index=1)
        for bx_off in (-0.065, 0.065):
            for by_off in (-0.215, 0.215):
                add_cylinder_z(bm, cx + bx_off, by_off, 0.39, 0.020, 0.425, 0.020, segments=6, mat_index=2)
        add_box(bm, cx - 0.065, cx + 0.065, -0.17, 0.17, 0.39, 1.90, mat_index=1)
        add_box(bm, cx - 0.085, cx + 0.085, -0.19, 0.19, 1.82, 1.90, mat_index=2)

    # Balok atas rangka dan aksen mahkota tengah kuningan
    add_box(bm, -0.79, 0.79, -0.19, 0.19, 1.90, 2.04, mat_index=1)
    add_box(bm, -0.22, 0.22, -0.20, 0.20, 2.04, 2.13, mat_index=2)
    add_box(bm, -0.09, 0.09, -0.09, 0.09, 2.13, 2.22, mat_index=1)

    # Balok horizontal penyangga bantalan dan tiang pengaku tengah
    shaft_xs = (-0.28, 0.28)
    shaft_zs = (0.90, 1.46)
    for sz in shaft_zs:
        add_box(bm, -0.615, 0.615, -0.13, 0.13, sz - 0.085, sz + 0.085, mat_index=1)
    add_box(bm, -0.05, 0.05, -0.09, 0.09, 0.32, 0.815, mat_index=1)
    add_box(bm, -0.05, 0.05, -0.09, 0.09, 0.985, 1.375, mat_index=1)
    add_box(bm, -0.05, 0.05, -0.09, 0.09, 1.545, 1.90, mat_index=1)

    # Empat as silinder horizontal menghadap ke depan (-Y Blender / +Z Godot)
    for sx in shaft_xs:
        for sz in shaft_zs:
            # Rumah bantalan depan dan belakang
            add_cylinder_y(bm, sx, sz, -0.18, 0.115, -0.13, 0.125, segments=16, mat_index=1)
            add_cylinder_y(bm, sx, sz, 0.13, 0.125, 0.18, 0.115, segments=16, mat_index=1)
            # Cincin penahan kuningan di pangkal poros
            add_cylinder_y(bm, sx, sz, -0.225, 0.088, -0.18, 0.096, segments=16, mat_index=2)
            add_cylinder_y(bm, sx, sz, 0.18, 0.096, 0.225, 0.088, segments=16, mat_index=2)
            # Batang poros utama tempat memasang roda gigi
            add_cylinder_y(bm, sx, sz, -0.46, 0.052, 0.27, 0.052, segments=16, mat_index=1)
            # Mur pengunci depan dan penutup belakang
            add_cylinder_y(bm, sx, sz, -0.49, 0.064, -0.46, 0.064, segments=8, mat_index=2)
            add_cylinder_y(bm, sx, sz, -0.52, 0.036, -0.49, 0.048, segments=8, mat_index=1)
            add_cylinder_y(bm, sx, sz, 0.27, 0.060, 0.30, 0.045, segments=8, mat_index=2)

    # Tuas pengunci pada sisi luar tiang kanan
    add_box(bm, 0.745, 0.88, -0.025, 0.025, 1.06, 1.11, mat_index=1)
    add_cylinder_z(bm, 0.88, 0.0, 1.03, 0.034, 1.14, 0.034, segments=8, mat_index=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("PorosMesinMesh")
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = False
    for mat in (mat_batu, mat_besi, mat_kuningan):
        mesh.materials.append(mat)

    obj = bpy.data.objects.new("PorosMesin", mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    return obj


def export_glb(filename="poros_mesin.glb"):
    base_dir = bpy.path.abspath("//")
    if not base_dir:
        base_dir = os.path.join(os.path.expanduser("~"), "Tubes-Godot-3D")
    export_dir = os.path.join(base_dir, "assets", "models")
    os.makedirs(export_dir, exist_ok=True)
    export_path = os.path.join(export_dir, filename)
    bpy.ops.export_scene.gltf(filepath=export_path, export_format="GLB", use_selection=True)
    print(f"[OK] Berhasil ekspor ke: {export_path}")


if __name__ == "__main__":
    build_poros_mesin()
    export_glb("poros_mesin.glb")