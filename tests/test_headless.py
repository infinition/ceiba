# SPDX-License-Identifier: GPL-3.0-or-later
"""Smoke suite: registration, the three Geometry Nodes groups, the material
graph, card meshes and pivot math, and the object-level operators that do
not need a window (weight paint mode and file drop are interactive and are
exercised by hand instead).

    blender --background --factory-startup --python tests/test_headless.py

Exits non zero on the first failure, so it doubles as a CI step.
"""

import os
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import bpy  # noqa: E402

FAIL = []


def check(label, cond, detail=""):
    print(("  OK   " if cond else "  FAIL ") + label + (" | " + detail if detail else ""))
    if not cond:
        FAIL.append(label)


def section(name):
    print("\n=== %s ===" % name)


def make_dummy_image(name, w=8, h=8, alpha=True):
    img = bpy.data.images.new(name, width=w, height=h, alpha=alpha)
    pixels = [0.5, 0.7, 0.3, 1.0] * (w * h)
    img.pixels[:] = pixels
    img.filepath_raw = "//%s.png" % name
    img.file_format = "PNG"
    return img


try:
    section("import")
    import ceiba
    from ceiba import (
        utils, material_builder, geonodes_wind, geonodes_bend,
        geonodes_scatter, properties,
    )
    check("import package", True)

    section("register")
    ceiba.register()
    check("scene properties", all(
        hasattr(bpy.types.Scene, name)
        for name in ("ceiba_wind", "ceiba_material", "ceiba_assembly", "ceiba_scatter")
    ))
    scene = bpy.context.scene

    section("card mesh + pivot")
    mesh = utils.create_card_mesh("TestCard", width=1.2, height=2.0, pivot_u=0.5, pivot_v=0.0)
    check("4 verts", len(mesh.vertices) == 4, str(len(mesh.vertices)))
    check("sway attribute present", "ceiba_sway" in mesh.attributes)

    def sway_values(m):
        vals = [0.0] * len(m.vertices)
        m.attributes["ceiba_sway"].data.foreach_get("value", vals)
        return vals

    sway_bc = sway_values(mesh)
    check("sway base=0 tip=1 (bottom-center pivot)",
          min(sway_bc) < 1e-6 and abs(max(sway_bc) - 1.0) < 1e-6, str(sway_bc))

    mesh_custom = utils.create_card_mesh("TestCardPivot", width=1.0, height=1.0, pivot_u=0.5, pivot_v=0.5)
    sway_c = sway_values(mesh_custom)
    check("sway centered pivot: 0 at center, 1 at every corner",
          min(sway_c) < 1e-6 and abs(max(sway_c) - 1.0) < 1e-6, str(sway_c))

    section("material builder")
    img = make_dummy_image("TestBaseColor")
    mat = material_builder.build_material(
        "TestMat", {"basecolor": img.filepath_raw}, scene.ceiba_material,
    )
    check("material created", mat is not None and mat.use_nodes)
    out_node = next((n for n in mat.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
    check("output connected", out_node is not None and out_node.inputs["Surface"].is_linked)
    principled = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    check("principled present", principled is not None)
    check("alpha wired (clip default)", principled is not None and principled.inputs["Alpha"].is_linked)

    section("wind node group")
    wind_tree = geonodes_wind.get_or_create_wind_node_group()
    wind_inputs = [s.name for s in wind_tree.interface.items_tree if s.in_out == "INPUT"]
    for wanted in ("Wind Direction", "Strength", "Speed", "Turbulence Strength",
                   "Gust Strength", "Flutter Strength", "Anchor Falloff", "Phase Seed"):
        check("wind socket " + wanted, wanted in wind_inputs)
    out_geo = next(n for n in wind_tree.nodes if n.bl_idname == "NodeGroupOutput")
    check("wind output geometry linked", out_geo.inputs[0].is_linked)

    section("curve bend node group")
    bend_tree = geonodes_bend.get_or_create_curve_bend_group()
    bend_inputs = [s.name for s in bend_tree.interface.items_tree if s.in_out == "INPUT"]
    for wanted in ("Axis", "Strength"):
        check("bend socket " + wanted, wanted in bend_inputs)
    curve_node = geonodes_bend.get_curve_profile_node()
    check("curve profile node retrievable", curve_node is not None and curve_node.mapping is not None)

    section("scatter node group")
    scatter_tree = geonodes_scatter.get_or_create_scatter_node_group()
    scatter_inputs = [s.name for s in scatter_tree.interface.items_tree if s.in_out == "INPUT"]
    for wanted in ("Collection", "Density Attribute", "Min Spacing", "Density Multiplier",
                   "Scale Min", "Scale Max", "Rotation Random Z", "Tilt Max",
                   "Align To Normal", "Normal Offset", "Seed"):
        check("scatter socket " + wanted, wanted in scatter_inputs)
    out_geo2 = next(n for n in scatter_tree.nodes if n.bl_idname == "NodeGroupOutput")
    check("scatter output geometry linked", out_geo2.inputs[0].is_linked)

    section("cross assembly + bend + wind operators")
    obj = bpy.data.objects.new("TestCardObj", mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    scene.ceiba_assembly.cross_count = 3
    scene.ceiba_assembly.join_copies = True
    check("cross assembly", bpy.ops.ceiba.create_cross_assembly() == {"FINISHED"})
    check("sway survives join", "ceiba_sway" in bpy.context.view_layer.objects.active.data.attributes)

    check("wind add", bpy.ops.ceiba.add_wind() == {"FINISHED"})
    check("wind modifier present", bpy.context.view_layer.objects.active.modifiers.get("Ceiba Wind") is not None)

    check("bend apply", bpy.ops.ceiba.apply_bend() == {"FINISHED"})
    check("curve bend apply", bpy.ops.ceiba.apply_curve_bend() == {"FINISHED"})

    obj2 = bpy.context.view_layer.objects.active
    mod_names = [m.name for m in obj2.modifiers]
    check("bend precedes wind in the stack",
          mod_names.index("Ceiba Bend") < mod_names.index("Ceiba Wind"), str(mod_names))

    check("wind remove", bpy.ops.ceiba.remove_wind() == {"FINISHED"})
    check("wind modifier gone", obj2.modifiers.get("Ceiba Wind") is None)

    section("unregister")
    ceiba.unregister()
    check("scene properties gone", not hasattr(bpy.types.Scene, "ceiba_wind"))

except Exception:
    traceback.print_exc()
    FAIL.append("exception")

print("\n" + "=" * 50)
if FAIL:
    print("FAILURES (%d): %s" % (len(FAIL), ", ".join(FAIL)))
else:
    print("ALL PASSED")
print("=" * 50)
sys.stdout.flush()
os._exit(1 if FAIL else 0)
