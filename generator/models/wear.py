"""wear (r44): what the palace's own models are made of.

Until r44 a model's part was one flat colour. Now it wears one of the GAME'S OWN surfaces (the detail textures its
multilayered materials are built from: brushed metal, polished stone, oak, leather, velvet ...), tinted to the colour the
model was designed in. A part points at the game's texture files by their paths: every player's own copy of the game has
them, so nothing of the game is in our packages and the models grow by nothing.

  SURF   surface -> colour, normal, roughness picture, how many metres one tile covers, the normals' strength
  RULES  a material's name -> surface (first match); what glows, is glass or has a picture of its own stays as it is
"""
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ncwe_package as K  # noqa: E402

G = "base\\surfaces\\materials\\"
M = G + "metal\\metal_generic\\metal_generic_"
WHITE, BLACK, FLAT = "engine\\textures\\editor\\white.xbm", "engine\\textures\\editor\\black.xbm", "engine\\textures\\editor\\normal.xbm"
GREY = G + "common\\plastic_common_01_300_d.xbm"
STONE = G + "common\\stone_common_polished_01_300_"
# surface: (colour, normal, roughness, metres a tile, normal strength, average colour of the picture, average roughness)
SURF = {
    "metal": (M + "bare_01_300_d.xbm", M + "bare_01_300_n.xbm", M + "bare_01_300_r.xbm", 3.0, 1.2, 0.512, 0.524),
    "metal_rolled": (M + "rolled_01_300_d.xbm", M + "rolled_01_300_n.xbm", M + "rolled_01_300_r.xbm", 3.0, 1.4, 0.438, 0.535),
    "metal_old": (M + "rough_01_300_d.xbm", G + "metal\\metal_generic_old\\metal_generic_old_01_300_n.xbm", G + "metal\\metal_generic_old\\metal_generic_old_01_300_r.xbm", 3.0, 1.6, 0.492, 0.515),
    "galvanized": (G + "metal\\steel_galvanized\\steel_galvanized_01_300_d.xbm", M + "hard_01_300_n.xbm", G + "metal\\steel_galvanized\\steel_galvanized_01_300_r.xbm", 3.0, 1.2, 0.43, 0.496),
    "perforated": (M + "perforated_01_100_d.xbm", M + "perforated_01_100_n.xbm", M + "perforated_01_100_r.xbm", 0.5, 1.0, 0.70, 0.392),
    "marble": (G + "stone\\marble\\marble_plain_01_d.xbm", STONE + "n.xbm", STONE + "r.xbm", 3.0, 0.8, 0.443, 0.519),
    "concrete": (G + "concrete\\concrete_smooth\\concrete_smooth_01_300_d.xbm", STONE + "n.xbm", STONE + "r.xbm", 3.0, 1.0, 0.461, 0.519),
    "plaster": (G + "concrete\\concrete_new\\concrete_new_clean_01_300_d.xbm", G + "concrete\\concrete_new\\concrete_new_clean_01_300_n.xbm", G + "concrete\\concrete_new\\concrete_new_clean_01_300_r.xbm", 3.0, 1.0, 0.502, 0.613),
    "rock": (G + "terrain\\rock\\cliff_rock\\cliff_rock_01_300_d.xbm", G + "terrain\\rock\\cliff_rock\\cliff_rock_01_300_n.xbm", G + "terrain\\rock\\cliff_rock\\cliff_rock_01_300_r.xbm", 3.0, 1.0, 0.356, 0.689),
    "snow": (WHITE, G + "terrain\\soil\\sand\\sand_loose_01_300_n.xbm", G + "terrain\\soil\\sand\\sand_loose_01_300_r.xbm", 3.0, 0.7, 1.0, 0.703),
    "plastic": (GREY, G + "plastic\\plastic_tech\\plastic_tech_01_300_n.xbm", G + "plastic\\plastic_tech\\plastic_tech_01_300_r.xbm", 3.0, 1.5, 0.497, 0.494),
    "paint": (GREY, G + "paint\\paint_fine\\paint_fine_clean_01_300_n.xbm", G + "paint\\paint_fine\\paint_fine_clean_01_300_r.xbm", 3.0, 1.5, 0.497, 0.513),
    "oak": (G + "wood\\wood_plain\\wood_plain_beech_01_300_d.xbm", G + "wood\\wood_generic\\wood_generic_01_300_n.xbm", G + "wood\\wood_generic\\wood_generic_01_300_r.xbm", 3.0, 1.2, 0.474, 0.457),
    "pine": (G + "wood\\wood_plain\\wood_plain_pine_01_300_d.xbm", G + "wood\\wood_generic\\wood_generic_01_300_n.xbm", G + "wood\\wood_generic\\wood_generic_01_300_r.xbm", 3.0, 1.2, (0.393, 0.228, 0.092), 0.457),
    "walnut": (G + "wood\\wood_plain\\wood_plain_oak_01_300_d.xbm", G + "wood\\wood_generic\\wood_generic_01_300_n.xbm", G + "wood\\wood_generic\\wood_generic_01_300_r.xbm", 3.0, 1.2, (0.183, 0.112, 0.045), 0.457),
    "leather": (G + "fabric\\leather\\leather_standard_clean_01_30_d.xbm", G + "fabric\\leather\\leather_standard_clean_01_30_n.xbm", G + "fabric\\leather\\leather_standard_clean_01_30_r.xbm", 0.3, 1.0, 0.489, 0.514),
    "velvet": (G + "fabric\\velvet\\velvet_clean_01_30_d.xbm", G + "fabric\\velvet\\velvet_clean_01_30_n.xbm", G + "fabric\\velvet\\velvet_clean_01_30_r.xbm", 0.3, 1.0, 0.476, 0.480),
    "cloth": (G + "fabric\\linen\\linen_clean_01_30_d.xbm", G + "fabric\\linen\\linen_clean_01_30_n.xbm", G + "fabric\\linen\\linen_clean_01_30_r.xbm", 0.3, 0.8, 0.495, 0.469),
    "felt": (G + "fabric\\felt\\felt_clean_01_30_d.xbm", G + "fabric\\felt\\felt_clean_01_30_n.xbm", G + "fabric\\felt\\felt_clean_01_30_r.xbm", 0.3, 0.7, 0.502, 0.496),
    "rubber": (G + "plastic\\rubber_simple\\rubber_simple_clean_01_30_d.xbm", G + "plastic\\rubber_simple\\rubber_simple_clean_01_30_n.xbm", G + "plastic\\rubber_simple\\rubber_simple_clean_01_30_r.xbm", 0.3, 1.0, 0.493, 0.407),
    "ceramic": (G + "tile\\ceramic\\ceramic_6x6_01_300_d.xbm", G + "tile\\ceramic\\ceramic_6x6_01_300_n.xbm", G + "tile\\ceramic\\ceramic_6x6_01_300_r.xbm", 3.0, 1.0, 0.455, 0.238),
}
KEEP = "keep"
RULES = (
    (r"glass|water|night_sky|shadow gap|mirror|screen|starfield|tv mount chrome|gauge|lamp_|picture|hologram", KEEP),
    (r"snow_block|ice_inner|^snow$", "snow"), (r"granite|marble|_stone$|top$.*counter|counter_top|table_top|plinth$|coffers", "marble"),
    (r"rock|sauna_stone|fire_stone|coal", "rock"), (r"bark|twig", "walnut"),
    (r"grating", "perforated"), (r"galvanized", "galvanized"),
    (r"sauna_pine|maple", "pine"), (r"wood|walnut|teak|ebony|planks", "walnut"),
    (r"leather|cabin_seat", "leather"), (r"velvet|curtain", "velvet"), (r"towel|scarf|cloth|cabin_wall|carpet|wrap", "cloth"), (r"hat$", "felt"),
    (r"rubber|cr_pad|hose|tip$|chalk", "rubber"), (r"tub_tile", "ceramic"),
    (r"gold|brass|bronze|chrome|silver|rack_metal|table_metal|mirror_frame|boutique_frame", "metal"),
    (r"graphite|dark steel|black steel|frame_dark|iron|stair riser|core dark|rack_body|rack_unit|sauna_steel|pit steel|pit rib|satin black|core band", "metal_rolled"),
    (r"steel|aluminium|skydome_frame|cr_fitting|cr_frame|cr_cylinder|pipe cladding|^band$|shuttle_shade", "metal"),
    (r"pipe|hazard|cr_pier|th_hull|body|dark|under", "paint"),
    (r"cream|ceiling|plaster|soffit|black_wall|wall$", "plaster"),
    (r"needles|carrot", KEEP),
    (r".", "plastic"),
)


def surface_of(name):
    for rx, s in RULES:
        if re.search(rx, name):
            return s
    return KEEP


def instance(surface, color, rough, metal, strength=1.0):
    """the game's metal_base material with a surface's pictures, tinted so that the surface's average is `color`"""
    d, n, r, tile, ns, ca, ra = SURF[surface]
    avg = np.ones(3) * np.asarray(ca)
    c = np.minimum(np.asarray(color[:3], float) / avg, 6.0)
    rs = 1.7 * rough * 0.5 / ra
    rb = rough - rs * ra
    return K.material("", "Instance", color=color[:3], rough=rough, metal=metal, base="engine\\materials\\metal_base.remt", params=[
        ("BaseColor", "Resource", d), ("BaseColorScale", "Vector", (*[round(float(x), 4) for x in c], 1.0)),
        ("Metalness", "Resource", WHITE), ("MetalnessScale", "Float", round(float(metal), 3)), ("MetalnessBias", "Float", 0.0),
        ("Roughness", "Resource", r), ("RoughnessScale", "Float", round(float(rs), 4)), ("RoughnessBias", "Float", round(float(rb), 4)),
        ("Normal", "Resource", n), ("NormalStrength", "Float", ns * strength)]), tile


def glow(color255, ev, tex=WHITE, base=(1.0, 1.0, 1.0)):
    return K.material("", "Instance", color=[c / 255.0 for c in color255], emissive=[c / 255.0 for c in color255], ev=ev, base="engine\\materials\\metal_base.remt", params=[
        ("BaseColor", "Resource", tex), ("BaseColorScale", "Vector", (*base, 1.0)), ("Metalness", "Resource", BLACK), ("Roughness", "Resource", WHITE),
        ("Normal", "Resource", FLAT), ("Emissive", "Resource", WHITE), ("EmissiveEV", "Float", ev), ("EmissiveColor", "Color", (*color255, 255))])


def box_uv(P, I, tile):
    """metre UVs by the side each triangle faces -> new (positions index, uv, triangles): vertices are split where sides meet.
    u runs to the right of whoever looks at the side, v down it: what is written on a sheet reads the right way round"""
    a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
    n = np.cross(b - a, c - a)                              # (counter-clockwise: outwards)
    ax = np.abs(n).argmax(1)                                # 0: faces x, 1: faces y, 2: faces up or down
    neg = np.take_along_axis(n, ax[:, None], 1)[:, 0] < 0
    key = I * 6 + (ax * 2 + neg)[:, None]
    u, inv = np.unique(key, return_inverse=True)
    src, side, s = u // 6, u % 6 // 2, np.where(u % 2, -1.0, 1.0)
    q = P[src]
    uv = np.where((side == 0)[:, None], np.c_[s * q[:, 1], -q[:, 2]], np.where((side == 1)[:, None], np.c_[-s * q[:, 0], -q[:, 2]], np.c_[s * q[:, 0], -q[:, 1]]))
    return src, uv / tile, inv.reshape(-1, 3)


def dressed(key, mesh, slots, textures=None):
    """a meshkit.Mesh -> a library item. slots: {name: (surface, colour, roughness, metalness[, normal strength])}, ("glow", rgb
    0..255, EV), ("sheet", a TONES name) or ("record", a whole material record, metres a tile or None to keep the mesh's UVs)"""
    out, rec = _Arrays(), {}
    for full, p in mesh.parts.items():
        P, N, U, I = np.concatenate(p[0]), np.concatenate(p[1]), np.concatenate(p[2]), np.concatenate(p[3])
        name, _, k = full.partition("#")                     # "marble#3": the same stone, another piece of it
        s = slots[name]
        tile = None
        if s[0] == "glow":
            rec[name] = glow(s[1], s[2])
        elif s[0] == "sheet":
            rec[name], tile = slot_wear(s[1]), SHEETS[TONES[s[1]][0]][1]
        elif s[0] == "record":
            rec[name], tile = s[1], s[2]
        else:
            rec[name], tile = instance(s[0], s[1], s[2], s[3], s[4] if len(s) > 4 else 1.0)
        if tile:
            src, U, I = box_uv(P, I, tile)
            P, N = P[src], N[src]
            if rec[name]["BaseMaterial"] == sheet_path("core"):   # (a sheet of 6 x 4 m)
                U = U * (1.0, 1.5)
            if k:
                U = U + ((int(k) * 0.381966) % 1.0, (int(k) * 0.754878) % 1.0)
        out.put(name, P, N, U, I)
    return K.Item(key, out, rec, textures=textures)


class _Arrays:
    """what Item wants of a meshkit.Mesh: parts {slot: [[P], [N], [U], [I], n]}; a slot's pieces hold at most 65,535 vertices"""

    def __init__(self):
        self.parts = {}

    def put(self, name, P, N, U, I):
        if len(P) > 65535:                                   # (sides split by their UVs can pass the game's limit)
            for J in (I[:len(I) // 2], I[len(I) // 2:]):
                u, inv = np.unique(J, return_inverse=True)
                self.put(name, P[u], N[u], U[u], inv.reshape(-1, 3))
            return
        k = 0
        while self.parts.get(name + ("\0%d" % k if k else ""), [0] * 5)[4] + len(P) > 65535:
            k += 1
        p = self.parts.setdefault(name + ("\0%d" % k if k else ""), [[], [], [], [], 0])
        p[0].append(P)
        p[1].append(N)
        p[2].append(U)
        p[3].append(I + p[4])
        p[4] += len(P)


# ---------------------------------------------------------------------------------- the palace's own sheets
# m_hulltex.py draws them; they are the Sky Port project's own materials (one copy for every model of every package):
# build44_station.py makes the project's records, a model's part points at the .mi file the project's export writes.
SHEET_PROJECT = "7d2e5c1a28a04b8e9c315a3f0b2d6e28"                     # crystal_palace_skyport.ncwe's id
SHEETS = {"plating": ("cp_hull_plating", 64.0), "band": ("cp_hull_band", 16.0), "hazard": ("cp_hazard", 4.0), "core": ("cp_core_panel", 6.0),
          "marble_dark": ("cp_marble_dark", 6.0), "marble_light": ("cp_marble_light", 6.0), "belt": ("cp_belt", 1.6), "signs": ("cp_walkway_signs", 4.0),
          "ads": ("cp_ads", 64.0)}
SHEET_EV = {"plating": 4.0, "core": 4.0, "belt": 2.6, "signs": 3.2, "ads": 3.6}                               # how bright the lit windows and lamps on them are
TONES = {"plate_a": ("plating", (1.0, 1.0, 1.0)), "plate_b": ("plating", (1.0, 0.90, 0.76)), "plate_c": ("plating", (0.52, 0.54, 0.58)), "plate_d": ("plating", (0.85, 0.60, 0.45)),
         "plate_e": ("plating", (1.16, 1.16, 1.14)), "band": ("band", (1.0, 1.0, 1.0)), "hazard": ("hazard", (1.0, 1.0, 1.0)), "core": ("core", (1.0, 1.0, 1.0)),
         "marble_dark": ("marble_dark", (1.0, 1.0, 1.0)), "marble_light": ("marble_light", (0.86, 0.85, 0.84)), "marble_grey": ("marble_light", (0.40, 0.405, 0.42)), "marble_honey": ("marble_light", (0.74, 0.67, 0.57)), "ads": ("ads", (1.0, 1.0, 1.0))}
GLOWS = {"hull_windows": ((150, 208, 255), 6.5, "base\\fx\\_textures\\masks\\gradients\\fx_reflected_vertical_gradient_01_noise_d.xbm"), "hull_line_a": ((255, 172, 0), 3.6),
         "hull_line_b": ((255, 181, 0), 3.6), "hull_line_w": ((255, 220, 149), 5.0), "hull_line_c": ((43, 174, 255), 5.0), "hull_glow": ((255, 214, 150), 3.4)}

# the game's running adverts (the rings' belt of screens, m_ads.py): picture, columns and rows of frames on it, frames a second,
# brightness, tint -- with the game's own hologram template, as the station's own bands wear it
_ADS = "base\\environment\\decoration\\advertising\\digital\\textures\\animated\\textures\\"
SCREENS = {"ad_live_sets": ("ads_set_2x4.xbm", 2, 4, 0.2, 5.0, (255, 255, 255)), "ad_live_sets_b": ("ads_set_2x4.xbm", 2, 4, 0.13, 5.0, (255, 255, 255)),
           "ad_live_food": ("all_foods_02.xbm", 7, 14, 6.0, 5.0, (255, 214, 246)),
           "ad_live_care": ("trauma_team_01.xbm", 5, 20, 6.0, 3.5, (231, 236, 255)), "ad_live_news": ("feedneews_01.xbm", 8, 15, 10.0, 6.0, (252, 252, 252))}


def screen(name):
    """a running advert: see-through light, so it wants something dark behind it"""
    tex, w, h, speed, glow_, c = SCREENS[name]
    return K.material("", "Instance", color=(0.02, 0.02, 0.02), rough=0.4, metal=0.0, emissive=[v / 255.0 for v in c], ev=3.0, base="base\\fx\\shaders\\parallaxscreen_transparent.mt", params=[
        ("ParalaxTexture", "Resource", _ADS + tex), ("TilesWidth", "Float", w), ("TilesHeight", "Float", h), ("PlaySpeed", "Float", speed), ("Emissive", "Float", glow_),
        ("InterlaceLines", "Float", 1.0), ("AdditiveOrAlphaBlened", "Float", 0.0), ("LayersSeparation", "Float", 0.006), ("IntensityPerLayer", "Vector", (1.0, 0.25, 0.08, 0.03)),
        ("ImageScale", "Vector", (1.0, 1.0, 0.0, 0.0)), ("Color", "Color", (*c, 255))])


def sheet_id(key):
    import hashlib
    return hashlib.md5(("crystal palace sheet " + key).encode()).hexdigest()


def sheet_path(key):
    i = sheet_id(key)
    return "ncwe\\materials\\%s\\%s\\%s.mi" % (SHEET_PROJECT, i, i)


def slot_wear(name):
    """a hullkit slot -> its material's record"""
    if name in TONES:
        key, c = TONES[name]
        return K.material("", "Instance", color=[min(1.0, 0.5 * v) for v in c], rough=0.5, metal=0.1, base=sheet_path(key), params=[("BaseColorScale", "Vector", (*c, 1.0))])
    if name in GLOWS:
        return glow(*GLOWS[name])
    if name in SCREENS:
        return screen(name)
    if name == "ad_back":                                   # the dark backing of the screens
        return K.material("", "Standard", color=(0.012, 0.012, 0.014), rough=0.42, metal=0.35)
    if name == "hull_decals":
        return K.material("", "Standard", color=(0.13, 0.13, 0.14), rough=0.5, metal=0.3)
    raise KeyError(name)
