"""Shared helpers for the low-poly prop generators.

The prop generators model with Blender's Z up and the front facing -Y, which
the glTF exporter (+Y up) turns into glTF +Z front. All geometry is baked in
world space so exported node transforms are identity and origins stay at the
ground-centre of each prop.
"""

import math
import os

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))
BLEND_OUT_DIR = os.path.join(REPO_ROOT, "assets", "blender", "props")
EXPORT_OUT_DIR = os.path.join(REPO_ROOT, "assets", "exported", "props")


def hex_to_rgba(hex_color, alpha=1.0):
    value = hex_color.lstrip("#")
    srgb = [int(value[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]

    def linear(channel):
        if channel <= 0.04045:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    return tuple(linear(c) for c in srgb) + (alpha,)


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                       bpy.data.cameras, bpy.data.lights):
        for datablock in list(datablocks):
            if datablock.users == 0:
                datablocks.remove(datablock)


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


_BOX_FACES = (
    (0, 3, 2, 1),  # bottom (-Z)
    (4, 5, 6, 7),  # top (+Z)
    (0, 1, 5, 4),  # front (-Y)
    (1, 2, 6, 5),  # right (+X)
    (2, 3, 7, 6),  # back (+Y)
    (3, 0, 4, 7),  # left (-X)
)


class MeshBuilder:
    """Accumulates flat-shaded low-poly solids for one named Blender object."""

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

    def translate(self, dx, dy, dz):
        """Bake a translation into the accumulated geometry before build()."""
        self.verts = [(x + dx, y + dy, z + dz) for x, y, z in self.verts]

    @property
    def tri_count(self):
        return sum(len(face) - 2 for face in self.faces)

    # -- simple primitives -------------------------------------------------
    def add_quad(self, p0, p1, p2, p3, mat_name, double_sided=False):
        base = self._add_vertices((p0, p1, p2, p3))
        self._face((base, base + 1, base + 2, base + 3), mat_name)
        if double_sided:
            self._face((base + 3, base + 2, base + 1, base), mat_name)

    def add_rect_front(self, x0, x1, z0, z1, y, mat_name, double_sided=False):
        """Rectangle in an XZ plane whose visible normal faces -Y (Blender front)."""
        self.add_quad((x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1),
                      mat_name, double_sided)

    def add_rect_back(self, x0, x1, z0, z1, y, mat_name, double_sided=False):
        self.add_quad((x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1),
                      mat_name, double_sided)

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

    def add_beam(self, p1, p2, width, height, mat_name):
        """Rectangular beam whose local Z runs from p1 to p2."""
        start, end = Vector(p1), Vector(p2)
        direction = end - start
        length = direction.length
        if length < 1e-8:
            return
        rotation = direction.normalized().to_track_quat("Z", "Y").to_matrix()
        hw, hh, hl = width / 2, height / 2, length / 2
        local = (
            (-hw, -hh, -hl), (hw, -hh, -hl), (hw, hh, -hl), (-hw, hh, -hl),
            (-hw, -hh, hl), (hw, -hh, hl), (hw, hh, hl), (-hw, hh, hl),
        )
        center = (start + end) / 2
        points = [tuple(rotation @ Vector(corner) + center) for corner in local]
        base = self._add_vertices(points)
        for face in _BOX_FACES:
            self._face(tuple(base + index for index in face), mat_name)

    def add_cylinder(self, p1, p2, r1, r2, sides, mat_name, *,
                     cap1=True, cap2=True, phase=0.0):
        """Flat-shaded frustum/cylinder/cone between two points (radius may be 0)."""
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

    def add_cable(self, points, radius, sides, mat_name, phase=math.pi / 4):
        """Connected low-poly tube along a polyline (used for the overhead cables)."""
        pts = [Vector(p) for p in points]
        rings = []
        for index, point in enumerate(pts):
            if index == 0:
                tangent = pts[1] - pts[0]
            elif index == len(pts) - 1:
                tangent = pts[-1] - pts[-2]
            else:
                tangent = pts[index + 1] - pts[index - 1]
            tangent.normalize()
            side = Vector((0, 1, 0))
            side = side - tangent * side.dot(tangent)
            if side.length < 1e-6:
                side = Vector((1, 0, 0))
            side.normalize()
            up = tangent.cross(side)  # side x up = tangent
            ring = []
            for i in range(sides):
                angle = phase + 2.0 * math.pi * i / sides
                local = radius * (math.cos(angle) * side + math.sin(angle) * up)
                ring.append(self._add_vertex(point + local))
            rings.append(ring)
        for first, second in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i + 1) % sides
                self._face((first[i], first[j], second[j], second[i]), mat_name)
        self._face(list(reversed(rings[0])), mat_name)
        self._face(rings[-1], mat_name)

    def add_diamond(self, center, radius, half_height, sides, mat_name, phase=0.0):
        """Bipyramid used for the low-poly hanging bulbs."""
        cx, cy, cz = center
        bottom = self._add_vertex((cx, cy, cz - half_height))
        top = self._add_vertex((cx, cy, cz + half_height))
        ring = []
        for i in range(sides):
            angle = phase + 2.0 * math.pi * i / sides
            ring.append(self._add_vertex((cx + radius * math.cos(angle),
                                          cy + radius * math.sin(angle), cz)))
        for i in range(sides):
            j = (i + 1) % sides
            self._face((ring[i], ring[j], top), mat_name)
            self._face((ring[i], bottom, ring[j]), mat_name)

    def add_loft(self, rings, mat_name, cap_start=True, cap_end=True):
        """Loft a sequence of rings that each run CCW around the loft direction."""
        ring_indices = [self._add_vertices(ring) for ring in rings]
        count = len(rings[0])
        for first, second in zip(ring_indices, ring_indices[1:]):
            for i in range(count):
                j = (i + 1) % count
                self._face((first + i, first + j, second + j, second + i), mat_name)
        if cap_start:
            self._face(tuple(reversed([ring_indices[0] + i for i in range(count)])), mat_name)
        if cap_end:
            last = ring_indices[-1]
            self._face(tuple(last + i for i in range(count)), mat_name)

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
    os.makedirs(EXPORT_OUT_DIR, exist_ok=True)
    os.makedirs(BLEND_OUT_DIR, exist_ok=True)
    glb_path = os.path.join(EXPORT_OUT_DIR, stem + ".glb")
    blend_path = os.path.join(BLEND_OUT_DIR, stem + ".blend")
    select_only(objects)
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_apply=True,
        export_yup=True,
        use_selection=True,
    )
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, check_existing=False)
    return glb_path, blend_path


class PreviewBuilder(MeshBuilder):
    pass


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
    shading.shadow_intensity = 0.32
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.cavity_ridge_factor = 1.1
    shading.cavity_valley_factor = 1.1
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
                   ground_z=0.0, ground_size=60.0, ground_hex="#C7C4BC",
                   background_rgb=(0.36, 0.47, 0.62), studio_light=None):
    scene = bpy.context.scene
    _workbench_style(scene, background_rgb, studio_light)

    ground_mat = make_material("_PreviewGround", ground_hex, roughness=0.9)
    ground = PreviewBuilder("_PreviewGround")
    half = ground_size / 2
    ground.add_quad((-half, -half, ground_z - 0.004), (half, -half, ground_z - 0.004),
                    (half, half, ground_z - 0.004), (-half, half, ground_z - 0.004),
                    "_PreviewGround")
    ground_obj = ground.build()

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
    return preview_path, ground_obj, cam_obj


def print_summary(stem, objects, builders):
    (x0, x1), (y0, y1), (z0, z1) = scene_bounds(objects)
    print("PROP_SUMMARY_BEGIN", stem)
    print("  bounds_blender_xyz: x[%.3f, %.3f] y[%.3f, %.3f] z[%.3f, %.3f]" % (x0, x1, y0, y1, z0, z1))
    print("  dimensions_blender_wdh: %.3f x %.3f x %.3f" % (x1 - x0, y1 - y0, z1 - z0))
    total = 0
    for obj, builder in zip(objects, builders):
        mats = sorted({name for name in builder.face_mats})
        print("  object=%s tris=%d materials=%s" % (obj.name, builder.tri_count, ",".join(mats)))
        total += builder.tri_count
    print("  total_tris=%d objects=%d" % (total, len(objects)))
    print("PROP_SUMMARY_END", stem)
