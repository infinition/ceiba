import bpy
from bpy.types import AddonPreferences
from bpy.props import BoolProperty


class CeibaPreferences(AddonPreferences):
    bl_idname = __package__

    auto_reuse_materials: BoolProperty(
        name="Reutiliser les materiaux identiques",
        description="Si une texture a deja ete importee, reutilise le materiau existant "
                    "plutot que d'en creer un doublon",
        default=True,
    )

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "auto_reuse_materials")
        layout.label(text="Ceiba cree un onglet 'Ceiba' dans le panneau lateral (N) de la vue 3D.", icon="INFO")


def get_prefs(context):
    return context.preferences.addons[__package__].preferences


def register():
    bpy.utils.register_class(CeibaPreferences)


def unregister():
    bpy.utils.unregister_class(CeibaPreferences)
