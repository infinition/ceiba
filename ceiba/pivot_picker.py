"""Choix precis du pivot (point d'attache de la branche) directement sur la
texture, dans l'Editeur d'images : clic gauche pour placer, un reticule
marque la position choisie. Necessaire des qu'un cutout de foliage n'est pas
centre/aligne sur le bas de l'image (branches partant du cote, du milieu...)."""

import bpy
import gpu
from gpu_extras.batch import batch_for_shader

_draw_handle = None


class CEIBA_OT_pick_pivot(bpy.types.Operator):
    """Clic gauche sur l'image pour placer le pivot (point d'attache de la
    branche). Echap ou clic droit pour annuler."""

    bl_idname = "ceiba.pick_pivot"
    bl_label = "Definir le pivot sur l'image"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        space = context.space_data
        return (
            context.area is not None
            and context.area.type == "IMAGE_EDITOR"
            and space is not None
            and getattr(space, "image", None) is not None
        )

    def modal(self, context, event):
        context.area.tag_redraw()

        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            region = context.region
            u, v = region.view2d.region_to_view(event.mouse_region_x, event.mouse_region_y)
            u = min(max(u, 0.0), 1.0)
            v = min(max(v, 0.0), 1.0)
            context.scene.ceiba_material.pivot_uv = (u, v)
            context.scene.ceiba_material.pivot_mode = "CUSTOM"
            context.window.cursor_modal_restore()
            self.report({"INFO"}, f"Pivot place : U={u:.3f} V={v:.3f}")
            return {"FINISHED"}

        if event.type in {"RIGHTMOUSE", "ESC"}:
            context.window.cursor_modal_restore()
            return {"CANCELLED"}

        return {"RUNNING_MODAL"}

    def invoke(self, context, event):
        context.window.cursor_modal_set("CROSSHAIR")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}


def _draw_pivot_marker():
    context = bpy.context
    area = context.area
    if area is None or area.type != "IMAGE_EDITOR":
        return
    space = context.space_data
    if space is None or getattr(space, "image", None) is None:
        return
    scene = context.scene
    if scene is None or not hasattr(scene, "ceiba_material"):
        return

    settings = scene.ceiba_material
    if settings.pivot_mode != "CUSTOM":
        return

    region = context.region
    if region is None:
        return

    u, v = settings.pivot_uv
    x, y = region.view2d.view_to_region(u, v, clip=False)

    size = 9.0
    coords = [(x - size, y), (x + size, y), (x, y - size), (x, y + size)]

    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.line_width_set(2.0)
    batch = batch_for_shader(shader, "LINES", {"pos": coords})
    shader.bind()
    shader.uniform_float("color", (1.0, 0.35, 0.05, 1.0))
    batch.draw(shader)
    gpu.state.line_width_set(1.0)


class IMAGE_PT_ceiba_pivot(bpy.types.Panel):
    bl_label = "Ceiba - Pivot"
    bl_space_type = "IMAGE_EDITOR"
    bl_region_type = "UI"
    bl_category = "Ceiba"

    def draw(self, context):
        layout = self.layout
        s = context.scene.ceiba_material

        layout.prop(s, "pivot_mode")
        if s.pivot_mode == "CUSTOM":
            layout.prop(s, "pivot_uv")

        layout.operator("ceiba.pick_pivot", icon="EYEDROPPER")
        layout.label(text="Clic gauche sur l'image = point d'attache.", icon="INFO")
        layout.label(text="Ce point devient l'origine de la carte creee.")


_classes = (
    CEIBA_OT_pick_pivot,
    IMAGE_PT_ceiba_pivot,
)


def register():
    global _draw_handle
    for c in _classes:
        bpy.utils.register_class(c)
    _draw_handle = bpy.types.SpaceImageEditor.draw_handler_add(
        _draw_pivot_marker, (), "WINDOW", "POST_PIXEL"
    )


def unregister():
    global _draw_handle
    if _draw_handle is not None:
        bpy.types.SpaceImageEditor.draw_handler_remove(_draw_handle, "WINDOW")
        _draw_handle = None
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
