import bpy
from bpy.types import Panel

from . import geonodes_bend


class CEIBA_PT_main(Panel):
    bl_label = "Ceiba - Foliage Cards"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Ceiba"

    def draw(self, context):
        layout = self.layout
        layout.operator("ceiba.create_card_from_files", icon="IMAGE_DATA", text="Creer carte depuis image(s)...")
        layout.label(text="Astuce : glissez une image directement dans la vue 3D.", icon="INFO")


class CEIBA_PT_material(Panel):
    bl_label = "Materiau"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Ceiba"
    bl_parent_id = "CEIBA_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        s = context.scene.ceiba_material

        col = layout.column()
        col.prop(s, "card_height")

        box = layout.box()
        box.label(text="Pivot (point d'attache de la branche)")
        box.prop(s, "pivot_mode")
        if s.pivot_mode == "CUSTOM":
            box.prop(s, "pivot_uv")
            box.label(text="Definir via clic dans l'Editeur d'images > onglet Ceiba.", icon="INFO")

        box = layout.box()
        box.label(text="Alpha")
        box.prop(s, "alpha_mode")
        if s.alpha_mode == "CLIP":
            box.prop(s, "alpha_clip_threshold", slider=True)
        if s.alpha_mode == "HASHED" and context.scene.ceiba_assembly.auto_wind:
            box.label(text="Grisaille possible : Hashed ne convient pas au foliage anime.", icon="ERROR")
        if s.alpha_mode == "BLEND":
            box.label(text="Attention : peut creer des artefacts de tri.", icon="ERROR")

        box = layout.box()
        box.label(text="Double face")
        box.prop(s, "backface_culling")
        sub = box.row()
        sub.enabled = not s.backface_culling
        sub.prop(s, "two_sided_normal_fix")

        box = layout.box()
        box.label(text="Translucidite")
        box.prop(s, "translucency_strength", slider=True)
        box.prop(s, "translucency_tint")

        box = layout.box()
        box.label(text="Textures annexes")
        box.prop(s, "use_ao_texture")
        row = box.row()
        row.enabled = s.use_ao_texture
        row.prop(s, "ao_strength", slider=True)
        box.prop(s, "roughness_default", slider=True)
        box.prop(s, "normal_strength", slider=True)
        box.prop(s, "emission_strength")

        layout.operator("ceiba.rebuild_material", icon="FILE_REFRESH")


class CEIBA_PT_assembly(Panel):
    bl_label = "Assemblage en croix"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Ceiba"
    bl_parent_id = "CEIBA_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        s = context.scene.ceiba_assembly

        layout.prop(s, "cross_count")
        layout.prop(s, "cross_mode")
        layout.prop(s, "join_copies")
        layout.prop(s, "random_rotation")
        layout.prop(s, "random_scale", slider=True)
        layout.operator("ceiba.create_cross_assembly", icon="MOD_ARRAY")


class CEIBA_PT_curve(Panel):
    bl_label = "Cintrage / Courbe"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Ceiba"
    bl_parent_id = "CEIBA_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        s = context.scene.ceiba_assembly

        box = layout.box()
        box.label(text="Rapide (sans courbe)")
        box.prop(s, "bend_amount", slider=True)
        box.prop(s, "bend_axis", expand=True)
        box.operator("ceiba.apply_bend", icon="MOD_SIMPLEDEFORM")

        box = layout.box()
        box.label(text="Avance : profil par courbe (type courbe d'exposition)")
        box.prop(s, "curve_bend_axis", expand=True)
        box.prop(s, "curve_bend_strength")

        node = geonodes_bend.get_curve_profile_node()
        if node is not None:
            box.template_curve_mapping(node, "mapping", type="NONE")
        box.label(text="Base a gauche (0) -> pointe a droite (1) de la carte.", icon="INFO")
        box.operator("ceiba.apply_curve_bend", icon="FCURVE")


class CEIBA_PT_wind(Panel):
    bl_label = "Vent procedural"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Ceiba"
    bl_parent_id = "CEIBA_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        s = context.scene.ceiba_wind
        asm = context.scene.ceiba_assembly

        layout.prop(asm, "auto_wind")

        layout.prop(s, "direction")
        layout.prop(s, "strength", slider=True)
        layout.prop(s, "speed")

        box = layout.box()
        box.label(text="Rafales")
        box.prop(s, "gust_strength", slider=True)
        box.prop(s, "gust_speed")

        box = layout.box()
        box.label(text="Turbulence")
        box.prop(s, "turbulence_scale")
        box.prop(s, "turbulence_strength", slider=True)

        box = layout.box()
        box.label(text="Frissonnement (feuilles)")
        box.prop(s, "flutter_strength", slider=True)
        box.prop(s, "flutter_speed")

        box = layout.box()
        box.label(text="Ancrage")
        box.prop(s, "anchor_falloff")

        row = layout.row(align=True)
        row.operator("ceiba.add_wind", icon="FORCE_WIND")
        row.operator("ceiba.remove_wind", icon="X", text="")


class CEIBA_PT_scatter(Panel):
    bl_label = "Peinture de foliage 3D (branches)"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Ceiba"
    bl_parent_id = "CEIBA_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        s = context.scene.ceiba_scatter

        layout.label(text="Disperse des objets 3D (plantes, assets) sur un mesh, type Foliage Painter UE5.")

        box = layout.box()
        box.prop(s, "source_collection")
        box.prop(s, "layer_name")
        box.operator("ceiba.scatter_new_layer", icon="BRUSH_DATA")

        box = layout.box()
        box.label(text="Peindre", icon="INFO")
        box.label(text="Pinceau = ajouter de la densite.")
        box.label(text="Ctrl + pinceau = gomme (retrait progressif).")
        box.label(text="Rayon/force du pinceau = outil Weight Paint natif.")
        box.label(text="Densite/echelle/rotation/inclinaison : onglet Modifier (cle a molette).")

        row = layout.row(align=True)
        row.operator("ceiba.scatter_exit_paint", icon="OBJECT_DATAMODE")

        layout.separator()
        layout.operator("ceiba.scatter_realize", icon="MESH_DATA")
        layout.label(text="Puis en Edit Mode : survoler une plante, L, X pour la supprimer seule.", icon="INFO")


_classes = (
    CEIBA_PT_main,
    CEIBA_PT_material,
    CEIBA_PT_assembly,
    CEIBA_PT_curve,
    CEIBA_PT_wind,
    CEIBA_PT_scatter,
)


def register():
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
