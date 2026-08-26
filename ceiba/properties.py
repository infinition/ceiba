import bpy
from bpy.types import PropertyGroup
from bpy.props import (
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    BoolProperty,
    EnumProperty,
    PointerProperty,
    StringProperty,
)


def _push_wind_to_objects(context):
    """Callback d'update : pousse en direct les reglages de vent de la scene
    vers tous les objets qui portent deja un modifier 'Ceiba Wind'."""
    from . import geonodes_wind
    scene = context.scene
    settings = scene.ceiba_wind
    for obj in scene.objects:
        mod = obj.modifiers.get("Ceiba Wind")
        if mod is None or mod.type != "NODES" or mod.node_group is None:
            continue
        geonodes_wind.apply_settings_to_modifier(mod, settings)


def _update_wind(self, context):
    _push_wind_to_objects(context)


class CeibaWindSettings(PropertyGroup):
    direction: FloatVectorProperty(
        name="Direction du vent",
        description="Direction du vent en espace local de l'objet",
        subtype="DIRECTION",
        size=3,
        default=(1.0, 0.0, 0.0),
        update=_update_wind,
    )
    strength: FloatProperty(
        name="Force",
        description="Amplitude du balancement principal",
        default=0.12, min=0.0, max=5.0,
        update=_update_wind,
    )
    speed: FloatProperty(
        name="Vitesse",
        description="Vitesse d'oscillation principale",
        default=1.0, min=0.0, max=20.0,
        update=_update_wind,
    )
    turbulence_scale: FloatProperty(
        name="Echelle turbulence",
        default=2.0, min=0.001, max=50.0,
        update=_update_wind,
    )
    turbulence_strength: FloatProperty(
        name="Force turbulence",
        description="Chaos basse frequence (rafales irregulieres)",
        default=0.25, min=0.0, max=5.0,
        update=_update_wind,
    )
    gust_strength: FloatProperty(
        name="Force des rafales",
        description="Module l'amplitude principale par vagues lentes",
        default=0.4, min=0.0, max=1.0,
        update=_update_wind,
    )
    gust_speed: FloatProperty(
        name="Vitesse des rafales",
        default=0.15, min=0.0, max=5.0,
        update=_update_wind,
    )
    flutter_strength: FloatProperty(
        name="Force du frissonnement",
        description="Micro-tremblement rapide type feuille (haute frequence)",
        default=0.04, min=0.0, max=1.0,
        update=_update_wind,
    )
    flutter_speed: FloatProperty(
        name="Vitesse du frissonnement",
        default=6.0, min=0.0, max=40.0,
        update=_update_wind,
    )
    anchor_falloff: FloatProperty(
        name="Rigidite a la base",
        description="Exposant du masque base->pointe. Plus haut = base plus rigide",
        default=2.0, min=0.01, max=10.0,
        update=_update_wind,
    )
    phase_seed: FloatProperty(
        name="Decalage de phase",
        description="Ajoute un offset manuel, combine a l'aleatoire automatique par objet",
        default=0.0, min=0.0, max=1000.0,
        update=_update_wind,
    )


class CeibaMaterialSettings(PropertyGroup):
    alpha_mode: EnumProperty(
        name="Mode Alpha",
        items=[
            ("CLIP", "Clip (recommande)", "Alpha binaire avec seuil, bords nets, aucun souci de tri ni de bruit sur du foliage anime par le vent"),
            ("HASHED", "Hashed", "Alpha bruit (dithering). Reserve aux cartes STATIQUES : sur une carte animee par le vent, le bruit ne converge jamais et reste visible en grisaille"),
            ("BLEND", "Blend", "Alpha progressif classique, sujet aux problemes de tri entre cartes superposees"),
        ],
        default="CLIP",
    )
    alpha_clip_threshold: FloatProperty(
        name="Seuil de coupe",
        default=0.5, min=0.0, max=1.0,
        description="Utilise uniquement en mode Clip",
    )
    backface_culling: BoolProperty(
        name="Backface culling",
        description="Cache les faces arriere. Deconseille pour du foliage a une seule couche "
                     "(prefer la correction de normale double-face ci-dessous)",
        default=False,
    )
    two_sided_normal_fix: BoolProperty(
        name="Eclairage recto-verso (flip normal)",
        description="Inverse la normale sur les faces arriere pour un eclairage correct des deux cotes "
                     "sans dupliquer la geometrie",
        default=True,
    )
    translucency_strength: FloatProperty(
        name="Translucidite",
        description="Simule la lumiere qui traverse une feuille fine (effet contre-jour)",
        default=0.35, min=0.0, max=1.0,
    )
    translucency_tint: FloatVectorProperty(
        name="Teinte translucidite",
        subtype="COLOR", size=3, min=0.0, max=1.0,
        default=(0.55, 0.75, 0.25),
    )
    use_ao_texture: BoolProperty(
        name="Utiliser texture AO",
        default=True,
    )
    ao_strength: FloatProperty(
        name="Force AO",
        default=1.0, min=0.0, max=1.0,
    )
    roughness_default: FloatProperty(
        name="Roughness (si pas de texture)",
        default=0.55, min=0.0, max=1.0,
    )
    emission_strength: FloatProperty(
        name="Force emission",
        default=1.0, min=0.0, max=50.0,
    )
    normal_strength: FloatProperty(
        name="Force normal map",
        default=1.0, min=0.0, max=2.0,
    )
    card_height: FloatProperty(
        name="Hauteur de carte (m)",
        default=1.0, min=0.01, max=100.0,
        description="Hauteur de la carte generee ; la largeur suit le ratio de la texture",
    )

    pivot_mode: EnumProperty(
        name="Pivot",
        description="Ou placer l'origine de l'objet (le point d'attache de la branche) sur l'image",
        items=[
            ("BOTTOM_CENTER", "Bas-centre", "Origine au centre du bord bas de l'image (defaut)"),
            ("CENTER", "Centre", "Origine au centre de l'image"),
            ("CUSTOM", "Personnalise", "Point choisi a la souris dans l'Editeur d'images (Ceiba > Definir le pivot)"),
        ],
        default="BOTTOM_CENTER",
    )
    pivot_uv: FloatVectorProperty(
        name="Position du pivot (UV)",
        description="Coordonnees UV (0-1) du point d'attache dans l'image, definies via le picker",
        size=2, default=(0.5, 0.0), min=0.0, max=1.0,
    )


class CeibaAssemblySettings(PropertyGroup):
    cross_count: IntProperty(
        name="Nombre de plans",
        default=3, min=2, max=12,
    )
    cross_mode: EnumProperty(
        name="Repartition",
        items=[
            ("STAR_360", "Etoile (360 deg.)", "Reparti sur un tour complet, ideal avec eclairage recto-verso"),
            ("FAN_180", "Eventail (180 deg.)", "Reparti sur un demi-tour, technique cross-card classique"),
        ],
        default="STAR_360",
    )
    join_copies: BoolProperty(
        name="Fusionner en un seul objet",
        default=True,
    )
    random_rotation: FloatProperty(
        name="Variation rotation (deg)",
        default=8.0, min=0.0, max=180.0,
    )
    random_scale: FloatProperty(
        name="Variation echelle",
        default=0.1, min=0.0, max=0.9,
    )

    bend_amount: FloatProperty(
        name="Cintrage (deg)",
        description="Positif = convexe (bombe vers l'exterieur), negatif = concave",
        default=25.0, min=-180.0, max=180.0,
    )
    bend_axis: EnumProperty(
        name="Axe de cintrage",
        items=[("X", "X (largeur)", ""), ("Y", "Y (profondeur)", ""), ("Z", "Z (hauteur)", "")],
        default="X",
    )
    curve_bend_axis: EnumProperty(
        name="Axe de cintrage (courbe)",
        items=[("X", "X (largeur)", ""), ("Y", "Y (profondeur)", ""), ("Z", "Z (hauteur)", "")],
        default="Y",
    )
    curve_bend_strength: FloatProperty(
        name="Force (courbe)",
        description="Amplitude du deplacement au point ou la courbe vaut 1.0. Negatif pour inverser",
        default=0.3, min=-5.0, max=5.0,
    )

    auto_wind: BoolProperty(
        name="Ajouter le vent automatiquement",
        default=True,
        description="Ajoute le modifier Ceiba Wind a chaque nouvelle carte creee",
    )


class CeibaScatterSettings(PropertyGroup):
    source_collection: PointerProperty(
        name="Collection source",
        type=bpy.types.Collection,
        description="Collection contenant les objets 3D (plantes, foliage, cailloux...) a disperser",
    )
    layer_name: StringProperty(
        name="Nom de couche",
        default="Plants",
        description="Nom de cette couche de peinture (vertex group + modifier)",
    )


_classes = (
    CeibaWindSettings,
    CeibaMaterialSettings,
    CeibaAssemblySettings,
    CeibaScatterSettings,
)


def register():
    for c in _classes:
        bpy.utils.register_class(c)

    bpy.types.Scene.ceiba_wind = PointerProperty(type=CeibaWindSettings)
    bpy.types.Scene.ceiba_material = PointerProperty(type=CeibaMaterialSettings)
    bpy.types.Scene.ceiba_assembly = PointerProperty(type=CeibaAssemblySettings)
    bpy.types.Scene.ceiba_scatter = PointerProperty(type=CeibaScatterSettings)


def unregister():
    del bpy.types.Scene.ceiba_scatter
    del bpy.types.Scene.ceiba_assembly
    del bpy.types.Scene.ceiba_material
    del bpy.types.Scene.ceiba_wind

    for c in reversed(_classes):
        bpy.utils.unregister_class(c)
