# Changelog

All notable changes to Ceiba are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
uses [semantic versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-08-26

First public release. Developed and verified against Blender 5.2 LTS. The
declared minimum is 5.0.0 because the Geometry Nodes modifier input API it
depends on changed at that boundary, but only 5.2 has actually been
exercised; earlier versions are not claimed.

### Foliage cards

- Drag an image straight into the 3D viewport (`bpy.types.FileHandler`,
  Blender 4.1+) to spawn a card sized to the texture's aspect ratio, or use
  the panel button for a regular file browser.
- Companion textures (`_normal`, `_roughness`, `_ao`, `_emission`,
  `_translucency`, `_alpha`...) are detected automatically next to the
  dropped file by filename suffix and wired into the material.
- Full material graph per card: Base Color x AO, Alpha in Clip / Hashed /
  Blend, backface normal flip for correct two-sided lighting without
  duplicated geometry, Normal Map, Roughness, Emission, and a
  Translucent-BSDF mix driven by facing ratio for backlit thin-leaf light
  transmission.
- Pivot picker: click a point directly on the image in the Image Editor to
  set the branch attachment point, instead of assuming the bottom-center of
  the image. The wind rigidity anchor follows the same point.

### Assembly and shaping

- One-click cross/star card assembly: duplicates the active card around its
  shared base, evenly spaced over 180 or 360 degrees, with rotation and
  scale jitter, optionally joined into a single object.
- Quick bend: signed angle, convex or concave, on any axis.
- Curve bend: a Float Curve node exposed in the panel through Blender's
  native curve widget (the same one used for image exposure/tone curves),
  so the bend profile can be any shape, not just a uniform arc.

### Procedural wind

- A generated Geometry Nodes group (`Ceiba Wind`) with primary sway, slow
  gusts, low-frequency turbulence, high-frequency flutter, and a
  perpendicular side-flutter component.
- Anchoring driven by a `ceiba_sway` point attribute (distance from the
  pivot), so the point near the branch attachment stays rigid while the tip
  moves freely.
- Per-object random phase offset, so identical cards never sway in sync.
- Scene-level panel pushes live to every object already carrying the
  modifier.

### 3D foliage painting

- Paint real 3D assets (not cards) onto a mesh's branches, close to Unreal's
  Foliage tool, built on Blender's native Weight Paint brush rather than a
  custom raycasting brush: add with the brush, subtract with Ctrl, radius
  and falloff are the built-in tool.
- A generated Geometry Nodes group (`Ceiba Scatter`) distributes instances
  from a source Collection with Poisson-disk spacing, density masked by the
  painted vertex group, per-instance scale/rotation/tilt randomization, and
  surface-normal alignment.
- "Realize" converts a painted layer to real geometry for precise, per-plant
  deletion in Edit Mode (hover, `L`, `X`).

### Known limits

- Interface labels are in French only; no locale system yet.
- Only Blender 5.2 has been run in practice. The Geometry Nodes modifier
  input compatibility path for pre-5.0 Blender exists in the code but has
  no test coverage.
