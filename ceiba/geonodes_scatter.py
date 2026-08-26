"""Node group Geometry Nodes 'Ceiba Scatter' : disperse des objets 3D (plantes,
foliage, cailloux...) d'une Collection sur la surface d'un mesh (branches,
tronc...), avec la densite pilotee par un Vertex Group peint en Weight Paint
(comme le Foliage Painter d'UE5). Variation d'echelle, rotation libre autour
de la normale, inclinaison aleatoire, alignement a la surface reglable."""

import math
import random

import bpy

GROUP_NAME = "Ceiba Scatter"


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
    iface.new_socket("Collection", in_out="INPUT", socket_type="NodeSocketCollection")
    s_attr = iface.new_socket("Density Attribute", in_out="INPUT", socket_type="NodeSocketString")
    s_attr.default_value = "Ceiba_Scatter"

    s_spacing = iface.new_socket("Min Spacing", in_out="INPUT", socket_type="NodeSocketFloat")
    s_spacing.default_value = 0.2
    s_spacing.min_value = 0.01

    s_density_mult = iface.new_socket("Density Multiplier", in_out="INPUT", socket_type="NodeSocketFloat")
    s_density_mult.default_value = 1.0
    s_density_mult.min_value = 0.0
    s_density_mult.max_value = 4.0

    s_scale_min = iface.new_socket("Scale Min", in_out="INPUT", socket_type="NodeSocketFloat")
    s_scale_min.default_value = 0.8
    s_scale_min.min_value = 0.001

    s_scale_max = iface.new_socket("Scale Max", in_out="INPUT", socket_type="NodeSocketFloat")
    s_scale_max.default_value = 1.2
    s_scale_max.min_value = 0.001

    s_rot_z = iface.new_socket("Rotation Random Z", in_out="INPUT", socket_type="NodeSocketFloat")
    s_rot_z.default_value = 360.0
    s_rot_z.min_value = 0.0
    s_rot_z.max_value = 360.0
    s_rot_z.subtype = "ANGLE"

    s_tilt = iface.new_socket("Tilt Max", in_out="INPUT", socket_type="NodeSocketFloat")
    s_tilt.default_value = 15.0
    s_tilt.min_value = 0.0
    s_tilt.max_value = 90.0
    s_tilt.subtype = "ANGLE"

    s_align = iface.new_socket("Align To Normal", in_out="INPUT", socket_type="NodeSocketFloat")
    s_align.default_value = 0.8
    s_align.min_value = 0.0
    s_align.max_value = 1.0

    s_noffset = iface.new_socket("Normal Offset", in_out="INPUT", socket_type="NodeSocketFloat")
    s_noffset.default_value = 0.0

    s_seed = iface.new_socket("Seed", in_out="INPUT", socket_type="NodeSocketInt")
    s_seed.default_value = 0

    iface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nt = tree
    links = nt.links

    group_in = _node(nt, "NodeGroupInput", -1600, 0)
    group_out = _node(nt, "NodeGroupOutput", 1400, 0)

    id_node = _node(nt, "GeometryNodeInputID", -1600, -300)

    # sockets "Rotation Random Z" / "Tilt Max" sont subtype ANGLE : deja en
    # radians en interne (l'UI affiche des degres), pas de conversion a faire.
    tilt_rad_neg = _node(nt, "ShaderNodeMath", -1100, -650, operation="MULTIPLY", label="-tilt_max")
    links.new(group_in.outputs["Tilt Max"], tilt_rad_neg.inputs[0])
    tilt_rad_neg.inputs[1].default_value = -1.0

    # distribution (Poisson disk, masque par l'attribut de densite = vertex group peint)
    density_attr = _node(nt, "GeometryNodeInputNamedAttribute", -1300, -100, data_type="FLOAT")
    links.new(group_in.outputs["Density Attribute"], density_attr.inputs["Name"])

    density_factor = _node(nt, "ShaderNodeMath", -1050, -100, operation="MULTIPLY", label="density_factor")
    links.new(density_attr.outputs["Attribute"], density_factor.inputs[0])
    links.new(group_in.outputs["Density Multiplier"], density_factor.inputs[1])

    spacing_sq = _node(nt, "ShaderNodeMath", -1300, 150, operation="MULTIPLY", label="spacing_sq")
    links.new(group_in.outputs["Min Spacing"], spacing_sq.inputs[0])
    links.new(group_in.outputs["Min Spacing"], spacing_sq.inputs[1])

    density_max = _node(nt, "ShaderNodeMath", -1050, 150, operation="DIVIDE", label="density_max")
    density_max.inputs[0].default_value = 2.0
    links.new(spacing_sq.outputs["Value"], density_max.inputs[1])

    distribute = _node(nt, "GeometryNodeDistributePointsOnFaces", -800, 0, distribute_method="POISSON")
    links.new(group_in.outputs["Geometry"], distribute.inputs["Mesh"])
    links.new(group_in.outputs["Min Spacing"], distribute.inputs["Distance Min"])
    links.new(density_max.outputs["Value"], distribute.inputs["Density Max"])
    links.new(density_factor.outputs["Value"], distribute.inputs["Density Factor"])
    links.new(group_in.outputs["Seed"], distribute.inputs["Seed"])

    # source des instances
    coll_info = _node(nt, "GeometryNodeCollectionInfo", -800, -350)
    links.new(group_in.outputs["Collection"], coll_info.inputs["Collection"])
    coll_info.inputs["Separate Children"].default_value = True
    coll_info.inputs["Reset Children"].default_value = True

    seed_idx = _node(nt, "ShaderNodeMath", -800, -550, operation="ADD", label="seed+17")
    links.new(group_in.outputs["Seed"], seed_idx.inputs[0])
    seed_idx.inputs[1].default_value = 17.0

    rand_index = _node(nt, "FunctionNodeRandomValue", -550, -450, data_type="INT", label="rand_index")
    rand_index.inputs["Min"].default_value = 0
    rand_index.inputs["Max"].default_value = 10000
    links.new(id_node.outputs["ID"], rand_index.inputs["ID"])
    links.new(seed_idx.outputs["Value"], rand_index.inputs["Seed"])

    # alignement a la normale de surface
    align = _node(nt, "FunctionNodeAlignEulerToVector", -550, 150, axis="Z")
    links.new(distribute.outputs["Normal"], align.inputs["Vector"])
    links.new(group_in.outputs["Align To Normal"], align.inputs["Factor"])

    # variation d'echelle
    seed_scale = _node(nt, "ShaderNodeMath", -550, -650, operation="ADD", label="seed+31")
    links.new(group_in.outputs["Seed"], seed_scale.inputs[0])
    seed_scale.inputs[1].default_value = 31.0

    rand_scale = _node(nt, "FunctionNodeRandomValue", -300, -600, data_type="FLOAT", label="rand_scale")
    links.new(group_in.outputs["Scale Min"], rand_scale.inputs["Min"])
    links.new(group_in.outputs["Scale Max"], rand_scale.inputs["Max"])
    links.new(id_node.outputs["ID"], rand_scale.inputs["ID"])
    links.new(seed_scale.outputs["Value"], rand_scale.inputs["Seed"])

    scale_vec = _node(nt, "ShaderNodeCombineXYZ", -100, -600, label="scale_vec")
    links.new(rand_scale.outputs["Value"], scale_vec.inputs["X"])
    links.new(rand_scale.outputs["Value"], scale_vec.inputs["Y"])
    links.new(rand_scale.outputs["Value"], scale_vec.inputs["Z"])

    instance = _node(nt, "GeometryNodeInstanceOnPoints", 150, 0)
    links.new(distribute.outputs["Points"], instance.inputs["Points"])
    links.new(coll_info.outputs["Instances"], instance.inputs["Instance"])
    instance.inputs["Pick Instance"].default_value = True
    links.new(rand_index.outputs["Value"], instance.inputs["Instance Index"])
    links.new(align.outputs["Rotation"], instance.inputs["Rotation"])
    links.new(scale_vec.outputs["Vector"], instance.inputs["Scale"])

    # inclinaison aleatoire (tilt) - locale, autour de l'orientation deja alignee
    seed_tx = _node(nt, "ShaderNodeMath", 150, -350, operation="ADD", label="seed+53")
    links.new(group_in.outputs["Seed"], seed_tx.inputs[0])
    seed_tx.inputs[1].default_value = 53.0
    rand_tilt_x = _node(nt, "FunctionNodeRandomValue", 400, -300, data_type="FLOAT", label="rand_tilt_x")
    links.new(tilt_rad_neg.outputs["Value"], rand_tilt_x.inputs["Min"])
    links.new(group_in.outputs["Tilt Max"], rand_tilt_x.inputs["Max"])
    links.new(id_node.outputs["ID"], rand_tilt_x.inputs["ID"])
    links.new(seed_tx.outputs["Value"], rand_tilt_x.inputs["Seed"])

    seed_ty = _node(nt, "ShaderNodeMath", 150, -500, operation="ADD", label="seed+71")
    links.new(group_in.outputs["Seed"], seed_ty.inputs[0])
    seed_ty.inputs[1].default_value = 71.0
    rand_tilt_y = _node(nt, "FunctionNodeRandomValue", 400, -450, data_type="FLOAT", label="rand_tilt_y")
    links.new(tilt_rad_neg.outputs["Value"], rand_tilt_y.inputs["Min"])
    links.new(group_in.outputs["Tilt Max"], rand_tilt_y.inputs["Max"])
    links.new(id_node.outputs["ID"], rand_tilt_y.inputs["ID"])
    links.new(seed_ty.outputs["Value"], rand_tilt_y.inputs["Seed"])

    tilt_vec = _node(nt, "ShaderNodeCombineXYZ", 650, -400, label="tilt_vec")
    links.new(rand_tilt_x.outputs["Value"], tilt_vec.inputs["X"])
    links.new(rand_tilt_y.outputs["Value"], tilt_vec.inputs["Y"])

    rotate_tilt = _node(nt, "GeometryNodeRotateInstances", 900, -200)
    links.new(instance.outputs["Instances"], rotate_tilt.inputs["Instances"])
    links.new(tilt_vec.outputs["Vector"], rotate_tilt.inputs["Rotation"])
    rotate_tilt.inputs["Local Space"].default_value = True

    # rotation libre autour de l'axe (deja aligne)
    seed_spin = _node(nt, "ShaderNodeMath", 650, -600, operation="ADD", label="seed+97")
    links.new(group_in.outputs["Seed"], seed_spin.inputs[0])
    seed_spin.inputs[1].default_value = 97.0
    rand_spin = _node(nt, "FunctionNodeRandomValue", 900, -550, data_type="FLOAT", label="rand_spin_z")
    rand_spin.inputs["Min"].default_value = 0.0
    links.new(group_in.outputs["Rotation Random Z"], rand_spin.inputs["Max"])
    links.new(id_node.outputs["ID"], rand_spin.inputs["ID"])
    links.new(seed_spin.outputs["Value"], rand_spin.inputs["Seed"])

    spin_vec = _node(nt, "ShaderNodeCombineXYZ", 1100, -500, label="spin_vec")
    links.new(rand_spin.outputs["Value"], spin_vec.inputs["Z"])

    rotate_spin = _node(nt, "GeometryNodeRotateInstances", 1150, -200)
    links.new(rotate_tilt.outputs["Instances"], rotate_spin.inputs["Instances"])
    links.new(spin_vec.outputs["Vector"], rotate_spin.inputs["Rotation"])
    rotate_spin.inputs["Local Space"].default_value = True

    # decollement le long de la normale (evite l'interpenetration avec la branche)
    normal_offset_vec = _node(nt, "ShaderNodeVectorMath", 900, 100, operation="SCALE", label="normal_offset_vec")
    links.new(distribute.outputs["Normal"], normal_offset_vec.inputs[0])
    links.new(group_in.outputs["Normal Offset"], normal_offset_vec.inputs["Scale"])

    translate = _node(nt, "GeometryNodeTranslateInstances", 1400, -200)
    links.new(rotate_spin.outputs["Instances"], translate.inputs["Instances"])
    links.new(normal_offset_vec.outputs["Vector"], translate.inputs["Translation"])
    translate.inputs["Local Space"].default_value = False

    # on garde la branche/mesh d'origine + on ajoute les instances par-dessus
    join = _node(nt, "GeometryNodeJoinGeometry", 1650, 0)
    links.new(group_in.outputs["Geometry"], join.inputs["Geometry"])
    links.new(translate.outputs["Instances"], join.inputs["Geometry"])

    links.new(join.outputs["Geometry"], group_out.inputs["Geometry"])

    return tree


def get_or_create_scatter_node_group():
    tree = bpy.data.node_groups.get(GROUP_NAME)
    if tree is not None and tree.bl_idname == "GeometryNodeTree":
        return tree
    return _build_tree()


def _set_gn_input(modifier, identifier, value):
    inputs = getattr(getattr(modifier, "properties", None), "inputs", None)
    if inputs is not None:
        socket = getattr(inputs, identifier, None)
        if socket is not None:
            socket.value = value
        return
    modifier[identifier] = value


def configure_modifier(modifier, collection, vg_name, set_defaults=True):
    node_group = modifier.node_group
    if node_group is None:
        return

    values = {
        "Collection": collection,
        "Density Attribute": vg_name,
    }
    if set_defaults:
        values.update({
            "Min Spacing": 0.2,
            "Density Multiplier": 1.0,
            "Scale Min": 0.8,
            "Scale Max": 1.2,
            "Rotation Random Z": math.radians(360.0),
            "Tilt Max": math.radians(15.0),
            "Align To Normal": 0.8,
            "Normal Offset": 0.0,
            "Seed": random.randint(0, 10000),
        })

    for item in node_group.interface.items_tree:
        if item.item_type != "SOCKET" or item.in_out != "INPUT":
            continue
        if item.name in values:
            _set_gn_input(modifier, item.identifier, values[item.name])
