#!/usr/bin/env python3
"""build45_world.py (r45): what release 45 puts into the palace's world -- and what it takes out.

    python3 build45_world.py <folder with the projects (world/)>

  consoles   issue 1, "security monitor vanta//os still not working": the five security desks carry a console of their own model now
             (models/m_vanta.py: three lit monitors with VANTA//OS on them, keyboard, mouse, mat), one piece of the world -- nothing has to be
             made by a script, nothing can stay black.
  adverts    issue 6, "add real night city billboard animated art and neon signs around the palace in perfect asthetic places".
             96 billboards were there already, in the walkways and on seven halls' walls, and all of them black: the game's mesh of a screen has
             no picture of its own, a widget of its entity draws that. 32 carry an Orbital Air panel and stay; 64 are taken out. In their places,
             and on the big walls that were bare, now hang 125 of the city's own animated billboards (117 in cases, 8 back to back over the halls'
             middle; ../entities/make_parts.py, cases models/m_adframes.py), and 22 of its neon signs in the halls where one eats, drinks and
             plays. data/r45_adverts.json says where: every one was laid against the palace's own geometry -- it cuts nothing, nothing stands
             before it -- and left out where a quiet place wants none (the Terrarium, the Snow Realm, the penthouses, the opera, the cinema).
  carriers   a model that only a script or an entity file uses has to be in one package all the same: each lies once, a hundredth of its size,
             inside a pool table (the plates and the reels of the gaming tables, the rocket's lamps).

Idempotent: everything has an id of its own made from its name and place. After a change of the data: begin with the projects of release 44
again (a thing that was moved would stay at its old place beside the new one)."""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
from ncwe_builder import fnv1a64  # noqa: E402

DATA = json.load(open(os.path.join(HERE, "data", "r45_adverts.json"), encoding="utf-8"))
IDS = json.load(open(os.path.join(HERE, "models", "ids.json"), encoding="utf-8"))["meshes"]
DEAD = "billboard_frame_a_screen_a.mesh"
# (the game's names: the editor knows no others. entities/own_names.py puts ours into the exported package: the same pictures, lit for indoors)
ADS = {f: "base\\gameplay\\devices\\advertising\\digital\\billboards\\digital_billboard_%s.ent" % n for f, n in (("16_9", "16_9"), ("9_16", "9_16"), ("10_33", "10_33"), ("16_9s", "4_3"))}
HEIGHT = {"9_16": 6.222, "16_9": 3.50, "10_33": 11.56, "16_9s": 2.86}
WIDTH = {"9_16": 3.50, "16_9": 6.222, "10_33": 3.50, "16_9s": 5.06}
# the security stations (resources/open77_vantaos/shared/config.lua): x, y, floor, which way their person looks at the desk from
CONSOLES = [("palace_security_1", -15008.073, 10482.0, 14908.002, 270.0), ("palace_monitoring_2", -15010.937, 10508.856, 15451.002, 231.0),
            ("palace_monitoring_3", -15012.539, 10506.389, 15451.002, 243.0), ("palace_monitoring_4", -15013.594, 10503.642, 15451.002, 255.0),
            ("palace_monitoring_5", -15014.054, 10500.737, 15451.002, 267.0)]
OFF = {"Type": "None", "AutohideScale": 255}         # nothing of this hides what is behind it (holes in the picture: releases 36 and 44)
# inside the pool tables' bodies (where the balls and the cues already lie)
POCKETS = [(-15257.8479, 10375.6851), (-15257.149, 10374.2458)]


def oid(kind, *key):
    return kind + ":" + hashlib.md5(("r45 " + " ".join(str(k) for k in key)).encode()).hexdigest()


def custom(key):
    i = IDS[key]
    return "ncwe\\custom\\%s\\%s.mesh" % (i, i)


def transform(x, y, z, q, scale=(1.0, 1.0, 1.0)):
    return {"Position": {"X": round(x, 4), "Y": round(y, 4), "Z": round(z, 4)}, "Rotation": {"IsIdentity": False, **{k: round(float(v), 7) for k, v in zip("XYZW", q)}},
            "Scale": {k: round(float(v), 5) for k, v in zip("XYZ", scale)}}


def yaw(a):
    return (0.0, 0.0, math.sin(math.radians(a) / 2), math.cos(math.radians(a) / 2))


def mesh(key, name, path, where, app="default", **more):
    i = oid("a", key)
    return i, {"Id": i, "Name": name, "Mesh": {"Hash": fnv1a64(path), "Path": path, "Appearance": app}, "Transform": where, "NodeReference": "", "Replaces": [], "Materials": [], "Occluder": dict(OFF), **more}


def entity(key, name, path, where, app="default"):
    i = oid("e", key)
    one = {"X": 1, "Y": 1, "Z": 1}
    return i, {"Id": i, "Name": name, "Properties": {
        "Kind": 6, "LightType": 0, "Color": dict(one), "Temperature": -1, "Intensity": 100, "Radius": 6, "InnerAngle": 30, "OuterAngle": 45, "Shadows": False, "Resource": path,
        "Appearance": app, "Door": None, "Alpha": 1, "OccluderType": "Default", "AutohideScale": 255, "Audio": None, "SoundEvent": "", "Interior": None, "Zone": None,
        "Interaction": None, "Workspot": None, "Npc": None, "Community": None, "CrowdExclusion": None, "Probe": None, "ResourceExtension": ".ent", "DisplayColor": dict(one)},
        "Transform": where, "NodeReference": "", "Replaces": []}


def turned(q):
    """the same place, looking the other way"""
    x, y, z, w = q
    return (y, -x, w, -z)                                # (q times half a turn about z)


def along(q, v):
    """v in the thing's own axes, in the world's"""
    x, y, z, w = q
    u = (y * v[2] - z * v[1] + w * v[0], z * v[0] - x * v[2] + w * v[1], x * v[1] - y * v[0] + w * v[2])
    return tuple(v[i] + 2 * c for i, c in enumerate((y * u[2] - z * u[1], z * u[0] - x * u[2], x * u[1] - y * u[0])))


def consoles(main):
    A = main["Added"]
    for n, x, y, z, a in CONSOLES:
        i, o = mesh("console " + n, "security console " + n, custom("cp_vanta_desk"), transform(x, y, z, yaw(a)))
        A[i] = o
    return len(CONSOLES)


def adverts(projects, lights):
    gone = 0
    dead = [tuple(p) for p in DATA["gone"]]
    for C in projects.values():
        for i in [i for i, o in C["Added"].items() if o["Mesh"]["Path"].endswith(DEAD)]:
            p = C["Added"][i]["Transform"]["Position"]
            if any(abs(p["X"] - q[0]) + abs(p["Y"] - q[1]) + abs(p["Z"] - q[2]) < 0.05 for q in dead):
                del C["Added"][i]
                gone += 1
    A, E = lights["Added"], lights["Elements"]
    n = dict(case=0, twin=0, neon=0, pictures=0)
    for r in DATA["up"]:
        at, q, k = (r["x"], r["y"], r["z"]), r["q"], r["k"]
        n[k] += 1
        key = "%s %s %.2f %.2f %.2f" % (k, r["n"], *at)
        put = lambda t: t[1] and t[0] and (A if t[0][0] == "a" else E).__setitem__(*t)
        if k == "neon":
            s = r.get("s", 1)
            put(mesh(key, r["n"], r["p"], transform(*at, q, (s, s, s)), r["a"]))
            continue
        f = r["f"]
        if k == "case":
            put(mesh(key, r["n"] + " case", custom("cp_ad_frame_" + f), transform(*at, q)))
            put(entity(key + " picture", r["n"], ADS[f], transform(*at, q)))
            n["pictures"] += 1
            continue
        put(mesh(key, r["n"] + " case", custom("cp_ad_twin_" + f), transform(*at, q)))
        for s, name in ((1, "a"), (-1, "b")):
            d = along(q, (0.0, 0.121 * s, 0.0))
            put(entity("%s picture %s" % (key, name), "%s %s" % (r["n"], name), ADS[f], transform(at[0] + d[0], at[1] + d[1], at[2] + d[2], q if s > 0 else turned(q))))
            n["pictures"] += 1
        for s, length in zip((-1, 1), r["rod"]):
            d = along(q, (s * 0.36 * WIDTH[f], 0.0, 0.0))
            put(mesh("%s rod %d" % (key, s), r["n"] + " rod", custom("cp_ad_rod"), transform(at[0] + d[0], at[1] + d[1], at[2] + HEIGHT[f] / 2 + 0.14 + length, (0, 0, 0, 1), (1, 1, length))))
    return gone, n


def carriers(casino):
    """every model of this release that no project shows"""
    A = casino["Added"]
    mine = [k for k in IDS if k.startswith(("cp_plate_", "cp_aim_", "cp_hand_ring", "cp_reel_", "cp_reels_", "cp_ship_lamp_"))]
    (x0, y0), (x1, y1) = POCKETS
    for j, k in enumerate(mine):
        t, layer = (j % 20) / 19.0, j // 20
        i, o = mesh("carrier " + k, "games props pack " + k[3:], custom(k), transform(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 15116.36 + 0.02 * layer, (0, 0, 0, 1), (0.01,) * 3))
        A[i] = o
    return len(mine)


def main():
    folder = sys.argv[1]
    names = ["crystal_palace"] + ["crystal_palace_" + n for n in ("casino", "lights", "ncart", "skyport", "theater", "xmas")]
    docs = {n: json.loads(open(os.path.join(folder, n + ".ncwe"), "rb").read().decode("utf-8-sig")) for n in names}
    C = {n: d["Changes"] for n, d in docs.items()}
    print("consoles   ", consoles(C["crystal_palace"]))
    gone, n = adverts(C, C["crystal_palace_lights"])
    print("adverts     %d dead frames taken out; %d cases, %d hanging pairs, %d pictures, %d neon signs" % (gone, n["case"], n["twin"], n["pictures"], n["neon"]))
    print("carriers   ", carriers(C["crystal_palace_casino"]))
    for name, d in docs.items():
        b = json.dumps(d, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        p = os.path.join(folder, name + ".ncwe")
        if b != open(p, "rb").read():
            assert len(b) < 64 * 1024 * 1024, (name, len(b))
            open(p, "wb").write(b)
            print("%-24s %d bytes, %d things, %d elements" % (name, len(b), len(d["Changes"]["Added"]), len(d["Changes"]["Elements"])))


if __name__ == "__main__":
    main()
