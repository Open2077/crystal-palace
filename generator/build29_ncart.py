# build29_ncart (r29; exec'd by build5.py after build29_pool.py, before the shift -- design frame): NCART, THE PALACE
# LINE -- a hidden rail loop under the Galleria Casino.
#
# The owner (2026-11-27): "figure out ways we can add ncart rail and full train and working rail system and build it in
# the empty spots of the casino to help players navigate around hide it under things and in things build a ncart
# entrance etc make sure it stays hiden tho and not easily visible". Answer: seated rides + a moving train.
#
# Where (survey 2026-11-27, rays in NCWE Studio): under the casino's floor (4116) the station's hull leaves a void 17..21 m
# tall all round the ring; its floor is a trench whose bottom runs at r ~280 (4094.0..4095.0 all round), rising to
# ~4096..4097 at r 268 and 4095.6..4100 at r 290. The casino's floor, walls and glass are one-sided from below and
# behind: from the casino nothing below the floor or behind the walls shows. So:
#   * the line: a loop of the game's NCART troughs (railtrack_a_trough: a concrete channel with the guide beam) round
#     r 280 on the trench's floor -- a closed polyline of ~15 m chords, straight through each station;
#   * six stations, each a straight 90 m chord: a 60 m platform on the inner side (the game's metro station kit: tiles,
#     a yellow edge line, walls, a lit ceiling), tunnel mouths at both ends with 9 m of tunnel beyond, NCART signs, a
#     route map, timetables, benches, a vending machine, a lift lobby behind the back wall (turnstiles, the lift doors);
#   * the entrances: in the casino, an unmarked staff door in a bay of the outer wall (a small NCART plate over it)
#     near each station -- E there takes the lift down to the platform (a fade: the lift ride), and the lobby's lift
#     doors take you back up;
#   * the trains: three trains (two of the city's yellow NCART units coupled) run the loop on the server's clock
#     (shared/ncart.lua), stopping at every station; each game shows the ones near the player (client/ncart.lua);
#   * the ride: E on the platform while a train stands there picks a station; you sit in a car (a hidden car in its
#     own dark tunnel at the loop's inside -- the shuttle's method) while that train runs there, then step out of it
#     onto that station's platform.
# A project of its own: crystal_palace_ncart. Deterministic.
import math as _mN

import math as _mN

# ---- the lines: each a closed loop round the palace's axis in a void under a floor (surveyed with rays in NCWE
# Studio, 2026-11-27: under the Galleria Casino 4094..4116 at r 280; under ring L the hull's bottom 4025.57 flat from r
# 385 (its inner wall) to 416, rising to 4032 at r 424.5, the floor 4042.02; under ring U the same, 4173.96 .. 4192.0,
# the spoke walkways' undersides 4187.97 at +/-90; under the penthouses 3887..3892 at r 235..250, 3896..3902 at r 265,
# the floor 3916/3918, the cinema's 3911 at -105..-75). Each line's deck (the troughs' top) sets its heights.
NC_LINE_SPECS = [
    {"id": "PL", "name": "Palace Line", "where": "under the Galleria Casino", "r": 280.0, "deck": 4098.25, "trains": 3,
     "color": "#E8B04A", "stations": [("NC1", "Casino East", -66.0), ("NC2", "Table Games", -12.0),
                                     ("NC3", "Starlight Lounge", 42.0), ("NC4", "Cashier", 96.0),
                                     ("NC5", "Champagne Bar", 172.5), ("NC6", "Casino West", 240.0)],
     "entrance": {"kind": "casino"}},
    {"id": "RL", "name": "Ring Line", "where": "under ring L (the casino ring)", "r": 415.0, "deck": 4030.5, "trains": 4,
     "color": "#4AB0E8", "stations": [("NC7", "Nightclub", -140.0), ("NC8", "Arrivals Hall", -90.0),
                                     ("NC9", "Sky Lounge", -40.0), ("NC10", "Snow Realm", 10.0),
                                     ("NC11", "Arms Market", 67.0), ("NC12", "Food Hall", 112.0),
                                     ("NC13", "Palace Core", 156.0)],
     "entrance": {"kind": "wall", "r_face": 436.97, "floor": ZL + 0.02, "room": -1, "wall": "outer wall"}},
    {"id": "RS", "name": "Resort Line", "where": "under ring U (the resort ring)", "r": 415.0, "deck": 4179.0, "trains": 4,
     "color": "#6BD36B", "stations": [("NC14", "Hotel Suites", -133.0), ("NC15", "Resort Lobby", -90.0),
                                     ("NC16", "Pool Deck", -40.0), ("NC17", "Grand Hotel East", 20.0),
                                     ("NC18", "Grand Hotel Lobby", 90.0), ("NC19", "Grand Hotel West", 150.0)],
     "entrance": {"kind": "wall", "r_face": 436.97, "floor": ZU + 1.5, "room": -1, "wall": "outer wall"},
     # the hotel wings' outer wall is the rooms': their stations' doors stand in the corridor, on the outer rooms' fronts
     # (rays: the corridor r 421.0 .. 425.0), clear of the rooms' doors
     "entrance_by_station": {s_: {"kind": "wall", "r_face": 424.995, "floor": ZU + 1.5, "room": -1, "wall": "front wall", "bay": 0.1}
                             for s_ in ("NC17", "NC19")}},
    {"id": "PH", "name": "Penthouse Line", "where": "under the penthouses", "r": 245.0, "deck": 3898.0, "trains": 3,
     "color": "#D36BD3", "stations": [("NC20", "Penthouses South-East", -60.0), ("NC21", "Penthouses East", 10.0),
                                     ("NC22", "Penthouse Lobby", 90.0), ("NC23", "Penthouses West", 160.0),
                                     ("NC24", "Penthouses South-West", 220.0)],
     "entrance": {"kind": "wall", "r_face": 229.99, "floor": 3918.0, "room": -1, "wall": "front wall", "within": (-75.0, 255.0)}},
]
# a line's heights from its deck: the trains' pivot 0.58 over it (the underframe 3 cm over the deck), the platform at
# the trains' floor, the station's ceiling 5.7 m over the platform, the tunnels' roof over the mouths' arches
D_TRAIN, D_PLAT_T = 0.58, 0.10


def line_z(deck):
    z = {"deck": deck, "trough": deck - 1.525, "train": deck + D_TRAIN}
    z["train_top"] = z["train"] + 3.85
    z["plat"] = z["train"] + D_PLAT_T
    z["ceil"] = z["plat"] + 5.7
    z["tun_roof"] = z["trough"] - 1.6 + NC_MOUTH_UP + 7.05
    assert z["plat"] - 0.2 > z["deck"] and z["ceil"] - z["train_top"] > 1.5, "the platform over the deck, the ceiling over the trains"
    assert z["trough"] - 1.6 + NC_MOUTH_UP + 6.91 - 1.0 > z["train"] + 3.0 + 0.05, "the trains clear the mouths' arches"
    return z


NC_EDGE_MAX = 15.0                        # the polyline's chords between stations
NC_ST_LEN = 90.0                          # a station's straight chord (15 m troughs x 6)
NC_BOX = 36.0                             # the station's box: +/- 36 m along its chord from the middle
NC_PLAT_HALF = 30.0                       # the platform: +/- 30 m
NC_PLAT_T0 = 2.45                         # across: its edge 2.45 m in from the track's centre (the trains'
                                          # sides overhang it a little above the floor, as at a real platform)
NC_BACK_T = 8.5                           # the back wall's face
NC_OUT_T = -3.6                           # the wall behind the track
NC_LOBBY = (-6.0, 0.0, 8.7, 12.5)         # the lift lobby behind the back wall: s0, s1, t0, t1 (one 6 m wall bay)
NC_RIDE_TH, NC_RIDE_R = 135.0, 267.5      # the hidden car: inside the Palace Line's loop, between Cashier and Champagne Bar
NC_MOUTH_UP = 1.0                         # the tunnel mouths stand this much over the kit's foot (rays 2026-11-27: the
                                          # arch's crown 6.91 m over its foot, 5.77 at 2.7 m out): a train clears it by
                                          # 0.35 m over its fins and 0.1 m at its shoulders
NC_STUB = 9.0                             # the tunnel beyond each mouth (the station's chord runs straight to +/-45 m)
NC_DOORWAY = (-5.4, -3.6)                 # the doorway in the back wall to the lobby (the door piece's opening, rays)
NC_LOBBY_POINT = (-4.5, 9.2)              # in the lobby, in front of the turnstiles: E there takes the lift up, and
                                          # the lift down sets you there (facing the platform)
NC_EDGE_LINE = (0.45, 0.14)               # the yellow line along the platform's edge: in from the edge, wide
NC_FLOOR_SLOTS = (0.6135, 4.3635)         # the kit's floor tile has two 1 m slots across it (rays: 0.625..1.625 and
                                          # 4.375..5.375 m along it, through to the slab): the kit's covers fill them,
                                          # their tops flush with the floor
NC_BENCHES = (-24.0, -14.0, 8.0, 18.0)    # bench pairs along the back wall (their middles)
NC_TIMETABLES = (-19.0, 13.0)
NC_MAP_S = -9.0
NC_VEND_S = 25.5
TROUGH = B + "architecture\\common\\railtrack\\railtrack_a_trough_single_w600_l1500_h300_straight_a.mesh"
PLATFORM_BODY = B + "architecture\\common\\railtrack\\railtrack_a_platform_surface_w600_l3000_h100_flat_a.mesh"
MK = B + "architecture\\common\\station_metro\\station_metro_a_%s.mesh"
CAR_BODY = "base\\open_world\\metro\\ue_metro\\entities\\meshes\\metro_train_body.mesh"   # the ride's car (its inside)
TRAIN_PARTS = ["base\\vehicles\\special\\public_train\\entities\\meshes\\public_train_a%s.mesh" % k_
               for k_ in ("_back", "", "_front")]         # the trains seen from the platforms (the city's NCART)
CAR_PARTS = ["base\\open_world\\metro\\ue_metro\\entities\\meshes\\metro_train_%s.mesh" % k_
             for k_ in ("windows", "lights", "screens", "doors_b", "doors_fr")]
NC_DOOR = B + "decoration\\doors\\unique\\space_shuttle_single_sliding_door\\space_shuttle_single_sliding_door_a.mesh"
NC_SIGN = B + "decoration\\advertising\\signage\\public_transport_signage\\public_transport_signage_b_ncart.mesh"
NC_LINES = "base\\prefabs\\environment\\decoration\\unique\\metro\\metro_ncart_lines_device_long.mesh"
NC_TIMETABLE = "base\\gameplay\\devices\\traffic\\ncart_timetables\\ncart_timetable_1.ent"
NC_MAP = "base\\open_world\\metro\\ue_metro\\entities\\ue_station_metro_map.ent"
NC_GATE = "base\\open_world\\metro\\ue_metro\\entities\\ue_metro_security_gate.ent"
NC_BENCH = B + "decoration\\furniture\\outdoor\\outdoor_bench\\outdoor_bench_a.mesh"     # its seat faces local +y
NC_LINE_DECAL = "base\\surfaces\\textures\\decals\\road_markings\\materials\\road_markings_yellow.mi"
# the pieces' boxes in their own frames (NCWE asset_info, 2026-11-27): x0, x1, y0, y1, z0, z1. The kit's walls are
# one face, on their local +y side (seen in Studio: from behind they are not drawn) -- turned to face the room.
KIT = {
    "floor_l600_a": (-6.0, 0.0, -6.0, 0.0, 0.0, 0.2), "ceiling_l600_b": (-6.0, 0.0, -6.0, 0.0, -0.3, 0.0),
    "wall_l600_h800_a": (-6.0, 0.0, 0.0, 0.2, 0.0, 7.8), "wall_l300_a": (-3.0, 0.0, 0.0, 0.2, 0.0, 3.8),
    "wall_door_single_l300_a": (-3.0, 0.0, 0.0, 0.2, 0.0, 3.8),
    "floor_shield_closed_l600_a": (-1.023, 0.0, 0.003, 6.003, -0.22, -0.08),
    "wall_hole_h800_l600_a": (-6.0, 0.0, 0.0, 0.2, 0.0, 8.0),
}
NCART_LOG = []


def _logN(msg):
    NCART_LOG.append(msg)
    print("build29: ncart: " + msg)


def _unitN(v):
    L_ = _mN.hypot(v[0], v[1])
    return (v[0] / L_, v[1] / L_)


def heading_of(v):
    """The game's heading for facing along v (0 = +Y, counter-clockwise): teleports, seats, plate_text's yaw."""
    return _mN.degrees(_mN.atan2(-v[0], v[1])) % 360.0


# ---- the project
_ncart_path = os.path.join(os.path.dirname(os.path.abspath(dst)), os.path.splitext(os.path.basename(dst))[0] + "_ncart.ncwe")
_skelN = {"SchemaVersion": 1, "Id": "29d5b2e1-6f4c-4a9d-8e32-3a7c0d1f2b29", "Name": "Crystal Palace - NCART",
          "ArchiveProfile": p.d.get("ArchiveProfile", "vanilla-content-v1"), "Sources": {},
          "Changes": {"Modified": {}, "Added": {}, "Roads": {}, "Elements": {}, "Collisions": {},
                      "Outliner": {"Folders": {}, "Entries": {}}, "Traffic": {}, "CrowdProfiles": {}, "Elevators": {},
                      "Terrain": {}, "Materials": {}, "Notes": {}, "NavZones": {}, "NavTiles": {}}}
with open(_ncart_path, "w") as _fN:
    _j29.dump(_skelN, _fN)
NCART_P = Project(_ncart_path)
_MAINN = p
p = NCART_P                        # plate_text and the helpers place into p




def trough_chord(a, b, z, name="ncart trough"):
    """A run of 15 m troughs from a to b (design xy) at z (their origin): the channel's local -y along a->b, scaled to fit."""
    L_ = _mN.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(_mN.ceil(L_ / 15.0 - 1e-6)))
    d = _unitN((b[0] - a[0], b[1] - a[1]))
    yaw = _mN.degrees(_mN.atan2(d[0], -d[1]))
    for k in range(n):
        o = (a[0] + d[0] * L_ * k / n, a[1] + d[1] * L_ * k / n)
        p.mesh(TROUGH, (o[0], o[1], z), yaw=yaw, scale=(1.0, L_ / n / 15.0, 1.0), name=name)
    return n


# ---- the frames: a chord's own (s along it, the trains' way; t across, inwards)
class _FrN:
    """A chord's frame: O at s = t = 0, U along the chord (the trains' way), N inwards (to the station's axis)."""

    def __init__(self, a, b, mid=False):
        self.a, self.b = a, b
        self.L = _mN.hypot(b[0] - a[0], b[1] - a[1])
        self.O = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0) if mid else a
        self.U = _unitN((b[0] - a[0], b[1] - a[1]))
        self.N = (-self.U[1], self.U[0])
        assert (self.N[0] * (CX - self.O[0]) + self.N[1] * (CY - self.O[1])) > 0, "N points to the axis"
        self.yaw = _mN.degrees(_mN.atan2(self.U[1], self.U[0]))        # a piece's local +x along U at yaw 0 here

    def lid(self, s0, s1, t0, t1, z, name):
        """A dark lid over the kit's slatted ceilings (nothing above shows through the slats): the Arasaka floor tile
        turned over (its face down at z), in runs of at most 6 m."""
        n = max(1, int(_mN.ceil((s1 - s0) / 6.0 - 1e-6)))
        w = (s1 - s0) / n
        for k in range(n):
            x, y = self.xy(s0 + w * (k + 1), t0)
            p.mesh(A["AR_FLOOR"]["path"], (x, y, z + 0.003), yaw=self.yaw, pitch=180.0, scale=(w / 6.0, (t1 - t0) / 6.0, 1.0),
                   name=name)

    def xy(self, s, t):
        return (self.O[0] + self.U[0] * s + self.N[0] * t, self.O[1] + self.U[1] * s + self.N[1] * t)

    def put(self, path, ext, psi, s0, t0, z0, scale=(1.0, 1.0, 1.0), app="default", name="ncart station"):
        """Place a piece so that its box, turned by psi (0/90/180/-90: its local x to U/N/-U/-N), starts at (s0, t0, z0)."""
        x0, x1, y0, y1, z0l, z1l = ext
        x0, x1, y0, y1, z0l, z1l = x0 * scale[0], x1 * scale[0], y0 * scale[1], y1 * scale[1], z0l * scale[2], z1l * scale[2]
        if psi == 0:
            smin, tmin = x0, y0
        elif psi == 90:
            smin, tmin = -y1, x0
        elif psi == 180:
            smin, tmin = -x1, -y1
        else:
            smin, tmin = y0, -x1
        x, y = self.xy(s0 - smin, t0 - tmin)
        return p.mesh(path, (x, y, z0 - z0l), yaw=(self.yaw + psi) % 360.0, scale=scale, app=app, name=name)

    def box(self, s0, s1, t0, t1, z0, z1, name):
        x, y = self.xy((s0 + s1) / 2.0, (t0 + t1) / 2.0)
        p.box((x, y, (z0 + z1) / 2.0), (s1 - s0, t1 - t0, z1 - z0), yaw=self.yaw, name=name)

    def light(self, s, t, z, intensity, radius, **kw):
        x, y = self.xy(s, t)
        p.light((x, y, z), intensity, radius, **kw)


class _StN(_FrN):
    """A station's frame: O the chord's middle."""

    def __init__(self, LN, sid, name, th):
        i0 = LN["st_edge"][sid]
        _FrN.__init__(self, LN["verts"][i0], LN["verts"][(i0 + 1) % len(LN["verts"])], mid=True)
        assert abs(self.L - NC_ST_LEN) < 1e-6
        self.id, self.name, self.th = sid, name, th
        self.s_mid = LN["len"][i0] + NC_ST_LEN / 2.0                    # the platform's middle along the loop


def line_loop(spec):
    """The line's loop: a closed polyline on its radius -- each station a 90 m chord, the arcs between them chords of
    at most NC_EDGE_MAX -- counter-clockwise (the trains' way)."""
    R = spec["r"]
    half = _mN.degrees(_mN.asin(NC_ST_LEN / 2.0 / R))           # a station chord's half-angle
    st = sorted(spec["stations"], key=lambda s_: s_[2])
    verts, edge = [], {}
    for i, (sid, snm, sth) in enumerate(st):
        nx = st[(i + 1) % len(st)][2] + (360.0 if i == len(st) - 1 else 0.0)
        edge[sid] = len(verts)
        verts.append(P(sth - half, R))
        a0, a1 = sth + half, nx - half                       # the arc to the next station's chord
        assert a1 - a0 > 20.0, ("stations too close", spec["id"], sid)
        n = int(_mN.ceil(_mN.radians(a1 - a0) * R / NC_EDGE_MAX))
        for k in range(n):
            verts.append(P(a0 + (a1 - a0) * k / n, R))
    ln = [0.0]
    for i in range(len(verts)):
        a, b = verts[i], verts[(i + 1) % len(verts)]
        ln.append(ln[-1] + _mN.hypot(b[0] - a[0], b[1] - a[1]))
    return verts, edge, ln


# ---- the stations and the tunnels of every line
NC_REC, NC_LINES_BUILT = [], []
_nt = 0
for _spec in NC_LINE_SPECS:
    LN = dict(_spec)
    LN["verts"], LN["st_edge"], LN["len"] = line_loop(_spec)
    LN["loop"] = LN["len"][-1]
    Z = LN["z"] = line_z(_spec["deck"])
    _logN("%s (%s): %d chords, %.1f m round (r %.1f, deck %.2f), stations at %s" % (
        LN["name"], LN["where"], len(LN["verts"]), LN["loop"], LN["r"], Z["deck"], ", ".join("%.1f" % s_[2] for s_ in LN["stations"])))
    p.folder("CP NCART %s line (r29)" % LN["name"], LN["color"])
    LN["troughs"] = 0
    for _i in range(len(LN["verts"])):
        LN["troughs"] += trough_chord(LN["verts"][_i], LN["verts"][(_i + 1) % len(LN["verts"])], Z["trough"])
    _nt += LN["troughs"]
    for _sid, _snm, _sth in LN["stations"]:
        S = _StN(LN, _sid, _snm, _sth)
        p.folder("CP NCART %s %s %s (r29)" % (LN["name"], _sid, _snm), LN["color"])
        nm = "ncart %s" % _snm.lower()
        _toN = (-S.N[0], -S.N[1])                                  # towards the track (from the back wall)
        # the platform: its concrete body (1 m; the end walkways' too) and the metro kit's tiles on it, edge to back wall
        for k_ in range(2):
            S.put(PLATFORM_BODY, (0.0, 6.0, -30.0, 0.0, 0.0, 1.0), 90, -NC_PLAT_HALF + 30.0 * k_, NC_PLAT_T0,
                  Z["plat"] - 1.2, name=nm + " platform body")
        for s0_ in (-NC_BOX, NC_PLAT_HALF):
            S.put(PLATFORM_BODY, (0.0, 6.0, -30.0, 0.0, 0.0, 1.0), 90, s0_, NC_PLAT_T0, Z["plat"] - 1.2, scale=(1.0, 0.2, 1.0),
                  name=nm + " platform body")
        _ty = (NC_BACK_T - NC_PLAT_T0) / 6.0

        def floor_tile(s0, t0, sy, what):
            S.put(MK % "floor_l600_a", KIT["floor_l600_a"], 0, s0, t0, Z["plat"] - 0.2, scale=(1.0, sy, 1.0), name=nm + " " + what)
            for ds_ in NC_FLOOR_SLOTS:
                S.put(MK % "floor_shield_closed_l600_a", KIT["floor_shield_closed_l600_a"], 0, s0 + ds_, t0 + 0.003 * sy,
                      Z["plat"] - 0.14, scale=(1.0, sy, 1.0), name=nm + " " + what + " cover")

        for k_ in range(12):
            floor_tile(-NC_BOX + 6.0 * k_, NC_PLAT_T0, _ty, "platform floor")
        # the yellow line along the edge (the game's road-marking paint as a decal)
        for k_ in range(12):
            x_, y_ = S.xy(-NC_BOX + 3.0 + 6.0 * k_, NC_PLAT_T0 + NC_EDGE_LINE[0])
            p._element(nm + " edge line", {"Kind": 4, "Resource": NC_LINE_DECAL, "ResourceExtension": ".mi"},
                       (x_, y_, Z["plat"] + 0.02), yaw=S.yaw, scale=(6.02, NC_EDGE_LINE[1], 0.3))
        # the lobby's floor; the back wall (the kit's walls show one face: +y, the piece turned to show it), the wall
        # behind the track
        floor_tile(NC_LOBBY[0], NC_LOBBY[2], (NC_LOBBY[3] - NC_LOBBY[2]) / 6.0, "lobby floor")
        floor_tile(NC_LOBBY[0], NC_LOBBY[2] - 0.2, 0.04, "lobby threshold")
        _bz = (Z["ceil"] + 0.3 - (Z["plat"] - 2.6)) / 7.8                   # the back wall: from under the platform to the ceiling
        for k_ in range(12):
            s0_ = -NC_BOX + 6.0 * k_
            if abs(s0_ - NC_LOBBY[0]) < 1e-6:                         # the lobby's bay: the doorway (a door piece) faced
                for psi_, side_ in ((180, "back wall"), (0, "lobby wall")):   # both ways, plain beside it
                    S.put(MK % "wall_door_single_l300_a", KIT["wall_door_single_l300_a"], psi_, s0_, NC_BACK_T, Z["plat"],
                          name=nm + " %s door" % side_)
                    S.put(MK % "wall_l300_a", KIT["wall_l300_a"], psi_, s0_ + 3.0, NC_BACK_T, Z["plat"], name=nm + " " + side_)
                for s1_ in (s0_, s0_ + 3.0):
                    S.put(MK % "wall_l300_a", KIT["wall_l300_a"], 180, s1_, NC_BACK_T, Z["plat"] + 3.8,
                          scale=(1.0, 1.0, (Z["ceil"] + 0.3 - Z["plat"] - 3.8) / 3.8), name=nm + " back wall")
                S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0_, NC_BACK_T, Z["plat"] - 2.6,
                      scale=(1.0, 1.0, 0.333), name=nm + " back wall footing")
            else:
                S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0_, NC_BACK_T, Z["plat"] - 2.6,
                      scale=(1.0, 1.0, _bz), name=nm + " back wall")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, s0_, NC_OUT_T - 0.2, Z["trough"] - 1.6,
                  scale=(1.0, 1.0, 1.32), name=nm + " track wall")
        # the ceiling over the platform and the track
        for k_ in range(12):
            for t0_ in (NC_OUT_T, NC_OUT_T + 6.0):
                S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, -NC_BOX + 6.0 * k_, t0_, Z["ceil"], name=nm + " ceiling")
            S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, -NC_BOX + 6.0 * k_, NC_OUT_T + 12.0, Z["ceil"],
                  scale=(1.0, 0.1, 1.0), name=nm + " ceiling")
        S.lid(-NC_BOX, NC_BOX, NC_OUT_T, NC_OUT_T + 12.6, Z["ceil"] + 0.35, nm + " ceiling lid")
        S.lid(NC_LOBBY[0], NC_LOBBY[1], NC_LOBBY[2] - 0.2, NC_LOBBY[3] + 0.2, Z["plat"] + 3.8 + 0.35, nm + " lobby ceiling lid")
        # the ends (faced inwards): the tunnel's mouth over the track (raised NC_MOUTH_UP: the cars clear its arch), plain
        # beside it over the end walkway, a strip over the arch, a filler to the track wall; beyond each, 9 m of tunnel
        # (the chord runs straight to +/-45 m) so the trains come out of the dark
        for s_e, psi_e in ((-NC_BOX, -90), (NC_BOX, 90)):
            s0e = s_e - (0.2 if s_e > 0 else 0.0)
            S.put(MK % "wall_hole_h800_l600_a", KIT["wall_hole_h800_l600_a"], psi_e, s0e, -3.0, Z["trough"] - 1.6 + NC_MOUTH_UP,
                  name=nm + " tunnel mouth")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, 3.0, Z["plat"] - 2.6, scale=(0.95, 1.0, 1.08),
                  name=nm + " end wall")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, NC_OUT_T, Z["trough"] - 1.6 + NC_MOUTH_UP + 8.0,
                  scale=(1.1, 1.0, 0.25), name=nm + " end wall")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, NC_OUT_T, Z["trough"] - 1.6,
                  scale=(0.1, 1.0, 1.03 + NC_MOUTH_UP / 7.8), name=nm + " end wall")
            s0t = s_e if s_e > 0 else s_e - NC_STUB
            _sz = (NC_MOUTH_UP + 7.35) / 7.8                          # up to the tunnel's roof
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, s0t, -3.2, Z["trough"] - 1.6, scale=(NC_STUB / 6.0, 1.0, _sz),
                  name=nm + " tunnel wall")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0t, 3.0, Z["trough"] - 1.6, scale=(NC_STUB / 6.0, 1.0, _sz),
                  name=nm + " tunnel wall")
            S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, s0t, -3.0, Z["tun_roof"], scale=(NC_STUB / 6.0, 1.0, 1.0),
                  name=nm + " tunnel roof")
            S.lid(s0t, s0t + NC_STUB, -3.2, 3.2, Z["tun_roof"] + 0.35, nm + " tunnel lid")
        # the lift lobby: walls round it (faced in), a ceiling, the lift's doors (two leaves) on its far wall
        s0_, s1_, t0_, t1_ = NC_LOBBY
        S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0_, t1_, Z["plat"], scale=(1.0, 1.0, 0.5), name=nm + " lobby wall")
        for s_w, psi_w in ((s0_ - 0.2, -90), (s1_, 90)):
            S.put(MK % "wall_l300_a", KIT["wall_l300_a"], psi_w, s_w, t0_ - 0.2, Z["plat"], scale=(1.4, 1.0, 1.0),
                  name=nm + " lobby wall")
        S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, s0_, t0_ - 0.2, Z["plat"] + 3.8, scale=(1.0, 0.7, 1.0),
              name=nm + " lobby ceiling")
        _liftL = ((s0_ + s1_) / 2.0, t1_ - 0.13)
        for ds_ in (-0.76, 0.76):
            x_, y_ = S.xy(_liftL[0] + ds_, _liftL[1])
            p.mesh(NC_DOOR, (x_, y_, Z["plat"]), yaw=S.yaw % 360.0, name=nm + " lift door")
        xs_, ys_ = S.xy(_liftL[0], t1_ - 0.05)
        p.mesh(NC_SIGN, (xs_, ys_, Z["plat"] + 3.05), yaw=(S.yaw + 180.0) % 360.0, scale=0.45, name=nm + " lobby ncart sign")
        plate_text("TO CASINO", *S.xy(_liftL[0], t1_ - 0.08), Z["plat"] + 2.72, heading_of(_toN), scale=0.42, app=GLOW,
                   name=nm + " lobby sign")
        # two turnstile gates across the lobby (the game's NCART gates); EXIT over the doorway on the platform's side
        for k_, ds_ in enumerate((-1.25, 1.35)):
            x_, y_ = S.xy((s0_ + s1_) / 2.0 + ds_, t0_ + 1.1)
            p._element(nm + " gate", {"Kind": 6, "Resource": NC_GATE, "Appearance": "default", "ResourceExtension": ".ent"},
                       (x_, y_, Z["plat"]), yaw=(S.yaw + 0.0) % 360.0)
        plate_text("EXIT", *S.xy((NC_DOORWAY[0] + NC_DOORWAY[1]) / 2.0, NC_BACK_T - 0.03), Z["plat"] + 3.3, heading_of(_toN),
                   scale=0.8, app=GLOW, name=nm + " exit sign")
        S.light((s0_ + s1_) / 2.0, t0_ + 1.9, Z["plat"] + 3.4, 900, 7, temp=5200, name=nm + " lobby light")
        # the platform's furniture along the back wall: benches in pairs (facing the track), timetables, the route map, a
        # vending machine; NCART signs high on the wall; the station's name over the track in lit letters; the line board
        for s_b in NC_BENCHES:
            for ds_ in (-1.08, 1.08):
                x_, y_ = S.xy(s_b + ds_, NC_BACK_T - 0.33)
                p.mesh(NC_BENCH, (x_, y_, Z["plat"]), yaw=(S.yaw + 180.0) % 360.0, app="darkgrey_ep1", name=nm + " bench")
            S.box(s_b - 2.1, s_b + 2.1, NC_BACK_T - 0.65, NC_BACK_T, Z["plat"], Z["plat"] + 1.0, nm + " bench collision")
        _vl = VEND_LOOKS[len(NC_REC) % len(VEND_LOOKS)]
        _vw, _vb, _vf = body(_vl)
        x_, y_ = S.xy(NC_VEND_S, NC_BACK_T - _vb - 0.03)
        p.entity(VEND, (x_, y_, Z["plat"]), yaw=heading_of(_toN), app=_vl, name=nm + " vending machine")
        S.box(NC_VEND_S - _vw / 2.0, NC_VEND_S + _vw / 2.0, NC_BACK_T - _vb - _vf - 0.03, NC_BACK_T, Z["plat"], Z["plat"] + 2.0,
              nm + " vending machine collision")
        for s_g in (-18.0, 18.0):
            x_, y_ = S.xy(s_g, NC_BACK_T - 0.02)
            p.mesh(NC_SIGN, (x_, y_, Z["plat"] + 3.6), yaw=(S.yaw + 180.0) % 360.0, scale=0.8, name=nm + " ncart sign")
        for s_g in (-15.0, 15.0):
            plate_text(_snm.upper(), *S.xy(s_g, NC_OUT_T + 0.25), Z["train_top"] + 0.6, heading_of(S.N), scale=0.9, app=GLOW,
                       name=nm + " name sign")
        for s_t in NC_TIMETABLES:
            x_, y_ = S.xy(s_t, NC_BACK_T - 0.01)
            p._element(nm + " timetable", {"Kind": 6, "Resource": NC_TIMETABLE, "Appearance": "", "ResourceExtension": ".ent"},
                       (x_, y_, Z["plat"] + 1.9), yaw=(S.yaw + 90.0) % 360.0)
        x_, y_ = S.xy(NC_MAP_S, NC_BACK_T - 0.01)
        p._element(nm + " route map", {"Kind": 6, "Resource": NC_MAP, "Appearance": "default", "ResourceExtension": ".ent"},
                   (x_, y_, Z["plat"] + 1.35), yaw=(S.yaw + 90.0) % 360.0)
        x_, y_ = S.xy(1.05, NC_OUT_T)                                # its board (local y -4.2..+2.1) centred on the middle
        p.mesh(NC_LINES, (x_, y_, Z["ceil"] - 0.55), yaw=(S.yaw - 90.0) % 360.0, app="line_a", name=nm + " line board")
        # light: two rows down the platform, the track's side, the tunnel mouths' warning lamps
        for k_ in range(11):
            s_l = -NC_PLAT_HALF + 6.0 * k_
            S.light(s_l, 5.3, Z["ceil"] - 0.25, 1200, 9, temp=5600, name=nm + " platform light")
            if k_ % 2 == 0:
                S.light(s_l, -0.5, Z["ceil"] - 0.25, 700, 8, temp=5600, name=nm + " track light")
        for s_m in (-NC_BOX + 0.6, NC_BOX - 0.6):
            S.light(s_m, 0.0, Z["train"] + 4.0, 300, 5, color=(1.0, 0.25, 0.15), name=nm + " mouth lamp")
        # collision: the platform and its walkways (one slab), the edge's waist rail (a train is boarded with E, not on foot),
        # the back wall either side of the doorway, the lobby, the ends, the ceiling
        S.box(-NC_BOX, NC_BOX, NC_PLAT_T0, NC_BACK_T, Z["plat"] - 1.2, Z["plat"], nm + " platform collision")
        S.box(-NC_BOX, NC_BOX, NC_PLAT_T0 - 0.15, NC_PLAT_T0, Z["plat"], Z["plat"] + 1.25, nm + " edge collision")
        S.box(-NC_BOX, NC_DOORWAY[0], NC_BACK_T, NC_BACK_T + 0.3, Z["plat"], Z["plat"] + 5.8, nm + " back wall collision")
        S.box(NC_DOORWAY[1], NC_BOX, NC_BACK_T, NC_BACK_T + 0.3, Z["plat"], Z["plat"] + 5.8, nm + " back wall collision")
        S.box(NC_LOBBY[0], NC_LOBBY[1], NC_LOBBY[2] - 0.3, NC_LOBBY[3], Z["plat"] - 1.0, Z["plat"], nm + " lobby floor collision")
        S.box(NC_LOBBY[0], NC_LOBBY[1], NC_LOBBY[3], NC_LOBBY[3] + 0.3, Z["plat"], Z["plat"] + 3.8, nm + " lobby wall collision")
        for s_w in (NC_LOBBY[0] - 0.3, NC_LOBBY[1]):
            S.box(s_w, s_w + 0.3, NC_LOBBY[2], NC_LOBBY[3], Z["plat"], Z["plat"] + 3.8, nm + " lobby wall collision")
        S.box(NC_LOBBY[0], NC_LOBBY[1], NC_LOBBY[2], NC_LOBBY[3], Z["plat"] + 3.8, Z["plat"] + 4.1, nm + " lobby ceiling collision")
        for s_e in (-NC_BOX - 0.3, NC_BOX):
            S.box(s_e, s_e + 0.3, NC_PLAT_T0 - 0.2, NC_BACK_T, Z["plat"], Z["plat"] + 5.8, nm + " end collision")
        S.box(-NC_BOX, NC_BOX, NC_OUT_T, NC_BACK_T + 0.3, Z["ceil"], Z["ceil"] + 0.4, nm + " ceiling collision")
        # the record: where a train stops (its middle at the platform's middle), the boarding strip, the lobby's point
        # (in front of the turnstiles: E there takes the lift up; the lift down lands you there), where riders step out
        _bx, _by = S.xy(0.0, NC_PLAT_T0 + 1.2)
        _lx, _ly = S.xy(*NC_LOBBY_POINT)
        _ex, _ey = S.xy(0.0, (NC_PLAT_T0 + NC_BACK_T) / 2.0)
        NC_REC.append({"id": _sid, "line": LN["id"], "name": _snm, "th": _sth, "s": round(S.s_mid, 3), "yaw": round(S.yaw, 3),
                       "o": [round(S.O[0], 3), round(S.O[1], 3)], "u": [round(S.U[0], 6), round(S.U[1], 6)],
                       "n": [round(S.N[0], 6), round(S.N[1], 6)],
                       "platform": {"s0": -NC_PLAT_HALF, "s1": NC_PLAT_HALF, "t0": NC_PLAT_T0, "t1": NC_BACK_T, "z": Z["plat"]},
                       "board": [round(_bx, 3), round(_by, 3), round(Z["plat"], 3)],
                       "lift": [round(_lx, 3), round(_ly, 3), round(Z["plat"], 3), round(heading_of(_toN), 2)],
                       "arrive": [round(_ex, 3), round(_ey, 3), round(Z["plat"], 3), round(heading_of(S.N), 2)],
                       "doorway": list(NC_DOORWAY), "lobby": list(NC_LOBBY), "vending": _vl,
                       "sector": "NCS" + _sid[2:]})
        # the station's sector (an oriented box round the platform, the lobby and the track)
        SECTORS.insert([s_["id"] for s_ in SECTORS].index("LX"), {
            "id": "NCS" + _sid[2:], "name": "NCART %s station" % _snm, "kind": "obox", "x": round(S.xy(0.0, 4.5)[0], 3),
            "y": round(S.xy(0.0, 4.5)[1], 3), "yaw": round(S.yaw, 3), "hx": NC_BOX + 0.5, "hy": 8.6,
            "z0": Z["trough"] - 1.6, "z1": Z["ceil"] + 0.5})


    # ---- the tunnels: between the stations the line runs in a tunnel of its own -- the kit's walls (faced in), a slatted
    # roof and a dark lid over it, chord by chord (each piece 0.15 m longer at both ends: no slits at the bends) -- with
    # dim blue lamps every third chord. From a platform you look into a dark tunnel; nothing of the line shows anywhere else.
    p.folder("CP NCART %s tunnels (r29)" % LN["name"], LN["color"])
    _stch = set(LN["st_edge"].values())
    _tun, _ll = 0, 0
    _szT = (Z["tun_roof"] + 0.3 - (Z["trough"] - 1.6)) / 7.8
    for _i in range(len(LN["verts"])):
        if _i in _stch:
            continue
        C = _FrN(LN["verts"][_i], LN["verts"][(_i + 1) % len(LN["verts"])])
        _sx = (C.L + 0.3) / 6.0
        C.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, -0.15, -3.2, Z["trough"] - 1.6, scale=(_sx, 1.0, _szT),
              name="ncart tunnel wall")
        C.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, -0.15, 3.0, Z["trough"] - 1.6, scale=(_sx, 1.0, _szT),
              name="ncart tunnel wall")
        C.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, -0.15, -3.0, Z["tun_roof"], scale=(_sx, 1.0, 1.0), name="ncart tunnel roof")
        C.lid(-0.15, C.L + 0.15, -3.2, 3.2, Z["tun_roof"] + 0.35, "ncart tunnel lid")
        _tun += 1
        if _tun % 3 == 1:
            C.light(C.L / 2.0, -2.7, Z["deck"] + 3.6, 260, 9, color=(0.35, 0.55, 1.0), name="ncart tunnel lamp")
            _ll += 1
    _logN("%s: tunnels: %d chords between the stations, %d lamps" % (LN["name"], _tun, _ll))
    LN["tunnel_chords"], LN["tunnel_lamps"] = _tun, _ll

    NC_LINES_BUILT.append(LN)

# ---- the entrances: in the casino, a plain staff door in a bay of the outer wall near each station
_wall29 = [tuple(a_) for a_ in CAS20.get("wall_skip", [])]
_vip29 = [(-5.9, 11.9), (148.6, 166.4), (196.6, 211.4), (91.7, 100.3)]       # the VIP rooms, the cashier's cage
_paint29 = [_mN.degrees(_mN.atan2(obj_pos(o_)[1] - CY, obj_pos(o_)[0] - CX)) for o_ in CASINO_P.added.values()
            if o_["Name"] == "Galleria Casino painting"]
_bar29 = {k_: o_ for k_, o_ in CASINO_P.added.items() if o_["Name"] in ("galleria casino light bar", "galleria casino return grille",
                                                                         "galleria casino supply grille")}


def _angN(o_):
    x_, y_ = obj_pos(o_)[0], obj_pos(o_)[1]
    return _mN.degrees(_mN.atan2(y_ - CY, x_ - CX))


def _adiff(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def _within(a, lo, hi, margin):
    """Is angle a in [lo - margin, hi + margin] (degrees, any turn)?"""
    return (a - (lo - margin)) % 360.0 <= (hi - lo) + 2.0 * margin


NC_DOORS = []
p = CASINO_P
p.folder("CP NCART entrances (r29)", "#E8B04A")
for _sid, _snm, _sth in [l_ for l_ in NC_LINE_SPECS if l_["entrance"]["kind"] == "casino"][0]["stations"]:
    _best = None
    for _k in range(-8, 9):
        _bay = (_mN.floor(_sth / 1.5) + 0.5 + _k) * 1.5
        if any(_within(_bay, lo_, hi_, 0.8) for lo_, hi_ in _wall29) or any(_within(_bay, lo_, hi_, 1.0) for lo_, hi_ in _vip29):
            continue
        if any(abs(_adiff(_bay, a_)) < 1.4 for a_ in _paint29):
            continue
        if not _within(_bay, -75.0, 255.0, -2.0):
            continue
        if _best is None or abs(_adiff(_bay, _sth)) < abs(_adiff(_best, _sth)):
            _best = _bay
    assert _best is not None and abs(_adiff(_best, _sth)) < 12.0, ("no plain bay near", _snm)
    # the bay's light bar and the grilles behind the door go (the door stands flush on the wall)
    _gone = [k_ for k_, o_ in _bar29.items() if abs(_adiff(_angN(o_), _best)) < _mN.degrees(1.35 / 294.0)]
    for k_ in _gone:
        CASINO_P.delete(k_)
        del _bar29[k_]
    _dx, _dy = P(_best, 294.14 - 0.12)
    _dyaw = (_best + 90.0) % 360.0          # the door's local x along the wall
    p.mesh(NC_DOOR, (_dx, _dy, C_F), yaw=_dyaw, name="ncart staff door %s" % _snm.lower())
    _sx, _sy = P(_best, 293.96)                  # the plate's back on the wall's face (rays: r 293.977)
    p.mesh(NC_SIGN, (_sx, _sy, C_F + 2.85), yaw=(_best + 90.0) % 360.0, scale=0.32, name="ncart door plate %s" % _snm.lower())
    _ix, _iy = P(_best, 293.0)
    NC_DOORS.append({"station": _sid, "line": "PL", "project": "casino", "th": round(_best, 3), "x": round(_ix, 3), "y": round(_iy, 3), "z": C_F,
                     "heading": round(heading_of((-outw(_best)[0], -outw(_best)[1])), 2), "removed": len(_gone),
                     "door": [round(_dx, 3), round(_dy, 3), C_F, round(_dyaw, 2)]})
p = NCART_P


# the other lines' entrances: a staff door in a wall of the rooms over the line (the ring rooms' outer wall -- their
# inner walls are glass; rays: its face at r 436.968 on both rings --, the penthouses' fronts on the promenade, r 229.99), the nearest clear spot to its station: nothing of the palace's (a collision
# box, a piece's pivot, a light) within 1.8 m along the wall and 1.6 m out from it, floor to 3.3 m, and the wall there
# (one of its pieces within 5 m). The door and a small NCART plate go into the palace's own project.
NC_REMOVABLE = ("light bar", "supply grille", "return grille", "outer wall vent", "wall vent")


def _wall_spot(prj, th, ent, wall_pieces):
    """Can a staff door stand on the wall at th? (ok, the decorations that must make room for it, why not)."""
    rf, rm, fl = ent["r_face"], ent["room"], ent["floor"]
    u_ = tang(th)
    n_ = (outw(th)[0] * rm, outw(th)[1] * rm)                    # into the room
    c_ = P(th, rf)

    def local(x, y):
        dx, dy = x - c_[0], y - c_[1]
        return dx * u_[0] + dy * u_[1], dx * n_[0] + dy * n_[1]

    def inside(x, y, z, pad=0.0, zpad=0.0):
        a_, b_ = local(x, y)                                    # in front of the wall's face only (behind it: rooms)
        return abs(a_) <= 1.1 + pad and -0.05 <= b_ <= 1.4 + pad and fl - 0.3 - zpad <= z <= fl + 3.0 + zpad

    gone = []
    for k_, o_ in prj.collisions.items():
        nm_ = o_.get("Name") or ""
        if nm_.endswith(ent["wall"] + " collision") or "floor" in nm_ or "ceiling" in nm_ or "lid" in nm_:
            continue
        x_, y_, z_ = obj_pos(o_)
        h_ = o_["Shapes"][0]["HalfExtents"]
        if abs(z_ - (fl + 1.35)) > 1.65 + h_["Z"]:
            continue
        a_, b_ = local(x_, y_)
        if abs(a_) > 30.0 or abs(b_) > 30.0:
            continue
        ps_ = _mN.radians(obj_yaw(o_))
        ex_, ey_ = (_mN.cos(ps_), _mN.sin(ps_)), (-_mN.sin(ps_), _mN.cos(ps_))
        span = lambda v: h_["X"] * abs(ex_[0] * v[0] + ex_[1] * v[1]) + h_["Y"] * abs(ey_[0] * v[0] + ey_[1] * v[1])
        if abs(a_) - span(u_) < 1.1 and (b_ + span(n_) > 0.02 and b_ - span(n_) < 1.4):
            return False, None, nm_
    for k_, o_ in list(prj.added.items()) + list(prj.elements.items()):
        nm_ = o_.get("Name") or ""
        if ent["wall"] in nm_ or "floor" in nm_ or "ceiling" in nm_ or "runner" in nm_:
            continue
        x_, y_, z_ = obj_pos(o_)
        if inside(x_, y_, z_, pad=0.4):
            if any(nm_.endswith(r_) for r_ in NC_REMOVABLE) and k_.startswith("a:"):
                gone.append(k_)
                continue
            return False, None, nm_
    if not any(abs(local(*obj_pos(o_)[:2])[0]) < 6.0 and abs(local(*obj_pos(o_)[:2])[1]) < 1.0 and
               fl - 1.0 <= obj_pos(o_)[2] <= fl + 1.0 for o_ in wall_pieces):
        return False, None, "no wall here"
    return True, gone, None


_why = {}
NC_DOOR_SEARCH = 8                  # bays either side of the station's (1.5 deg each)
for LN_ in NC_LINES_BUILT:
    ent = LN_["entrance"]
    if ent["kind"] != "wall":
        continue
    _walls = [o_ for o_ in _MAINN.added.values() if (o_.get("Name") or "").endswith(ent["wall"])]
    for _sid, _snm, _sth in LN_["stations"]:
        ent = (LN_.get("entrance_by_station") or {}).get(_sid, LN_["entrance"])
        _walls = [o_ for o_ in _MAINN.added.values() if (o_.get("Name") or "").endswith(ent["wall"])]
        _best, _gone = None, []
        _bw = ent.get("bay", 1.5)
        _nb = int(round(12.0 / _bw))
        _bays = [(_mN.floor(_sth / _bw) + 0.5 + k_) * _bw for k_ in range(-_nb, _nb + 1)]
        if ent.get("bay_offset") is not None:
            _bays = [b_ - 0.5 * ent.get("bay", 1.5) + ent["bay_offset"] for b_ in _bays]
        for th_ in sorted(_bays, key=lambda b_: (abs(_adiff(b_, _sth)), b_)):
            if "within" in ent and not _within(th_, ent["within"][0], ent["within"][1], -1.0):
                continue
            ok_, gone_, why_ = _wall_spot(_MAINN, th_, ent, _walls)
            if ok_ and (_best is None or len(gone_) < len(_gone)):
                _best, _gone = th_, gone_
                if not gone_:
                    break
            if not ok_:
                _why.setdefault(_sid, []).append((round(th_, 2), why_))
            if _best is not None and abs(_adiff(th_, _sth)) > abs(_adiff(_best, _sth)) + max(1.6, 2.0 * _bw):
                break                                                  # a nearer bay with removals beats a far clean one
        if _best is None:
            raise AssertionError("no clear wall near %s %s: %s" % (LN_["id"], _snm, "; ".join("%.2f %s" % w_ for w_ in sorted(_why.get(_sid, [])))))
        for k_ in _gone:
            _MAINN.delete(k_)
        _rm = ent["room"]
        _dx, _dy = P(_best, ent["r_face"] - 0.06 * _rm)        # the door 6 cm proud of the wall
        _dyaw = (_best + 90.0) % 360.0
        _MAINN.folder("CP NCART entrances (r29)", "#E8B04A")
        _MAINN.mesh(NC_DOOR, (_dx, _dy, ent["floor"]), yaw=_dyaw, name="ncart staff door %s" % _snm.lower())
        _sx, _sy = P(_best, ent["r_face"] + 0.015 * _rm)    # its back 1.5 cm proud of the wall
        _pyaw = (_best + 90.0) % 360.0 if _rm < 0 else (_best - 90.0) % 360.0   # the plate's face (local +y) into the room
        _MAINN.mesh(NC_SIGN, (_sx, _sy, ent["floor"] + 2.85), yaw=_pyaw, scale=0.32, name="ncart door plate %s" % _snm.lower())
        _ix, _iy = P(_best, ent["r_face"] + 1.0 * _rm)          # where you stand to use it (1 m out), facing into the room
        NC_DOORS.append({"station": _sid, "line": LN_["id"], "project": "main", "th": round(_best, 3), "x": round(_ix, 3),
                         "y": round(_iy, 3), "z": ent["floor"],
                         "heading": round(heading_of((outw(_best)[0] * _rm, outw(_best)[1] * _rm)), 2), "removed": len(_gone),
                         "door": [round(_dx, 3), round(_dy, 3), ent["floor"], round(_dyaw, 2)]})
        _logN("%s %s: door at %.2f deg (%d decorations made room; %d bays nearer were taken: %s)" % (
            _sid, _snm, _best, len(_gone), len(_why.get(_sid, [])), "; ".join("%s %s" % w_ for w_ in _why.get(_sid, [])[:3])))
# the casino's record follows (the world checks count its light bars, grilles and objects against it)
_cas_n = lambda n_: sum(1 for o_ in CASINO_P.added.values() if o_["Name"] == n_)
NC_CASINO = {"doors": len(NC_DOORS), "plates": len(NC_DOORS), "removed": sum(d_["removed"] for d_ in NC_DOORS),
             "light_bars_before": CAS20["light_bars"], "grilles_before": dict(CAS20["grilles"]).get("supply"),
             "meshes_before": (CAS20.get("objects") or {}).get("meshes")}
CAS20["light_bars"] = _cas_n("galleria casino light bar")
CAS20["grilles"]["supply"] = _cas_n("galleria casino supply grille")
CAS20["grilles"]["return"] = _cas_n("galleria casino return grille")
CAS20["objects"] = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
                    "lights": CASINO_P.count["lights"]}
CAS20["ncart_doors"] = [d_["th"] for d_ in NC_DOORS]
_logN("the casino: %d staff doors and plates; %d light bars, %d supply and %d return grilles left (were %d, %d); %d meshes "
      "(were %s)" % (len(NC_DOORS), CAS20["light_bars"], CAS20["grilles"]["supply"], CAS20["grilles"]["return"],
                     NC_CASINO["light_bars_before"], NC_CASINO["grilles_before"], CAS20["objects"]["meshes"], NC_CASINO["meshes_before"]))

# ---- the ride: one hidden car in a dark tunnel of its own at the loop's inside (riders sit here while their train runs)
p.folder("CP NCART ride car (r29)", "#E8B04A")
_rx, _ry = P(NC_RIDE_TH, NC_RIDE_R)
_ru = tang(NC_RIDE_TH)                      # the car's way (its local +y)
_ryaw = (_mN.degrees(_mN.atan2(_ru[1], _ru[0])) - 90.0) % 360.0
_RZ = NC_LINES_BUILT[0]["z"]["plat"]        # its floor: the Palace Line's platforms' height (the hull is 1.5 m under it)
_rpz = _RZ + 2.88                          # metro_train_body: its floor 2.88 m under the pivot (rays)
p.mesh(CAR_BODY, (_rx, _ry, _rpz), yaw=_ryaw, app="yellow", name="ncart ride car")
for _part in CAR_PARTS:
    p.mesh(_part, (_rx, _ry, _rpz), yaw=_ryaw, name="ncart ride car part")
_rn = outw(NC_RIDE_TH)
for _off, _rot in ((3.6, 0.0), (-3.6, 180.0)):            # the tunnel's two walls, 3.6 m either side of the car's middle
    for _k in range(5):
        _sc = -12.0 + 6.0 * _k
        _wx, _wy = _rx + _rn[0] * _off + _ru[0] * _sc, _ry + _rn[1] * _off + _ru[1] * _sc
        p.mesh(MK % "wall_l600_h800_a", (_wx, _wy, _RZ - 2.0), yaw=(_mN.degrees(_mN.atan2(_ru[1], _ru[0])) + _rot) % 360.0,
               name="ncart ride tunnel wall")
for _k in range(5):
    for _off in (-3.6, 2.4):
        _sc = -12.0 + 6.0 * _k
        _wx, _wy = _rx + _rn[0] * _off + _ru[0] * _sc, _ry + _rn[1] * _off + _ru[1] * _sc
        p.mesh(MK % "ceiling_l600_b", (_wx, _wy, _RZ + 4.6), yaw=_mN.degrees(_mN.atan2(_ru[1], _ru[0])) % 360.0,
               scale=(1.0, 1.0, 1.0), name="ncart ride tunnel roof")
for _sc, _sg in ((-15.0, 1.0), (15.0, -1.0)):                # the tunnel's ends, closed, faced in (local +y along _sg*ru)
    _wx, _wy = _rx + _ru[0] * _sc + _rn[0] * 3.6 * _sg, _ry + _ru[1] * _sc + _rn[1] * 3.6 * _sg
    p.mesh(MK % "wall_l600_h800_a", (_wx, _wy, _RZ - 2.0), yaw=(_mN.degrees(_mN.atan2(_rn[1] * _sg, _rn[0] * _sg))) % 360.0,
           scale=(1.2, 1.0, 1.0), name="ncart ride tunnel end")
for _sc in (-6.0, 0.0, 6.0):
    p.light((_rx + _ru[0] * _sc, _ry + _ru[1] * _sc, _RZ + 2.35), 500, 6, temp=6000, name="ncart ride car light")
p.box((_rx, _ry, _RZ - 0.5), (2.6, 17.0, 1.0), yaw=_ryaw, name="ncart ride car floor collision")
for _off in (-2.05, 2.05):
    p.box((_rx + _rn[0] * _off, _ry + _rn[1] * _off, _RZ + 1.4), (0.3, 18.0, 2.8), yaw=_ryaw, name="ncart ride car side collision")
for _sc in (-9.4, 9.4):
    p.box((_rx + _ru[0] * _sc, _ry + _ru[1] * _sc, _RZ + 1.4), (4.2, 0.3, 2.8), yaw=_ryaw, name="ncart ride car end collision")
# the seats: the car's two benches (rays 2026-11-27: their tops 0.48 m over the floor at 1.5 m either side of the middle,
# along -8..+5 m of the car), riders face the aisle
NC_SEATS = []                               # [x, y, floor z, heading] -- the seat's pivot; the chair posture's anchor
for _side in (-1, 1):                       # goes 0.40 m in front of it on the floor (the shuttle's rule)
    for _k in range(14):
        _sy_ = -8.0 + _k * 1.0
        _ax = _rx + _rn[0] * (1.55 * _side) + _ru[0] * _sy_
        _ay = _ry + _rn[1] * (1.55 * _side) + _ru[1] * _sy_
        NC_SEATS.append([round(_ax, 3), round(_ay, 3), round(_RZ, 3), round(heading_of((-_rn[0] * _side, -_rn[1] * _side)), 2)])
SECTORS.insert([s_["id"] for s_ in SECTORS].index("LX"), {
    "id": "NCR", "name": "NCART car", "kind": "obox", "x": round(_rx, 3), "y": round(_ry, 3),
    "yaw": round(_mN.degrees(_mN.atan2(_ru[1], _ru[0])), 3), "hx": 15.5, "hy": 4.0, "z0": _RZ - 2.5, "z1": _RZ + 5.0})

# ---- the trains (each game's props on the server's clock: shared/ncart.lua, client/ncart.lua)
NC_TRAIN = {"units": 2, "unit_len": 20.747, "gap": 0.5, "front": 11.041, "back": 9.706, "parts": TRAIN_PARTS,
            "appearance": "on", "half_width": 2.58, "height": 3.85, "pivot_over_deck": D_TRAIN}
p = _MAINN
R29_LAYOUT["ncart"] = {
    "file": os.path.basename(_ncart_path),
    "lines": [{"id": l_["id"], "name": l_["name"], "where": l_["where"], "color": l_["color"], "r": l_["r"],
               "loop": round(l_["loop"], 3), "trains": l_["trains"],
               "stations": [s_[0] for s_ in sorted(l_["stations"], key=lambda s_: s_[2])],
               "verts": [[round(x_, 3), round(y_, 3)] for x_, y_ in l_["verts"]],
               "z": {k_: round(v_, 3) for k_, v_ in l_["z"].items()},
               "troughs": l_["troughs"], "tunnel_chords": l_["tunnel_chords"], "tunnel_lamps": l_["tunnel_lamps"]}
              for l_ in NC_LINES_BUILT],
    "stations": NC_REC, "doors": NC_DOORS, "seats": NC_SEATS, "casino": NC_CASINO,
    "ride": {"x": round(_rx, 3), "y": round(_ry, 3), "z": _RZ, "yaw": round(_ryaw, 2), "sector": "NCR"},
    "train": NC_TRAIN, "timing": {"speed": 16.0, "accel": 1.1, "dwell": 24.0, "doors_close": 4.0},
    "counts": {"troughs": _nt, "meshes": len(NCART_P.added), "elements": len(NCART_P.elements),
               "collisions": len(NCART_P.collisions), "doors_main": sum(1 for d_ in NC_DOORS if d_["project"] == "main")},
}
_logN("%d lines, %d stations, %d troughs; casino doors at %s (%d light bars/grilles moved out of their bays); the ride car at "
      "%.1f deg r %.1f, %d seats; the project: %d meshes, %d elements, %d collision boxes" % (
          len(NC_LINES_BUILT), len(NC_REC), _nt, ", ".join("%.2f" % d_["th"] for d_ in NC_DOORS if d_["project"] == "casino"),
          sum(d_["removed"] for d_ in NC_DOORS), NC_RIDE_TH, NC_RIDE_R,
          len(NC_SEATS), len(NCART_P.added), len(NCART_P.elements), len(NCART_P.collisions)))
