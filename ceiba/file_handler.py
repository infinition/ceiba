"""Glisser-deposer d'images dans la vue 3D : cree automatiquement une (ou
plusieurs) carte(s) de foliage avec materiau complet. Necessite Blender 4.1+
(API bpy.types.FileHandler)."""

import bpy


class CEIBA_FH_image_drop(bpy.types.FileHandler):
    bl_idname = "CEIBA_FH_image_drop"
    bl_label = "Ceiba - Import de textures de foliage"
    bl_import_operator = "ceiba.create_card_from_files"
    bl_file_extensions = ".png;.jpg;.jpeg;.tga;.tif;.tiff;.exr;.webp;.bmp"

    @classmethod
    def poll_drop(cls, context):
        return context.area is not None and context.area.type == "VIEW_3D"


_classes = (CEIBA_FH_image_drop,)


def register():
    if not hasattr(bpy.types, "FileHandler"):
        return
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    if not hasattr(bpy.types, "FileHandler"):
        return
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
