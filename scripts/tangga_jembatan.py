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


def add_prism_yz(bm, pts_yz, x0, x1, mat_index=0):
    left = [bm.verts.new((x0, y, z)) for (y, z) in pts_yz]
    right = [bm.verts.new((x1, y, z)) for (y, z) in pts_yz]
    created = [
        bm.faces.new(list(reversed(left))),
        bm.faces.new(right),
    ]
    n = len(pts_yz)
    for i in range(n):
        ni = (i + 1) % n
        created.append(bm.faces.new((left[i], left[ni], right[ni], right[i])))
    set_face_mat(created, mat_index)


def add_bar_between(bm, p0, p1, half_w, mat_index=0):
    # Buat batang persegi yang menghubungkan dua titik 3D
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


def create_material(name, base_color, metallic=0.0, roughness=0.6):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = base_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def build_tangga_jembatan():
    clear_scene()

    mat_kayu = create_material("Mat_KayuTangga", (0.34, 0.21, 0.11, 1.0), roughness=0.75)
    mat_besi = create_material("Mat_BesiRangka", (0.15, 0.14, 0.13, 1.0), metallic=0.84, roughness=0.46)
    mat_kuningan = create_material("Mat_KuninganSusuran", (0.72, 0.52, 0.20, 1.0), metallic=0.88, roughness=0.34)

    bm = bmesh.new()

    num_steps = 12
    width = 1.60
    half_w = width / 2.0
    step_depth = 0.34
    step_rise = 0.25
    step_thick = 0.06
    total_y = num_steps * step_depth       # 4.08 m
    total_z = num_steps * step_rise        # 3.00 m
    slope = step_rise / step_depth

    deck_planks = 6
    plank_depth = 0.30
    plank_gap = 0.04
    deck_pitch = plank_depth + plank_gap   # 0.34 m
    deck_len = deck_planks * deck_pitch    # 2.04 m
    deck_end_y = total_y + deck_len        # 6.12 m
    rail_height = 0.98
    mid_rail_height = 0.49

    # Susun anak tangga kayu
    for i in range(num_steps):
        y0 = i * step_depth
        y1 = total_y if i == num_steps - 1 else y0 + step_depth + 0.03
        z1 = (i + 1) * step_rise
        z0 = z1 - step_thick
        add_box(bm, -half_w, half_w, y0, y1, z0, z1, mat_index=0)

    # Susun papan dek jembatan Lantai 2 dengan jarak seragam
    for k in range(deck_planks):
        y0 = total_y + plank_gap + k * deck_pitch
        y1 = y0 + plank_depth
        add_box(bm, -half_w, half_w, y0, y1, total_z - step_thick, total_z, mat_index=0)

    # Balok penopang bawah dek
    add_box(bm, -0.06, 0.06, total_y, deck_end_y, total_z - 0.20, total_z - step_thick, mat_index=1)
    for by in (total_y, total_y + deck_len * 0.5 - 0.06, deck_end_y - 0.12):
        add_box(bm, -half_w, -0.06, by, by + 0.12, total_z - 0.20, total_z - step_thick, mat_index=1)
        add_box(bm, 0.06, half_w, by, by + 0.12, total_z - 0.20, total_z - step_thick, mat_index=1)

    # Profil balok miring samping (stringer) berhenti rata di total_y
    z_low_off = -0.14
    z_high_off = 0.16
    y_floor_hit = -z_low_off / slope
    y_top_hit = (total_z - z_high_off) / slope
    z_end_bot = slope * total_y + z_low_off

    stringer_yz = [
        (0.0, 0.0),
        (y_floor_hit, 0.0),
        (total_y, z_end_bot),
        (total_y, total_z),
        (y_top_hit, total_z),
        (0.0, z_high_off),
    ]

    for side in (-1.0, 1.0):
        # Pasang x_in tepat di half_w agar tidak bertumpuk (z-fighting) dengan kayu
        x_in = side * half_w
        x_out = side * (half_w + 0.08)
        x0, x1 = min(x_in, x_out), max(x_in, x_out)

        # Stringer tangga miring dan balok girder samping dek horizontal
        add_prism_yz(bm, stringer_yz, x0, x1, mat_index=1)
        add_box(bm, x0, x1, total_y, deck_end_y, total_z - 0.20, total_z, mat_index=1)

        sx = side * (half_w + 0.04)

        # Tiang pagar area tangga (bawah, tengah, transisi atas)
        stair_posts = (0.04, 4 * step_depth, 8 * step_depth, total_y)
        for py in stair_posts:
            z_rail = slope * py + rail_height
            if py == 0.04:
                post_base = 0.0
            elif py == total_y:
                post_base = total_z - 0.20
            else:
                z_str_bot = max(0.0, slope * py + z_low_off)
                z_str_top = min(total_z, slope * py + z_high_off)
                post_base = 0.5 * (z_str_bot + z_str_top)
            add_box(bm, sx - 0.032, sx + 0.032, py - 0.032, py + 0.032, post_base, z_rail - 0.01, mat_index=1)
            add_box(bm, sx - 0.042, sx + 0.042, py - 0.042, py + 0.042, z_rail - 0.045, z_rail - 0.005, mat_index=2)

        # Tiang pagar pengaman pada area dek jembatan (tengah dan ujung)
        deck_posts = (total_y + deck_len * 0.5, deck_end_y - 0.04)
        for py in deck_posts:
            z_rail = total_z + rail_height
            add_box(bm, sx - 0.032, sx + 0.032, py - 0.032, py + 0.032, total_z - 0.20, z_rail - 0.01, mat_index=1)
            add_box(bm, sx - 0.042, sx + 0.042, py - 0.042, py + 0.042, z_rail - 0.045, z_rail - 0.005, mat_index=2)

        # Pegangan tangan kuningan miring lalu menyambung rata sepanjang dek
        add_bar_between(bm, (sx, 0.0, rail_height), (sx, total_y, total_z + rail_height), half_w=0.028, mat_index=2)
        add_bar_between(bm, (sx, total_y, total_z + rail_height), (sx, deck_end_y, total_z + rail_height), half_w=0.028, mat_index=2)
        # Kotak sambungan sudut kuningan di titik tekukan tangga ke dek
        add_box(bm, sx - 0.036, sx + 0.036, total_y - 0.036, total_y + 0.036,
                total_z + rail_height - 0.036, total_z + rail_height + 0.036, mat_index=2)

        # Palang pengaman tengah besi di tangga dan dek
        add_bar_between(bm, (sx, 0.0, mid_rail_height), (sx, total_y, total_z + mid_rail_height), half_w=0.016, mat_index=1)
        add_bar_between(bm, (sx, total_y, total_z + mid_rail_height), (sx, deck_end_y, total_z + mid_rail_height), half_w=0.016, mat_index=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("TanggaJembatanMesh")
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = False
    for mat in (mat_kayu, mat_besi, mat_kuningan):
        mesh.materials.append(mat)

    obj = bpy.data.objects.new("TanggaJembatan", mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (0.0, 0.0, 0.0)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    return obj


def export_glb(filename="tangga_jembatan.glb"):
    base_dir = bpy.path.abspath("//")
    if not base_dir:
        base_dir = os.path.join(os.path.expanduser("~"), "Tubes-Godot-3D")
    export_dir = os.path.join(base_dir, "assets", "models")
    os.makedirs(export_dir, exist_ok=True)
    export_path = os.path.join(export_dir, filename)
    bpy.ops.export_scene.gltf(filepath=export_path, export_format="GLB", use_selection=True)
    print(f"[OK] Berhasil ekspor ke: {export_path}")


if __name__ == "__main__":
    build_tangga_jembatan()
    export_glb("tangga_jembatan.glb")