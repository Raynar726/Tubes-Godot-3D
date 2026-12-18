import bpy
import bmesh
import math
import os


def clear_scene():
    """Hapus objek dan data mesh/material lama tanpa mereset tata letak UI Blender."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def add_ring(bm, angles, r_in, r_out_list, z0, z1):
    """Bangun cincin berlubang tertutup (quad) di antara z0 dan z1."""
    n = len(angles)
    b_in, b_out, t_in, t_out = [], [], [], []

    for i, ang in enumerate(angles):
        ca, sa = math.cos(ang), math.sin(ang)
        ro = r_out_list[i]
        b_in.append(bm.verts.new((r_in * ca, r_in * sa, z0)))
        b_out.append(bm.verts.new((ro * ca, ro * sa, z0)))
        t_in.append(bm.verts.new((r_in * ca, r_in * sa, z1)))
        t_out.append(bm.verts.new((ro * ca, ro * sa, z1)))

    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((t_in[i], t_out[i], t_out[ni], t_in[ni]))      # Atas
        bm.faces.new((b_in[i], b_in[ni], b_out[ni], b_out[i]))      # Bawah
        bm.faces.new((b_out[i], b_out[ni], t_out[ni], t_out[i]))    # Dinding luar
        bm.faces.new((b_in[i], t_in[i], t_in[ni], b_in[ni]))        # Lubang poros


def add_cylinder(bm, cx, cy, z0, z1, radius, segments=12):
    """Bangun silinder tertutup untuk detail paku keling / baut."""
    bottom, top = [], []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        x = cx + radius * math.cos(ang)
        y = cy + radius * math.sin(ang)
        bottom.append(bm.verts.new((x, y, z0)))
        top.append(bm.verts.new((x, y, z1)))

    for i in range(segments):
        ni = (i + 1) % segments
        bm.faces.new((bottom[i], bottom[ni], top[ni], top[i]))
    bm.faces.new(top)
    bm.faces.new(list(reversed(bottom)))


def create_brass_material(name="Mat_Kuningan"):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.78, 0.56, 0.20, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.88
        bsdf.inputs["Roughness"].default_value = 0.34
    return mat


def build_roda_gigi(
    num_teeth=12,
    r_hole=0.075,
    r_root=0.22,
    r_tip=0.28,
    thickness=0.07,
    hub_r_out=0.125,
    hub_extra_h=0.025,
    rivet_count=6,
    rivet_ring_r=0.175,
    rivet_r=0.014,
    rivet_h=0.016,
):
    clear_scene()

    mesh = bpy.data.meshes.new("RodaGigiKuninganMesh")
    obj = bpy.data.objects.new("RodaGigiKuningan", mesh)
    bpy.context.collection.objects.link(obj)

    bm = bmesh.new()

    # 1. Profil luar gigi roda dengan perulangan trigonometri
    angles = []
    r_outer = []
    sector = (2.0 * math.pi) / num_teeth
    for i in range(num_teeth):
        base = i * sector
        angles.extend([
            base + sector * 0.16,
            base + sector * 0.26,
            base + sector * 0.52,
            base + sector * 0.62,
        ])
        r_outer.extend([r_root, r_tip, r_tip, r_root])

    add_ring(bm, angles, r_hole, r_outer, 0.0, thickness)

    # 2. Cincin poros (hub collar) di sisi atas
    hub_segs = 32
    hub_angles = [2.0 * math.pi * i / hub_segs for i in range(hub_segs)]
    add_ring(bm, hub_angles, r_hole, [hub_r_out] * hub_segs, thickness, thickness + hub_extra_h)

    # 3. Enam paku keling melingkar di permukaan atas
    for i in range(rivet_count):
        ang = 2.0 * math.pi * i / rivet_count
        cx = rivet_ring_r * math.cos(ang)
        cy = rivet_ring_r * math.sin(ang)
        add_cylinder(bm, cx, cy, thickness, thickness + rivet_h, rivet_r, segments=12)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    # Pastikan origin tetap di (0, 0, 0) / alas z = 0
    obj.location = (0.0, 0.0, 0.0)

    # Terapkan material kuningan
    mat = create_brass_material()
    obj.data.materials.append(mat)

    # Flat shading agar tepi gigi tetap tegas saat diimpor ke Godot
    for poly in mesh.polygons:
        poly.use_smooth = False

    # Pilih objek untuk ekspor GLB
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    return obj


def export_glb(filename="roda_gigi.glb"):
    # Jika .blend belum disimpan, arahkan ke folder ~/Tubes-Godot-3D/assets/models
    base_dir = bpy.path.abspath("//")
    if not base_dir:
        base_dir = os.path.join(os.path.expanduser("~"), "Tubes-Godot-3D")

    export_dir = os.path.join(base_dir, "assets", "models")
    os.makedirs(export_dir, exist_ok=True)
    export_path = os.path.join(export_dir, filename)

    bpy.ops.export_scene.gltf(
        filepath=export_path,
        export_format="GLB",
        use_selection=True,
    )
    print(f"[OK] Berhasil ekspor ke: {export_path}")


if __name__ == "__main__":
    build_roda_gigi()
    export_glb("roda_gigi.glb")