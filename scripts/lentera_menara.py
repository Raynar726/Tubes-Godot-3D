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
        bm.faces.new((v[0], v[3], v[2], v[1])),  # Bawah
        bm.faces.new((v[4], v[5], v[6], v[7])),  # Atas
        bm.faces.new((v[0], v[1], v[5], v[4])),  # Depan (-Y)
        bm.faces.new((v[2], v[3], v[7], v[6])),  # Belakang (+Y)
        bm.faces.new((v[0], v[4], v[7], v[3])),  # Kiri (-X)
        bm.faces.new((v[1], v[2], v[6], v[5])),  # Kanan (+X)
    ]
    set_face_mat(faces, mat_index)


def add_frustum_z(bm, cx, cy, z0, r0, z1, r1, segments=6, cap_bottom=True, cap_top=True, angle_offset=0.0, mat_index=0):
    bottom, top = [], []
    for i in range(segments):
        ang = angle_offset + 2.0 * math.pi * i / segments
        ca, sa = math.cos(ang), math.sin(ang)
        bottom.append(bm.verts.new((cx + r0 * ca, cy + r0 * sa, z0)))
        top.append(bm.verts.new((cx + r1 * ca, cy + r1 * sa, z1)))

    created = []
    for i in range(segments):
        ni = (i + 1) % segments
        created.append(bm.faces.new((bottom[i], bottom[ni], top[ni], top[i])))
    if cap_bottom and r0 > 0.0:
        created.append(bm.faces.new(list(reversed(bottom))))
    if cap_top and r1 > 0.0:
        created.append(bm.faces.new(top))
    set_face_mat(created, mat_index)


def add_bar_between(bm, p0, p1, half_w, mat_index=0):
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    tz = (dx / length, dy / length, dz / length)
    up = (0.0, 0.0, 1.0) if abs(tz[2]) < 0.9 else (1.0, 0.0, 0.0)
    ux = tz[1] * up[2] - tz[2] * up[1]
    uy = tz[2] * up[0] - tz[0] * up[2]
    uz = tz[0] * up[1] - tz[1] * up[0]
    ul = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
    u = (ux / ul, uy / ul, uz / ul)
    vx = tz[1] * u[2] - tz[2] * u[1]
    vy = tz[2] * u[0] - tz[0] * u[2]
    vz = tz[0] * u[1] - tz[1] * u[0]
    v = (vx, vy, vz)

    offsets = [(-half_w, -half_w), (half_w, -half_w), (half_w, half_w), (-half_w, half_w)]
    ring0 = [bm.verts.new((p0[0] + ox * u[0] + oy * v[0],
                           p0[1] + ox * u[1] + oy * v[1],
                           p0[2] + ox * u[2] + oy * v[2])) for ox, oy in offsets]
    ring1 = [bm.verts.new((p1[0] + ox * u[0] + oy * v[0],
                           p1[1] + ox * u[1] + oy * v[1],
                           p1[2] + ox * u[2] + oy * v[2])) for ox, oy in offsets]

    created = [
        bm.faces.new(list(reversed(ring0))),
        bm.faces.new(ring1),
    ]
    for i in range(4):
        ni = (i + 1) % 4
        created.append(bm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i])))
    set_face_mat(created, mat_index)


def bezier_yz(p0, p1, p2, steps=12):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        y = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        z = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pts.append((y, z))
    return pts


def add_swept_bar_yz(bm, pts_yz, half_w_x, half_h_n, mat_index=0):
    rings = []
    n = len(pts_yz)
    for i in range(n):
        if i == 0:
            dy = pts_yz[1][0] - pts_yz[0][0]
            dz = pts_yz[1][1] - pts_yz[0][1]
        elif i == n - 1:
            dy = pts_yz[-1][0] - pts_yz[-2][0]
            dz = pts_yz[-1][1] - pts_yz[-2][1]
        else:
            dy = pts_yz[i + 1][0] - pts_yz[i - 1][0]
            dz = pts_yz[i + 1][1] - pts_yz[i - 1][1]
        length = math.hypot(dy, dz) or 1.0
        ty, tz = dy / length, dz / length
        ny, nz = -tz, ty
        py, pz = pts_yz[i]
        ring = [
            bm.verts.new((-half_w_x, py + half_h_n * ny, pz + half_h_n * nz)),
            bm.verts.new((half_w_x, py + half_h_n * ny, pz + half_h_n * nz)),
            bm.verts.new((half_w_x, py - half_h_n * ny, pz - half_h_n * nz)),
            bm.verts.new((-half_w_x, py - half_h_n * ny, pz - half_h_n * nz)),
        ]
        rings.append(ring)

    created = [
        bm.faces.new(list(reversed(rings[0]))),
        bm.faces.new(rings[-1]),
    ]
    for i in range(n - 1):
        for j in range(4):
            nj = (j + 1) % 4
            created.append(bm.faces.new((rings[i][j], rings[i][nj], rings[i + 1][nj], rings[i + 1][j])))
    set_face_mat(created, mat_index)


def create_material(name, base_color, metallic=0.0, roughness=0.5, emission_color=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission_color is not None:
            em_input = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
            if em_input:
                em_input.default_value = emission_color
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def finalize_mesh(bm, name, materials, parent):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = False
    for mat in materials:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = parent
    return obj


def build_lentera_menara():
    clear_scene()

    mat_besi = create_material("Mat_BesiTua", (0.14, 0.13, 0.12, 1.0), metallic=0.85, roughness=0.50)
    mat_kuningan = create_material("Mat_KuninganAksen", (0.72, 0.50, 0.18, 1.0), metallic=0.85, roughness=0.35)
    mat_kaca = create_material(
        "Mat_KacaLentera",
        (1.0, 0.78, 0.30, 1.0),
        metallic=0.0,
        roughness=0.18,
        emission_color=(1.0, 0.68, 0.20, 1.0),
        emission_strength=4.5,
    )

    root = bpy.data.objects.new("LenteraDindingMenara", None)
    bpy.context.collection.objects.link(root)
    root.location = (0.0, 0.0, 0.0)

    cy = 0.28
    sides = 6
    ang_off = math.pi / 6.0

    # --- 1. Rangka, Braket Dinding, & Tudung Kerucut ---
    bm = bmesh.new()

    # Pelat braket dinding (alas tepat di z = 0)
    add_box(bm, -0.052, 0.052, 0.0, 0.024, 0.0, 0.50, mat_index=0)
    add_box(bm, -0.040, 0.040, 0.024, 0.032, 0.03, 0.47, mat_index=0)
    # Paku keling kuningan pada pelat dinding
    add_box(bm, -0.008, 0.008, 0.032, 0.038, 0.055, 0.071, mat_index=1)
    add_box(bm, -0.008, 0.008, 0.032, 0.038, 0.429, 0.445, mat_index=1)

    # Braket dinding lengkung atas & penopang lengkung bawah
    upper_arm = bezier_yz((0.015, 0.46), (0.14, 0.65), (cy, 0.54), steps=12)
    add_swept_bar_yz(bm, upper_arm, half_w_x=0.012, half_h_n=0.012, mat_index=0)
    lower_brace = bezier_yz((0.015, 0.30), (0.085, 0.40), upper_arm[5], steps=10)
    add_swept_bar_yz(bm, lower_brace, half_w_x=0.009, half_h_n=0.009, mat_index=0)

    # Ujung bawah & alas wadah lentera
    add_frustum_z(bm, 0.0, cy, 0.04, 0.010, 0.085, 0.042, segments=sides, angle_offset=ang_off, mat_index=1)
    add_frustum_z(bm, 0.0, cy, 0.085, 0.058, 0.12, 0.112, segments=sides, angle_offset=ang_off, mat_index=0)
    add_frustum_z(bm, 0.0, cy, 0.12, 0.112, 0.14, 0.112, segments=sides, angle_offset=ang_off, mat_index=0)

    # Enam tiang rangka pelindung vertikal (miring mengikuti kaca)
    r_bar_bot, r_bar_top = 0.091, 0.103
    for i in range(sides):
        ang = ang_off + 2.0 * math.pi * i / sides
        ca, sa = math.cos(ang), math.sin(ang)
        p0 = (r_bar_bot * ca, cy + r_bar_bot * sa, 0.132)
        p1 = (r_bar_top * ca, cy + r_bar_top * sa, 0.368)
        add_bar_between(bm, p0, p1, half_w=0.007, mat_index=0)

    # Cincin atas rangka & tudung kerucut atas
    add_frustum_z(bm, 0.0, cy, 0.36, 0.108, 0.382, 0.118, segments=sides, angle_offset=ang_off, mat_index=0)
    add_frustum_z(bm, 0.0, cy, 0.382, 0.148, 0.485, 0.044, segments=sides, angle_offset=ang_off, mat_index=0)
    # Cerobong ventilasi & puncak finial kuningan
    add_frustum_z(bm, 0.0, cy, 0.485, 0.046, 0.518, 0.036, segments=sides, angle_offset=ang_off, mat_index=1)
    add_frustum_z(bm, 0.0, cy, 0.518, 0.020, 0.555, 0.012, segments=8, mat_index=1)

    rangka_obj = finalize_mesh(bm, "RangkaLentera", [mat_besi, mat_kuningan], root)

    # --- 2. Inti Kaca Bercahaya (objek terpisah agar mudah toggle nyala/padam di Godot) ---
    bm_kaca = bmesh.new()
    add_frustum_z(bm_kaca, 0.0, cy, 0.14, 0.072, 0.36, 0.082, segments=sides, angle_offset=ang_off, mat_index=0)
    kaca_obj = finalize_mesh(bm_kaca, "KacaLentera", [mat_kaca], root)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in (root, rangka_obj, kaca_obj):
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root

    return root


def export_glb(filename="lentera_menara.glb"):
    base_dir = bpy.path.abspath("//")
    if not base_dir:
        base_dir = os.path.join(os.path.expanduser("~"), "Tubes-Godot-3D")
    export_dir = os.path.join(base_dir, "assets", "models")
    os.makedirs(export_dir, exist_ok=True)
    export_path = os.path.join(export_dir, filename)
    bpy.ops.export_scene.gltf(filepath=export_path, export_format="GLB", use_selection=True)
    print(f"[OK] Berhasil ekspor ke: {export_path}")


if __name__ == "__main__":
    build_lentera_menara()
    export_glb("lentera_menara.glb")