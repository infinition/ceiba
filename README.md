<p align="center">
  <img src="docs/ceiba.png" alt="Ceiba" width="200">
</p>

<h1 align="center">Ceiba</h1>

<p align="center">
  <strong>Foliage cards for Blender: drop a texture and get a shaded card, assemble a volumetric cluster, bend the profile, animate it in the wind, or paint real 3D plants onto branches.</strong>
</p>

<p align="center">
  <a href="README.md">English</a> &nbsp;·&nbsp; <a href="README.fr.md">Français</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License GPL-3.0-or-later" src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue"></a>
  <img alt="Blender 5.0+" src="https://img.shields.io/badge/Blender-5.0%2B-orange">
  <a href="../../actions/workflows/ci.yml"><img alt="CI" src="../../actions/workflows/ci.yml/badge.svg"></a>
  <a href="../../releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/infinition/ceiba?display_name=tag"></a>
</p>

---

Ceiba turns a leaf or branch texture into a game-ready foliage card in one
drop, with the material decisions that usually take a shader graph and some
trial and error already made: which alpha mode survives wind animation,
how to light both sides of a single-layer card, how backlit leaves let light
through.

| Stage | What it decides | Where it acts |
| --- | --- | --- |
| Card | mesh sized to the texture, pivot at the branch attachment point | new object per dropped image |
| Material | alpha mode, two-sided lighting, translucency, AO, normal, emission | per card |
| Assembly | duplicate into a cross/star cluster around a shared base | selected card |
| Bend | quick angle or a hand-drawn curve profile | selected card(s) |
| Wind | procedural sway, gusts, turbulence, flutter, per-object phase | Geometry Nodes modifier |
| 3D paint | scatter real plant objects onto a mesh's branches | Weight Paint + Geometry Nodes |

Blender 5.0 or newer. Developed and verified against Blender 5.2 LTS.

---

## Start here

Drag a texture straight into the 3D viewport. A card appears, sized to the
image, with a complete material already wired. Companion maps next to the
dropped file (`_normal`, `_roughness`, `_ao`, `_emission`, `_translucency`,
`_alpha`...) are picked up automatically by filename suffix.

If the branch does not attach at the bottom-center of the image, open it in
the **Image Editor**, **Ceiba** tab, and click the attachment point. It
becomes the card's origin and the wind's rigid anchor.

## Material

- **Alpha**: **Clip** (binary threshold, no temporal noise — the right
  default for anything the wind will animate), **Hashed** (dithered, only
  clean on a *static* card: EEVEE Next needs several accumulated frames to
  resolve the dither pattern, which a mesh displaced every frame by the wind
  modifier never lets converge), or **Blend** (classic, sorting artifacts
  between overlapping cards).
- **Two-sided lighting** without duplicated geometry: the normal is flipped
  on backfacing polygons in the shader graph itself.
- **Translucency**: a Translucent BSDF mixed in by facing ratio, so a
  backlit leaf lets light through.
- Base Color × AO, Normal Map, Roughness, Emission, all optional and
  auto-detected from companion textures.

## Assembly and bending

**Cross assembly**: duplicate the active card around its shared base, fanned
over 180° or spread over a full 360° star, with rotation/scale jitter,
optionally joined into one object.

**Bend**: a signed angle slider for a quick convex/concave arc, or a curve
profile drawn by hand in the panel — the same curve widget Blender uses for
an image's exposure/tone curve — for a bend that is not a uniform arc.

## Wind

A Geometry Nodes group (built by the add-on, not hand-authored) layers a
primary sway, slow gusts, low-frequency turbulence, high-frequency flutter,
and a side-to-side component perpendicular to the wind direction. A point
attribute (`ceiba_sway`, distance from the pivot) keeps the area near the
branch attachment rigid while the rest moves. Every card gets an independent
random phase, so identical cards never swing in sync. The panel's sliders
push live to every card that already carries the modifier.

## Painting 3D foliage on branches

For volume a flat card cannot give: point Ceiba at a **Collection** of 3D
plant objects, start a paint layer on a branch mesh, and paint density with
Blender's own **Weight Paint** brush — add with the brush, subtract with
Ctrl, radius and falloff are the built-in tool, not a custom brush engine. A
Geometry Nodes group scatters instances with Poisson-disk spacing, masked by
the painted weight, with randomized scale/rotation/tilt and alignment to the
surface normal.

Deleting one plant precisely: **Realize** converts a layer to real geometry,
then in Edit Mode, hover the plant, `L` to select the island, `X` to delete
it — no custom picking tool needed.

---

## How the code is laid out

```
ceiba/
    blender_manifest.toml  Extensions Platform manifest
    __init__.py             bl_info, module registration
    properties.py           scene PropertyGroups (material, wind, assembly, scatter)
    preferences.py          add-on preferences
    utils.py                texture detection, card mesh + pivot, version-safe RNA access
    material_builder.py     the shader node graph, built per card
    geonodes_wind.py        builds the "Ceiba Wind" Geometry Nodes group
    geonodes_bend.py        builds the "Ceiba Curve Bend" Geometry Nodes group
    geonodes_scatter.py     builds the "Ceiba Scatter" Geometry Nodes group
    operators.py            every action: create, assemble, bend, wind, paint, realize
    file_handler.py         drag-and-drop import (bpy.types.FileHandler)
    pivot_picker.py         click-to-place pivot in the Image Editor
    panels.py               the Ceiba sidebar tab
```

Three Geometry Nodes groups are constructed by Python at first use rather
than shipped as a `.blend` — there is nothing to keep in sync between a
binary asset and the code that configures it, and every socket a modifier
reads is defined next to the node graph that produces it.

### Writing for Blender 5.x

Blender 5.0 replaced the old `modifier["Socket_id"] = value` ID-property
storage for Geometry Nodes modifier inputs with typed RNA properties
(`modifier.properties.inputs[...].value = ...`). Every place that sets a
modifier input goes through `_set_gn_input()`, which tries the 5.x path
first and falls back to the old one, so the same code can in principle run
against pre-5.0 Blender — untested, since only 5.2 has been verified.

---

## Tests

```bash
blender --background --factory-startup --python tests/test_headless.py
```

Registration, the three Geometry Nodes groups (expected sockets, connected
output), the material graph (alpha wiring, connected output), card mesh
generation and pivot math, and the operators that do not need a window
(cross assembly, wind, bend, curve bend). The pivot picker and the
weight-paint workflow are interactive by nature and are exercised by hand.
Exits non-zero on the first failure, so it doubles as a CI step. CI runs it
against Blender 5.0 and 5.2.

---

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
