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

    # 1. Pedestal batu bertingkat (alas tepat di z = 0)
    add_box(bm, -0.34, 0.34, -0.34, 0.34, 0.0, 0.14, mat_index=0)
    add_box(bm, -0.26, 0.26, -0.26, 0.26, 0.14, 0.28, mat_index=0)

    # 2. Dudukan bantalan besi (flange bawah + 4 baut kuningan)
    add_cylinder_z(bm, 0.0, 0.0, 0.28, 0.22, 0.35, 0.20, segments=12, mat_index=1)
    for i in range(4):
        ang = math.pi / 4.0 + i * math.pi / 2.0
        bx, by = 0.17 * math.cos(ang), 0.17 * math.sin(ang)
        add_cylinder_z(bm, bx, by, 0.35, 0.022, 0.38, 0.022, segments=6, mat_index=2)

    # 3. Poros utama silinder vertikal + cincin pengunci kuningan
    add_cylinder_z(bm, 0.0, 0.0, 0.35, 0.095, 1.05, 0.095, segments=16, mat_index=1)
    add_cylinder_z(bm, 0.0, 0.0, 0.62, 0.125, 0.68, 0.125, segments=16, mat_index=2)
    add_cylinder_z(bm, 0.0, 0.0, 0.96, 0.135, 1.03, 0.135, segments=16, mat_index=2)

    # 4. Ujung pasak kotak (slot dudukan untuk Roda Gigi A-01 di Godot)
    add_box(bm, -0.055, 0.055, -0.055, 0.055, 1.05, 1.24, mat_index=1)
    add_cylinder_z(bm, 0.0, 0.0, 1.24, 0.068, 1.29, 0.048, segments=8, mat_index=2)

    # 5. Tuas pengunci samping (masuk sedikit ke x = 0.075 agar menyatu rapat dengan poros)
    add_box(bm, 0.075, 0.20, -0.025, 0.025, 0.72, 0.77, mat_index=1)
    add_cylinder_z(bm, 0.20, 0.0, 0.70, 0.032, 0.79, 0.032, segments=8, mat_index=2)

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