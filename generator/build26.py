# build26 (kit r26; exec'd by build5.py after build25.py, before the shift -- design frame): THE CORPORATIONS THAT MADE
# THE PALACE, ON THE SKY DECK.
#
# The owner (2026-11-18): "add esa logos for european space agency and arasaka and militech logos around the skydeck to
# show the corp part of making the palace" -- the ESA as a name sign in the station's own letters (his choice), not a
# copy of the agency's emblem.
#
# The Sky Deck's middle is the lift core: the Grand Lift's shaft (x -15000.01..-14992.99, y -5003.51..-4997.28) and the
# North Lift's beside it (x -15007.01..-14999.99, y -5002.22..-4995.99), both walled with Arasaka panels to the deck's
# glass roof (its collar at 4422.98). The corporations go round it (faces bare: rays and object lists in NCWE Studio):
#   1. ARASAKA -- over the GRAND LIFT portal on the Grand Lift's south face, straight ahead of the arrivals coming in
#      through the round door (the gate is 18 m south, on the same line; the Moon and Mars holograms stand either side
#      of the way and leave it clear -- QA from the gate: on the North Lift's face beside it the Moon hid the name): the
#      corporation's own sign (corporation_d_arasaka: the emblem over the name), lit red, 4.3 x 2.3 m;
#   2. EUROPEAN SPACE AGENCY -- the Grand Lift's east face, over the deck's east half: "ESA" in the station's Konpeki
#      letters, 1.7 m tall, and EUROPEAN SPACE AGENCY under it, both in neon blue;
#   3. MILITECH -- the Grand Lift's north face, over the deck's north half and the North Lift's door: Militech's emblem
#      and name (the VR tutorial's logo, q000_vr_tutorial_logo_militech), 3.8 x 3.9 m.
# Each sits on its face (its back 2-5 mm off the panel), clear of the floor by more than a head (its foot 1.9 m up or
# more), of the roof collar by 0.4 m and of its face's edges, with a light in front of it.
import math as _m26

R26_LAYOUT = {}
R26_START = {"meshes": len(p.added), "elements": len(p.elements), "collisions": len(p.collisions)}


def _log26(msg):
    print("build26: " + msg)


def _pos26(o):
    q = o["Transform"]["Position"]
    return (q["X"], q["Y"], q["Z"])


def _yaw26(o):
    q = o["Transform"]["Rotation"]
    return _m26.degrees(2.0 * _m26.atan2(q.get("Z", 0.0), q.get("W", 1.0)))


def _face26(name, pos, yaw):
    """the lift core's wall panel `name` at the deck's level, where build7 put it (pos, yaw): it must be there"""
    hits = [k for k, o in p.added.items() if o.get("Name") == name and
            all(abs(a - b) < 0.01 for a, b in zip(_pos26(o), pos)) and abs(((_yaw26(o) - yaw + 180.0) % 360.0) - 180.0) < 0.5]
    assert len(hits) == 1, ("the lift core's panel", name, pos, yaw, len(hits))
    return hits[0]


COLLAR26 = DECK_Z + 6.98              # the deck roof's collar round the lift core (4422.98)
GL_SFACE_Y26 = -5003.509              # the Grand Lift's south face (its front panels y -5003.509..-5003.308)
GL_FACE_X26 = -14992.991              # the Grand Lift's east face (its panel x -14993.192..-14992.991)
GL_NFACE_Y26 = -4997.281              # the Grand Lift's north face (its panel y -4997.482..-4997.281)
PORTAL_TOP26 = DECK_Z + 4.0           # the GRAND LIFT portal's lintel: z 4418.8..4420.0, 0.45 m out from the face
_face26("Grand Lift shaft front", (-14997.693, -5003.308, DECK_Z + 2.58), 180.0)
_face26("Grand Lift shaft side", (-14993.192, -5003.51, DECK_Z - 0.018), -90.0)
_face26("Grand Lift shaft back", (-14992.99, -4997.482, DECK_Z - 0.018), 0.0)
_lint26 = [o for o in p.added.values() if o.get("Name") == "Grand Lift portal lintel" and abs(_pos26(o)[1] - (-5003.758)) < 0.01
           and abs(_pos26(o)[2] - (DECK_Z + 2.8)) < 0.01]
assert len(_lint26) == 1, ("the GRAND LIFT portal's lintel", len(_lint26))

p.folder("CP Sky Deck corporations (r26)", "#E2222E")
LOGOS26 = []

# ---------------------------------------------------------------- 1. Arasaka, over the GRAND LIFT, facing the arrivals
ARASAKA26 = "base\\environment\\decoration\\advertising\\signage\\corporation\\corporation_d_arasaka.mesh"
ARASAKA_DIM26 = {"x": (-39.443, 39.443), "y": (-0.007, 1.578), "z": (-20.592, 20.592)}    # its face +y
AR_S26 = 0.055                        # 4.34 x 2.27 m, 0.09 m deep
AR_X26, AR_Z26 = -14996.5, DECK_Z + 5.44
AR_Y26 = GL_SFACE_Y26 + ARASAKA_DIM26["y"][0] * AR_S26 - 0.002    # yaw 180: its back (local y -0.007) 2 mm off the panel
_k = p.mesh(ARASAKA26, (AR_X26, AR_Y26, AR_Z26), yaw=180.0, scale=AR_S26, app="emissive_red", name="Arasaka sign (Sky Deck)")
p.light((AR_X26, GL_SFACE_Y26 - 2.6, DECK_Z + 6.0), 450, 6, color=(1.0, 0.28, 0.25), name="Arasaka sign light")
LOGOS26.append({"corp": "Arasaka", "id": _k, "asset": ARASAKA26, "app": "emissive_red", "face": "Grand Lift south",
                "plane": GL_SFACE_Y26, "axis": "y", "facing": -1, "x": AR_X26, "y": round(AR_Y26, 4), "z": AR_Z26,
                "yaw": 180.0, "scale": AR_S26,
                "w": round((ARASAKA_DIM26["x"][1] - ARASAKA_DIM26["x"][0]) * AR_S26, 3),
                "h": round((ARASAKA_DIM26["z"][1] - ARASAKA_DIM26["z"][0]) * AR_S26, 3),
                "bottom": round(AR_Z26 + ARASAKA_DIM26["z"][0] * AR_S26, 3), "top": round(AR_Z26 + ARASAKA_DIM26["z"][1] * AR_S26, 3),
                "span": (round(AR_X26 + ARASAKA_DIM26["x"][0] * AR_S26, 3), round(AR_X26 + ARASAKA_DIM26["x"][1] * AR_S26, 3)),
                "face_span": (-15000.01, -14992.99)})
assert LOGOS26[-1]["bottom"] >= PORTAL_TOP26 + 0.25, ("over the portal's lintel", LOGOS26[-1]["bottom"])

# ---------------------------------------------------------------- 2. the European Space Agency, over the deck's east
ESA_X26 = GL_FACE_X26 + 0.005         # the letters' backs (local y 0) 5 mm off the panel, facing +x (yaw -90)
ESA_Y26 = -5000.395
ESA_S26, ESA_Z26 = 7.0, DECK_Z + 2.95                 # "ESA": 1.71 m tall, 4.8 m wide, its foot 2.95 m up
NAME_S26, NAME_Z26 = 1.15, DECK_Z + 2.35              # EUROPEAN SPACE AGENCY: 0.28 m tall, 5.76 m wide, under it
_n0 = len(p.added)
plate_text("ESA", ESA_X26, ESA_Y26, ESA_Z26, -90.0, scale=ESA_S26, app="neon_blue", name="ESA sign")
plate_text("EUROPEAN SPACE AGENCY", ESA_X26, ESA_Y26, NAME_Z26, -90.0, scale=NAME_S26, app="neon_blue",
           name="European Space Agency sign")
_letters26 = list(p.added.keys())[_n0:]
p.light((GL_FACE_X26 + 2.3, ESA_Y26, DECK_Z + 4.4), 500, 6, color=(0.45, 0.75, 1.0), name="ESA sign light")
_half26 = (0.24 * NAME_S26 * 20 + 0.21 * NAME_S26) / 2.0
LOGOS26.append({"corp": "European Space Agency", "ids": _letters26, "face": "Grand Lift east", "plane": GL_FACE_X26,
                "axis": "x", "facing": 1, "x": ESA_X26, "y": ESA_Y26, "yaw": -90.0, "app": "neon_blue",
                "lines": [{"text": "ESA", "scale": ESA_S26, "z": ESA_Z26},
                          {"text": "EUROPEAN SPACE AGENCY", "scale": NAME_S26, "z": NAME_Z26}],
                "bottom": NAME_Z26, "top": round(ESA_Z26 + 0.244 * ESA_S26, 3),
                "span": (round(ESA_Y26 - _half26, 3), round(ESA_Y26 + _half26, 3)), "face_span": (-5003.51, -4997.28)})

# ---------------------------------------------------------------- 3. Militech, over the deck's north
MILITECH26 = "base\\environment\\decoration\\unique\\quest\\q000\\q000_vr_tutorial\\q000_vr_tutorial_logo_militech.mesh"
MILITECH_DIM26 = {"x": (-0.97, 0.97), "y": (-0.04, 0.04), "z": (-1.0, 1.0)}             # its face +y
ML_S26 = 1.95                         # 3.78 x 3.9 m, 0.16 m deep: its top 0.35 m under the glass roof's beam that runs
ML_X26, ML_Z26 = -14996.5, DECK_Z + 3.85                         # 0.25 m in front of this face (QA in Studio: it hid the top)
ML_Y26 = GL_NFACE_Y26 - MILITECH_DIM26["y"][0] * ML_S26 + 0.003   # yaw 0: its back (local y -0.04) 3 mm off the panel
_k = p.mesh(MILITECH26, (ML_X26, ML_Y26, ML_Z26), yaw=0.0, scale=ML_S26, name="Militech sign (Sky Deck)")
p.light((ML_X26, GL_NFACE_Y26 + 2.4, DECK_Z + 4.9), 500, 6, temp=6500, name="Militech sign light")
LOGOS26.append({"corp": "Militech", "id": _k, "asset": MILITECH26, "app": "default", "face": "Grand Lift north",
                "plane": GL_NFACE_Y26, "axis": "y", "facing": 1, "x": ML_X26, "y": round(ML_Y26, 4), "z": ML_Z26,
                "yaw": 0.0, "scale": ML_S26,
                "w": round((MILITECH_DIM26["x"][1] - MILITECH_DIM26["x"][0]) * ML_S26, 3),
                "h": round((MILITECH_DIM26["z"][1] - MILITECH_DIM26["z"][0]) * ML_S26, 3),
                "bottom": round(ML_Z26 + MILITECH_DIM26["z"][0] * ML_S26, 3), "top": round(ML_Z26 + MILITECH_DIM26["z"][1] * ML_S26, 3),
                "span": (round(ML_X26 + MILITECH_DIM26["x"][0] * ML_S26, 3), round(ML_X26 + MILITECH_DIM26["x"][1] * ML_S26, 3)),
                "face_span": (-15000.01, -14992.99)})

# the deck's glass roof beams run along x every 6.29 m (z 4422.15..4422.75, 0.36 m deep): one passes 0.25 m in front
# of the Grand Lift's north face -- a sign's top keeps 0.3 m under any beam within a metre in front of its face
BEAMS26 = []
for _o in p.added.values():
    if _o.get("Name") == "sky deck glass roof beam":
        _q = _pos26(_o)
        BEAMS26.append({"y": _q[1], "bottom": _q[2] - 0.30, "x0": _q[0], "x1": _q[0] + 44.0})
assert len(BEAMS26) == 8, ("the deck's glass roof beams", len(BEAMS26))
for _l in LOGOS26:
    assert _l["top"] <= COLLAR26 - 0.4, ("under the roof collar", _l["corp"], _l["top"])
    if _l["axis"] == "y":
        for _b in BEAMS26:
            _ahead = (_b["y"] - _l["plane"]) * _l["facing"]          # how far in front of the face the beam's middle runs
            if -0.2 < _ahead < 1.0:
                assert _l["top"] <= _b["bottom"] - 0.3, ("under the roof beam in front", _l["corp"], _l["top"], _b)
    assert _l["bottom"] >= DECK_Z + 1.9, ("over the heads", _l["corp"], _l["bottom"])
    assert _l["face_span"][0] + 0.2 <= _l["span"][0] and _l["span"][1] <= _l["face_span"][1] - 0.2, ("on its face", _l["corp"], _l["span"])
R26_LAYOUT["logos"] = LOGOS26
R26_LAYOUT["collar"] = COLLAR26
R26_LAYOUT["counts"] = {"meshes": len(p.added) - R26_START["meshes"], "elements": len(p.elements) - R26_START["elements"],
                        "collisions": len(p.collisions) - R26_START["collisions"]}
_log26("the corporations on the Sky Deck: %s; %+d meshes, %+d lights" % (
    "; ".join("%s on the %s face (%s..%s m up)" % (l["corp"], l["face"], round(l["bottom"] - DECK_Z, 2), round(l["top"] - DECK_Z, 2))
              for l in LOGOS26), R26_LAYOUT["counts"]["meshes"], R26_LAYOUT["counts"]["elements"]))
