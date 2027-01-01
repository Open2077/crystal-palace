# build5 final step (exec'd last inside build5.py): move the whole palace out into space. Everything was built in
# the design frame (the station as first imported at x -15000 y -5000 z 3000..4678, about 4 km over the sea west of
# Morro Rock). The shift lifts it 11 km and moves it 15.5 km north: the station base sits at 14 km, the Night City
# map is 22+ km away and behind the windows. Every coordinate stays inside +-16384 m (REDengine's WorldPosition is
# fixed point, 17 fractional bits) -- the highest walkable floor is the Head Admin office at 15426.
SHIFT = (0.0, 15500.0, 11000.0)


def _shift(pos):
    pos["X"] = round(pos["X"] + SHIFT[0], 4)
    pos["Y"] = round(pos["Y"] + SHIFT[1], 4)
    pos["Z"] = round(pos["Z"] + SHIFT[2], 4)


moved = {"added": 0, "elements": 0, "collisions": 0, "elevators": 0}
for table, key in ((p.added, "added"), (p.elements, "elements"), (p.collisions, "collisions")):
    for obj in table.values():
        _shift(obj["Transform"]["Position"])
        moved[key] += 1
for lift_ in p.d["Changes"]["Elevators"].values():
    _shift(lift_["Position"])
    moved["elevators"] += 1
# r20: the Galleria Casino's project (build20_casino) moves with the palace
casino_moved = {"added": 0, "elements": 0, "collisions": 0}
_cp = globals().get("CASINO_P")
if _cp is not None:
    for table, key in ((_cp.added, "added"), (_cp.elements, "elements"), (_cp.collisions, "collisions")):
        for obj in table.values():
            _shift(obj["Transform"]["Position"])
            casino_moved[key] += 1
    for lift_ in _cp.d["Changes"]["Elevators"].values():          # r36: the Palace Core's lift (build36_core)
        _shift(lift_["Position"])
        casino_moved["elevators"] = casino_moved.get("elevators", 0) + 1
    print("shift: the casino project moved", casino_moved)
# r24: the accent lights' project (build24) too
_lp = globals().get("LIGHTS_P")
if _lp is not None:
    lights_moved = {"added": 0, "elements": 0, "collisions": 0}
    for table, key in ((_lp.added, "added"), (_lp.elements, "elements"), (_lp.collisions, "collisions")):
        for obj in table.values():
            _shift(obj["Transform"]["Position"])
            lights_moved[key] += 1
    print("shift: the lights project moved", lights_moved)
# r28: the Sky Port's project (build28) too
_sp = globals().get("SKYPORT_P")
if _sp is not None:
    skyport_moved = {"added": 0, "elements": 0, "collisions": 0}
    for table, key in ((_sp.added, "added"), (_sp.elements, "elements"), (_sp.collisions, "collisions")):
        for obj in table.values():
            _shift(obj["Transform"]["Position"])
            skyport_moved[key] += 1
    print("shift: the sky port project moved", skyport_moved)
# r29: the projects of their own (the Christmas tree, NCART) move with the palace too
_r29p = [globals().get(n_) for n_ in ("XMAS_P", "NCART_P", "THEATER_P") if globals().get(n_) is not None]   # r30: the opera
for _xp in _r29p:
    _xpm = {"added": 0, "elements": 0, "collisions": 0}
    for table, key in ((_xp.added, "added"), (_xp.elements, "elements"), (_xp.collisions, "collisions")):
        for obj in table.values():
            _shift(obj["Transform"]["Position"])
            _xpm[key] += 1
    for lift_ in _xp.d["Changes"]["Elevators"].values():
        _shift(lift_["Position"])
        _xpm["elevators"] = _xpm.get("elevators", 0) + 1         # (r36: NCART's 24 entrance lifts)
    print("shift: the %s project moved" % _xp.d.get("Name"), _xpm)
worst = 0.0
for table in (p.added, p.elements, p.collisions) + ((_cp.added, _cp.elements, _cp.collisions) if _cp is not None else ()) + \
        ((_lp.added, _lp.elements, _lp.collisions) if _lp is not None else ()) + \
        ((_sp.added, _sp.elements, _sp.collisions) if _sp is not None else ()) + \
        tuple(tb_ for _xp in _r29p for tb_ in (_xp.added, _xp.elements, _xp.collisions)):
    for obj in table.values():
        pos = obj["Transform"]["Position"]
        worst = max(worst, abs(pos["X"]), abs(pos["Y"]), abs(pos["Z"]))
print("shift", SHIFT, "moved", moved, "largest coordinate %.1f" % worst)
assert worst < 16384.0, "a node lies outside REDengine's WorldPosition range"

# hand the sector table and the travel points to the resource generator (design frame + the shift)
out_dir = os.path.dirname(os.path.abspath(dst))
# <out>.ncwe -> <out>.layout.json next to it
with open(os.path.join(out_dir, os.path.splitext(os.path.basename(dst))[0] + ".layout.json"), "w") as f_:
    _json.dump({"shift": SHIFT, "station_center_design": STATION_C, "ring_center_design": (CX, CY),
                "sectors": SECTORS, "points": NEW_POINTS, "space": SPACE_INFO,
                "grand_lift": {"x": GL_X, "y": GL_Y, "floors": [f["Height"] for f in grand["Floors"]],
                               "names": [f["Name"] for f in grand["Floors"]], "base_z": globals().get("GL_BASE_Z", D1_Z)},
                "admin_box": (AX0, AY0, ADMIN_Z, AX1, AY1, ADMIN_Z + AH), "dome": (CX, CY, ADMIN_Z, DOME_R), "cabin": CAB, "shuttle": (SX0, SY0, SZ0, SYAW),
                "north_lift": NORTH_INFO["lift"], "hotel": HOTEL_LAYOUT,
                "penthouses": globals().get("PH_LAYOUT"), "r15": globals().get("R15_LAYOUT"),
                "r16": globals().get("R16_LAYOUT"), "r17": globals().get("R17_LAYOUT"),
                "r18": globals().get("R18_LAYOUT"), "r20": globals().get("R20_LAYOUT"),
                "r21": globals().get("R21_LAYOUT"), "r22": globals().get("R22_LAYOUT"),
                "r23": globals().get("R23_LAYOUT"), "r24": globals().get("R24_LAYOUT"),
                "r25": globals().get("R25_LAYOUT"), "r26": globals().get("R26_LAYOUT"),
                "r26b": globals().get("R26B_LAYOUT"), "r27": globals().get("R27_LAYOUT"),
                "r28": globals().get("R28_LAYOUT"), "r28b": globals().get("R28B_LAYOUT"),
                "r28c": globals().get("R28C_LAYOUT"), "r29": globals().get("R29_LAYOUT"), "r30": globals().get("R30_LAYOUT"),
                "r36": globals().get("R36_LAYOUT"), "r37": globals().get("R37_LAYOUT"),
                "r372": globals().get("R372_LAYOUT"), "r373": globals().get("R373_LAYOUT"), "r374": globals().get("R374_LAYOUT"),
                "r41": globals().get("R41_LAYOUT") or {}, "r42": globals().get("R42") or {},
                "r44": globals().get("R44") or {}},
               f_, indent=1)
