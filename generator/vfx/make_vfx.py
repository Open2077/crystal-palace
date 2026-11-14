"""NCWE VFX definitions for r15 (the Snow Realm): falling snow, hot-tub steam, the fire pits. Written as api.vfx.put payloads."""
import json, sys


def V(a, b=None, mode=None, uniform=False):
    a = list(a) + [a[-1]] * (4 - len(a)) if isinstance(a, (list, tuple)) else [a] * 4
    if b is None:
        return {"mode": mode or "constant", "a": a, "b": a, "keys": [], "uniform": uniform, "per_channel": True, "va": {}, "vb": {}}
    b = list(b) + [b[-1]] * (4 - len(b)) if isinstance(b, (list, tuple)) else [b] * 4
    return {"mode": "random", "a": a, "b": b, "keys": [], "uniform": uniform, "per_channel": True, "va": {}, "vb": {}}


def C(keys):
    return {"mode": "curve", "a": [0, 0, 0, 0], "b": [0, 0, 0, 0],
            "keys": [{"time": t, "value": (list(v) + [v[-1]] * (4 - len(v))) if isinstance(v, (list, tuple)) else [v] * 4} for t, v in keys],
            "uniform": False, "per_channel": True, "va": {}, "vb": {}}


def M(kind, values=None, numbers=None, flags=None):
    return {"kind": kind, "enabled": True, "values": values or {}, "numbers": numbers or {}, "flags": flags or {}}


def renderer(texture, covers, brightness, color, soft=0.5):
    return {"drawer": "billboard", "shader": "generic", "template": "",
            "scalars": {"AdditiveAlphaBlend": 1 if covers else 0, "ColorMultiplier": brightness, "SubUVWidth": 1, "SubUVHeight": 1,
                        "AlphaSoft": soft},
            "vectors": {"Color": list(color) + [1]}, "textures": {"Diffuse": texture}, "pivot_offset": 0,
            "stretch_per_velocity": 0, "orientation": [0, 0, 0], "meshes": [], "mesh_orientation": "normal",
            "textures_per_unit": 1, "template_path": "base\\fx\\shaders\\particles_generic_expanded.mt"}


def emitter(name, maxp, rate, modules, rend):
    return {"name": name, "enabled": True, "solo": False, "max_particles": maxp, "loops": 0, "duration": 1,
            "duration_low": -1, "delay": 0, "delay_low": -1, "delay_once": False, "spawn_rate": V(rate), "bursts": [],
            "initial_particles": 0, "local": False, "sub_frame_emission": False, "sorted": False, "modules": modules,
            "renderer": rend, "activity": {}}


SNOWDOT = "ncwe\\vfx\\textures\\cp_snowflake_dot.xbm"   # r15: imported (api.vfx.texture) from vfx/cp_snowflake_dot.png
FLARE = "base\\fx\\_textures\\flares\\fx_round_flare_01_d.xbm"

# Falling snow over a 24 x 23 m patch of the ring, from 20 m up: flakes 3-7 cm, drifting down at about 0.85 m/s with a
# little flutter, fading in near the camera and out with distance. The element's local X runs along the ring.
SNOW = {"version": 1, "name": "cp_snowfall", "length": 24, "loop": True, "loop_start": 0, "loop_end": 0, "prewarm": 24,
        "auto_hide_distance": 75,
        "emitters": [
            emitter("Snow", 2600, 105, [
                M("life_time", {"lifetime": V(23, 26)}),
                M("spawn_box", {"extents": V((12.0, 11.3, 0.6))}),
                M("velocity", {"velocity": V((-0.12, -0.12, -1.0), (0.12, 0.12, -0.72))}, {"scale": [1]}, {"world_space": True}),
                M("velocity_turbulize", {"strength": V((0.32, 0.32, 0.06)), "until": V(1)}, {"interval": [0.7], "duration": [0.7]},
                  {"world_space": True}),
                M("size", {"size": V(0.016, 0.036, uniform=True)}, {"scale": [1]}),
                M("rotation", {"rotation": V(0, 1)}),
                M("rotation_rate", {"rate": V(-0.12, 0.12)}),
                M("color", {"color": V((0.96, 0.98, 1.0))}),
                M("alpha_over_life", {"alpha": C([(0, 0), (0.04, 1), (0.92, 1), (1, 0)])}, None, {"modulate": True}),
                M("alpha_by_distance", None, {"near_start": [0.2], "near_end": [0.9], "far_start": [42], "far_end": [62]}),
            ], renderer(SNOWDOT, True, 1.25, (0.96, 0.98, 1.0)))],
        "lights": [], "sounds": [], "source": "", "notes": "Crystal Palace r15: Snow Realm snowfall"}

# Steam off a hot tub: soft white puffs rising slowly from a 2.4 x 1.6 m surface, growing and fading.
STEAM = {"version": 1, "name": "cp_tub_steam", "length": 6, "loop": True, "loop_start": 0, "loop_end": 0, "prewarm": 6,
         "auto_hide_distance": 60,
         "emitters": [
             emitter("Steam", 70, 11, [
                 M("life_time", {"lifetime": V(3.5, 5.5)}),
                 M("spawn_box", {"extents": V((1.4, 0.9, 0.05))}),
                 M("velocity", {"velocity": V((-0.08, -0.08, 0.25), (0.08, 0.08, 0.5))}, {"scale": [1]}, {"world_space": True}),
                 M("velocity_turbulize", {"strength": V((0.12, 0.12, 0.05)), "until": V(1)}, {"interval": [0.5], "duration": [0.5]},
                   {"world_space": True}),
                 M("size", {"size": V(0.35, 0.6, uniform=True)}, {"scale": [1]}),
                 M("rotation", {"rotation": V(0, 1)}),
                 M("rotation_rate", {"rate": V(-0.04, 0.04)}),
                 M("size_over_life", {"size": C([(0, 0.6), (1, 2.2)])}, {"scale": [1]}, {"modulate": True}),
                 M("alpha_over_life", {"alpha": C([(0, 0), (0.25, 0.22), (1, 0)])}, None, {"modulate": True}),
                 M("texture_animation", {"initial_frame": V(0, 63), "speed": V(16)}, None, {"per_second": False}),
             ], dict(renderer("base\\fx\\_textures\\smoke\\fx_smoke_medium_8x8_d.xbm", True, 1.0, (0.92, 0.95, 1.0)), scalars={"AdditiveAlphaBlend": 1, "ColorMultiplier": 1.0, "SubUVWidth": 8, "SubUVHeight": 8, "AlphaSoft": 0.5}))],
         "lights": [], "sounds": [], "source": "", "notes": "Crystal Palace r15: hot-tub steam"}

# A fire pit's flames (blackbody), smoke and embers, made of the modules Studio's exporter writes: its Acceleration,
# Position offset, Drag, ring/sphere shapes and colour-over-life modules fail the export ("Invalid default val for
# CParticleModificatorAcceleration.scale", "...CParticleInitializerPosition.position"), so the flames rise on their own
# speed and flicker with turbulence, fade with opacity over life, and every shape is a box. The element stands on the
# pit's coals.
FIRE_RENDER = {"drawer": "billboard", "shader": "blackbody", "template": "",
               "scalars": {"AdditiveAlphaBlend": 0, "Temperature": 35, "subUVWidth": 8, "subUVHeight": 8, "MultiplierExponent": 0.6,
                           "AlphaExponent": 1, "maxAlpha": 1, "SoftAlpha": 0.5, "EatUpOrStraightAlpha": 1, "NoAlphaOnTexture": 1},
               "vectors": {}, "textures": {"FireScatterAlpha": "base\\fx\\_textures\\fire\\fx_gasalin_fire_detail_big_8x8.xbm"},
               "pivot_offset": 0, "stretch_per_velocity": 0.1, "orientation": [0, 0, 0], "meshes": [], "mesh_orientation": "normal",
               "textures_per_unit": 1, "template_path": "base\\fx\\shaders\\blackbodyradiation.mt"}
SMOKE_RENDER = dict(FIRE_RENDER, scalars={"AdditiveAlphaBlend": 1, "Temperature": 0, "subUVWidth": 8, "subUVHeight": 8,
                                          "MultiplierExponent": 0.6, "AlphaExponent": 1, "maxAlpha": 1, "SoftAlpha": 0.5,
                                          "EatUpOrStraightAlpha": 1, "NoAlphaOnTexture": 0},
                    textures={"FireScatterAlpha": "base\\fx\\_textures\\smoke\\fx_smoke_medium_8x8_d.xbm"})
EMBER_RENDER = renderer(FLARE, False, 14, (1, 0.6, 0.25))
EMBER_RENDER["stretch_per_velocity"] = 0.1


def _start_end(a, b, uniform=True):
    return {"mode": "start_end", "a": [a] * 4, "b": [b] * 4, "keys": [], "uniform": uniform, "per_channel": True, "va": {}, "vb": {}}


FIRE = {"version": 1, "name": "cp_firepit_fire", "length": 4, "loop": True, "loop_start": 0, "loop_end": 0, "prewarm": 0,
        "auto_hide_distance": 50,
        "emitters": [
            dict(emitter("Fire", 24, 9, [
                M("life_time", {"lifetime": V(0.8, 1.2)}),
                M("spawn_box", {"extents": V((0.18, 0.18, 0.02))}),
                M("velocity", {"velocity": V((0, 0, 0.5, 0), (0, 0, 1.0, 0))}, {"scale": [1]}, {"world_space": True}),
                M("velocity_turbulize", {"strength": V((0.15, 0.15, 0.05)), "until": V(1)}, {"interval": [0.15], "duration": [0.15]},
                  {"world_space": True}),
                M("size", {"size": V(0.25, 0.5, uniform=True)}, {"scale": [1]}),
                M("rotation", {"rotation": V(-0.5, 0.5)}),
                M("rotation_rate", {"rate": V(-0.02, 0.02)}),
                M("color", {"color": V((0.9, 1, 1, 0))}),
                M("size_over_life", {"size": _start_end(0.85, 0.8)}, {"scale": [1.25]}, {"modulate": True}),
                M("alpha_over_life", {"alpha": C([(0, 0), (0.15, 1), (0.7, 1), (1, 0)])}, None, {"modulate": True}),
                M("texture_animation", {"speed": V(64)}, None, {"per_second": False}),
            ], FIRE_RENDER), local=True),
            dict(emitter("Smoke", 40, 5, [
                M("life_time", {"lifetime": V(3, 4.5)}),
                M("spawn_box", {"extents": V((0.2, 0.2, 0.1))}),
                M("velocity", {"velocity": V((-0.15, -0.15, 0.5, 0), (0.15, 0.15, 0.9, 0))}, {"scale": [1]}, {"world_space": True}),
                M("size", {"size": V(0.35, 0.5, uniform=True)}, {"scale": [1]}),
                M("rotation", {"rotation": V(0, 1)}),
                M("rotation_rate", {"rate": V(-0.05, 0.05)}),
                M("color", {"color": V((0, 0, 1, 0))}),
                M("size_over_life", {"size": _start_end(1, 3.2)}, {"scale": [1]}, {"modulate": True}),
                M("alpha_over_life", {"alpha": C([(0, 0), (0.25, 0.5), (1, 0)])}, None, {"modulate": True}),
                M("texture_animation", {"speed": V(63)}, None, {"per_second": False}),
            ], SMOKE_RENDER), sorted=True),
            emitter("Embers", 60, 10, [
                M("life_time", {"lifetime": V(1.5, 3)}),
                M("spawn_box", {"extents": V((0.25, 0.25, 0.1))}),
                M("velocity", {"velocity": V((-0.2, -0.2, 0.5, 0), (0.2, 0.2, 1.3, 0))}, {"scale": [1]}, {"world_space": True}),
                M("size", {"size": V(0.02, 0.04, uniform=True)}, {"scale": [1]}),
                M("velocity_turbulize", {"strength": V((0.8, 0.8, 0.4, 0)), "until": V(1)}, {"interval": [0.25], "duration": [0.25]},
                  {"world_space": True}),
                M("color", {"color": V((1, 0.55, 0.2))}),
                M("alpha_over_life", {"alpha": C([(0, 0), (0.1, 1), (0.8, 0.8), (1, 0)])}, None, {"modulate": True}),
            ], EMBER_RENDER)],
        "lights": [], "sounds": [], "source": "", "notes": "Crystal Palace r15: Snow Realm fire pit (exportable modules only)"}

if __name__ == "__main__":
    for e in (SNOW, STEAM, FIRE):
        json.dump(e, open(e["name"] + ".vfx.json", "w"), indent=1)
    print(json.dumps(SNOW, separators=(",", ":")))
