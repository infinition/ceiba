"""Fonctions utilitaires partagees par Ceiba : detection de textures,
creation de mesh de carte, et acces securise aux proprietes RNA qui varient
d'une version de Blender a l'autre (EEVEE Legacy / EEVEE Next / Cycles)."""

import os
import bpy
import bmesh


# ---------------------------------------------------------------------------
# Detection intelligente des textures (packs de type albedo/normal/rough/...)
# ---------------------------------------------------------------------------

SUFFIX_MAP = {
    "basecolor": ["_albedo", "_basecolor", "_base_color", "_diffuse", "_diff", "_color", "_col", "_bc", "_d"],
    "alpha": ["_alpha", "_opacity", "_mask", "_a"],
    "normal": ["_normal", "_nrm", "_norm", "_n"],
    "roughness": ["_roughness", "_rough", "_r"],
    "ao": ["_ao", "_occlusion", "_occ"],
    "emission": ["_emission", "_emissive", "_emit", "_glow", "_e"],
    "translucency": ["_translucency", "_transmission", "_sss", "_subsurface", "_sub"],
}

IMAGE_EXT = (".png", ".jpg", ".jpeg", ".tga", ".tif", ".tiff", ".exr", ".webp", ".bmp")


def _strip_known_suffix(stem_lower):
    """Retire un suffixe connu (ex: '_albedo') d'un nom de fichier sans extension.
    Retourne (base_stem, role) ou (stem_lower, None) si aucun suffixe trouve."""
    for role, suffixes in SUFFIX_MAP.items():
        for suf in suffixes:
            if stem_lower.endswith(suf):
                return stem_lower[: -len(suf)], role
    return stem_lower, None


def find_texture_set(filepath):
    """A partir d'un chemin d'image dropped par l'utilisateur, cherche dans le
    meme dossier les textures compagnes (normal, roughness, AO, emission...).
    Retourne un dict role -> chemin absolu. Le role de l'image de depart est
    toujours 'basecolor' (meme si son nom porte un autre suffixe detecte)."""
    folder = os.path.dirname(filepath)
    filename = os.path.basename(filepath)
    stem, ext = os.path.splitext(filename)
    stem_lower = stem.lower()

    base_stem, _role = _strip_known_suffix(stem_lower)

    result = {"basecolor": filepath}

    try:
        entries = os.listdir(folder)
    except OSError:
        return result

    for entry in entries:
        entry_stem, entry_ext = os.path.splitext(entry)
        if entry_ext.lower() not in IMAGE_EXT:
            continue
        entry_lower = entry_stem.lower()
        candidate_base, role = _strip_known_suffix(entry_lower)
        if role is None:
            continue
        if candidate_base != base_stem:
            continue
        full = os.path.join(folder, entry)
        if os.path.normcase(full) == os.path.normcase(filepath):
            continue
        result[role] = full

    return result


def get_or_load_image(filepath, non_color=False):
    """Reutilise une image deja chargee (meme chemin) sinon la charge."""
    abspath = bpy.path.abspath(filepath)
    for img in bpy.data.images:
        try:
            if os.path.normcase(bpy.path.abspath(img.filepath)) == os.path.normcase(abspath):
                return img
        except Exception:
            continue
    img = bpy.data.images.load(abspath, check_existing=True)
    if non_color:
        try:
            img.colorspace_settings.name = "Non-Color"
        except Exception:
            pass
    return img


def image_has_alpha(image):
    if image is None:
        return False
    try:
        return image.depth in (32,) or (image.channels == 4 and image.alpha_mode != "NONE")
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Reglages RNA robustes multi-version (blend_method legacy vs surface_render_method EEVEE Next)
# ---------------------------------------------------------------------------

def safe_set(rna, prop, value):
    try:
        if prop in rna.bl_rna.properties:
            setattr(rna, prop, value)
            return True
    except Exception:
        pass
    return False


def try_set_any(rna, candidates):
    """candidates: liste de (prop_name, value). Applique le premier qui existe."""
    applied = False
    for prop, value in candidates:
        if safe_set(rna, prop, value):
            applied = True
    return applied


def get_input(node, *names):
    for n in names:
        if n in node.inputs:
            return node.inputs[n]
    return None


# ---------------------------------------------------------------------------
# Creation du mesh de carte (plan vertical, pivot a la base)
# ---------------------------------------------------------------------------

def create_card_mesh(name, width, height, pivot_u=0.5, pivot_v=0.0):
    """pivot_u/pivot_v : position normalisee (0-1) du point d'attache dans
    l'image, qui devient l'origine locale (0,0,0) de l'objet. (0.5, 0.0) =
    bas-centre (comportement historique)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    w = max(width, 0.001)
    h = max(height, 0.001)
    pu = min(max(pivot_u, 0.0), 1.0)
    pv = min(max(pivot_v, 0.0), 1.0)

    x0 = -pu * w
    x1 = (1.0 - pu) * w
    z0 = -pv * h
    z1 = (1.0 - pv) * h

    v0 = bm.verts.new((x0, 0.0, z0))
    v1 = bm.verts.new((x1, 0.0, z0))
    v2 = bm.verts.new((x1, 0.0, z1))
    v3 = bm.verts.new((x0, 0.0, z1))
    face = bm.faces.new((v0, v1, v2, v3))
    bm.normal_update()

    uv_layer = bm.loops.layers.uv.new("UVMap")
    uv_coords = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(face.loops, uv_coords):
        loop[uv_layer].uv = uv

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    write_sway_attribute(mesh, h)
    return mesh


def write_sway_attribute(mesh, height_ref):
    """Attribut point 'ceiba_sway' : 0 au pivot (point d'attache, Z local = 0),
    croissant avec la distance a ce pivot. Utilise par le node group de vent
    comme masque d'ancrage (rigide pres du point d'attache, mobile loin).
    Avec le pivot par defaut (bas-centre), equivaut a l'ancien calcul
    (0 en bas, 1 en haut)."""
    if "ceiba_sway" in mesh.attributes:
        mesh.attributes.remove(mesh.attributes["ceiba_sway"])
    attr = mesh.attributes.new(name="ceiba_sway", type="FLOAT", domain="POINT")

    zs = [v.co.z for v in mesh.vertices]
    if not zs:
        return
    max_dist = max(abs(z) for z in zs)
    if max_dist <= 1e-6:
        max_dist = max(height_ref, 1e-6)

    values = [abs(z) / max_dist for z in zs]
    attr.data.foreach_set("value", values)
    mesh.update()


def next_free_offset(context):
    """Decale legerement chaque nouvel objet cree pour eviter la superposition
    quand plusieurs textures sont deposees d'un coup."""
    idx = context.scene.get("_ceiba_drop_index", 0)
    context.scene["_ceiba_drop_index"] = idx + 1
    return (idx % 6) * 1.4
