bl_info = {
    "name": "Ceiba - Foliage Card Toolkit",
    "author": "infinition",
    "version": (1, 0, 0),
    "blender": (5, 0, 0),
    "location": "View3D > Sidebar > Ceiba",
    "description": (
        "Creation de cartes de foliage (foliage cards) en un clic : materiau "
        "PBR complet a partir de textures glissees-deposees, assemblage en "
        "croix perpendiculaire, cintrage convexe/concave, et vent procedural "
        "ultra parametrable via Geometry Nodes."
    ),
    "category": "Object",
    "doc_url": "",
}

import bpy

from . import properties
from . import preferences
from . import material_builder
from . import geonodes_wind
from . import operators
from . import file_handler
from . import pivot_picker
from . import panels

_modules = (
    properties,
    preferences,
    operators,
    file_handler,
    pivot_picker,
    panels,
)


def register():
    for m in _modules:
        m.register()


def unregister():
    for m in reversed(_modules):
        m.unregister()


if __name__ == "__main__":
    register()
