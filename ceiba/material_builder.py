"""Construction du materiau Ceiba : PBR complet avec alpha (hashed/clip/blend),
correction de normale recto-verso, translucidite (feuille en contre-jour),
AO, roughness, emission. Fonctionne en Cycles et EEVEE (Legacy et Next),
avec reglage defensif des proprietes qui varient selon la version de Blender."""

import bpy
from . import utils


def _new(nodes, node_type, x, y, label=None):
    n = nodes.new(node_type)
    n.location = (x, y)
    if label:
        n.label = label
    return n


def build_material(name, textures, settings):
    """textures: dict role -> filepath (voir utils.find_texture_set).
    settings: CeibaMaterialSettings."""

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = _new(nodes, "ShaderNodeOutputMaterial", 900, 0)
    principled = _new(nodes, "ShaderNodeBsdfPrincipled", 550, 200)

    # ---- Texture coordinates / mapping partages ----------------------------
    tex_coord = _new(nodes, "ShaderNodeTexCoord", -900, 0)
    mapping = _new(nodes, "ShaderNodeMapping", -700, 0)
    links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    def make_image_node(role, filepath, x, y, non_color=False):
        img = utils.get_or_load_image(filepath, non_color=non_color)
        node = _new(nodes, "ShaderNodeTexImage", x, y, label=role)
        node.image = img
        if non_color:
            try:
                node.image.colorspace_settings.name = "Non-Color"
            except Exception:
                pass
        links.new(mapping.outputs["Vector"], node.inputs["Vector"])
        return node

    # ---- Base Color + AO -----------------------------------------------
    base_path = textures.get("basecolor")
    basecolor_node = make_image_node("BaseColor", base_path, -400, 300) if base_path else None

    base_color_socket = None
    if basecolor_node:
        base_color_socket = basecolor_node.outputs["Color"]

        ao_path = textures.get("ao")
        if ao_path and settings.use_ao_texture:
            ao_node = make_image_node("AO", ao_path, -400, 550, non_color=True)
            ao_mix = _new(nodes, "ShaderNodeMix", -100, 420, label="BaseColor x AO")
            ao_mix.data_type = "RGBA"
            ao_mix.blend_type = "MULTIPLY"
            ao_mix.inputs["Factor"].default_value = settings.ao_strength
            links.new(base_color_socket, ao_mix.inputs["A"])
            links.new(ao_node.outputs["Color"], ao_mix.inputs["B"])
            base_color_socket = ao_mix.outputs["Result"]

        links.new(base_color_socket, principled.inputs["Base Color"])

    # ---- Alpha ------------------------------------------------------------
    alpha_socket = None
    alpha_path = textures.get("alpha")
    if alpha_path:
        alpha_node = make_image_node("Alpha", alpha_path, -400, 100, non_color=True)
        alpha_socket = alpha_node.outputs["Color"]
    elif basecolor_node and utils.image_has_alpha(basecolor_node.image):
        alpha_socket = basecolor_node.outputs["Alpha"]

    if alpha_socket is not None:
        if settings.alpha_mode == "CLIP":
            clip = _new(nodes, "ShaderNodeMath", -100, 100, label="Alpha Clip")
            clip.operation = "GREATER_THAN"
            clip.inputs[1].default_value = settings.alpha_clip_threshold
            links.new(alpha_socket, clip.inputs[0])
            alpha_socket = clip.outputs["Value"]
        links.new(alpha_socket, principled.inputs["Alpha"])

    utils.try_set_any(mat, [
        ("use_backface_culling", settings.backface_culling),
        ("use_backface_culling_shadow", True),
        ("show_transparent_back", not settings.backface_culling),
        ("use_transparent_shadow", True),
    ])

    if settings.alpha_mode == "HASHED":
        utils.try_set_any(mat, [("surface_render_method", "DITHERED"), ("blend_method", "HASHED"), ("shadow_method", "HASHED")])
    elif settings.alpha_mode == "CLIP":
        utils.try_set_any(mat, [("surface_render_method", "DITHERED"), ("blend_method", "CLIP"), ("shadow_method", "CLIP")])
        utils.safe_set(mat, "alpha_threshold", settings.alpha_clip_threshold)
    else:  # BLEND
        utils.try_set_any(mat, [("surface_render_method", "BLENDED"), ("blend_method", "BLEND"), ("shadow_method", "HASHED")])

    # ---- Normal map + correction recto-verso ------------------------------
    normal_socket = None
    normal_path = textures.get("normal")
    if normal_path:
        normal_tex = make_image_node("Normal", normal_path, -100, -150, non_color=True)
        normal_map = _new(nodes, "ShaderNodeNormalMap", 150, -150)
        normal_map.inputs["Strength"].default_value = settings.normal_strength
        links.new(normal_tex.outputs["Color"], normal_map.inputs["Color"])
        normal_socket = normal_map.outputs["Normal"]

    if settings.two_sided_normal_fix and not settings.backface_culling:
        geometry = _new(nodes, "ShaderNodeNewGeometry", -100, -400)
        base_normal = normal_socket if normal_socket else geometry.outputs["Normal"]

        flip = _new(nodes, "ShaderNodeVectorMath", 150, -350, label="Flip Z on backface")
        flip.operation = "MULTIPLY"
        flip.inputs[1].default_value = (1.0, 1.0, -1.0)
        links.new(base_normal, flip.inputs[0])

        mix_normal = _new(nodes, "ShaderNodeMix", 350, -250, label="Backface Normal Fix")
        mix_normal.data_type = "VECTOR"
        links.new(geometry.outputs["Backfacing"], mix_normal.inputs["Factor"])
        links.new(base_normal, mix_normal.inputs["A"])
        links.new(flip.outputs["Vector"], mix_normal.inputs["B"])
        links.new(mix_normal.outputs["Result"], principled.inputs["Normal"])
    elif normal_socket:
        links.new(normal_socket, principled.inputs["Normal"])

    # ---- Roughness ----------------------------------------------------
    rough_path = textures.get("roughness")
    if rough_path:
        rough_node = make_image_node("Roughness", rough_path, -400, -50, non_color=True)
        links.new(rough_node.outputs["Color"], principled.inputs["Roughness"])
    else:
        principled.inputs["Roughness"].default_value = settings.roughness_default

    principled.inputs["Metallic"].default_value = 0.0

    # ---- Emission -----------------------------------------------------
    emission_path = textures.get("emission")
    emission_input = utils.get_input(principled, "Emission Color", "Emission")
    strength_input = utils.get_input(principled, "Emission Strength")
    if emission_path and emission_input is not None:
        emission_node = make_image_node("Emission", emission_path, -400, -250)
        links.new(emission_node.outputs["Color"], emission_input)
        if strength_input is not None:
            strength_input.default_value = settings.emission_strength
    elif strength_input is not None:
        strength_input.default_value = 0.0

    # ---- Translucidite (feuille en contre-jour) ----------------------
    surface_socket = principled.outputs["BSDF"]
    if settings.translucency_strength > 0.0:
        translucent = _new(nodes, "ShaderNodeBsdfTranslucent", 550, -50)
        trans_path = textures.get("translucency")
        if trans_path:
            trans_node = make_image_node("Translucency", trans_path, -400, -450)
            links.new(trans_node.outputs["Color"], translucent.inputs["Color"])
        elif base_color_socket is not None:
            tint_mix = _new(nodes, "ShaderNodeMix", -100, -550, label="Translucency Tint")
            tint_mix.data_type = "RGBA"
            tint_mix.blend_type = "MULTIPLY"
            tint_mix.inputs["Factor"].default_value = 1.0
            links.new(base_color_socket, tint_mix.inputs["A"])
            tint_mix.inputs["B"].default_value = (*settings.translucency_tint, 1.0)
            links.new(tint_mix.outputs["Result"], translucent.inputs["Color"])
        else:
            translucent.inputs["Color"].default_value = (*settings.translucency_tint, 1.0)

        layer_weight = _new(nodes, "ShaderNodeLayerWeight", 300, -50)
        layer_weight.inputs["Blend"].default_value = 0.35

        fac_scale = _new(nodes, "ShaderNodeMath", 300, -180, label="Translucency Amount")
        fac_scale.operation = "MULTIPLY"
        fac_scale.inputs[1].default_value = settings.translucency_strength
        links.new(layer_weight.outputs["Facing"], fac_scale.inputs[0])

        mix_shader = _new(nodes, "ShaderNodeMixShader", 700, 100)
        links.new(fac_scale.outputs["Value"], mix_shader.inputs["Fac"])
        links.new(surface_socket, mix_shader.inputs[1])
        links.new(translucent.outputs["BSDF"], mix_shader.inputs[2])
        surface_socket = mix_shader.outputs["Shader"]

    links.new(surface_socket, out.inputs["Surface"])

    return mat
