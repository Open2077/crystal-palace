#!/usr/bin/env python3
"""make_parts.py (r45): the palace's own entity files -- small files that name the game's parts -- in one archive:

  python3 make_parts.py OUT_DIR --wolvenkit "dotnet .../WolvenKit.CLI.dll"     -> OUT_DIR/crystal_palace_parts.archive

  crystal_palace\\ship\\*.ent   the Orbital Air rocket as things a resource can put into the world and move
  crystal_palace\\indoor\\advertising\\digital\\billboards\\*.ent    the city's animated billboards, for indoors

THE ROCKET.
The owner (2027-01-01): "the shuttle ride is just a box frame and not the actual rocket we need the actual rocket showing so if
somebody is in the server at the og night city map they can see the shuttle take off at tycho terminal".

Why it was never seen. Until r44 the ship was the game's own ep1\\vehicles\\special\\orbital_air_rocket_basic_01.ent. Its parts
hang on an animated skeleton and are shown by the vehicles' level-of-detail rule (LODMode "Appearance": away from it a two-metre
stand-in takes their place): made by a script it shows nothing but the cabin we fly in it. The game's own launch (Phantom
Liberty's last quest) uses another kind of file: plain mesh components, always visible, without a distance at which they go.
These files are of that kind: the rocket's own meshes, by path, on one root.

  orbital_air.ent        the ship: hull, boosters, lettering, the passengers' capsule in its bay, the doors shut round it (the game's shapes;
                         z along the nose, the foot at 0)
  orbital_air_legs.ent   ... its three legs, out (it stands on them)
  orbital_air_lamps.ent  ... its lamps: red ones round it, white floods up its sides (our own lamps: cp_ship_lamp_red, _white)
  orbital_air_fire.ent   its three engines burning: the game's own rocket engine effect (q306) on the nozzles, and their light
  orbital_air_brake.ent  ... and coming down (the game's shorter landing flames, q306)
  orbital_air_trail.ent  the trail it leaves behind, drawn up to 8 km away (the game's own, q301)
  orbital_air_idle.ent   ... standing: the vapour that comes off it (q306)
  orbital_air_flame.ent  the palace's own flames (cp_rocket_flame), with their light: what is left of the fire for a viewer kilometres away, and all of it
                         in space (the game's own hang straight down, whichever way the ship lies: seen in the game, 2027-01-02)
  mount_smoke.ent        the clouds round the mount as the engines start, and as the ship comes down (q306)
Nothing of the game is in the archive: the files name its meshes and effects by their paths.
THE BILLBOARDS (issue 6: "add real night city billboard animated art and neon signs around the palace in perfect asthetic places").
The game's own digital_billboard_*.ent carry a lamp 1.7 cm before their picture, 1,250 to 3,000 nit strong, made for a facade in the
sun: indoors it lights the picture itself and burns it white (seen in his game, 2027-01-01). These are the same picture (the game's
mesh, its pool of adverts, its format) with a lamp that shines away from the picture, into the hall, in the advert's colour.
  digital_billboard_16_9.ent 6.22 x 3.50 m, _9_16.ent 3.50 x 6.22 m, _10_33.ent 3.50 x 11.56 m, _sml.ent 5.06 x 2.86 m (the low bridges).
  Front +y, pivot in the middle; their cases are generator/models/m_adframes.py's. The editor knows only the game's own entities: the
  world's project names those, and own_names.py puts ours into the package it exports.

The entities' form (chunks, fields) is WolvenKit's JSON of an entEntityTemplate; WolvenKit CLI turns it into the game's own and
packs it. Deterministic but for WolvenKit itself."""
import argparse
import json
import math
import os
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEPOT = "crystal_palace\\"
SHIP = "ep1\\vehicles\\special\\orbital_air_rocket\\entities\\meshes\\orbital_air_rocket_ext01_"
FX = "ep1\\fx\\quest\\"
CAPSULE = "ep1\\vehicles\\special\\orbital_air_capsule\\entities\\meshes\\orbital_air_capsule_ext01_exterior_01.mesh"
# the engines' bells: where the fire stands in them
NOZZLES = ((12.05, 0.0, 12.1), (-6.05, 10.65, 12.1), (-6.05, -10.65, 12.1))
# the bay's frame and doors hang on joints of the ship's skeleton: where those stand
FRAME, TOP, BOTTOM = (-5.246, 0.0, 146.557), (-8.43, 0.0, 156.054), (-9.303, 0.0, 132.441)
FAR = 0.0                                  # autoHideDistance 0: never hidden (the game's own launch has 0)


class Doc:
    """one entity file"""
    def __init__(self, name, root=True):
        self.folder, self.name = name.rsplit("\\", 1) if "\\" in name else ("ship", name)
        self.chunks, self.deps, self.handle, self.ids = [], [], 0, {"0": "0"}
        self.chunks.append({"$type": "entEntity", "customCameraTarget": "ECCTV_All", "renderSceneLayerMask": "Default"})
        # every moved thing hangs on "root", the entity's own place
        self.root = root
        if root: self.add({"$type": "entTransformComponent", "name": cname("root"), "localTransform": place(), "parentTransform": None, "isReplicable": 0})

    def hid(self):
        self.handle += 1
        return str(self.handle - 1)

    def add(self, c):
        n = len(self.chunks)
        cid = 4500000000000000000 + sum(ord(x) * 131 ** (i % 7) for i, x in enumerate(self.name)) % 10 ** 9 * 1000 + n      # any number of its own
        c["id"] = str(cid)
        self.ids[str(n)] = str(cid)
        self.chunks.append(c)
        return c

    def bind(self, to="root", slot="None"):
        return {"HandleId": self.hid(), "Data": {"$type": "entHardTransformBinding", "bindName": cname(to), "enabled": 1, "slotName": cname(slot),
                "enableMask": {"$type": "entTagMask", "excludedTags": {"$type": "redTagList", "tags": [cname("NoBinding")]},
                               "hardTags": {"$type": "redTagList", "tags": []}, "softTags": {"$type": "redTagList", "tags": []}}}}

    def mesh(self, name, path, at=(0, 0, 0), shadows=True, appearance="default", scale=(1, 1, 1), q=(0, 0, 0, 1)):
        s = "Always" if shadows else "Never"
        if path not in self.deps: self.deps.append(path)
        return self.add({"$type": "entMeshComponent", "LODMode": "AlwaysVisible", "autoHideDistance": FAR, "castLocalShadows": s,
                         "castRayTracedGlobalShadows": s, "castRayTracedLocalShadows": "Default" if shadows else "Never", "castShadows": s,
                         "chunkMask": "18446744073709551615", "forceLODLevel": -1, "forcedLodDistance": "Default", "isEnabled": 1, "isReplicable": 0,
                         "localTransform": place(at, q), "mesh": ref(path), "meshAppearance": cname(appearance), "motionBlurScale": 1, "name": cname(name),
                         "navigationImpact": {"$type": "NavGenNavigationSetting", "navmeshImpact": "Ignored"}, "numInstances": 0,
                         "objectTypeID": "ROT_Static", "order": 0, "overrideMeshNavigationImpact": 1, "parentTransform": self.bind() if self.root else None,
                         "renderSceneLayerMask": "Default", "renderingPlane": "RPl_Scene", "version": 0, "visualScale": vec3(scale)})

    def slots(self, name, places):
        """places: {slot: (x, y, z) or ((x, y, z), (i, j, k, r))}"""
        out = []
        for slot, p in places.items():
            at, q = (p, (0, 0, 0, 1)) if not isinstance(p[0], tuple) else p
            out.append({"$type": "entSlot", "boneName": cname("None"), "relativePosition": vec3(at), "relativeRotation": quat(q), "slotName": cname(slot)})
        return self.add({"$type": "entSlotComponent", "fallbackSlots": [], "isReplicable": 0, "localTransform": place(), "name": cname(name),
                         "parentTransform": self.bind(), "slots": out})

    def effect(self, name, path, events, tags=(), rots=((0, 0, 0, 1),), at=((0, 0, 0),), infos=None, parts=()):
        """An effect that starts by itself as the entity comes. events: the effect's own track numbers (RUIDs, sorted) with the places each
        is played at (a mask over infos) and the components it drives (a mask over parts); infos: (flags, tag, position, turn)"""
        infos = infos or [(9, 255, 0, 0)]
        desc = {"$type": "entEffectDesc", "autoSpawnTag": cname("_autospawn"), "id": "0", "isAutoSpawn": 1, "randomWeight": 1, "effectName": cname(name),
                "effect": ref(path), "compiledEffectInfo": {
                    "$type": "worldCompiledEffectInfo", "componentNames": [cname(p) for p in parts], "placementTags": [cname(t) for t in tags],
                    "eventsSortedByRUID": [{"$type": "worldCompiledEffectEventInfo", "eventRUID": str(r), "placementIndexMask": str(m),
                                            "componentIndexMask": str(c), "flags": f} for r, m, c, f in sorted(events)],
                    "placementInfos": [{"$type": "worldCompiledEffectPlacementInfo", "flags": f, "placementTagIndex": t, "relativePositionIndex": p,
                                        "relativeRotationIndex": q} for f, t, p, q in infos],
                    "relativePositions": [vec3(p) for p in at], "relativeRotations": [quat(q) for q in rots]}}
        c = self.add({"$type": "entEffectSpawnerComponent", "autoHideDistance": FAR, "effectDescs": [], "forceLODLevel": -1, "isReplicable": 0,
                      "localTransform": place(), "name": cname("fx_" + name), "parentTransform": self.bind(), "renderSceneLayerMask": "Default"})
        desc["id"] = str(int(c["id"]) + 500)
        c["effectDescs"].append({"HandleId": self.hid(), "Data": desc})
        return c

    def light(self, name, slots, slot, at=(0, 0, 0), q=(0, 0, 0, 1), kind="LT_Point", color=(254, 166, 120), intensity=0.0, radius=25.0, ev=4.0,
              inner=30.0, outer=45.0, flicker=0.6, shadows=0, hide=2500, far=1):
        return self.add({"$type": "entLightComponent", "EV": ev, "allowDistantLight": far, "areaRectSideA": 1, "areaRectSideB": 1, "areaShape": "ALS_Capsule",
                         "areaTwoSided": 1, "attenuation": "LA_InverseSquare", "autoHideDistance": hide, "capsuleLength": 1, "clampAttenuation": 1,
                         "color": {"$type": "Color", "Alpha": 255, "Red": color[0], "Green": color[1], "Blue": color[2]}, "colorGroupSaturation": 100,
                         "contactShadows": "CSR_None", "directional": 0, "enableContactShadows": 0, "enableLocalShadows": shadows,
                         "enableLocalShadowsForceStaticsOnly": 0, "enableShadowAngleControl": 0, "envColorGroup": "ECG_Default",
                         "flicker": {"$type": "rendSLightFlickering", "flickerPeriod": 0.1, "flickerStrength": flicker, "positionOffset": 0},
                         "forceLODLevel": -1, "group": "LG_Group0", "iesProfile": {"DepotPath": {"$type": "ResourcePath", "$storage": "uint64", "$value": "0"}, "Flags": "Soft"},
                         "initialTransform": None, "innerAngle": inner, "intensity": intensity, "isEnabled": 1, "isReplicable": 0,
                         "lightChannel": "LC_Channel1, LC_Channel2, LC_Channel3, LC_Channel4, LC_Channel5, LC_Channel6, LC_Channel7, LC_Channel8, LC_ChannelWorld",
                         "localTransform": place(at, q), "name": cname(name), "noSpecular": 0, "outerAngle": outer, "parentTransform": self.bind(slots, slot) if slots else None,
                         "pathTracingLightUsage": "PTLU_Everywhere", "pathTracingOverrideScaleGI": 1, "placedEditorData": None, "portalAngleCutoff": 0,
                         "radius": radius, "rayTracedShadowsPlatform": "RLSP_All", "rayTracingContactShadowRange": -1, "rayTracingIntensityScale": 1,
                         "rayTracingLightSourceRadius": -1, "renderSceneLayerMask": "Default", "roughnessBias": 0, "rtxdiShadowStartingDistance": -1,
                         "scaleEnvProbes": 100, "scaleGI": 100, "scaleVolFog": 0, "sceneDiffuse": 1, "sceneSpecular": 0, "sceneSpecularScale": 100,
                         "shadowAngle": -1, "shadowFadeDistance": 60, "shadowFadeRange": 50, "shadowRadius": -1, "shadowSoftnessMode": "LSSM_Default",
                         "softness": 2, "sourceRadius": 0.05, "spotCapsule": 0, "temperature": -1, "type": kind, "unit": "LU_Lumen", "useInEnvProbes": 0,
                         "useInFog": 0, "useInGI": 0, "useInParticles": 1, "useInTransparents": 1})

    def json(self):
        root = {"$type": "entEntityTemplate", "appearances": [], "backendDataOverrides": [], "bindingOverrides": [], "compiledEntityLODFlags": 0,
                "componentResolveSettings": [], "components": [], "cookingPlatform": "PLATFORM_PC", "defaultAppearance": cname("default"),
                "compiledData": {"BufferId": "0", "Flags": 7471104,
                                 "Type": "WolvenKit.RED4.Archive.Buffer.RedPackage, WolvenKit.RED4, Version=9.1.0.0, Culture=neutral, PublicKeyToken=null",
                                 "Data": {"Version": 4, "Sections": 7, "CruidIndex": 0, "CruidDict": self.ids, "Chunks": self.chunks}},
                "entity": None, "includeInstanceBuffer": None, "includes": [], "inplaceResources": [], "localData": None,
                "resolvedDependencies": [dict(ref(p), Flags="Soft") for p in self.deps], "visualTagsSchema": None}
        return {"Header": {"WolvenKitVersion": "9.1.0", "WKitJsonVersion": "0.0.9", "GameVersion": 2310, "ExportedDateTime": "2027-01-01T00:00:00Z",
                           "DataType": "CR2W", "ArchiveFileName": DEPOT + self.folder + "\\" + self.name + ".ent"},
                "Data": {"Version": 195, "BuildVersion": 0, "RootChunk": root, "EmbeddedFiles": []}}


def cname(s): return {"$type": "CName", "$storage": "string", "$value": s}
def vec3(p): return {"$type": "Vector3", "X": p[0], "Y": p[1], "Z": p[2]}
def quat(q): return {"$type": "Quaternion", "i": q[0], "j": q[1], "k": q[2], "r": q[3]}
def ref(p): return {"DepotPath": {"$type": "ResourcePath", "$storage": "string", "$value": p}, "Flags": "Default"}
def fixed(m): return {"$type": "FixedPoint", "Bits": int(round(m * 131072))}
def place(at=(0, 0, 0), q=(0, 0, 0, 1)):
    return {"$type": "WorldTransform", "Orientation": quat(q), "Position": {"$type": "WorldPosition", "x": fixed(at[0]), "y": fixed(at[1]), "z": fixed(at[2])}}


def ship():
    d = Doc("orbital_air")
    for part in ("chassis", "boosters", "chassis_stickers"): d.mesh(part, SHIP + part + ".mesh")
    d.mesh("frame", SHIP + "capsule_frame.mesh", FRAME)
    d.mesh("door_top", SHIP + "door_top.mesh", TOP)
    d.mesh("door_bottom", SHIP + "door_bottom.mesh", BOTTOM)
    for side in ("left", "right"): d.mesh("door_" + side, SHIP + "door_%s.mesh" % side)
    # the capsule lies in the bay on its side: its nose to the ship's, its back to the frame
    d.mesh("capsule", CAPSULE, (-7.35, 0.0, 144.8), q=(0.5, -0.5, -0.5, 0.5))
    return d


def legs():
    d = Doc("orbital_air_legs")
    d.mesh("legs", SHIP + "legs.mesh")
    return d


def flame():
    """the palace's own flames, in the ship's frame, and the light they throw on its tail (in space they burn alone)"""
    d = Doc("orbital_air_flame")
    d.slots("engines", ENGINES)
    d.mesh("flame", FLAME, shadows=False)
    for k in (1, 2, 3): d.light("light%d" % k, "engines", "engine%d" % k, (0, 0, -14), color=(255, 176, 104), intensity=26000.0, radius=46.0, ev=4.0, flicker=0.35, hide=1500, far=0)
    return d


ENGINES = dict([("engine%d" % (k + 1), p) for k, p in enumerate(NOZZLES)] + [("smoke", (0.0, 0.0, 45.0)), ("below", (0.0, 0.0, -6.0))])


def engine_lights(d):
    """the lights the effects turn up (by name), and a wide lamp under the ship, straight down: the mount and the clouds round it"""
    for k in (1, 2, 3): d.light("light_engine%d" % k, "engines", "engine%d" % k, (0, 0, -8), flicker=0.6)
    d.light("lightbiggg", "engines", "below", (0, 0, -16), radius=60.0, flicker=0.2)
    d.light("glow", "engines", "below", (0, 0, -4), (-0.70710678, 0.0, 0.0, 0.70710678), kind="LT_Spot", color=(255, 214, 168), intensity=60000.0, radius=170.0, ev=4.0,
            inner=70.0, outer=150.0, flicker=0.35)


def fire():
    """The engines of the game's own launch: the numbers are that effect's tracks and what the quest's rocket plays them with (its exhaust_burn_001)."""
    d = Doc("orbital_air_fire")
    d.slots("engines", ENGINES)
    d.effect("burn", FX + "q306\\space_rocket\\q306_space_rocket_engine.effect",
             [(2178081848344313856, 42, 0, 1), (2242067823906652160, 0, 14, 1), (3131733063970099200, 0, 1, 0), (3197410136348463104, 1, 0, 1), (3583602869712490496, 84, 0, 1)],
             tags=("smoke", "engine3", "engine2", "engine1"), at=((0, 0, 0), (0, 0, -4)),
             infos=[(5, 0, 0, 0), (5, 1, 0, 0), (5, 1, 1, 0), (5, 2, 0, 0), (5, 2, 1, 0), (5, 3, 0, 0), (5, 3, 1, 0)],
             parts=("lightbiggg", "light_engine2", "light_engine3", "light_engine1"))
    engine_lights(d)
    return d


def brake():
    """... and of its landing (the quest's rocket comes down on them)"""
    d = Doc("orbital_air_brake")
    d.slots("engines", ENGINES)
    d.effect("brake", FX + "q306\\space_rocket\\q306_space_rocket_engine_landing.effect",
             [(2178081848344313856, 7, 0, 1), (2242067823906652160, 0, 14, 1), (3131733063970099200, 0, 1, 0)],
             tags=("engine3", "engine2", "engine1"), infos=[(5, 0, 0, 0), (5, 1, 0, 0), (5, 2, 0, 0)],
             parts=("lightbiggg", "light_engine2", "light_engine3", "light_engine1"))
    engine_lights(d)
    return d


def toward(d):
    """the turn that brings +y (the way a lamp shines) to d"""
    n = math.sqrt(sum(v * v for v in d))
    x, y, z = (v / n for v in d)
    w = math.sqrt(max(0.0, (1.0 + y) / 2.0))
    return (z / (2.0 * w), 0.0, -x / (2.0 * w), w)


def lamps():
    """Its lamps, three alike thirds of a turn apart as the ship is: red ones low on the boosters, at their shoulders' height and under the bays; white floods from
    the boosters' shoulders and the neck up the hull. Lamps show from far, the light they throw near"""
    d = Doc("orbital_air_lamps")
    rows = []
    for third in (0.0, 120.0, 240.0):
        rows += [(third + 17.0, 21.7, 31.5, "red", 12.0), (third - 17.0, 21.7, 31.5, "red", 12.0), (third + 36.0, 14.9, 82.6, "red", 10.0), (third - 36.0, 14.9, 82.6, "red", 10.0),
                 (third + 180.0, 9.6, 125.5, "red", 4.0), (third, 16.0, 81.5, "white", 14.0), (third, 8.7, 129.8, "white", 2.0)]
    places = {}
    for k, (a, r, z, kind, tilt) in enumerate(rows):
        c, s, t = math.cos(math.radians(a)), math.sin(math.radians(a)), math.radians(tilt)
        places["l%d" % k] = ((round(r * c, 3), round(r * s, 3), z), tuple(round(v, 6) for v in toward((-c * math.sin(t), -s * math.sin(t), math.cos(t)))))
    d.slots("rows", places)
    for k, (a, r, z, kind, tilt) in enumerate(rows):
        at, q = places["l%d" % k]
        d.mesh("lamp%d" % k, LAMPS[kind], at, shadows=False, q=q)
        d.light("light%d" % k, "rows", "l%d" % k, (0, 1.2, 0), kind="LT_Spot", color=(255, 50, 43) if kind == "red" else (228, 243, 255), intensity=1000.0,
                radius=45.0 if kind == "red" else 28.0, ev=3.0 if kind == "red" else 4.0, inner=120.0, outer=178.0, flicker=0.0, hide=600, far=0)
    return d


def trail():
    d = Doc("orbital_air_trail")
    d.effect("trail", FX + "q301\\space_force_one\\q301_sf1_condensation_trail.effect", [(3785727501888528384, 1, 0, 1)], at=((0.0, 0.0, -90.0),))
    return d


def idle():
    """... and of the quest's rocket standing (its "idle"): the vapour's places on this ship's boosters and neck"""
    d = Doc("orbital_air_idle")
    d.slots("vents", {"small_smoke_big_02": (-5.3, 11.6, 70.0), "small_smoke_03": (-4.7, -8.6, 118.0), "small_smoke_light": (-9.4, 12.4, 60.0),
                      "smoke_decoration_01": (-10.6, -6.0, 59.0), "smoke_decoration_02": (-6.4, 9.0, 97.0), "smoke_decoration_03": (9.2, 14.6, 66.0),
                      "smoke_decoration_04": (15.5, 0.0, 74.0)})
    d.effect("vapour", FX + "q306\\scenes\\q306_11_resolution\\q306_rocket_smoke_idle.effect",
             [(3292428443383795712, 12, 0, 1), (3292432564639797248, 18, 0, 1), (3292439160702930944, 97, 0, 1), (3744892928637046784, 0, 0, 1),
              (3992694359425847296, 0, 0, 1), (3992716689850011648, 0, 0, 1)],
             tags=("small_smoke_big_02", "smoke_decoration_02", "smoke_decoration_03", "smoke_decoration_01", "smoke_decoration_04", "small_smoke_03", "small_smoke_light"),
             infos=[(5, k, 0, 0) for k in range(7)])
    return d


def mount_smoke():
    """The clouds round the mount (q306: "smoke_main", 55 s: up in four, thinning out by itself after the sixteenth): a column, and clouds rolling away --
    the quest's to two sides, here to all four"""
    d = Doc("mount_smoke")
    h = 0.70710678
    d.effect("smoke_main", FX + "q306\\space_rocket\\space_rocket_landing_smoke_main.effect", [(3673900914676633600, 1, 0, 1), (3677953429223280640, 30, 0, 1)],
             rots=((0, 0, 0, 1), (0, 0, h, h), (0, 0, -h, h), (0, 0, 1, 0)), infos=[(9, 255, 0, 0), (9, 255, 0, 1), (9, 255, 0, 2), (9, 255, 0, 0), (9, 255, 0, 3)])
    return d


def advert(name, fmt, kind, size, scale=(1, 1, 1)):
    """one of the game's animated billboards: kind is the format its adverts are made in; a soft lamp before it, away from the picture"""
    d = Doc(BOARDS + name, root=False)
    d.add({"$type": "AdvertisementWidgetComponent", "adGroupTDBID": {"$type": "TweakDBID", "$storage": "string", "$value": "Adverts.AllAdvertisements"},
           "adOverrideTDBID": {"$type": "TweakDBID", "$storage": "uint64", "$value": "0"}, "adVersion": 0, "enableOverride": 0, "format": kind, "glitchValue": 0,
           "isEnabled": 1, "isReplicable": 0, "localTransform": place(), "meshTargetBinding": {"HandleId": d.hid(), "Data": {
               "$type": "worlduiMeshTargetBinding", "bindName": cname("picture"), "enabled": 1,
               "enableMask": {"$type": "entTagMask", "excludedTags": {"$type": "redTagList", "tags": [cname("NoBinding")]},
                              "hardTags": {"$type": "redTagList", "tags": []}, "softTags": {"$type": "redTagList", "tags": []}}}},
           "name": cname("ui"), "parentTransform": None, "screenAreaMultiplier": 1, "textureMaxMipBias": 0, "textureMinMipBias": 0,
           "tintColor": {"$type": "Color", "Alpha": 0, "Blue": 0, "Green": 0, "Red": 0}, "useOnlyAttachedLights": 0})
    d.mesh("picture", ADS + fmt + ".mesh", shadows=False, appearance="default_device", scale=scale)
    # the lamp: the widget gives it the advert's colour (it has none of its own); a wide cone from 6 cm before the picture, no shadows
    c = d.light("L_Front", None, None, (0, 0.06, 0), kind="LT_Spot", color=(0, 0, 0), intensity=ADLIGHT * size[0] * size[1], radius=14.0, ev=0.0, inner=100.0, outer=168.0,
                flicker=0.0, hide=40, far=0)
    c["color"]["Alpha"] = 0
    c.update({"$type": "gameLightComponent", "autoHideRange": 0, "colliderName": cname("None"), "colliderTag": cname("None"),
              "destructionEffect": {"DepotPath": {"$type": "ResourcePath", "$storage": "uint64", "$value": "0"}, "Flags": "Soft"}, "emissiveOnly": 0,
              "genericCurveSetOverride": {"DepotPath": {"$type": "ResourcePath", "$storage": "uint64", "$value": "0"}, "Flags": "Default"}, "isDestructible": 0,
              "loopCurve": cname("None"), "loopTime": 0, "materialZone": "Zero", "meshBrokenAppearance": cname("None"), "onStrength": 1, "synchronizedLoop": 0,
              "turnOffCurve": cname("None"), "turnOffTime": 0.3, "turnOnByDefault": 1, "turnOnCurve": cname("None"), "turnOnTime": 0.3})
    return d


ADS = "base\\environment\\decoration\\advertising\\digital\\billboards\\digital_billboard_"
ADLIGHT = 60.0                             # lumens a square metre of picture
BOARDS = "indoor\\advertising\\digital\\billboards\\digital_billboard_"     # as long as the game's own, letter for letter: see own_names.py


def adverts():
    return [advert("16_9", "16_9", "Format_16x9", (6.222, 3.50)), advert("9_16", "9_16", "Format_9x16", (3.50, 6.222)),
            advert("10_33", "10_33", "Format_1x3_3", (3.50, 11.56)),
            advert("sml", "16_9", "Format_16x9", (5.06, 2.86), (round(5.06 / 6.222, 5), 1, round(2.86 / 3.50, 5)))]


FLAME, LAMPS = None, {}


def main():
    global FLAME
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--wolvenkit", required=True, help="the command that runs WolvenKit CLI")
    A = ap.parse_args()
    ids = json.load(open(os.path.join(HERE, "..", "models", "ids.json"), encoding="utf-8"))["meshes"]
    own = lambda n: "ncwe\\custom\\%s\\%s.mesh" % (ids[n], ids[n])
    FLAME = own("cp_rocket_flame")
    LAMPS.update(red=own("cp_ship_lamp_red"), white=own("cp_ship_lamp_white"))
    base = os.path.join(A.out, "crystal_palace_parts")
    if os.path.isdir(base): shutil.rmtree(base)
    wk = shlex.split(A.wolvenkit)
    for doc in [ship(), legs(), lamps(), fire(), brake(), trail(), idle(), flame(), mount_smoke()] + adverts():
        d = os.path.join(base, *(DEPOT + doc.folder).split("\\"))
        os.makedirs(d, exist_ok=True)
        j = os.path.join(d, doc.name + ".ent.json")
        with open(j, "w", encoding="utf-8") as f: json.dump(doc.json(), f, indent=1)
        r = subprocess.run(wk + ["convert", "deserialize", j, "-v", "Minimal"], capture_output=True, text=True)
        f = j[:-5]
        if not os.path.isfile(f): sys.exit("WolvenKit made no %s:\n%s%s" % (f, r.stdout, r.stderr))
        os.remove(j)
        print("%-24s %6d bytes, %d parts" % (doc.name + ".ent", os.path.getsize(f), len(doc.chunks) - 1))
    r = subprocess.run(wk + ["pack", base, "-o", A.out, "-v", "Minimal"], capture_output=True, text=True)
    a = os.path.join(A.out, "crystal_palace_parts.archive")
    if not os.path.isfile(a): sys.exit("WolvenKit made no archive:\n%s%s" % (r.stdout, r.stderr))
    print("%s %d bytes" % (a, os.path.getsize(a)))


if __name__ == "__main__":
    main()
