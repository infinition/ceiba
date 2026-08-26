import os
import math
import random

import bpy
from bpy.types import Operator, OperatorFileListElement
from bpy.props import StringProperty, CollectionProperty
from bpy_extras.io_utils import ImportHelper

from . import utils
from . import material_builder
from . import geonodes_wind
from . import geonodes_bend
from . import geonodes_scatter
from .preferences import get_prefs


IMAGE_FILTER = "*.png;*.jpg;*.jpeg;*.tga;*.tif;*.tiff;*.exr;*.webp;*.bmp"


def _ensure_shape_before_wind(obj, mod):
    """Les modifiers de forme (Bend/Curve) doivent s'evaluer avant le vent."""
    wind_mod = obj.modifiers.get("Ceiba Wind")
    if wind_mod is None:
        return
    mods = list(obj.modifiers)
    idx_mod = mods.index(mod)
    idx_wind = mods.index(wind_mod)
    if idx_mod > idx_wind:
        obj.modifiers.move(idx_mod, idx_wind)


def _add_wind_to_object(context, obj):
    tree = geonodes_wind.get_or_create_wind_node_group()
    mod = obj.modifiers.get("Ceiba Wind")
    if mod is None:
        mod = obj.modifiers.new("Ceiba Wind", "NODES")
    mod.node_group = tree
    geonodes_wind.apply_settings_to_modifier(mod, context.scene.ceiba_wind)
    geonodes_wind.set_modifier_input(mod, "Phase Seed", random.uniform(0.0, 1000.0))
    return mod


def _resolve_pivot(settings):
    if settings.pivot_mode == "CENTER":
        return 0.5, 0.5
    if settings.pivot_mode == "CUSTOM":
        return settings.pivot_uv[0], settings.pivot_uv[1]
    return 0.5, 0.0  # BOTTOM_CENTER


def _create_single_card(context, filepath):
    mat_settings = context.scene.ceiba_material
    asm_settings = context.scene.ceiba_assembly

    textures = utils.find_texture_set(filepath)
    base_img = utils.get_or_load_image(filepath)
    w, h = base_img.size[0], base_img.size[1]
    aspect = (w / h) if h else 1.0

    height = mat_settings.card_height
    width = height * aspect
    pivot_u, pivot_v = _resolve_pivot(mat_settings)

    stem = os.path.splitext(os.path.basename(filepath))[0]
    obj_name = f"Ceiba_{stem}"

    mesh = utils.create_card_mesh(obj_name, width, height, pivot_u, pivot_v)
    obj = bpy.data.objects.new(obj_name, mesh)
    context.collection.objects.link(obj)

    cursor = context.scene.cursor.location
    obj.location = cursor.copy()
    obj.location.x += utils.next_free_offset(context)

    mat_name = f"Ceiba_{stem}_MAT"
    prefs = get_prefs(context)
    existing = bpy.data.materials.get(mat_name) if prefs.auto_reuse_materials else None
    mat = existing if existing else material_builder.build_material(mat_name, textures, mat_settings)
    obj.data.materials.append(mat)

    for o in context.selected_objects:
        o.select_set(False)
    obj.select_set(True)
    context.view_layer.objects.active = obj

    if asm_settings.auto_wind:
        _add_wind_to_object(context, obj)

    return obj


class CEIBA_OT_create_card_from_files(Operator, ImportHelper):
    """Cree une carte de foliage par image selectionnee (materiau complet
    genere automatiquement). Fonctionne aussi bien via le bouton du panneau
    que par glisser-deposer d'images dans la vue 3D."""

    bl_idname = "ceiba.create_card_from_files"
    bl_label = "Creer carte(s) de foliage"
    bl_options = {"REGISTER", "UNDO"}

    directory: StringProperty(subtype="DIR_PATH", options={"HIDDEN", "SKIP_SAVE"})
    files: CollectionProperty(type=OperatorFileListElement, options={"HIDDEN", "SKIP_SAVE"})
    filter_glob: StringProperty(default=IMAGE_FILTER, options={"HIDDEN"})

    def execute(self, context):
        if not self.files or len(self.files) == 0:
            if self.filepath:
                created = _create_single_card(context, self.filepath)
                return {"FINISHED"} if created else {"CANCELLED"}
            self.report({"ERROR"}, "Aucun fichier selectionne")
            return {"CANCELLED"}

        count = 0
        for f in self.files:
            if not f.name:
                continue
            filepath = os.path.join(self.directory, f.name)
            if not os.path.isfile(filepath):
                continue
            _create_single_card(context, filepath)
            count += 1

        if count == 0:
            self.report({"ERROR"}, "Aucune image valide trouvee")
            return {"CANCELLED"}

        self.report({"INFO"}, f"{count} carte(s) de foliage creee(s)")
        return {"FINISHED"}


class CEIBA_OT_create_cross_assembly(Operator):
    """Duplique la carte active en plusieurs plans perpendiculaires partageant
    la meme base, technique standard des cross-cards/star-cards pour du
    foliage volumique en un clic."""

    bl_idname = "ceiba.create_cross_assembly"
    bl_label = "Assemblage en croix"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.active_object is not None and context.active_object.type == "MESH"

    def execute(self, context):
        settings = context.scene.ceiba_assembly
        src = context.active_object

        count = settings.cross_count
        total_angle = 360.0 if settings.cross_mode == "STAR_360" else 180.0
        step = math.radians(total_angle / count)

        base_name = src.name
        copies = [src]

        for i in range(1, count):
            dup = src.copy()
            dup.data = src.data.copy()
            dup.name = f"{base_name}_c{i}"
            context.collection.objects.link(dup)

            dup.rotation_euler.z += step * i
            if settings.random_rotation > 0:
                jitter = math.radians(random.uniform(-settings.random_rotation, settings.random_rotation))
                dup.rotation_euler.z += jitter
            if settings.random_scale > 0:
                s = 1.0 + random.uniform(-settings.random_scale, settings.random_scale)
                dup.scale = (dup.scale[0] * s, dup.scale[1] * s, dup.scale[2] * s)

            copies.append(dup)

        for o in context.selected_objects:
            o.select_set(False)
        for o in copies:
            o.select_set(True)
        context.view_layer.objects.active = src

        if settings.join_copies and len(copies) > 1:
            bpy.ops.object.join()

        return {"FINISHED"}


class CEIBA_OT_apply_bend(Operator):
    """Cintre la/les carte(s) selectionnee(s) : angle positif = convexe,
    negatif = concave. Rapide, sans besoin de courbe."""

    bl_idname = "ceiba.apply_bend"
    bl_label = "Cintrer (convexe / concave)"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return any(o.type == "MESH" for o in context.selected_objects)

    def execute(self, context):
        settings = context.scene.ceiba_assembly
        objs = [o for o in context.selected_objects if o.type == "MESH"]

        for obj in objs:
            mod = obj.modifiers.get("Ceiba Bend")
            if mod is None:
                mod = obj.modifiers.new("Ceiba Bend", "SIMPLE_DEFORM")
            mod.deform_method = "BEND"
            mod.deform_axis = settings.bend_axis
            mod.angle = math.radians(settings.bend_amount)
            _ensure_shape_before_wind(obj, mod)

        return {"FINISHED"}


class CEIBA_OT_apply_curve_bend(Operator):
    """Mode avance : cintre la carte selon une courbe de valeur editable dans
    le panneau (widget natif, comme une courbe d'exposition d'image), plutot
    qu'un objet Courbe 3D a dessiner. La forme de la courbe est partagee par
    toutes les cartes qui utilisent ce mode (comme un preset global)."""

    bl_idname = "ceiba.apply_curve_bend"
    bl_label = "Appliquer le cintrage courbe"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return any(o.type == "MESH" for o in context.selected_objects)

    def execute(self, context):
        settings = context.scene.ceiba_assembly
        tree = geonodes_bend.get_or_create_curve_bend_group()

        objs = [o for o in context.selected_objects if o.type == "MESH"]
        for obj in objs:
            mod = obj.modifiers.get("Ceiba Curve Bend")
            if mod is None:
                mod = obj.modifiers.new("Ceiba Curve Bend", "NODES")
            mod.node_group = tree
            geonodes_bend.apply_settings_to_modifier(mod, settings.curve_bend_axis, settings.curve_bend_strength)
            _ensure_shape_before_wind(obj, mod)

        return {"FINISHED"}


class CEIBA_OT_add_wind(Operator):
    """Ajoute (ou met a jour) le modifier Geometry Nodes 'Ceiba Wind' sur la
    selection, avec un dephasage aleatoire par objet."""

    bl_idname = "ceiba.add_wind"
    bl_label = "Ajouter / mettre a jour le vent"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return any(o.type == "MESH" for o in context.selected_objects)

    def execute(self, context):
        objs = [o for o in context.selected_objects if o.type == "MESH"]
        for obj in objs:
            _add_wind_to_object(context, obj)
        self.report({"INFO"}, f"Vent applique a {len(objs)} objet(s)")
        return {"FINISHED"}


class CEIBA_OT_remove_wind(Operator):
    bl_idname = "ceiba.remove_wind"
    bl_label = "Retirer le vent"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        count = 0
        for obj in context.selected_objects:
            mod = obj.modifiers.get("Ceiba Wind")
            if mod:
                obj.modifiers.remove(mod)
                count += 1
        self.report({"INFO"}, f"{count} modifier(s) de vent retire(s)")
        return {"FINISHED"}


class CEIBA_OT_rebuild_material(Operator):
    """Reconstruit le materiau Ceiba des objets selectionnes avec les
    reglages actuels du panneau (utile apres avoir change alpha/translucidite/etc)."""

    bl_idname = "ceiba.rebuild_material"
    bl_label = "Reconstruire le materiau"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return any(o.type == "MESH" for o in context.selected_objects)

    def execute(self, context):
        settings = context.scene.ceiba_material
        objs = [o for o in context.selected_objects if o.type == "MESH"]
        done = 0

        for obj in objs:
            if not obj.data.materials or obj.data.materials[0] is None:
                continue
            old_mat = obj.data.materials[0]
            base_path = None
            if old_mat.use_nodes:
                for node in old_mat.node_tree.nodes:
                    if node.type == "TEX_IMAGE" and node.label == "BaseColor" and node.image:
                        base_path = bpy.path.abspath(node.image.filepath)
                        break
            if not base_path:
                self.report({"WARNING"}, f"{obj.name}: texture de base introuvable, ignore")
                continue

            textures = utils.find_texture_set(base_path)
            new_mat = material_builder.build_material(old_mat.name, textures, settings)
            obj.data.materials[0] = new_mat
            done += 1

        self.report({"INFO"}, f"{done} materiau(x) reconstruit(s)")
        return {"FINISHED"}


class CEIBA_OT_scatter_new_layer(Operator):
    """Cree une couche de peinture de foliage 3D sur l'objet actif : un
    Vertex Group (densite, vide au depart) + un modifier Geometry Nodes qui
    disperse les objets de la Collection choisie la ou le poids est peint.
    Bascule automatiquement en Weight Paint (pinceau = ajouter, Ctrl = gomme)."""

    bl_idname = "ceiba.scatter_new_layer"
    bl_label = "Nouvelle couche de peinture"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        settings = context.scene.ceiba_scatter
        return (
            context.active_object is not None
            and context.active_object.type == "MESH"
            and settings.source_collection is not None
        )

    def execute(self, context):
        settings = context.scene.ceiba_scatter
        obj = context.active_object
        collection = settings.source_collection

        layer_name = settings.layer_name.strip() or collection.name
        vg_name = f"Ceiba_Scatter_{layer_name}"

        vg = obj.vertex_groups.get(vg_name)
        if vg is None:
            vg = obj.vertex_groups.new(name=vg_name)
        obj.vertex_groups.active_index = vg.index

        tree = geonodes_scatter.get_or_create_scatter_node_group()
        mod_name = f"Ceiba Scatter: {layer_name}"
        mod = obj.modifiers.get(mod_name)
        is_new = mod is None
        if is_new:
            mod = obj.modifiers.new(mod_name, "NODES")
        mod.node_group = tree
        geonodes_scatter.configure_modifier(mod, collection, vg_name, set_defaults=is_new)

        if context.mode != "PAINT_WEIGHT":
            bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
        try:
            context.tool_settings.unified_paint_settings.weight = 1.0
        except Exception:
            pass

        self.report({"INFO"}, f"Couche '{layer_name}' prete : peignez (Ctrl = gomme). Reglages fins dans l'onglet Modifier.")
        return {"FINISHED"}


class CEIBA_OT_scatter_exit_paint(Operator):
    bl_idname = "ceiba.scatter_exit_paint"
    bl_label = "Quitter le mode peinture"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        return context.mode == "PAINT_WEIGHT"

    def execute(self, context):
        bpy.ops.object.mode_set(mode="OBJECT")
        return {"FINISHED"}


class CEIBA_OT_scatter_realize(Operator):
    """Convertit le scatter peint (branche + instances) en geometrie reelle
    sur les objets selectionnes : permet ensuite de supprimer une plante
    individuellement en Edit Mode (survol + L pour selectionner l'ilot, puis
    X pour supprimer). Operation destructive (retire le modifier, fige les
    positions) : Ctrl+Z pour annuler si besoin."""

    bl_idname = "ceiba.scatter_realize"
    bl_label = "Realiser en geometrie (gomme individuelle)"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return any(
            o.type == "MESH" and any(
                m.type == "NODES" and m.node_group and m.node_group.name == geonodes_scatter.GROUP_NAME
                for m in o.modifiers
            )
            for o in context.selected_objects
        )

    def execute(self, context):
        targets = [
            o for o in context.selected_objects
            if o.type == "MESH" and any(
                m.type == "NODES" and m.node_group and m.node_group.name == geonodes_scatter.GROUP_NAME
                for m in o.modifiers
            )
        ]
        if not targets:
            self.report({"ERROR"}, "Aucun objet avec une couche de peinture Ceiba")
            return {"CANCELLED"}

        prev_selection = list(context.selected_objects)
        prev_active = context.view_layer.objects.active

        for o in context.selected_objects:
            o.select_set(False)
        for o in targets:
            o.select_set(True)
        context.view_layer.objects.active = targets[0]

        bpy.ops.object.convert(target="MESH")

        for o in prev_selection:
            if o.name in bpy.data.objects:
                o.select_set(True)
        if prev_active is not None and prev_active.name in bpy.data.objects:
            context.view_layer.objects.active = prev_active

        self.report({"INFO"}, f"{len(targets)} objet(s) realise(s) en geometrie fixe")
        return {"FINISHED"}


_classes = (
    CEIBA_OT_create_card_from_files,
    CEIBA_OT_create_cross_assembly,
    CEIBA_OT_apply_bend,
    CEIBA_OT_apply_curve_bend,
    CEIBA_OT_add_wind,
    CEIBA_OT_remove_wind,
    CEIBA_OT_rebuild_material,
    CEIBA_OT_scatter_new_layer,
    CEIBA_OT_scatter_exit_paint,
    CEIBA_OT_scatter_realize,
)


def register():
    for c in _classes:
        bpy.utils.register_class(c)


def unregister():
    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
