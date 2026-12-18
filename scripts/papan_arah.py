import bpy
import bmesh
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


def add_pyramid_frustum(bm, half_w0, half_w1, z0, z1, mat_index=0):
    b = [
        bm.verts.new((-half_w0, -half_w0, z0)),
        bm.verts.new((half_w0, -half_w0, z0)),
        bm.verts.new((half_w0, half_w0, z0)),
        bm.verts.new((-half_w0, half_w0, z0)),
    ]
    t = [
        bm.verts.new((-half_w1, -half_w1, z1)),
        bm.verts.new((half_w1, -half_w1, z1)),
        bm.verts.new((half_w1, half_w1, z1)),
        bm.verts.new((-half_w1, half_w1, z1)),
    ]
    faces = [
        bm.faces.new(list(reversed(b))),
        bm.faces.new(t),
    ]
    for i in range(4):
        ni = (i + 1) % 4
        faces.append(bm.faces.new((b[i], b[ni], t[ni], t[i])))
    set_face_mat(faces, mat_index)


def add_prism_xz(bm, pts_xz, y0, y1, mat_index=0):
    front = [bm.verts.new((x, y0, z)) for (x, z) in pts_xz]
    back = [bm.verts.new((x, y1, z)) for (x, z) in pts_xz]
    created = [
        bm.faces.new(front),
        bm.faces.new(list(reversed(back))),
    ]
    n = len(pts_xz)
    for i in range(n):
        ni = (i + 1) % n
        created.append(bm.faces.new((front[i], back[i], back[ni], front[ni])))
    set_face_mat(created, mat_index)


def create_material(name, base_color, metallic=0.0, roughness=0.6):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_papan_arah():
    clear_scene()

    mat_kayu_tiang = create_material("Mat_KayuTiang", (0.20, 0.12, 0.07, 1.0), roughness=0.78)
    mat_kayu_papan = create_material("Mat_KayuPapan", (0.38, 0.24, 0.13, 1.0), roughness=0.70)
    mat_batu = create_material("Mat_BatuAlas", (0.30, 0.30, 0.31, 1.0), roughness=0.88)
    mat_besi = create_material("Mat_BesiBaut", (0.16, 0.15, 0.14, 1.0), metallic=0.82, roughness=0.48)

    bm = bmesh.new()

    # 1. Dudukan batu bertingkat (alas tepat di z = 0)
    add_box(bm, -0.17, 0.17, -0.17, 0.17, 0.0, 0.08, mat_index=2)
    add_box(bm, -0.12, 0.12, -0.12, 0.12, 0.08, 0.14, mat_index=2)

    # 2. Tiang kayu vertikal dan topi limas
    add_box(bm, -0.055, 0.055, -0.055, 0.055, 0.14, 1.85, mat_index=0)
    add_pyramid_frustum(bm, 0.072, 0.072, 1.85, 1.88, mat_index=0)
    add_pyramid_frustum(bm, 0.072, 0.012, 1.88, 1.95, mat_index=0)

    # 3. Bilah papan penunjuk Barat (-X: Ruang Arsip) — menghadap pemain di sisi -Y
    pts_barat = [
        (0.10, 1.48),
        (-0.56, 1.48),
        (-0.74, 1.58),
        (-0.56, 1.68),
        (0.10, 1.68),
    ]
    add_prism_xz(bm, pts_barat, y0=-0.085, y1=-0.055, mat_index=1)
    add_box(bm, -0.025, -0.007, -0.095, -0.085, 1.625, 1.643, mat_index=3)
    add_box(bm, 0.007, 0.025, -0.095, -0.085, 1.517, 1.535, mat_index=3)

    # 4. Bilah papan penunjuk Timur (+X: Ruang Gudang) — sedikit lebih rendah
    pts_timur = [
        (-0.10, 1.22),
        (0.56, 1.22),
        (0.74, 1.32),
        (0.56, 1.42),
        (-0.10, 1.42),
    ]
    add_prism_xz(bm, pts_timur, y0=-0.085, y1=-0.055, mat_index=1)
    add_box(bm, -0.025, -0.007, -0.095, -0.085, 1.365, 1.383, mat_index=3)
    add_box(bm, 0.007, 0.025, -0.095, -0.085, 1.257, 1.275, mat_index=3)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("PapanPenunjukArahMesh")
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = False
    for mat in (mat_kayu_tiang, mat_kayu_papan, mat_batu, mat_besi):
        mesh.materials.append(mat)

    obj = bpy.data.objects.new("PapanPenunjukArah", mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    return obj


def export_glb(filename="papan_arah.glb"):
    base_dir = bpy.path.abspath("//")
    if not base_dir:
        base_dir = os.path.join(os.path.expanduser("~"), "Tubes-Godot-3D")
    export_dir = os.path.join(base_dir, "assets", "models")
    os.makedirs(export_dir, exist_ok=True)
    export_path = os.path.join(export_dir, filename)
    bpy.ops.export_scene.gltf(filepath=export_path, export_format="GLB", use_selection=True)
    print(f"[OK] Berhasil ekspor ke: {export_path}")


if __name__ == "__main__":
    build_papan_arah()
    export_glb("papan_arah.glb")