"""Node group Geometry Nodes 'Ceiba Curve Bend' : cintrage de carte pilote par
une courbe de valeur editable directement dans le panneau (widget natif
Blender, comme la courbe d'exposition/tonalite d'une image), plutot que par
un objet Courbe 3D a dessiner a la main. La courbe prend en entree l'attribut
'ceiba_sway' (0 a la base, 1 a la pointe) et sort un facteur de deplacement,
multiplie par une force et projete sur un axe."""

import bpy

GROUP_NAME = "Ceiba Curve Bend"
CURVE_NODE_NAME = "CeibaCurveProfile"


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
    s_axis = iface.new_socket("Axis", in_out="INPUT", socket_type="NodeSocketVector")
    s_axis.default_value = (0.0, 1.0, 0.0)
    s_strength = iface.new_socket("Strength", in_out="INPUT", socket_type="NodeSocketFloat")
    s_strength.default_value = 0.3

    iface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nt = tree
    links = nt.links

    group_in = _node(nt, "NodeGroupInput", -700, 0)
    group_out = _node(nt, "NodeGroupOutput", 500, 0)

    sway_attr = _node(nt, "GeometryNodeInputNamedAttribute", -700, -250, data_type="FLOAT")
    sway_attr.inputs["Name"].default_value = "ceiba_sway"

    curve_node = _node(nt, "ShaderNodeFloatCurve", -400, -200)
    curve_node.name = CURVE_NODE_NAME
    curve_node.label = "Profil de cintrage"
    curve_node.inputs["Factor"].default_value = 1.0
    links.new(sway_attr.outputs["Attribute"], curve_node.inputs["Value"])
    try:
        curve_node.mapping.update()
    except Exception:
        pass

    displacement = _node(nt, "ShaderNodeMath", -150, -200, operation="MULTIPLY", label="displacement_amount")
    links.new(curve_node.outputs["Value"], displacement.inputs[0])
    links.new(group_in.outputs["Strength"], displacement.inputs[1])

    axis_norm = _node(nt, "ShaderNodeVectorMath", -150, 100, operation="NORMALIZE", label="axis_normalized")
    links.new(group_in.outputs["Axis"], axis_norm.inputs[0])

    offset = _node(nt, "ShaderNodeVectorMath", 100, 0, operation="SCALE", label="offset")
    links.new(axis_norm.outputs["Vector"], offset.inputs[0])
    links.new(displacement.outputs["Value"], offset.inputs["Scale"])

    set_pos = _node(nt, "GeometryNodeSetPosition", 300, 0)
    links.new(group_in.outputs["Geometry"], set_pos.inputs["Geometry"])
    links.new(offset.outputs["Vector"], set_pos.inputs["Offset"])

    links.new(set_pos.outputs["Geometry"], group_out.inputs["Geometry"])

    return tree


def get_or_create_curve_bend_group():
    tree = bpy.data.node_groups.get(GROUP_NAME)
    if tree is not None and tree.bl_idname == "GeometryNodeTree":
        return tree
    return _build_tree()


def get_curve_profile_node():
    """Retourne le node Float Curve interne, en creant le groupe si besoin,
    pour que le widget de courbe soit toujours affichable dans le panneau."""
    tree = get_or_create_curve_bend_group()
    return tree.nodes.get(CURVE_NODE_NAME)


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


AXIS_VECTORS = {
    "X": (1.0, 0.0, 0.0),
    "Y": (0.0, 1.0, 0.0),
    "Z": (0.0, 0.0, 1.0),
}


def apply_settings_to_modifier(modifier, axis_key, strength):
    node_group = modifier.node_group
    if node_group is None:
        return
    mapping = {
        "Axis": AXIS_VECTORS.get(axis_key, (0.0, 1.0, 0.0)),
        "Strength": strength,
    }
    for item in node_group.interface.items_tree:
        if item.item_type != "SOCKET" or item.in_out != "INPUT":
            continue
        if item.name in mapping:
            _set_gn_input(modifier, item.identifier, mapping[item.name])
