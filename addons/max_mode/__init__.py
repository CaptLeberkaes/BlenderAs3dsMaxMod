# Max-Modus: Navigation und Tasten wie in 3ds Max, dazu ein Befehlspanel
# im Stil von Edit Poly (Sidebar des 3D-Viewports, Reiter "Max").
#
# Es werden keine Modifier und keine neuen Modellierfunktionen gebaut.
# Jeder Knopf und jede Taste ruft einen vorhandenen Blender-Befehl auf.
# Deaktiviert man das Add-on, ist Blender wieder im Ausgangszustand.

bl_info = {
    "name": "Max-Modus",
    "author": "lokal",
    "version": (1, 0, 0),
    "blender": (5, 0, 0),
    "location": "3D-Viewport > Sidebar (N) > Max",
    "description": "Navigation, Tasten und Edit-Poly-Panel wie in 3ds Max",
    "category": "Interface",
}

from collections import deque
import math

import bmesh
import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Matrix, Vector
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty
from bpy.types import Operator, Panel

# ---------------------------------------------------------------------------
# Tabellen: Tasten
# ---------------------------------------------------------------------------

VIEW = ("3D View",)
MODES = ("Object Mode", "Mesh")
ALL = ("3D View Generic", "Object Mode", "Mesh", "3D View")
MESH = ("Mesh",)
OBJ = ("Object Mode",)

# Werkzeug-Keymaps werden vor den Modus-Keymaps ausgewertet. Was dort schon
# belegt ist (Umschalt+Ziehen erweitert die Rahmenauswahl), muss dort überdeckt werden.
TOOLS = (
    "3D View Tool: Select Box", "3D View Tool: Select Box (fallback)",
    "3D View Tool: Tweak", "3D View Tool: Tweak (fallback)",
    "3D View Tool: Move", "3D View Tool: Rotate", "3D View Tool: Scale",
)

KEYMAP_SPACE = {
    **{name: "VIEW_3D" for name in TOOLS},
    "3D View": "VIEW_3D",
    "3D View Generic": "VIEW_3D",
    "Object Mode": "EMPTY",
    "Mesh": "EMPTY",
}


def K(idname, key, kms=ALL, value="PRESS", ctrl=False, shift=False, alt=False, **props):
    return {
        "idname": idname, "key": key, "kms": kms, "value": value,
        "ctrl": ctrl, "shift": shift, "alt": alt, "props": props,
    }


KEYS = [
    # Navigation
    K("view3d.move", "MIDDLEMOUSE", kms=VIEW),
    K("view3d.rotate", "MIDDLEMOUSE", kms=VIEW, alt=True),
    K("view3d.zoom", "MIDDLEMOUSE", kms=VIEW, ctrl=True, alt=True),
    K("maxmode.zoom_extents", "Z"),
    K("screen.region_quadview", "W", alt=True),
    # Ansichten
    K("view3d.view_axis", "F", type="FRONT"),
    K("view3d.view_axis", "T", type="TOP"),
    K("view3d.view_axis", "L", type="LEFT"),
    K("view3d.view_axis", "B", type="BOTTOM"),
    K("maxmode.view_perspective", "P"),
    K("view3d.view_camera", "C"),
    # Darstellung
    K("wm.context_toggle_enum", "F3", data_path="space_data.shading.type",
      value_1="WIREFRAME", value_2="SOLID"),
    K("wm.context_toggle", "F4", data_path="space_data.overlay.show_wireframes"),
    K("wm.context_toggle", "G", data_path="space_data.overlay.show_floor"),
    K("view3d.toggle_xray", "X", alt=True),
    K("view3d.localview", "Q", alt=True),
    # Werkzeuge
    K("wm.tool_set_by_id", "Q", name="builtin.select_box"),
    K("wm.tool_set_by_id", "W", name="builtin.move"),
    K("wm.tool_set_by_id", "E", name="builtin.rotate"),
    K("wm.tool_set_by_id", "R", name="builtin.scale"),
    # Allgemein
    K("wm.search_menu", "X"),
    K("ed.redo", "Y", ctrl=True),
    # Auswahl
    K("maxmode.select", "LEFTMOUSE", kms=TOOLS + ("Mesh", "3D View"),
      value="CLICK", mode="REPLACE"),
    K("maxmode.select", "LEFTMOUSE", kms=TOOLS + ("Mesh", "3D View"),
      value="CLICK", ctrl=True, mode="TOGGLE"),
    K("maxmode.select", "LEFTMOUSE", kms=TOOLS + ("Mesh", "3D View"),
      value="CLICK", alt=True, mode="DESELECT"),
    K("view3d.select", "LEFTMOUSE", kms=("Object Mode", "Mesh", "3D View"),
      value="CLICK", ctrl=True, toggle=True),
    K("view3d.select", "LEFTMOUSE", kms=("Object Mode", "Mesh", "3D View"),
      value="CLICK", alt=True, deselect=True),
    K("maxmode.align", "A", kms=OBJ, alt=True),
    K("maxmode.clone", "V", kms=OBJ, ctrl=True),
    K("object.select_all", "A", kms=OBJ, ctrl=True, action="SELECT"),
    K("object.select_all", "D", kms=OBJ, ctrl=True, action="DESELECT"),
    K("mesh.select_all", "A", kms=MESH, ctrl=True, action="SELECT"),
    K("mesh.select_all", "D", kms=MESH, ctrl=True, action="DESELECT"),
    # Unterobjekt-Ebenen
    K("maxmode.subobject", "ONE", kms=MODES, level="VERTEX"),
    K("maxmode.subobject", "TWO", kms=MODES, level="EDGE"),
    K("maxmode.subobject", "THREE", kms=MODES, level="BORDER"),
    K("maxmode.subobject", "FOUR", kms=MODES, level="POLYGON"),
    K("maxmode.subobject", "FIVE", kms=MODES, level="ELEMENT"),
    K("maxmode.subobject", "SIX", kms=MODES, level="OBJECT"),
    # Polygonmodellierung
    K("mesh.select_edge_ring_multi", "R", kms=MESH, alt=True),
    K("mesh.select_edge_loop_multi", "L", kms=MESH, alt=True),
    K("mesh.select_more", "PAGE_UP", kms=MESH, ctrl=True),
    K("mesh.select_less", "PAGE_DOWN", kms=MESH, ctrl=True),
    K("view3d.edit_mesh_extrude_move_normal", "E", kms=MESH, shift=True),
    K("mesh.subdivide", "E", kms=MESH, ctrl=True, shift=True),
    K("mesh.bevel", "C", kms=MESH, ctrl=True, shift=True),
    K("mesh.dissolve_mode", "BACK_SPACE", kms=MESH, use_verts=False),
    K("mesh.dissolve_mode", "BACK_SPACE", kms=MESH, ctrl=True, use_verts=True),
    K("mesh.knife_tool", "C", kms=MESH, alt=True),
    K("maxmode.shift_extrude", "LEFTMOUSE", kms=TOOLS + MESH, value="CLICK_DRAG", shift=True),
    K("maxmode.shift_extrude", "LEFTMOUSE", kms=TOOLS + MESH, value="CLICK_DRAG",
      shift=True, alt=True, lock_axis=True),
]

# ---------------------------------------------------------------------------
# Tabellen: Knöpfe der Rollouts
# ---------------------------------------------------------------------------


def B(text, idname, run=False, **props):
    # run=True: sofort ausführen statt interaktiv starten
    return {"text": text, "idname": idname, "run": run, "props": props}


CREATE = [
    B("Box", "mesh.primitive_cube_add"),
    B("Cone", "mesh.primitive_cone_add"),
    B("Sphere", "mesh.primitive_uv_sphere_add"),
    B("GeoSphere", "mesh.primitive_ico_sphere_add"),
    B("Cylinder", "mesh.primitive_cylinder_add"),
    B("Torus", "mesh.primitive_torus_add"),
    B("Pyramid", "mesh.primitive_cone_add", vertices=4),
    B("Plane", "mesh.primitive_plane_add"),
    B("Text", "object.text_add"),
    B("Attach", "object.join", run=True),
    B("Align", "maxmode.align"),
    B("Clone", "maxmode.clone"),
]

SELECTION = [
    B("Shrink", "mesh.select_less", run=True),
    B("Grow", "mesh.select_more", run=True),
]
SELECTION_EDGE = [
    B("Ring", "mesh.select_edge_ring_multi", run=True),
    B("Loop", "mesh.select_edge_loop_multi", run=True),
]
SELECTION_BORDER = [
    B("Select Borders", "mesh.select_non_manifold", run=True, extend=False,
      use_wire=False, use_boundary=True, use_multi_face=False,
      use_non_contiguous=False, use_verts=False),
    B("Loop", "mesh.select_boundary_loop_multi", run=True),
]
SELECTION_ELEMENT = [
    B("Select Element", "mesh.select_linked", run=True),
]

EDIT_VERTICES = [
    B("Remove", "mesh.dissolve_verts", run=True),
    B("Break", "mesh.edge_split", run=True, type="VERT"),
    B("Extrude", "view3d.edit_mesh_extrude_move_normal"),
    B("Weld", "mesh.remove_doubles", run=True),
    B("Chamfer", "mesh.bevel", affect="VERTICES"),
    B("Target Weld", "maxmode.target_weld", run=True),
    B("Connect", "mesh.vert_connect_path", run=True),
    B("Remove Isolated", "mesh.delete_loose", run=True),
]

EDIT_EDGES = [
    B("Insert Vertex", "mesh.subdivide", run=True),
    B("Remove", "mesh.dissolve_edges", run=True),
    B("Split", "mesh.edge_split", run=True, type="EDGE"),
    B("Extrude", "view3d.edit_mesh_extrude_move_normal"),
    B("Weld", "mesh.remove_doubles", run=True),
    B("Chamfer", "mesh.bevel", affect="EDGES"),
    B("Bridge", "mesh.bridge_edge_loops", run=True),
    B("Connect", "mesh.subdivide", run=True),
    B("Hard", "mesh.mark_sharp", run=True, clear=False),
    B("Smooth", "mesh.mark_sharp", run=True, clear=True),
    B("Crease", "transform.edge_crease"),
    B("Turn", "mesh.edge_rotate", run=True),
]

EDIT_BORDERS = [
    B("Cap", "mesh.edge_face_add", run=True),
    B("Bridge", "mesh.bridge_edge_loops", run=True),
    B("Extrude", "view3d.edit_mesh_extrude_move_normal"),
    B("Chamfer", "mesh.bevel", affect="EDGES"),
]

EDIT_POLYGONS = [
    B("Insert Vertex", "mesh.poke", run=True),
    B("Extrude", "view3d.edit_mesh_extrude_move_normal"),
    B("Bevel", "mesh.bevel", affect="EDGES"),
    B("Inset", "mesh.inset"),
    B("Bridge", "mesh.bridge_edge_loops", run=True),
    B("Flip", "mesh.flip_normals", run=True),
    B("Retriangulate", "mesh.beautify_fill", run=True),
    B("Turn", "mesh.edge_rotate", run=True),
]

EDIT_GEOMETRY = [
    B("Repeat Last", "screen.repeat_last"),
    B("Slide", "transform.vert_slide"),
    B("Create", "mesh.edge_face_add", run=True),
    B("Collapse", "mesh.merge", run=True, type="COLLAPSE"),
    B("Detach", "mesh.separate", run=True, type="SELECTED"),
    B("Delete", "mesh.delete", type="FACE"),
    B("Slice Plane", "mesh.bisect"),
    B("QuickSlice", "mesh.bisect"),
    B("Cut", "mesh.knife_tool"),
    B("Loop Cut", "mesh.loopcut_slide"),
    B("MSmooth", "mesh.subdivide", run=True, smoothness=1.0),
    B("Tessellate", "mesh.subdivide", run=True, smoothness=0.0),
    B("Make Planar", "mesh.face_make_planar", run=True),
    B("Relax", "mesh.vertices_smooth", run=True),
]
PLANAR_AXES = [
    B("X", "transform.resize", run=True, value=(0.0, 1.0, 1.0), orient_type="GLOBAL"),
    B("Y", "transform.resize", run=True, value=(1.0, 0.0, 1.0), orient_type="GLOBAL"),
    B("Z", "transform.resize", run=True, value=(1.0, 1.0, 0.0), orient_type="GLOBAL"),
]
HIDE = [
    B("Hide Selected", "mesh.hide", run=True, unselected=False),
    B("Unhide All", "mesh.reveal", run=True),
    B("Hide Unselected", "mesh.hide", run=True, unselected=True),
]

MATERIAL_IDS = [
    B("Set ID", "object.material_slot_assign", run=True),
    B("Select ID", "object.material_slot_select", run=True),
    B("Clear Selection", "object.material_slot_deselect", run=True),
]

SMOOTHING = [
    B("Smooth", "mesh.faces_shade_smooth", run=True),
    B("Clear All", "mesh.faces_shade_flat", run=True),
]

PIVOT_ALIGNMENT = [
    B("Center to Object", "object.origin_set", run=True,
      type="ORIGIN_GEOMETRY", center="BOUNDS"),
    B("Align to World", "object.transform_apply", run=True,
      location=False, rotation=True, scale=False),
]

MODIFIERS = [
    B("Edit Poly", "object.editmode_toggle", run=True),
    B("TurboSmooth", "object.modifier_add", run=True, type="SUBSURF"),
    B("ProOptimizer", "object.modifier_add", run=True, type="DECIMATE"),
    B("Symmetry", "maxmode.add_mirror", run=True, weld=True),
    B("Material", "maxmode.add_material", run=True),
    B("Unwrap UVW", "maxmode.unwrap", run=True),
    B("Normal", "maxmode.flip_normals", run=True),
    B("Mirror", "maxmode.add_mirror", run=True, weld=False),
    B("Shell", "object.modifier_add", run=True, type="SOLIDIFY"),
]

# Operatoren der Stapelzeilen, jeweils mit der Eigenschaft "modifier"
STACK_OPS = ("object.modifier_set_active", "object.modifier_move_up",
             "object.modifier_move_down", "object.modifier_apply",
             "object.modifier_remove")

BUTTON_TABLES = {
    "MODIFIERS": MODIFIERS,
    "PIVOT_ALIGNMENT": PIVOT_ALIGNMENT,
    "CREATE": CREATE, "SELECTION": SELECTION, "SELECTION_EDGE": SELECTION_EDGE,
    "SELECTION_BORDER": SELECTION_BORDER, "SELECTION_ELEMENT": SELECTION_ELEMENT,
    "EDIT_VERTICES": EDIT_VERTICES, "EDIT_EDGES": EDIT_EDGES,
    "EDIT_BORDERS": EDIT_BORDERS, "EDIT_POLYGONS": EDIT_POLYGONS,
    "EDIT_GEOMETRY": EDIT_GEOMETRY, "PLANAR_AXES": PLANAR_AXES, "HIDE": HIDE,
    "MATERIAL_IDS": MATERIAL_IDS, "SMOOTHING": SMOOTHING,
}

# Einstellungen, die das Panel direkt anzeigt (Besitzer, Eigenschaft)
TOOL_SETTINGS_PROPS = (
    "use_proportional_edit", "proportional_edit_falloff", "proportional_size",
    "use_transform_correct_face_attributes", "mesh_select_mode",
    "use_transform_data_origin",
)

# ---------------------------------------------------------------------------
# Unterobjekt-Ebenen
# ---------------------------------------------------------------------------

LEVELS = [
    ("VERTEX", "Vertex", ""),
    ("EDGE", "Edge", ""),
    ("BORDER", "Border", ""),
    ("POLYGON", "Polygon", ""),
    ("ELEMENT", "Element", ""),
    ("OBJECT", "Object", ""),
]
LEVEL_MODE = {
    "VERTEX": (True, False, False),
    "EDGE": (False, True, False),
    "BORDER": (False, True, False),
    "POLYGON": (False, False, True),
    "ELEMENT": (False, False, True),
}


def current_level(context):
    if context.mode != "EDIT_MESH":
        return "OBJECT"
    vert, edge, face = context.tool_settings.mesh_select_mode
    hint = context.window_manager.maxmode_level
    if face:
        return "ELEMENT" if hint == "ELEMENT" else "POLYGON"
    if edge:
        return "BORDER" if hint == "BORDER" else "EDGE"
    return "VERTEX"


class MAXMODE_OT_subobject(Operator):
    """Unterobjekt-Ebene wie in 3ds Max wählen, erneutes Wählen geht zurück zum Objekt"""
    bl_idname = "maxmode.subobject"
    bl_label = "Sub-Object Level"
    bl_options = {"REGISTER", "UNDO"}

    level: EnumProperty(items=LEVELS, default="VERTEX")

    @classmethod
    def poll(cls, context):
        ob = context.active_object
        return ob is not None and ob.type == "MESH" and context.mode in {"OBJECT", "EDIT_MESH"}

    def execute(self, context):
        wm = context.window_manager
        in_edit = context.mode == "EDIT_MESH"
        if self.level == "OBJECT" or (in_edit and current_level(context) == self.level):
            if in_edit:
                bpy.ops.object.mode_set(mode="OBJECT")
            wm.maxmode_level = "OBJECT"
            return {"FINISHED"}
        if not in_edit:
            bpy.ops.object.mode_set(mode="EDIT")
        context.tool_settings.mesh_select_mode = LEVEL_MODE[self.level]
        wm.maxmode_level = self.level
        return {"FINISHED"}


def _face_angle(face_a, face_b):
    na, nb = face_a.normal, face_b.normal
    if na.length_squared < 1e-12 or nb.length_squared < 1e-12:
        return 0.0
    return na.angle(nb)


def collect_element_faces(seed):
    """Collect all visible faces connected to seed via shared vertices/edges."""
    visited = {seed}
    queue = deque([seed])
    while queue:
        face = queue.popleft()
        for vert in face.verts:
            for neighbor in vert.link_faces:
                if not neighbor.hide and neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
    return visited


def collect_angle_faces(seed, max_angle):
    """Collect visible edge-adjacent faces whose normal angle stays within max_angle."""
    limit = max_angle + 1e-5
    visited = {seed}
    queue = deque([seed])
    while queue:
        face = queue.popleft()
        for edge in face.edges:
            for neighbor in edge.link_faces:
                if neighbor.hide or neighbor in visited:
                    continue
                if _face_angle(face, neighbor) <= limit:
                    visited.add(neighbor)
                    queue.append(neighbor)
    return visited


def apply_face_selection(bm, selected_indices, active_index=-1):
    """Apply an exact set of face indices cleanly without stray vert/edge selections."""
    for v in bm.verts:
        v.select = False
    for e in bm.edges:
        e.select = False
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        f.select = False
    for idx in selected_indices:
        bm.faces[idx].select_set(True)
    if 0 <= active_index < len(bm.faces):
        bm.faces.active = bm.faces[active_index]
    else:
        bm.faces.active = None
    bm.select_flush_mode()


class MAXMODE_OT_select(Operator):
    """Click selection for Element mode and Polygon By Angle mode"""
    bl_idname = "maxmode.select"
    bl_label = "Max Select"
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(
        items=[
            ("REPLACE", "Replace", "Replace current selection"),
            ("TOGGLE", "Toggle", "Add or remove clicked group"),
            ("DESELECT", "Deselect", "Remove clicked group from selection"),
        ],
        default="REPLACE",
    )

    @classmethod
    def poll(cls, context):
        if context.mode != "EDIT_MESH" or context.area is None or context.area.type != "VIEW_3D":
            return False
        level = current_level(context)
        if level == "ELEMENT":
            return True
        return level == "POLYGON" and context.window_manager.maxmode_by_angle

    def invoke(self, context, event):
        level = current_level(context)
        objs = [ob for ob in context.objects_in_mode_unique_data if ob.type == "MESH"]
        if not objs:
            return {"PASS_THROUGH"}

        saved = {}
        for ob in objs:
            bm = bmesh.from_edit_mesh(ob.data)
            bm.faces.index_update()
            prev_faces = {f.index for f in bm.faces if f.select}
            prev_active = bm.faces.active.index if bm.faces.active is not None else -1
            saved[ob] = (prev_faces, prev_active)
            # Clear selection so view3d.select identifies the exact face under the cursor
            apply_face_selection(bm, set(), -1)
            bmesh.update_edit_mesh(ob.data, loop_triangles=False, destructive=False)

        bpy.ops.view3d.select(location=(event.mouse_region_x, event.mouse_region_y))

        hit_ob = None
        hit_index = -1
        for ob in objs:
            bm = bmesh.from_edit_mesh(ob.data)
            bm.faces.index_update()
            selected = [f for f in bm.faces if f.select]
            if selected:
                hit_ob = ob
                hit_index = selected[0].index
                break

        if hit_ob is None:
            # Empty click: keep cleared in REPLACE mode, restore previous in TOGGLE/DESELECT
            if self.mode != "REPLACE":
                for ob in objs:
                    bm = bmesh.from_edit_mesh(ob.data)
                    prev_faces, prev_active = saved[ob]
                    apply_face_selection(bm, prev_faces, prev_active)
                    bmesh.update_edit_mesh(ob.data, loop_triangles=False, destructive=False)
            return {"FINISHED"}

        # Compute target group on the hit object
        bm_hit = bmesh.from_edit_mesh(hit_ob.data)
        bm_hit.faces.ensure_lookup_table()
        bm_hit.faces.index_update()
        seed = bm_hit.faces[hit_index]
        if level == "ELEMENT":
            group = {f.index for f in collect_element_faces(seed)}
        else:
            group = {f.index for f in collect_angle_faces(seed, context.window_manager.maxmode_angle)}

        for ob in objs:
            bm = bmesh.from_edit_mesh(ob.data)
            prev_faces, prev_active = saved[ob]
            if ob == hit_ob:
                if self.mode == "REPLACE":
                    new_faces = group
                    new_active = hit_index
                elif self.mode == "DESELECT":
                    new_faces = prev_faces - group
                    new_active = -1 if prev_active in group else prev_active
                else:  # TOGGLE
                    if hit_index in prev_faces:
                        new_faces = prev_faces - group
                        new_active = -1 if prev_active in group else prev_active
                    else:
                        new_faces = prev_faces | group
                        new_active = hit_index
            else:
                if self.mode == "REPLACE":
                    new_faces = set()
                    new_active = -1
                else:
                    new_faces = prev_faces
                    new_active = prev_active
            apply_face_selection(bm, new_faces, new_active)
            bmesh.update_edit_mesh(ob.data, loop_triangles=False, destructive=False)

        return {"FINISHED"}


class MAXMODE_OT_target_weld(Operator):
    """Merge selected vertices onto the last clicked vertex"""
    bl_idname = "maxmode.target_weld"
    bl_label = "Target Weld"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "EDIT_MESH"

    def execute(self, context):
        try:
            return bpy.ops.mesh.merge(type="LAST")
        except TypeError:
            self.report({"WARNING"}, "Target Weld: erst Quell- und Ziel-Vertex anklicken")
            return {"CANCELLED"}


class MAXMODE_OT_zoom_extents(Operator):
    """Auf die Auswahl zoomen, ohne Auswahl auf die ganze Szene"""
    bl_idname = "maxmode.zoom_extents"
    bl_label = "Zoom Extents Selected"

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == "VIEW_3D"

    def execute(self, context):
        has_selection = bool(context.selected_objects)
        if context.mode == "EDIT_MESH":
            has_selection = any(context.edit_object.data.count_selected_items())
        if has_selection:
            bpy.ops.view3d.view_selected("INVOKE_DEFAULT")
        else:
            bpy.ops.view3d.view_all("INVOKE_DEFAULT")
        return {"FINISHED"}


class MAXMODE_OT_view_perspective(Operator):
    """Zur perspektivischen Ansicht wechseln"""
    bl_idname = "maxmode.view_perspective"
    bl_label = "Perspective View"

    @classmethod
    def poll(cls, context):
        return context.region_data is not None

    def execute(self, context):
        context.region_data.view_perspective = "PERSP"
        return {"FINISHED"}


class MAXMODE_OT_align(Operator):
    """Ausgewählte Objekte auf den Pivot eines anderen Objekts setzen: Ziel anklicken"""
    bl_idname = "maxmode.align"
    bl_label = "Align"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(context.selected_objects)

    def align(self, context, target):
        position = target.matrix_world.translation.copy()
        moved = 0
        for ob in context.selected_objects:
            if ob == target:
                continue
            matrix = ob.matrix_world.copy()
            matrix.translation = position
            ob.matrix_world = matrix
            moved += 1
        return moved

    def execute(self, context):
        # Ohne Mausklick: das aktive Objekt ist das Ziel
        target = context.active_object
        if target is None or not self.align(context, target):
            self.report({"WARNING"}, "Align: kein Ziel oder nichts zu verschieben")
            return {"CANCELLED"}
        return {"FINISHED"}

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            return self.execute(context)
        context.window_manager.modal_handler_add(self)
        context.workspace.status_text_set("Align: Zielobjekt anklicken, Esc bricht ab")
        context.window.cursor_modal_set("EYEDROPPER")
        return {"RUNNING_MODAL"}

    def finish(self, context):
        context.workspace.status_text_set(None)
        context.window.cursor_modal_restore()

    def pick(self, context, event):
        from bpy_extras import view3d_utils
        for region in context.area.regions:
            if region.type != "WINDOW":
                continue
            x, y = event.mouse_x - region.x, event.mouse_y - region.y
            if not (0 <= x < region.width and 0 <= y < region.height):
                continue
            rv3d = region.data
            direction = view3d_utils.region_2d_to_vector_3d(region, rv3d, (x, y))
            origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, (x, y))
            if not rv3d.is_perspective:
                origin = origin - direction * 10000.0
            hit = context.scene.ray_cast(context.evaluated_depsgraph_get(), origin, direction)
            if hit[0] and hit[4] is not None:
                return hit[4].original
        return None

    def modal(self, context, event):
        if event.type in {"ESC", "RIGHTMOUSE"}:
            self.finish(context)
            return {"CANCELLED"}
        if event.type in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "MOUSEMOVE"}:
            return {"PASS_THROUGH"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            target = self.pick(context, event)
            if target is None or target in context.selected_objects:
                self.report({"WARNING"}, "Align: ein anderes Objekt anklicken")
                return {"RUNNING_MODAL"}
            self.align(context, target)
            self.finish(context)
            return {"FINISHED"}
        return {"RUNNING_MODAL"}


# ---------------------------------------------------------------------------
# Panels
# ---------------------------------------------------------------------------


def draw_buttons(layout, items, columns=2):
    grid = layout.grid_flow(row_major=True, columns=columns, even_columns=True,
                            even_rows=True, align=True)
    for item in items:
        cell = grid.row(align=True)
        cell.operator_context = "EXEC_DEFAULT" if item["run"] else "INVOKE_DEFAULT"
        op = cell.operator(item["idname"], text=item["text"])
        for name, value in item["props"].items():
            setattr(op, name, value)


def draw_levels(layout, context):
    level = current_level(context)
    row = layout.row(align=True)
    for ident, label, _ in LEVELS[:5]:
        op = row.operator("maxmode.subobject", text=label[:4], depress=(level == ident))
        op.level = ident


class MaxPanel:
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Max"


class MeshEditPanel(MaxPanel):
    levels = None  # None = alle Ebenen

    @classmethod
    def poll(cls, context):
        if context.mode != "EDIT_MESH":
            return False
        return cls.levels is None or current_level(context) in cls.levels


class MAXMODE_PT_create(MaxPanel, Panel):
    bl_label = "Object Type"
    bl_idname = "MAXMODE_PT_create"

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT"

    def draw(self, context):
        draw_buttons(self.layout, CREATE)


class MAXMODE_PT_name(MaxPanel, Panel):
    bl_label = "Name and Color"
    bl_idname = "MAXMODE_PT_name"

    @classmethod
    def poll(cls, context):
        return context.active_object is not None

    def draw(self, context):
        ob = context.active_object
        row = self.layout.row(align=True)
        row.prop(ob, "name", text="")
        sub = row.row(align=True)
        sub.scale_x = 0.3
        sub.prop(ob, "color", text="")
        if ob.type == "MESH":
            draw_levels(self.layout, context)


class MAXMODE_OT_shift_extrude(Operator):
    """Mit Umschalt ziehen: Flächen oder Kanten frei extrudieren.
    Mit Alt + Umschalt: auf die Gizmo-Achse fixiert, die zur Ziehrichtung passt"""
    bl_idname = "maxmode.shift_extrude"
    bl_label = "Shift Extrude"

    lock_axis: BoolProperty(name="Lock Axis", default=False)

    @classmethod
    def poll(cls, context):
        # Schlägt das fehl, greift Blenders eigene Belegung der Taste
        if context.mode != "EDIT_MESH":
            return False
        vert, edge, face = context.tool_settings.mesh_select_mode
        return edge or face

    # Pixel, die die Maus zurücklegen muss, bevor die Achse feststeht
    DECIDE_DISTANCE = 12

    def invoke(self, context, event):
        mesh = context.edit_object.data
        # Index in count_selected_items(): 1 = Kanten, 2 = Flächen
        face = context.tool_settings.mesh_select_mode[2]
        index = 2 if face else 1
        if not mesh.count_selected_items()[index]:
            # Nichts ausgewählt: das Element unter der Maus nehmen
            bpy.ops.view3d.select(location=(event.mouse_region_x, event.mouse_region_y))
            if not mesh.count_selected_items()[index]:
                return {"PASS_THROUGH"}
        if not self.lock_axis:
            # Frei: Blender verschiebt parallel zur Bildschirmebene
            bpy.ops.mesh.extrude_region_move(
                "INVOKE_DEFAULT", TRANSFORM_OT_translate={"release_confirm": True})
            return {"FINISHED"}
        # Achse: erst ein Stück Mausweg abwarten, dann die Achse wählen
        region = context.region
        self.start = Vector((event.mouse_prev_press_x - region.x,
                             event.mouse_prev_press_y - region.y))
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.type in {"ESC", "RIGHTMOUSE"} or (
                event.type == "LEFTMOUSE" and event.value == "RELEASE"):
            return {"CANCELLED"}
        if event.type != "MOUSEMOVE":
            return {"RUNNING_MODAL"}
        drag = Vector((event.mouse_region_x, event.mouse_region_y)) - self.start
        if drag.length < self.DECIDE_DISTANCE:
            return {"RUNNING_MODAL"}
        orient, axis = drag_axis(context, drag)
        constraint = [False, False, False]
        constraint[axis] = True
        bpy.ops.mesh.extrude_region_move(
            "INVOKE_DEFAULT",
            TRANSFORM_OT_translate={"orient_type": orient,
                                    "constraint_axis": constraint,
                                    "release_confirm": True})
        return {"FINISHED"}


def drag_axis(context, drag):
    """Achse des Gizmos, die auf dem Bildschirm am besten zur Ziehrichtung passt.

    Gibt (orient_type, Achsindex 0..2) zurück. Unterstützt Global, Local und
    View; jede andere Ausrichtung fällt auf Global zurück.
    """
    obj = context.edit_object
    region, rv3d = context.region, context.region_data
    orient = context.scene.transform_orientation_slots[0].type
    if orient == "LOCAL":
        basis = obj.matrix_world.to_3x3().normalized()
    elif orient == "VIEW":
        basis = rv3d.view_rotation.to_matrix()
    else:
        orient, basis = "GLOBAL", Matrix.Identity(3)

    verts = [v.co for v in bmesh.from_edit_mesh(obj.data).verts if v.select]
    pivot = obj.matrix_world @ (sum(verts, Vector()) / len(verts))
    origin = location_3d_to_region_2d(region, rv3d, pivot)
    step = rv3d.view_distance * 0.1  # kurz genug, um vor der Kamera zu bleiben

    direction = drag.normalized()
    best, best_score = 0, -1.0
    for i in range(3):
        tip = location_3d_to_region_2d(region, rv3d, pivot + basis.col[i] * step)
        if origin is None or tip is None:
            continue
        screen = tip - origin
        if screen.length < 1.0:  # Achse zeigt fast genau in die Kamera
            continue
        score = abs(screen.normalized().dot(direction))
        if score > best_score:
            best, best_score = i, score
    return orient, best


def next_free_name(name):
    base, dot, suffix = name.rpartition(".")
    if not (dot and suffix.isdigit()):
        base = name
    number = 1
    while "%s.%03d" % (base, number) in bpy.data.objects:
        number += 1
    return "%s.%03d" % (base, number)


class MAXMODE_OT_clone(Operator):
    """Auswahl an Ort und Stelle klonen, als Kopie oder Instanz, danach verschieben"""
    bl_idname = "maxmode.clone"
    bl_label = "Clone Options"
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(
        name="Object",
        items=[("COPY", "Copy", "Eigenständige Kopie mit eigenen Objektdaten"),
               ("INSTANCE", "Instance", "Teilt sich die Objektdaten mit dem Original")],
        default="COPY",
    )
    copies: IntProperty(name="Number of Copies", default=1, min=1, max=1000)
    name: StringProperty(name="Name", default="")

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and bool(context.selected_objects)

    def invoke(self, context, event):
        source = context.active_object or context.selected_objects[0]
        self.name = next_free_name(source.name)
        return context.window_manager.invoke_props_dialog(self, width=260)

    def draw(self, context):
        layout = self.layout
        col = layout.column(align=True)
        col.label(text="Object")
        col.prop(self, "mode", expand=True)
        layout.prop(self, "copies")
        if len(context.selected_objects) == 1:
            layout.prop(self, "name")

    def execute(self, context):
        sources = list(context.selected_objects)
        old_active = context.active_object
        new_active = None
        created = []
        for _ in range(self.copies):
            for source in sources:
                clone = source.copy()
                if self.mode == "COPY" and source.data is not None:
                    clone.data = source.data.copy()
                if len(sources) == 1 and self.name:
                    clone.name = self.name
                for collection in source.users_collection:
                    collection.objects.link(clone)
                created.append(clone)
                if source == old_active and new_active is None:
                    new_active = clone
        for source in sources:
            source.select_set(False)
        for clone in created:
            clone.select_set(True)
        context.view_layer.objects.active = new_active or created[0]
        if not bpy.app.background:
            try:
                bpy.ops.transform.translate("INVOKE_DEFAULT")
            except RuntimeError as exc:
                self.report({"INFO"}, "Clone: Verschieben nicht gestartet (%s)" % exc)
        return {"FINISHED"}


def active_mesh(context):
    ob = context.active_object
    return ob if ob is not None and ob.type == "MESH" else None


class MeshObjectOperator:
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return active_mesh(context) is not None and context.mode in {"OBJECT", "EDIT_MESH"}


class MAXMODE_OT_add_mirror(MeshObjectOperator, Operator):
    """Mirror-Modifier anlegen, als Symmetry mit Verschweißen an der Spiegelebene"""
    bl_idname = "maxmode.add_mirror"
    bl_label = "Mirror / Symmetry"

    weld: BoolProperty(default=True)

    def execute(self, context):
        ob = active_mesh(context)
        mod = ob.modifiers.new("Symmetry" if self.weld else "Mirror", "MIRROR")
        mod.use_clip = self.weld
        mod.use_mirror_merge = self.weld
        ob.modifiers.active = mod
        return {"FINISHED"}


class MAXMODE_OT_add_material(MeshObjectOperator, Operator):
    """Neues Material anlegen und dem Objekt als weiteren Slot geben"""
    bl_idname = "maxmode.add_material"
    bl_label = "Material"

    def execute(self, context):
        ob = active_mesh(context)
        ob.data.materials.append(bpy.data.materials.new("Material"))
        ob.active_material_index = len(ob.material_slots) - 1
        return {"FINISHED"}


class MAXMODE_OT_flip_normals(MeshObjectOperator, Operator):
    """Normalen umdrehen: im Edit Mode die Auswahl, sonst das ganze Objekt"""
    bl_idname = "maxmode.flip_normals"
    bl_label = "Normal"

    def execute(self, context):
        if context.mode == "EDIT_MESH":
            return bpy.ops.mesh.flip_normals()
        mesh = active_mesh(context).data
        mesh.flip_normals()
        mesh.update()
        return {"FINISHED"}


class MAXMODE_OT_unwrap(MeshObjectOperator, Operator):
    """In den Edit Mode und in den Arbeitsbereich UV Editing wechseln"""
    bl_idname = "maxmode.unwrap"
    bl_label = "Unwrap UVW"

    def execute(self, context):
        if context.mode != "EDIT_MESH":
            bpy.ops.object.mode_set(mode="EDIT")
        workspace = bpy.data.workspaces.get("UV Editing")
        if workspace is None:
            self.report({"WARNING"}, "Arbeitsbereich 'UV Editing' fehlt in dieser Datei")
        elif context.window is not None:
            context.window.workspace = workspace
        return {"FINISHED"}


def draw_modifier_params(layout, mod):
    col = layout.column(align=True)
    if mod.type == "SUBSURF":
        col.prop(mod, "levels", text="Iterations")
        col.prop(mod, "render_levels", text="Render Iters")
    elif mod.type == "DECIMATE":
        col.prop(mod, "ratio", text="Vertex %")
    elif mod.type == "MIRROR":
        row = col.row(align=True)
        row.prop(mod, "use_axis", text="X", index=0, toggle=True)
        row.prop(mod, "use_axis", text="Y", index=1, toggle=True)
        row.prop(mod, "use_axis", text="Z", index=2, toggle=True)
        col.prop(mod, "use_clip", text="Slice Along Mirror")
        col.prop(mod, "use_mirror_merge", text="Weld Seam")
        col.prop(mod, "merge_threshold", text="Threshold")
    elif mod.type == "SOLIDIFY":
        col.prop(mod, "thickness", text="Thickness")
        col.prop(mod, "offset", text="Offset")
        col.prop(mod, "use_even_offset", text="Even Thickness")
    else:
        col.label(text="Parameter im Properties-Editor")


class MAXMODE_PT_modifiers(MaxPanel, Panel):
    bl_label = "Modifier List"
    bl_idname = "MAXMODE_PT_modifiers"

    @classmethod
    def poll(cls, context):
        return active_mesh(context) is not None and context.mode in {"OBJECT", "EDIT_MESH"}

    def draw(self, context):
        layout = self.layout
        ob = active_mesh(context)
        layout.operator_menu_enum("object.modifier_add", "type", text="Modifier List")
        draw_buttons(layout, MODIFIERS)

        # Stapel wie in Max: das Grundobjekt unten, spätere Modifier darüber
        active = ob.modifiers.active
        box = layout.box()
        col = box.column(align=True)
        for mod in reversed(ob.modifiers):
            row = col.row(align=True)
            row.prop(mod, "show_viewport", text="", emboss=False)
            op = row.operator("object.modifier_set_active", text=mod.name,
                              depress=(mod == active))
            op.modifier = mod.name
            # Anzeige ist umgekehrt: nach oben heißt später im Stapel
            row.operator("object.modifier_move_down", text="", icon="TRIA_UP").modifier = mod.name
            row.operator("object.modifier_move_up", text="", icon="TRIA_DOWN").modifier = mod.name
            row.operator("object.modifier_apply", text="", icon="CHECKMARK").modifier = mod.name
            row.operator("object.modifier_remove", text="", icon="X").modifier = mod.name
        row = col.row()
        row.label(text="Editable Poly" if context.mode == "EDIT_MESH" else "Mesh",
                  icon="MESH_DATA")
        if active is not None:
            draw_modifier_params(layout, active)


class MAXMODE_PT_adjust_pivot(MaxPanel, Panel):
    bl_label = "Adjust Pivot"
    bl_idname = "MAXMODE_PT_adjust_pivot"

    @classmethod
    def poll(cls, context):
        return context.mode == "OBJECT" and context.active_object is not None

    def draw(self, context):
        layout = self.layout
        box = layout.box()
        box.label(text="Move/Rotate/Scale:")
        box.prop(context.tool_settings, "use_transform_data_origin",
                 text="Affect Pivot Only", toggle=True)
        box = layout.box()
        box.label(text="Alignment:")
        draw_buttons(box, PIVOT_ALIGNMENT, columns=1)


class MAXMODE_PT_selection(MeshEditPanel, Panel):
    bl_label = "Selection"
    bl_idname = "MAXMODE_PT_selection"

    def draw(self, context):
        layout = self.layout
        level = current_level(context)
        draw_buttons(layout, SELECTION)
        if level == "EDGE":
            draw_buttons(layout, SELECTION_EDGE)
        elif level == "BORDER":
            draw_buttons(layout, SELECTION_BORDER)
        elif level == "POLYGON":
            wm = context.window_manager
            row = layout.row(align=True)
            row.prop(wm, "maxmode_by_angle", text="By Angle")
            sub = row.row(align=True)
            sub.active = wm.maxmode_by_angle
            sub.prop(wm, "maxmode_angle", text="")
        elif level == "ELEMENT":
            draw_buttons(layout, SELECTION_ELEMENT, columns=1)
        verts, edges, faces = context.edit_object.data.count_selected_items()
        if level == "VERTEX":
            text = "%d Vertices Selected" % verts
        elif level in {"EDGE", "BORDER"}:
            text = "%d Edges Selected" % edges
        else:
            text = "%d Polygons Selected" % faces
        row = layout.row()
        row.alignment = "CENTER"
        row.label(text=text)


class MAXMODE_PT_soft_selection(MeshEditPanel, Panel):
    bl_label = "Soft Selection"
    bl_idname = "MAXMODE_PT_soft_selection"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        ts = context.tool_settings
        col = self.layout.column()
        col.prop(ts, "use_proportional_edit", text="Use Soft Selection")
        sub = col.column()
        sub.active = ts.use_proportional_edit
        sub.prop(ts, "proportional_size", text="Falloff")
        sub.prop(ts, "proportional_edit_falloff", text="")


class MAXMODE_PT_edit_vertices(MeshEditPanel, Panel):
    bl_label = "Edit Vertices"
    bl_idname = "MAXMODE_PT_edit_vertices"
    levels = {"VERTEX"}

    def draw(self, context):
        draw_buttons(self.layout, EDIT_VERTICES)


class MAXMODE_PT_edit_edges(MeshEditPanel, Panel):
    bl_label = "Edit Edges"
    bl_idname = "MAXMODE_PT_edit_edges"
    levels = {"EDGE"}

    def draw(self, context):
        draw_buttons(self.layout, EDIT_EDGES)


class MAXMODE_PT_edit_borders(MeshEditPanel, Panel):
    bl_label = "Edit Borders"
    bl_idname = "MAXMODE_PT_edit_borders"
    levels = {"BORDER"}

    def draw(self, context):
        draw_buttons(self.layout, EDIT_BORDERS)


class MAXMODE_PT_edit_polygons(MeshEditPanel, Panel):
    bl_label = "Edit Polygons"
    bl_idname = "MAXMODE_PT_edit_polygons"
    levels = {"POLYGON", "ELEMENT"}

    def draw(self, context):
        draw_buttons(self.layout, EDIT_POLYGONS)


class MAXMODE_PT_edit_geometry(MeshEditPanel, Panel):
    bl_label = "Edit Geometry"
    bl_idname = "MAXMODE_PT_edit_geometry"

    def draw(self, context):
        layout = self.layout
        layout.prop(context.tool_settings, "use_transform_correct_face_attributes",
                    text="Preserve UVs")
        draw_buttons(layout, EDIT_GEOMETRY)
        draw_buttons(layout, PLANAR_AXES, columns=3)
        draw_buttons(layout, HIDE)


class MAXMODE_PT_material_ids(MeshEditPanel, Panel):
    bl_label = "Polygon: Material IDs"
    bl_idname = "MAXMODE_PT_material_ids"
    levels = {"POLYGON", "ELEMENT"}

    def draw(self, context):
        layout = self.layout
        ob = context.edit_object
        row = layout.row()
        row.template_list("MATERIAL_UL_matslots", "", ob, "material_slots",
                          ob, "active_material_index", rows=3)
        col = row.column(align=True)
        col.operator("object.material_slot_add", icon="ADD", text="")
        col.operator("object.material_slot_remove", icon="REMOVE", text="")
        layout.template_ID(ob, "active_material", new="material.new")
        draw_buttons(layout, MATERIAL_IDS)


class MAXMODE_PT_smoothing(MeshEditPanel, Panel):
    bl_label = "Polygon: Smoothing"
    bl_idname = "MAXMODE_PT_smoothing"
    levels = {"POLYGON", "ELEMENT"}

    def draw(self, context):
        draw_buttons(self.layout, SMOOTHING)


CLASSES = (
    MAXMODE_OT_subobject,
    MAXMODE_OT_select,
    MAXMODE_OT_target_weld,
    MAXMODE_OT_zoom_extents,
    MAXMODE_OT_view_perspective,
    MAXMODE_OT_align,
    MAXMODE_OT_clone,
    MAXMODE_OT_shift_extrude,
    MAXMODE_OT_add_mirror,
    MAXMODE_OT_add_material,
    MAXMODE_OT_flip_normals,
    MAXMODE_OT_unwrap,
    MAXMODE_PT_create,
    MAXMODE_PT_name,
    MAXMODE_PT_modifiers,
    MAXMODE_PT_adjust_pivot,
    MAXMODE_PT_selection,
    MAXMODE_PT_soft_selection,
    MAXMODE_PT_edit_vertices,
    MAXMODE_PT_edit_edges,
    MAXMODE_PT_edit_borders,
    MAXMODE_PT_edit_polygons,
    MAXMODE_PT_edit_geometry,
    MAXMODE_PT_material_ids,
    MAXMODE_PT_smoothing,
)

# ---------------------------------------------------------------------------
# Selbstprüfung: existiert jeder Befehl und jede Eigenschaft in dieser Version?
# ---------------------------------------------------------------------------


def selfcheck():
    """Liefert eine Liste von Fehlern, leer heißt: alles vorhanden."""
    errors = []

    def check(where, idname, props):
        module, _, name = idname.partition(".")
        try:
            rna = getattr(getattr(bpy.ops, module), name).get_rna_type()
        except Exception:
            errors.append("%s: Befehl fehlt: %s" % (where, idname))
            return
        for prop, value in props.items():
            p = rna.properties.get(prop)
            if p is None:
                errors.append("%s: %s kennt '%s' nicht" % (where, idname, prop))
            elif p.type == "ENUM" and isinstance(value, str) and len(p.enum_items):
                if value not in {e.identifier for e in p.enum_items}:
                    errors.append("%s: %s.%s kennt den Wert '%s' nicht"
                                  % (where, idname, prop, value))

    for key in KEYS:
        check("Taste %s" % key["key"], key["idname"], key["props"])
        for km in key["kms"]:
            if km not in KEYMAP_SPACE:
                errors.append("Taste %s: unbekannte Keymap %s" % (key["key"], km))
    for table, items in BUTTON_TABLES.items():
        for item in items:
            check("Knopf %s/%s" % (table, item["text"]), item["idname"], item["props"])
    for idname in ("object.material_slot_add", "object.material_slot_remove",
                   "material.new", "view3d.view_selected", "view3d.view_all",
                   "object.mode_set", "mesh.flip_normals"):
        check("intern", idname, {})
    check("intern", "view3d.select", {"location": (0, 0)})
    for idname in STACK_OPS:
        check("Stapel", idname, {"modifier": ""})
    check("Stapel", "object.modifier_add", {"type": "MIRROR"})
    for owner, props in ((bpy.types.SubsurfModifier, ("levels", "render_levels")),
                         (bpy.types.DecimateModifier, ("ratio",)),
                         (bpy.types.MirrorModifier, ("use_axis", "use_clip",
                                                     "use_mirror_merge", "merge_threshold")),
                         (bpy.types.SolidifyModifier, ("thickness", "offset", "use_even_offset")),
                         (bpy.types.Modifier, ("show_viewport", "name", "type"))):
        for prop in props:
            if prop not in owner.bl_rna.properties:
                errors.append("%s.%s fehlt" % (owner.__name__, prop))
    if "active" not in bpy.types.ObjectModifiers.bl_rna.properties:
        errors.append("ObjectModifiers.active fehlt")
    if "flip_normals" not in bpy.types.Mesh.bl_rna.functions:
        errors.append("Mesh.flip_normals fehlt")
    icons = {e.identifier for e in
             bpy.types.UILayout.bl_rna.functions["operator"].parameters["icon"].enum_items}
    for icon in ("TRIA_UP", "TRIA_DOWN", "CHECKMARK", "X", "MESH_DATA", "ADD", "REMOVE"):
        if icon not in icons:
            errors.append("Symbol %s fehlt" % icon)

    ts = bpy.types.ToolSettings.bl_rna.properties
    for prop in TOOL_SETTINGS_PROPS:
        if prop not in ts:
            errors.append("ToolSettings.%s fehlt" % prop)
    for owner, prop in ((bpy.types.View3DShading, "type"),
                        (bpy.types.View3DOverlay, "show_wireframes"),
                        (bpy.types.View3DOverlay, "show_floor"),
                        (bpy.types.RegionView3D, "view_perspective"),
                        (bpy.types.Object, "color"),
                        (bpy.types.Object, "active_material_index")):
        if prop not in owner.bl_rna.properties:
            errors.append("%s.%s fehlt" % (owner.__name__, prop))
    if "count_selected_items" not in bpy.types.Mesh.bl_rna.functions:
        errors.append("Mesh.count_selected_items fehlt")
    if not hasattr(bpy.types, "MATERIAL_UL_matslots"):
        errors.append("Liste MATERIAL_UL_matslots fehlt")
    return errors


# ---------------------------------------------------------------------------
# Registrierung
# ---------------------------------------------------------------------------

_keymap_items = []


def register_keys():
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:  # Hintergrundmodus ohne Fenster
        return
    for key in KEYS:
        for name in key["kms"]:
            if name in TOOLS:
                km = kc.keymaps.new(name=name, space_type="VIEW_3D",
                                    region_type="WINDOW", tool=True)
            else:
                km = kc.keymaps.new(name=name, space_type=KEYMAP_SPACE[name])
            kmi = km.keymap_items.new(key["idname"], key["key"], key["value"],
                                      ctrl=key["ctrl"], shift=key["shift"], alt=key["alt"])
            for prop, value in key["props"].items():
                setattr(kmi.properties, prop, value)
            _keymap_items.append((km, kmi))


def unregister_keys():
    for km, kmi in _keymap_items:
        try:
            km.keymap_items.remove(kmi)
        except Exception as exc:
            print("Max-Modus: Taste nicht entfernt:", exc)
    _keymap_items.clear()


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.maxmode_level = StringProperty(default="OBJECT")
    bpy.types.WindowManager.maxmode_by_angle = BoolProperty(
        name="By Angle",
        description="Select contiguous polygons within the angle threshold",
        default=False,
    )
    bpy.types.WindowManager.maxmode_angle = FloatProperty(
        name="Angle",
        description="Maximum angle between adjacent polygons",
        default=math.radians(45.0),
        min=0.0,
        max=math.radians(180.0),
        subtype="ANGLE",
        unit="ROTATION",
    )
    register_keys()


def unregister():
    unregister_keys()
    del bpy.types.WindowManager.maxmode_angle
    del bpy.types.WindowManager.maxmode_by_angle
    del bpy.types.WindowManager.maxmode_level
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
