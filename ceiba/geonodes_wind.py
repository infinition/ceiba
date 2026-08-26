"""Node group Geometry Nodes 'Ceiba Wind' : vent procedural multi-couches
(balancement principal, rafales lentes, turbulence, frissonnement haute
frequence, flutter lateral) avec ancrage base/pointe via l'attribut
'ceiba_sway' ecrit a la creation de chaque carte. Le dephasage par objet se
fait via l'entree 'Phase Seed', dont la valeur par defaut est randomisee par
objet au moment de l'ajout du modifier (voir operators.py)."""

import bpy

GROUP_NAME = "Ceiba Wind"


def _node(nt, node_type, x, y, **props):
    n = nt.nodes.new(node_type)
    n.location = (x, y)
    for k, v in props.items():
        setattr(n, k, v)
    return n


def _build_tree():
    tree = bpy.data.node_groups.new(GROUP_NAME, "GeometryNodeTree")
    iface = tree.interface

    iface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_dir = iface.new_socket("Wind Direction", in_out="INPUT", socket_type="NodeSocketVector")
    s_dir.default_value = (1.0, 0.0, 0.0)
    s_strength = iface.new_socket("Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    s_strength.default_value = 0.12
    s_strength.min_value = 0.0
    s_speed = iface.new_socket("Speed", in_out="INPUT", socket_type="NodeSocketFloat")
    s_speed.default_value = 1.0
    s_speed.min_value = 0.0
    s_turb_scale = iface.new_socket("Turbulence Scale", in_out="INPUT", socket_type="NodeSocketFloat")
    s_turb_scale.default_value = 2.0
    s_turb_scale.min_value = 0.001
    s_turb_strength = iface.new_socket("Turbulence Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    s_turb_strength.default_value = 0.25
    s_turb_strength.min_value = 0.0
    s_gust_strength = iface.new_socket("Gust Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    s_gust_strength.default_value = 0.4
    s_gust_strength.min_value = 0.0
    s_gust_strength.max_value = 1.0
    s_gust_speed = iface.new_socket("Gust Speed", in_out="INPUT", socket_type="NodeSocketFloat")
    s_gust_speed.default_value = 0.15
    s_gust_speed.min_value = 0.0
    s_flutter_strength = iface.new_socket("Flutter Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    s_flutter_strength.default_value = 0.04
    s_flutter_strength.min_value = 0.0
    s_flutter_speed = iface.new_socket("Flutter Speed", in_out="INPUT", socket_type="NodeSocketFloat")
    s_flutter_speed.default_value = 6.0
    s_flutter_speed.min_value = 0.0
    s_anchor = iface.new_socket("Anchor Falloff", in_out="INPUT", socket_type="NodeSocketFloat")
    s_anchor.default_value = 2.0
    s_anchor.min_value = 0.01
    s_phase = iface.new_socket("Phase Seed", in_out="INPUT", socket_type="NodeSocketFloat")
    s_phase.default_value = 0.0

    iface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nt = tree
    links = nt.links

    group_in = _node(nt, "NodeGroupInput", -1400, 0)
    group_out = _node(nt, "NodeGroupOutput", 1400, 0)

    sway_attr = _node(nt, "GeometryNodeInputNamedAttribute", -1400, -350, data_type="FLOAT")
    sway_attr.inputs["Name"].default_value = "ceiba_sway"

    scene_time = _node(nt, "GeometryNodeInputSceneTime", -1400, -550)
    position = _node(nt, "GeometryNodeInputPosition", -1400, -750)

    # t_phase = phase_seed * 13 + seconds
    t_phase = _node(nt, "ShaderNodeMath", -1150, -550, operation="MULTIPLY_ADD", label="t_phase")
    links.new(group_in.outputs["Phase Seed"], t_phase.inputs[0])
    t_phase.inputs[1].default_value = 13.0
    links.new(scene_time.outputs["Seconds"], t_phase.inputs[2])

    # t_wind = t_phase * speed
    t_wind = _node(nt, "ShaderNodeMath", -950, -350, operation="MULTIPLY", label="t_wind")
    links.new(t_phase.outputs["Value"], t_wind.inputs[0])
    links.new(group_in.outputs["Speed"], t_wind.inputs[1])

    # balancement principal
    sway_sine = _node(nt, "ShaderNodeMath", -750, -300, operation="SINE", label="sway_sine")
    links.new(t_wind.outputs["Value"], sway_sine.inputs[0])

    sway_primary = _node(nt, "ShaderNodeMath", -550, -300, operation="MULTIPLY", label="sway_primary")
    links.new(sway_sine.outputs["Value"], sway_primary.inputs[0])
    links.new(group_in.outputs["Strength"], sway_primary.inputs[1])

    # rafales : module l'amplitude entre (1-gust) et 1
    gust_phase = _node(nt, "ShaderNodeMath", -950, -550, operation="MULTIPLY", label="gust_phase")
    links.new(t_phase.outputs["Value"], gust_phase.inputs[0])
    links.new(group_in.outputs["Gust Speed"], gust_phase.inputs[1])

    gust_sine = _node(nt, "ShaderNodeMath", -750, -550, operation="SINE", label="gust_sine")
    links.new(gust_phase.outputs["Value"], gust_sine.inputs[0])

    gust01 = _node(nt, "ShaderNodeMath", -550, -550, operation="MULTIPLY_ADD", label="gust01")
    links.new(gust_sine.outputs["Value"], gust01.inputs[0])
    gust01.inputs[1].default_value = 0.5
    gust01.inputs[2].default_value = 0.5

    gust_base = _node(nt, "ShaderNodeMath", -550, -700, operation="SUBTRACT", label="1-gust_strength")
    gust_base.inputs[0].default_value = 1.0
    links.new(group_in.outputs["Gust Strength"], gust_base.inputs[1])

    gust_factor = _node(nt, "ShaderNodeMath", -350, -600, operation="MULTIPLY_ADD", label="gust_factor")
    links.new(gust01.outputs["Value"], gust_factor.inputs[0])
    links.new(group_in.outputs["Gust Strength"], gust_factor.inputs[1])
    links.new(gust_base.outputs["Value"], gust_factor.inputs[2])

    sway_gusted = _node(nt, "ShaderNodeMath", -150, -350, operation="MULTIPLY", label="sway_gusted")
    links.new(sway_primary.outputs["Value"], sway_gusted.inputs[0])
    links.new(gust_factor.outputs["Value"], sway_gusted.inputs[1])

    # turbulence basse frequence
    turb_vec_scale = _node(nt, "ShaderNodeVectorMath", -1150, -750, operation="SCALE", label="turb_pos_scale")
    links.new(position.outputs["Position"], turb_vec_scale.inputs[0])
    links.new(group_in.outputs["Turbulence Scale"], turb_vec_scale.inputs["Scale"])

    turb_noise = _node(nt, "ShaderNodeTexNoise", -950, -800, noise_dimensions="4D", label="turb_noise")
    links.new(turb_vec_scale.outputs["Vector"], turb_noise.inputs["Vector"])
    links.new(t_wind.outputs["Value"], turb_noise.inputs["W"])
    turb_noise.inputs["Scale"].default_value = 1.0
    turb_noise.inputs["Detail"].default_value = 2.0

    turb_signed = _node(nt, "ShaderNodeMath", -750, -800, operation="MULTIPLY_ADD", label="turb_signed")
    links.new(turb_noise.outputs["Fac"], turb_signed.inputs[0])
    turb_signed.inputs[1].default_value = 2.0
    turb_signed.inputs[2].default_value = -1.0

    turb_component = _node(nt, "ShaderNodeMath", -550, -850, operation="MULTIPLY", label="turb_component")
    links.new(turb_signed.outputs["Value"], turb_component.inputs[0])
    links.new(group_in.outputs["Turbulence Strength"], turb_component.inputs[1])

    # frissonnement haute frequence (flutter)
    flutter_phase = _node(nt, "ShaderNodeMath", -1150, -1000, operation="MULTIPLY", label="flutter_phase")
    links.new(t_phase.outputs["Value"], flutter_phase.inputs[0])
    links.new(group_in.outputs["Flutter Speed"], flutter_phase.inputs[1])

    flutter_pos_scale = _node(nt, "ShaderNodeVectorMath", -950, -1050, operation="SCALE", label="flutter_pos_scale")
    links.new(position.outputs["Position"], flutter_pos_scale.inputs[0])
    flutter_pos_scale.inputs["Scale"].default_value = 8.0

    flutter_noise = _node(nt, "ShaderNodeTexNoise", -750, -1050, noise_dimensions="4D", label="flutter_noise")
    links.new(flutter_pos_scale.outputs["Vector"], flutter_noise.inputs["Vector"])
    links.new(flutter_phase.outputs["Value"], flutter_noise.inputs["W"])
    flutter_noise.inputs["Scale"].default_value = 1.0
    flutter_noise.inputs["Detail"].default_value = 1.0

    flutter_signed = _node(nt, "ShaderNodeMath", -550, -1050, operation="MULTIPLY_ADD", label="flutter_signed")
    links.new(flutter_noise.outputs["Fac"], flutter_signed.inputs[0])
    flutter_signed.inputs[1].default_value = 2.0
    flutter_signed.inputs[2].default_value = -1.0

    flutter_component = _node(nt, "ShaderNodeMath", -350, -1000, operation="MULTIPLY", label="flutter_component")
    links.new(flutter_signed.outputs["Value"], flutter_component.inputs[0])
    links.new(group_in.outputs["Flutter Strength"], flutter_component.inputs[1])

    # somme des contributions scalaires
    sum1 = _node(nt, "ShaderNodeMath", 50, -500, operation="ADD", label="sway+turb")
    links.new(sway_gusted.outputs["Value"], sum1.inputs[0])
    links.new(turb_component.outputs["Value"], sum1.inputs[1])

    total_scalar = _node(nt, "ShaderNodeMath", 250, -600, operation="ADD", label="total_scalar")
    links.new(sum1.outputs["Value"], total_scalar.inputs[0])
    links.new(flutter_component.outputs["Value"], total_scalar.inputs[1])

    # ancrage base -> pointe
    anchor = _node(nt, "ShaderNodeMath", 50, -150, operation="POWER", label="anchor")
    links.new(sway_attr.outputs["Attribute"], anchor.inputs[0])
    links.new(group_in.outputs["Anchor Falloff"], anchor.inputs[1])

    displacement = _node(nt, "ShaderNodeMath", 450, -350, operation="MULTIPLY", label="displacement_amount")
    links.new(total_scalar.outputs["Value"], displacement.inputs[0])
    links.new(anchor.outputs["Value"], displacement.inputs[1])

    # direction principale
    dir_norm = _node(nt, "ShaderNodeVectorMath", 250, 0, operation="NORMALIZE", label="dir_normalized")
    links.new(group_in.outputs["Wind Direction"], dir_norm.inputs[0])

    offset_main = _node(nt, "ShaderNodeVectorMath", 650, -150, operation="SCALE", label="offset_main")
    links.new(dir_norm.outputs["Vector"], offset_main.inputs[0])
    links.new(displacement.outputs["Value"], offset_main.inputs["Scale"])

    # flutter lateral (perpendiculaire au vent)
    z_up = _node(nt, "ShaderNodeCombineXYZ", 250, 200, label="Z up")
    z_up.inputs["Z"].default_value = 1.0

    cross = _node(nt, "ShaderNodeVectorMath", 450, 100, operation="CROSS_PRODUCT", label="perp_raw")
    links.new(dir_norm.outputs["Vector"], cross.inputs[0])
    links.new(z_up.outputs["Vector"], cross.inputs[1])

    perp_norm = _node(nt, "ShaderNodeVectorMath", 650, 100, operation="NORMALIZE", label="perp_normalized")
    links.new(cross.outputs["Vector"], perp_norm.inputs[0])

    flutter_side_amount = _node(nt, "ShaderNodeMath", 650, 300, operation="MULTIPLY", label="flutter_side_amount")
    links.new(flutter_component.outputs["Value"], flutter_side_amount.inputs[0])
    flutter_side_amount.inputs[1].default_value = 0.6

    offset_side = _node(nt, "ShaderNodeVectorMath", 850, 150, operation="SCALE", label="offset_side")
    links.new(perp_norm.outputs["Vector"], offset_side.inputs[0])
    links.new(flutter_side_amount.outputs["Value"], offset_side.inputs["Scale"])

    total_offset = _node(nt, "ShaderNodeVectorMath", 1050, -50, operation="ADD", label="total_offset")
    links.new(offset_main.outputs["Vector"], total_offset.inputs[0])
    links.new(offset_side.outputs["Vector"], total_offset.inputs[1])

    set_pos = _node(nt, "GeometryNodeSetPosition", 1200, 0)
    links.new(group_in.outputs["Geometry"], set_pos.inputs["Geometry"])
    links.new(total_offset.outputs["Vector"], set_pos.inputs["Offset"])

    links.new(set_pos.outputs["Geometry"], group_out.inputs["Geometry"])

    return tree


def get_or_create_wind_node_group():
    tree = bpy.data.node_groups.get(GROUP_NAME)
    if tree is not None and tree.bl_idname == "GeometryNodeTree":
        return tree
    return _build_tree()


def apply_settings_to_modifier(modifier, settings):
    """Copie les valeurs de CeibaWindSettings vers les entrees du modifier GN
    (sans toucher a 'Phase Seed', propre a chaque objet)."""
    node_group = modifier.node_group
    if node_group is None:
        return

    mapping = {
        "Wind Direction": tuple(settings.direction),
        "Strength": settings.strength,
        "Speed": settings.speed,
        "Turbulence Scale": settings.turbulence_scale,
        "Turbulence Strength": settings.turbulence_strength,
        "Gust Strength": settings.gust_strength,
        "Gust Speed": settings.gust_speed,
        "Flutter Strength": settings.flutter_strength,
        "Flutter Speed": settings.flutter_speed,
        "Anchor Falloff": settings.anchor_falloff,
    }

    for item in node_group.interface.items_tree:
        if item.item_type != "SOCKET" or item.in_out != "INPUT":
            continue
        if item.name in mapping:
            _set_gn_input(modifier, item.identifier, mapping[item.name])

    try:
        modifier.node_group.interface_update(bpy.context)
    except Exception:
        pass


def set_modifier_input(modifier, socket_name, value):
    node_group = modifier.node_group
    if node_group is None:
        return
    for item in node_group.interface.items_tree:
        if item.item_type == "SOCKET" and item.in_out == "INPUT" and item.name == socket_name:
            _set_gn_input(modifier, item.identifier, value)
            return


def _set_gn_input(modifier, identifier, value):
    """Ecrit la valeur d'une entree de modifier Geometry Nodes par identifiant
    de socket. Blender 5.0+ a remplace le stockage par ID-properties
    (modifier[identifier] = value) par des proprietes RNA typees.
    L'acces doit se faire par attribut : inputs[identifier] renvoie le
    IDPropertyGroup brut de stockage et ecrire dedans n'a aucun effet."""
    inputs = getattr(getattr(modifier, "properties", None), "inputs", None)
    if inputs is not None:
        socket = getattr(inputs, identifier, None)
        if socket is not None:
            socket.value = value
        return
    modifier[identifier] = value
