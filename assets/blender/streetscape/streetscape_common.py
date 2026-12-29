"""Shared helpers for the original low-poly streetscape generators.

Model space is metres with Z up and the front facing -Y (the glTF exporter with
+Y up maps that to glTF +Z front). Every vertex is baked in world space so the
exported mesh nodes keep identity transforms and the origin sits at the ground
centre of the prop.
"""

import math
import os

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
BLEND_OUT_DIR = os.path.join(REPO_ROOT, "assets", "blender", "streetscape")
EXPORT_OUT_DIR = os.path.join(REPO_ROOT, "assets", "exported", "streetscape")


def hex_to_rgba(hex_color, alpha=1.0):
    value = hex_color.lstrip("#")
    srgb = [int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def linear(channel):
        if channel <= 0.04045:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    return tuple(linear(c) for c in srgb) + (alpha,)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    # No .blend1 backups when a generator overwrites its existing source file.
    bpy.context.preferences.filepaths.save_version = 0


def make_material(name, color_hex, *, roughness=0.7, metallic=0.0,
                  emission_hex=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    rgba = hex_to_rgba(color_hex)
    mat.diffuse_color = rgba
    mat.metallic = metallic
    mat.roughness = roughness

    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission_hex:
        emission = hex_to_rgba(emission_hex)
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    else:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    return mat


def hash_unit(a, b=0.0, c=0.0):
    """Deterministic pseudo-random value in [0, 1) for organic vertex jitter."""
    value = math.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453
    return value - math.floor(value)


_BOX_FACES = (
    (0, 3, 2, 1),  # bottom (-Z)
    (4, 5, 6, 7),  # top (+Z)
    (0, 1, 5, 4),  # front (-Y)
    (1, 2, 6, 5),  # right (+X)
    (2, 3, 7, 6),  # back (+Y)
    (3, 0, 4, 7),  # left (-X)
)


class MeshBuilder:
    """Accumulates flat-shaded, outward-wound low-poly solids for one object."""

    def __init__(self, name):
        self.name = name
        self.verts = []
        self.faces = []
        self.face_mats = []

    # -- low level ---------------------------------------------------------
    def _add_vertex(self, point):
        self.verts.append((float(point[0]), float(point[1]), float(point[2])))
        return len(self.verts) - 1

    def _add_vertices(self, points):
        start = len(self.verts)
        for point in points:
            self.verts.append((float(point[0]), float(point[1]), float(point[2])))
        return start

    def _face(self, indices, mat_name):
        self.faces.append(tuple(indices))
        self.face_mats.append(mat_name)

    @property
    def tri_count(self):
        return sum(len(face) - 2 for face in self.faces)

    # -- boxes and planes --------------------------------------------------
    def add_quad(self, p0, p1, p2, p3, mat_name, double_sided=False):
        base = self._add_vertices((p0, p1, p2, p3))
        self._face((base, base + 1, base + 2, base + 3), mat_name)
        if double_sided:
            self._face((base + 3, base + 2, base + 1, base), mat_name)

    def add_rect_front(self, x0, x1, z0, z1, y, mat_name):
        """XZ rectangle whose visible normal faces -Y (Blender front)."""
        self.add_quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1), mat_name)

    def add_rect_back(self, x0, x1, z0, z1, y, mat_name):
        """XZ rectangle whose visible normal faces +Y (Blender back)."""
        self.add_quad((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1), mat_name)

    def add_box(self, center, size, mat_name, rot=None):
        cx, cy, cz = center
        sx, sy, sz = size
        local = (
            (-sx / 2, -sy / 2, -sz / 2),
            (sx / 2, -sy / 2, -sz / 2),
            (sx / 2, sy / 2, -sz / 2),
            (-sx / 2, sy / 2, -sz / 2),
            (-sx / 2, -sy / 2, sz / 2),
            (sx / 2, -sy / 2, sz / 2),
            (sx / 2, sy / 2, sz / 2),
            (-sx / 2, sy / 2, sz / 2),
        )
        rotation = Euler(rot, "XYZ").to_matrix() if rot else None
        points = []
        for corner in local:
            vec = Vector(corner)
            if rotation is not None:
                vec = rotation @ vec
            points.append((vec.x + cx, vec.y + cy, vec.z + cz))
        base = self._add_vertices(points)
        for face in _BOX_FACES:
            self._face(tuple(base + index for index in face), mat_name)

    def add_box_bounds(self, x0, x1, y0, y1, z0, z1, mat_name):
        self.add_box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                     (x1 - x0, y1 - y0, z1 - z0), mat_name)

    def add_frustum_box(self, cx, cy, z0, z1, bottom_half, top_half, mat_name):
        """Rectangular frustum (tapered box cap, footing or plinth)."""
        bx, by = bottom_half
        tx, ty = top_half
        points = (
            (cx - bx, cy - by, z0), (cx + bx, cy - by, z0),
            (cx + bx, cy + by, z0), (cx - bx, cy + by, z0),
            (cx - tx, cy - ty, z1), (cx + tx, cy - ty, z1),
            (cx + tx, cy + ty, z1), (cx - tx, cy + ty, z1),
        )
        base = self._add_vertices(points)
        for face in _BOX_FACES:
            self._face(tuple(base + index for index in face), mat_name)

    def add_chamfered_frustum(self, cx, cy, z0, z1, half0, half1, chamfer0, chamfer1,
                              mat_name):
        """Eight-sided tapered shaft with chamfered corners (2.2 m pier style)."""
        hx0, hy0 = half0
        hx1, hy1 = half1

        def ring(hx, hy, c, z):
            return (
                (cx + hx, cy - (hy - c), z),
                (cx + hx, cy + (hy - c), z),
                (cx + (hx - c), cy + hy, z),
                (cx - (hx - c), cy + hy, z),
                (cx - hx, cy + (hy - c), z),
                (cx - hx, cy - (hy - c), z),
                (cx - (hx - c), cy - hy, z),
                (cx + (hx - c), cy - hy, z),
            )

        rings = [ring(hx0, hy0, chamfer0, z0), ring(hx1, hy1, chamfer1, z1)]
        self.add_loft(rings, mat_name, cap_start=True, cap_end=True)

    # -- lofts and tubes ---------------------------------------------------
    def add_loft(self, rings, mats, cap_start=True, cap_end=True):
        """Loft rings that run counter-clockwise when viewed along the loft direction."""
        count = len(rings[0])
        if any(len(ring) != count for ring in rings):
            raise ValueError("All loft rings need the same vertex count")
        segments = len(rings) - 1
        if isinstance(mats, str):
            mats = [mats] * segments
        if len(mats) != segments:
            raise ValueError("Need one material per loft segment")
        ring_ids = [[self._add_vertex(point) for point in ring] for ring in rings]
        for seg in range(segments):
            lower, upper = ring_ids[seg], ring_ids[seg + 1]
            for i in range(count):
                j = (i + 1) % count
                self._face((lower[i], lower[j], upper[j], upper[i]), mats[seg])
        if cap_start:
            self._face(tuple(reversed(ring_ids[0])), mats[0])
        if cap_end:
            self._face(tuple(ring_ids[-1]), mats[-1])

    def add_tube(self, centers, radii, sides, mats, *, phase=0.0,
                 ref=(0.0, 1.0, 0.0), cap_start=True, cap_end=True):
        """Continuous bent tube along a polyline, with a stable ring frame."""
        pts = [Vector(center) for center in centers]
        if len(pts) != len(radii) or len(pts) < 2:
            raise ValueError("add_tube needs matching centers/radii and at least 2 points")
        ref_vec = Vector(ref)
        rings = []
        for index, center in enumerate(pts):
            if index == 0:
                tangent = pts[1] - pts[0]
            elif index == len(pts) - 1:
                tangent = pts[-1] - pts[-2]
            else:
                tangent = pts[index + 1] - pts[index - 1]
            tangent.normalize()
            reference = ref_vec
            if abs(reference.dot(tangent)) > 0.92:
                reference = Vector((1.0, 0.0, 0.0))
                if abs(reference.dot(tangent)) > 0.92:
                    reference = Vector((0.0, 0.0, 1.0))
            axis_u = reference.cross(tangent).normalized()
            axis_v = tangent.cross(axis_u)
            ring = []
            for k in range(sides):
                angle = phase + 2.0 * math.pi * k / sides
                offset = radii[index] * (math.cos(angle) * axis_u + math.sin(angle) * axis_v)
                ring.append(tuple(center + offset))
            rings.append(ring)
        self.add_loft(rings, mats, cap_start=cap_start, cap_end=cap_end)

    def add_cylinder(self, p1, p2, r1, r2, sides, mat_name, *,
                     cap1=True, cap2=True, phase=0.0):
        """Flat-shaded frustum/cylinder/cone between two points."""
        start, end = Vector(p1), Vector(p2)
        direction = end - start
        length = direction.length
        if length < 1e-8:
            return
        rotation = direction.normalized().to_track_quat("Z", "Y").to_matrix()
        axis_x = rotation @ Vector((1, 0, 0))
        axis_y = rotation @ Vector((0, 1, 0))

        def ring_point(origin, radius, angle):
            return origin + radius * (math.cos(angle) * axis_x + math.sin(angle) * axis_y)

        angles = [phase + 2.0 * math.pi * i / sides for i in range(sides)]
        is_point1 = r1 < 1e-6
        is_point2 = r2 < 1e-6
        if is_point1 and is_point2:
            return
        if is_point1:
            apex = self._add_vertex(start)
            top = [self._add_vertex(ring_point(end, r2, a)) for a in angles]
            for i in range(sides):
                j = (i + 1) % sides
                self._face((apex, top[j], top[i]), mat_name)
            if cap2:
                self._face(top, mat_name)
            return
        if is_point2:
            bottom = [self._add_vertex(ring_point(start, r1, a)) for a in angles]
            apex = self._add_vertex(end)
            for i in range(sides):
                j = (i + 1) % sides
                self._face((bottom[i], bottom[j], apex), mat_name)
            if cap1:
                self._face(list(reversed(bottom)), mat_name)
            return

        bottom = [self._add_vertex(ring_point(start, r1, a)) for a in angles]
        top = [self._add_vertex(ring_point(end, r2, a)) for a in angles]
        for i in range(sides):
            j = (i + 1) % sides
            self._face((bottom[i], bottom[j], top[j], top[i]), mat_name)
        if cap1:
            self._face(list(reversed(bottom)), mat_name)
        if cap2:
            self._face(top, mat_name)

    # -- faceted organic lobes --------------------------------------------
    def add_lobe(self, center, radii, mat_name, *, sides=7,
                 ring_lats=(-0.54, -0.18, 0.18, 0.54), phase=0.0, twist=0.0,
                 jitter=0.0, seed=0.0):
        """Faceted ellipsoid built from two poles and latitude rings.

        Top and bottom poles sit exactly on center +/- rz so callers can pin the
        overall height. Jitter is deterministic and only shifts ring vertices.
        """
        cx, cy, cz = center
        rx, ry, rz = radii
        bottom = self._add_vertex((cx, cy, cz - rz))
        ring_ids = []
        for ring_index, lat in enumerate(ring_lats):
            ids = []
            for k in range(sides):
                angle = phase + twist * ring_index + 2.0 * math.pi * k / sides
                jxy = 1.0 + jitter * (2.0 * hash_unit(k + 1, ring_index + 1, seed) - 1.0)
                jz = 1.0 + 0.5 * jitter * (2.0 * hash_unit(k + 1, ring_index + 1, seed + 17.0) - 1.0)
                radius_xy = math.cos(lat) * jxy
                ids.append(self._add_vertex((
                    cx + rx * radius_xy * math.cos(angle),
                    cy + ry * radius_xy * math.sin(angle),
                    cz + rz * math.sin(lat) * jz,
                )))
            ring_ids.append(ids)
        top = self._add_vertex((cx, cy, cz + rz))
        first = ring_ids[0]
        for k in range(sides):
            j = (k + 1) % sides
            self._face((bottom, first[j], first[k]), mat_name)
        for ring_index in range(len(ring_ids) - 1):
            lower, upper = ring_ids[ring_index], ring_ids[ring_index + 1]
            for k in range(sides):
                j = (k + 1) % sides
                self._face((lower[k], lower[j], upper[j], upper[k]), mat_name)
        last = ring_ids[-1]
        for k in range(sides):
            j = (k + 1) % sides
            self._face((last[k], last[j], top), mat_name)

    # -- object creation ---------------------------------------------------
    def build(self):
        if not self.faces:
            raise ValueError("MeshBuilder %r has no geometry" % self.name)
        mesh = bpy.data.meshes.new(self.name + "_mesh")
        mesh.from_pydata(self.verts, [], self.faces)
        unique_mats = []
        for mat_name in self.face_mats:
            if mat_name not in unique_mats:
                unique_mats.append(mat_name)
        for mat_name in unique_mats:
            mat = bpy.data.materials.get(mat_name)
            if mat is None:
                raise KeyError("Material %r was not created before building %r" % (mat_name, self.name))
            mesh.materials.append(mat)
        for polygon, mat_name in zip(mesh.polygons, self.face_mats):
            polygon.material_index = unique_mats.index(mat_name)
            polygon.use_smooth = False
        mesh.validate(clean_customdata=False)
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def build_objects(builders):
    return [builder.build() for builder in builders]


def scene_bounds(objects):
    xs, ys, zs = [], [], []
    for obj in objects:
        for vertex in obj.data.vertices:
            world = obj.matrix_world @ vertex.co
            xs.append(world.x)
            ys.append(world.y)
            zs.append(world.z)
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def select_only(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


def export_prop(stem, objects):
    """Export the prop meshes to GLB, then save a clean .blend (no preview helpers)."""
    os.makedirs(EXPORT_OUT_DIR, exist_ok=True)
    os.makedirs(BLEND_OUT_DIR, exist_ok=True)
    glb_path = os.path.join(EXPORT_OUT_DIR, stem + ".glb")
    blend_path = os.path.join(BLEND_OUT_DIR, stem + ".blend")
    select_only(objects)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_materials="EXPORT",
        export_normals=True,
        export_texcoords=False,
        export_tangents=False,
        export_vertex_color="NONE",
        export_extras=False,
        export_image_format="NONE",
        check_existing=False,
    )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, check_existing=False)
    return glb_path, blend_path


def _workbench_style(scene, background_rgb, studio_light=None):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0

    shading = scene.display.shading
    shading.light = "STUDIO"
    if studio_light:
        try:
            shading.studio_light = studio_light
        except Exception:
            pass
    shading.color_type = "MATERIAL"
    shading.show_shadows = True
    shading.shadow_intensity = 0.28
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.cavity_ridge_factor = 1.0
    shading.cavity_valley_factor = 1.0
    shading.curvature_ridge_factor = 1.0
    shading.curvature_valley_factor = 1.0
    shading.show_object_outline = False
    shading.show_specular_highlight = True
    shading.background_type = "VIEWPORT"
    shading.background_color = background_rgb
    shading.show_xray = False
    try:
        scene.display.render_aa = "16"
    except Exception:
        pass


def render_preview(stem, camera_location, target, *, lens=50.0,
                   ground_hex="#C7C4BC", ground_size=40.0,
                   background_rgb=(0.33, 0.45, 0.60)):
    """Workbench preview at 960x640. Helpers are added after the .blend save."""
    scene = bpy.context.scene
    _workbench_style(scene, background_rgb)

    ground_mat = make_material("_PreviewGround", ground_hex, roughness=0.9)
    ground = MeshBuilder("_PreviewGround")
    half = ground_size / 2.0
    ground.add_quad((-half, -half, -0.006), (half, -half, -0.006),
                    (half, half, -0.006), (-half, half, -0.006), "_PreviewGround")
    ground.build()
    ground_mat.use_fake_user = False

    cam_data = bpy.data.cameras.new("_PreviewCamera")
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_obj = bpy.data.objects.new("_PreviewCamera", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = camera_location
    direction = Vector(target) - Vector(camera_location)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj

    preview_path = os.path.join(BLEND_OUT_DIR, stem + "_preview.png")
    scene.render.filepath = preview_path
    bpy.ops.render.render(write_still=True)
    print("PREVIEW_WRITTEN", preview_path)
    return preview_path


def print_summary(stem, objects, builders):
    (x0, x1), (y0, y1), (z0, z1) = scene_bounds(objects)
    total = sum(builder.tri_count for builder in builders)
    print("PROP_SUMMARY_BEGIN", stem)
    print("  bounds_blender_xyz: x[%.3f, %.3f] y[%.3f, %.3f] z[%.3f, %.3f]" % (x0, x1, y0, y1, z0, z1))
    print("  bounds_gltf_xyz: x[%.3f, %.3f] y[%.3f, %.3f] z[%.3f, %.3f]" % (x0, x1, z0, z1, -y1, -y0))
    print("  dimensions_gltf_wxhxd: %.3f x %.3f x %.3f" % (x1 - x0, z1 - z0, y1 - y0))
    for obj, builder in zip(objects, builders):
        mats = sorted(set(builder.face_mats))
        print("  object=%s tris=%d materials=%s" % (obj.name, builder.tri_count, ",".join(mats)))
    print("  total_tris=%d objects=%d" % (total, len(objects)))
    print("PROP_SUMMARY_END", stem)
