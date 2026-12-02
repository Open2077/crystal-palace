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
    {"id": "PL", "name": "Palace Line", "where": "under the Galleria Casino", "r": 280.0, "deck": 4098.25, "trains": 2,
     "color": "#E8B04A", "stations": [("NC1", "Casino East", -66.0), ("NC2", "Table Games", -12.0),
                                     ("NC3", "Starlight Lounge", 42.0), ("NC4", "Cashier", 96.0),
                                     ("NC5", "Champagne Bar", 172.5), ("NC6", "Casino West", 240.0)],
     "side": "in", "entrance": {"kind": "along", "room": "casino", "floor": None, "face_r": 264.6, "face": "glass"}},
    {"id": "RL", "name": "Ring Line", "where": "under ring L (the casino ring)", "r": 415.0, "deck": 4030.5, "trains": 2,
     "color": "#4AB0E8", "stations": [("NC7", "Nightclub", -140.0), ("NC8", "Arrivals Hall", -90.0),
                                     ("NC9", "Sky Lounge", -40.0), ("NC10", "Snow Realm", 10.0),
                                     ("NC11", "Arms Market", 67.0), ("NC12", "Food Hall", 112.0),
                                     ("NC13", "Palace Core", 156.0)],
     "side": "out", "entrance": {"kind": "radial", "room": "main", "floor": ZL + 0.02, "face_r": 436.97}},
    {"id": "RS", "name": "Resort Line", "where": "under ring U (the resort ring)", "r": 415.0, "deck": 4179.0, "trains": 2,
     "color": "#6BD36B", "stations": [("NC14", "Hotel Suites", -133.0), ("NC15", "Resort Lobby", -90.0),
                                     ("NC16", "Pool Deck", -40.0), ("NC17", "Grand Hotel East", -11.25),
                                     ("NC18", "Grand Hotel Lobby", 90.0), ("NC19", "Grand Hotel West", -156.72)],
     "side": "out", "entrance": {"kind": "radial", "room": "main", "floor": ZU + 1.5, "face_r": 436.97},
     # r29b: the hotel wings' rooms fill the ring wall to wall -- their stations stand under the gaps at the wings' far
     # ends (the ring is open there), each with a hall of its own behind a door at the end of the wing's corridor
     "entrance_by_station": {"NC17": {"kind": "hall", "room": "main", "floor": ZU + 1.5, "face_r": 436.97, "gap": (-11.97, -10.53),
                                      "door_wall": "wing end wall", "door_th": -10.53, "door_r": (420.95, 424.85)},
                             "NC19": {"kind": "hall", "room": "main", "floor": ZU + 1.5, "face_r": 436.97, "gap": (-158.97, -154.47),
                                      "door_wall": "hotel wing end wall", "door_th": -158.97, "door_r": (420.95, 424.85)}}},
    {"id": "PH", "name": "Penthouse Line", "where": "under the penthouses", "r": 245.0, "deck": 3898.0, "trains": 2,
     "color": "#D36BD3", "stations": [("NC20", "Penthouses South-East", -62.0), ("NC21", "Penthouses East", 10.0),
                                     ("NC22", "Penthouse Lobby", 90.0), ("NC23", "Penthouses West", 161.0),
                                     ("NC24", "Penthouses South-West", 220.0)],
     # r29b (the owner, 2026-11-28: the booths on the promenade "sticking out the side of the ring and ... visible on the
     # inner side"; "we can remove some of the penthouses to fit the entrances"): each station's stairs go up at its
     # platform's CCW end (behind the hub's inner wall, r 234..240) into the penthouse unit over it, a station hall
     # (build13's PH_NCART_HALLS). NC20 2 deg and NC23 1 deg further round (-60 -> -62, 160 -> 161): their stairs then
     # come up well inside a unit, not against its party wall.
     "side": "in", "entrance": {"kind": "unit", "room": "main", "floor": 3918.0, "end": 1, "to": "THE PENTHOUSES"}},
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
# r31: the trains' make-up, here (before the stations: their platform screen doors know where a standing train's doors are)
NC_TRAIN = {"units": 2, "unit_len": 20.747, "gap": 0.5, "front": 11.041, "back": 9.706, "parts": TRAIN_PARTS,
            "appearance": "on", "half_width": 2.58, "height": 3.85, "pivot_over_deck": D_TRAIN}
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

    def __init__(self, a, b, mid=False, inward=True):
        self.a, self.b = a, b
        self.L = _mN.hypot(b[0] - a[0], b[1] - a[1])
        self.O = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0) if mid else a
        self.U = _unitN((b[0] - a[0], b[1] - a[1]))
        self.N = (-self.U[1], self.U[0])
        # N to the axis -- or (r29b, a station whose platform is on the line's outer side: the chord taken b -> a) away
        assert ((self.N[0] * (CX - self.O[0]) + self.N[1] * (CY - self.O[1])) > 0) == inward, "N's side"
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
        a_, b_ = LN["verts"][i0], LN["verts"][(i0 + 1) % len(LN["verts"])]
        self.out = LN.get("side") == "out"            # r29b: the platform on the outer side (s then runs against the trains)
        _FrN.__init__(self, b_, a_, mid=True, inward=False) if self.out else _FrN.__init__(self, a_, b_, mid=True)
        assert abs(self.L - NC_ST_LEN) < 1e-6
        self.id, self.name, self.th = sid, name, th
        self.s_mid = LN["len"][i0] + NC_ST_LEN / 2.0                    # the platform's middle along the loop


# r32: the second track beside every loop. The owner (2026-11-29): "the server is spawning multiple cars on the same track
# we cant have that add another track alongside the current to deffreinatiate between the two" -- and chose a second
# track beside each loop with the trains split between them, one train a track. Track B runs NC_B_OFF from track A
# (centre to centre: the trains' sides 0.84 m apart) on the side away from the platforms (the platforms are A's): outside
# the Palace and Penthouse Lines' loops, inside the Ring and Resort Lines'. Both run the same way round; a train on B
# stands across from the platform on the far track (it is boarded with E, as every train is). The train elevator's spurs
# stay A's (build29_ncart_lift.py): the Ring and Resort Lines' spurs cross B on the level inside the loop's tunnel.
# Surveyed with rays in NCWE Studio (2026-12-01): ring L's and ring U's hull floor flat under B (15025.57, 15173.96; ring U's
# underside 0.7 m over B's trains at the spoke walkways); nothing under the Penthouse Line's B for 6 m; under the Palace
# Line's the trench's outer slope rises to 0.68 m over B's deck at its trough's outer rim (290..350 deg): below the cars'
# floors, inside the tunnel.
NC_B_OFF = 6.0


def line_loop_b(V, tB):
    """Track B: A's loop (V, counter-clockwise) offset tB across (+ inwards, the chords' N), mitred at the joins: each of
    B's chords parallel to A's at tB (a station's chord stays straight, the same length plus a few cm). -> verts, lengths"""
    n = len(V)
    N = []
    for i in range(n):
        a, b = V[i], V[(i + 1) % n]
        u = _unitN((b[0] - a[0], b[1] - a[1]))
        N.append((-u[1], u[0]))
    VB = []
    for i in range(n):
        n0, n1 = N[i - 1], N[i]
        d = 1.0 + n0[0] * n1[0] + n0[1] * n1[1]
        VB.append((V[i][0] + tB * (n0[0] + n1[0]) / d, V[i][1] + tB * (n0[1] + n1[1]) / d))
    ln = [0.0]
    for i in range(n):
        a, b = VB[i], VB[(i + 1) % n]
        ln.append(ln[-1] + _mN.hypot(b[0] - a[0], b[1] - a[1]))
    return VB, ln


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
        assert a1 - a0 > 6.0, ("stations too close", spec["id"], sid)     # r29b: 20 -> 6 (the hotel wings' stations)
        n = int(_mN.ceil(_mN.radians(a1 - a0) * R / NC_EDGE_MAX))
        for k in range(n):
            verts.append(P(a0 + (a1 - a0) * k / n, R))
    ln = [0.0]
    for i in range(len(verts)):
        a, b = verts[i], verts[(i + 1) % len(verts)]
        ln.append(ln[-1] + _mN.hypot(b[0] - a[0], b[1] - a[1]))
    return verts, edge, ln


exec(open("build29_ncart_entr.py").read())
exec(open("build29_ncart_hall.py").read())
exec(open("build29_ncart_unit.py").read())          # r29b: the Penthouse Line's entrances in penthouse units
exec(open("build36_ncart_lifts.py").read())         # r36: lifts instead of the stairs (wraps plan_ and build_entrance)
exec(open("build31_ncart_psd.py").read())           # r31: the platform screen doors, the station boards, the occluders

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
    # r32: track B -- outside a loop whose platforms are inside, inside one whose platforms are outside
    LN["tB"] = -NC_B_OFF if _spec.get("side") != "out" else NC_B_OFF
    LN["vertsB"], LN["lenB"] = line_loop_b(LN["verts"], LN["tB"])
    LN["loopB"] = LN["lenB"][-1]
    LN["troughsB"] = 0
    for _i in range(len(LN["vertsB"])):
        LN["troughsB"] += trough_chord(LN["vertsB"][_i], LN["vertsB"][(_i + 1) % len(LN["vertsB"])], Z["trough"],
                                       name="ncart trough B")
    _nt += LN["troughsB"]
    _logN("%s: track B %s the loop (%.1f m across), %.1f m round, %d troughs" % (
        LN["name"], "inside" if LN["tB"] > 0 else "outside", abs(LN["tB"]), LN["loopB"], LN["troughsB"]))
    for _sid, _snm, _sth in LN["stations"]:
        S = _StN(LN, _sid, _snm, _sth)
        E = plan_entrance(LN, S)                                    # r29b: where its staircase and booth go
        _g0, _g1 = E["gap"]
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
        # the back wall (the kit's walls show one face: +y, the piece turned to show it) either side of the stairs' way
        # through it (r29b), the wall behind the track
        _bz = (Z["ceil"] + 0.3 - (Z["plat"] - 2.6)) / 7.8                   # the back wall: from under the platform to the ceiling
        for _w0, _w1 in ((-NC_BOX, _g0), (_g1, NC_BOX)):
            if _w1 - _w0 < 0.05:
                continue
            _nw = max(1, int(_mN.ceil((_w1 - _w0) / 6.0 - 1e-6)))
            for k_ in range(_nw):
                S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, _w0 + (_w1 - _w0) * k_ / _nw, NC_BACK_T,
                      Z["plat"] - 2.6, scale=((_w1 - _w0) / _nw / 6.0, 1.0, _bz), name=nm + " back wall")
        # over the doorway (r36: the lift passage's mouth): wall up to the ceiling; r36: none where a lift's shaft fills the gap
        _lin = E.get("lintel", 3.0 if E["kind"] == "along" else None)
        if _lin is not None and _g1 - _g0 > 0.05:
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, _g0, NC_BACK_T, Z["plat"] + _lin,
                  scale=((_g1 - _g0) / 6.0, 1.0, (Z["ceil"] + 0.3 - Z["plat"] - _lin) / 7.8), name=nm + " back wall")
        if _g1 - _g0 > 0.05:                                        # (r29b: kind "unit" has no doorway in it)
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, _g0, NC_BACK_T, Z["plat"] - 2.6,
                  scale=((_g1 - _g0) / 6.0, 1.0, 2.6 / 7.8), name=nm + " back wall footing")
        for k_ in range(12):          # r32: beyond track B (B at t -NC_B_OFF: the station frame's N is the platform's side)
            s0_ = -NC_BOX + 6.0 * k_
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, s0_, NC_OUT_T - NC_B_OFF - 0.2, Z["trough"] - 1.6,
                  scale=(1.0, 1.0, 1.32), name=nm + " track wall")
        # the ceiling over the platform and the track, its lid and their collision (r29b, kind "unit": open over the
        # stairwell at the platform's end; r36: open over a lift's shaft only -- on the platform's back, or in its end
        # walkway -- the shaft's walls go on up to the room's floor)
        _wl = E.get("well")                                         # the shaft's (the stairwell's) footprint: s0, s1, t0, t1

        def _minus(r_, w_):
            """the rectangle r_ (s0, s1, t0, t1) less w_: up to four rectangles"""
            s0_, s1_, t0_, t1_ = r_
            if w_ is None or w_[1] <= s0_ or w_[0] >= s1_ or w_[3] <= t0_ or w_[2] >= t1_:
                return [r_]
            out_ = []
            if w_[0] > s0_:
                out_.append((s0_, w_[0], t0_, t1_))
            if w_[1] < s1_:
                out_.append((w_[1], s1_, t0_, t1_))
            m0_, m1_ = max(s0_, w_[0]), min(s1_, w_[1])
            if w_[2] > t0_:
                out_.append((m0_, m1_, t0_, w_[2]))
            if w_[3] < t1_:
                out_.append((m0_, m1_, w_[3], t1_))
            return [q_ for q_ in out_ if q_[1] - q_[0] > 0.02 and q_[3] - q_[2] > 0.02]

        for k_ in range(12):
            s0_ = -NC_BOX + 6.0 * k_
            for t0_, h_ in ((NC_OUT_T - NC_B_OFF, 6.0), (NC_OUT_T, 6.0), (NC_OUT_T + 6.0, 6.0), (NC_OUT_T + 12.0, 0.6)):
                for a_, b_, c_, d_ in _minus((s0_, s0_ + 6.0, t0_, t0_ + h_), _wl):
                    S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, a_, c_, Z["ceil"], scale=((b_ - a_) / 6.0, (d_ - c_) / 6.0, 1.0),
                          name=nm + " ceiling")
        for a_, b_, c_, d_ in _minus((-NC_BOX, NC_BOX, NC_OUT_T - NC_B_OFF, NC_OUT_T + 12.6), _wl):
            S.lid(a_, b_, c_, d_, Z["ceil"] + 0.35, nm + " ceiling lid")
        # the ends (faced inwards): the tunnel's mouth over the track (raised NC_MOUTH_UP: the cars clear its arch), plain
        # beside it over the end walkway, a strip over the arch, a filler to the track wall; beyond each, 9 m of tunnel
        # (the chord runs straight to +/-45 m) so the trains come out of the dark
        for s_e, psi_e in ((-NC_BOX, -90), (NC_BOX, 90)):
            s0e = s_e - (0.2 if s_e > 0 else 0.0)
            for t_m in (-3.0, -3.0 - NC_B_OFF):        # r32: A's mouth and B's beside it
                S.put(MK % "wall_hole_h800_l600_a", KIT["wall_hole_h800_l600_a"], psi_e, s0e, t_m,
                      Z["trough"] - 1.6 + NC_MOUTH_UP, name=nm + " tunnel mouth")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, 3.0, Z["plat"] - 2.6, scale=(0.95, 1.0, 1.08),
                  name=nm + " end wall")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, NC_OUT_T - NC_B_OFF,
                  Z["trough"] - 1.6 + NC_MOUTH_UP + 8.0, scale=(1.1 + NC_B_OFF / 6.0, 1.0, 0.25), name=nm + " end wall")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, NC_OUT_T - NC_B_OFF, Z["trough"] - 1.6,
                  scale=(0.1, 1.0, 1.03 + NC_MOUTH_UP / 7.8), name=nm + " end wall")
            s0t = s_e if s_e > 0 else s_e - NC_STUB
            _sz = (NC_MOUTH_UP + 7.35) / 7.8                          # up to the tunnel's roof
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, s0t, -3.2 - NC_B_OFF, Z["trough"] - 1.6,
                  scale=(NC_STUB / 6.0, 1.0, _sz), name=nm + " tunnel wall")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0t, 3.0, Z["trough"] - 1.6, scale=(NC_STUB / 6.0, 1.0, _sz),
                  name=nm + " tunnel wall")
            for t_r in (-3.0, -3.0 - NC_B_OFF):
                S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, s0t, t_r, Z["tun_roof"], scale=(NC_STUB / 6.0, 1.0, 1.0),
                      name=nm + " tunnel roof")
            S.lid(s0t, s0t + NC_STUB, -3.2 - NC_B_OFF, 3.2, Z["tun_roof"] + 0.35, nm + " tunnel lid")
        # r29b: the entrance -- the staircase to the booth upstairs, its real door (build29_ncart_entr.py); EXIT over its way
        ENT = build_entrance(LN, S, E)
        p.folder("CP NCART %s %s %s (r29)" % (LN["name"], _sid, _snm), LN["color"])
        if ENT.get("exit"):           # r36: on the lift's shaft over its door, or on the lintel over the passage's mouth
            _ex_p, _ex_z, _ex_h = (ENT["exit"][0], ENT["exit"][1]), ENT["exit"][2], ENT["exit"][3]
        elif E["kind"] == "unit":     # r29b: on the stairwell's face over its door, read from the platform
            _ex_p, _ex_h, _ex_z = S.xy(_wl[0] - 0.03, ENT["door_t"]), heading_of((-S.U[0], -S.U[1])), Z["plat"] + 3.75
        else:
            _ex_p, _ex_h = S.xy((_g0 + _g1) / 2.0, NC_BACK_T - 0.03), heading_of(_toN)
            _ex_z = Z["plat"] + (3.3 if E["kind"] == "along" else 5.05)
        plate_text("EXIT", _ex_p[0], _ex_p[1], _ex_z, _ex_h, scale=0.8, app=GLOW, name=nm + " exit sign")
        plate_text("TO " + E["spec"].get("to", "THE PALACE"), _ex_p[0], _ex_p[1], _ex_z - 0.25 - 0.32, _ex_h, scale=0.42,
                   app=GLOW, name=nm + " exit way sign")
        # the platform's furniture along the back wall: benches in pairs (facing the track), timetables, the route map, a
        # vending machine; NCART signs high on the wall; the station's name over the track in lit letters; the line board.
        # r29b: each where it was, or the nearest place clear of the stairs' way (and of what is already there)
        _occ = [(_g0 - 0.5, _g1 + 0.5)] if E["kind"] != "unit" else [(_wl[0] - 3.0, NC_BOX)]       # (unit: the way to its door)
        _occ_hi = [(_g0 - 1.2, _g1 + 1.2)] if E["kind"] != "unit" else [(_wl[0] - 3.0, NC_BOX)]

        def _free(s_c, w, occ):
            for k_f in range(0, 240):
                for sg_f in ((1,) if k_f == 0 else (1, -1)):
                    s_f_ = s_c + sg_f * k_f * 0.25
                    a_f, b_f = s_f_ - w / 2.0, s_f_ + w / 2.0
                    if a_f < -NC_PLAT_HALF + 0.3 or b_f > NC_PLAT_HALF - 0.3:
                        continue
                    if all(b_f <= o0 or a_f >= o1 for o0, o1 in occ):
                        occ.append((a_f - 0.3, b_f + 0.3))
                        return s_f_
            raise AssertionError("ncart: no room on %s's platform for a %.1f m piece near %.1f" % (_snm, w, s_c))

        _moved = []
        for s_b0 in NC_BENCHES:
            s_b = _free(s_b0, 4.4, _occ)
            if abs(s_b - s_b0) > 1e-6:
                _moved.append("bench %.0f->%.2f" % (s_b0, s_b))
            for ds_ in (-1.08, 1.08):
                x_, y_ = S.xy(s_b + ds_, NC_BACK_T - 0.33)
                p.mesh(NC_BENCH, (x_, y_, Z["plat"]), yaw=(S.yaw + 180.0) % 360.0, app="darkgrey_ep1", name=nm + " bench")
            S.box(s_b - 2.1, s_b + 2.1, NC_BACK_T - 0.65, NC_BACK_T, Z["plat"], Z["plat"] + 1.0, nm + " bench collision")
        _vl = VEND_LOOKS[len(NC_REC) % len(VEND_LOOKS)]
        _vw, _vb, _vf = body(_vl)
        _vs = _free(NC_VEND_S, _vw + 0.3, _occ)
        x_, y_ = S.xy(_vs, NC_BACK_T - _vb - 0.03)
        p.entity(VEND, (x_, y_, Z["plat"]), yaw=heading_of(_toN), app=_vl, name=nm + " vending machine")
        S.box(_vs - _vw / 2.0, _vs + _vw / 2.0, NC_BACK_T - _vb - _vf - 0.03, NC_BACK_T, Z["plat"], Z["plat"] + 2.0,
              nm + " vending machine collision")
        for s_g0 in (-18.0, 18.0):
            s_g = _free(s_g0, 3.6, _occ_hi)
            x_, y_ = S.xy(s_g, NC_BACK_T - 0.02)
            p.mesh(NC_SIGN, (x_, y_, Z["plat"] + 3.6), yaw=(S.yaw + 180.0) % 360.0, scale=0.8, name=nm + " ncart sign")
        for s_g in (-15.0, 15.0):
            plate_text(_snm.upper(), *S.xy(s_g, NC_OUT_T - NC_B_OFF + 0.25), Z["train_top"] + 0.6, heading_of(S.N), scale=0.9,
                       app=GLOW, name=nm + " name sign")
        _boards = []                         # r31: the timetables' bodies and screens (each game draws our countdown on them)
        for s_t0 in NC_TIMETABLES:
            s_t = _free(s_t0, 1.1, _occ)
            _boards.append(nc_board(S, s_t, Z["plat"], nm))
        _psd = psd_build(LN, S, Z["plat"], nm)       # r31: the platform screen doors along the edge
        if ENT.get("board"):                         # r31: a penthouse hall's board (up in the hall)
            _boards.append(ENT["board"])
        _ms = _free(NC_MAP_S, 2.3, _occ)
        x_, y_ = S.xy(_ms, NC_BACK_T - 0.01)
        p._element(nm + " route map", {"Kind": 6, "Resource": NC_MAP, "Appearance": "default", "ResourceExtension": ".ent"},
                   (x_, y_, Z["plat"] + 1.35), yaw=(S.yaw + 90.0) % 360.0)
        if _moved:
            _logN("%s %s: platform furniture moved clear of the stairs: %s" % (_sid, _snm, ", ".join(_moved)))
        x_, y_ = S.xy(1.05, NC_OUT_T - NC_B_OFF)                     # its board (local y -4.2..+2.1) centred on the middle
        p.mesh(NC_LINES, (x_, y_, Z["ceil"] - 0.55), yaw=(S.yaw - 90.0) % 360.0, app="line_a", name=nm + " line board")
        # light: two rows down the platform, the track's side, the tunnel mouths' warning lamps
        for k_ in range(11):
            s_l = -NC_PLAT_HALF + 6.0 * k_
            S.light(s_l, 5.3, Z["ceil"] - 0.25, 1200, 9, temp=5600, name=nm + " platform light")
            if k_ % 2 == 0:
                S.light(s_l, -0.5, Z["ceil"] - 0.25, 700, 8, temp=5600, name=nm + " track light")
                S.light(s_l, -0.5 - NC_B_OFF, Z["ceil"] - 0.25, 700, 8, temp=5600, name=nm + " track light")
        for s_m in (-NC_BOX + 0.6, NC_BOX - 0.6):
            for t_m in (0.0, -NC_B_OFF):
                S.light(s_m, t_m, Z["train"] + 4.0, 300, 5, color=(1.0, 0.25, 0.15), name=nm + " mouth lamp")
        # collision: the platform and its walkways (one slab), the edge's waist rail (a train is boarded with E, not on foot),
        # the back wall either side of the doorway, the lobby, the ends, the ceiling
        S.box(-NC_BOX, NC_BOX, NC_PLAT_T0, NC_BACK_T, Z["plat"] - 1.2, Z["plat"], nm + " platform collision")
        S.box(-NC_BOX, NC_BOX, NC_PLAT_T0 - 0.15, NC_PLAT_T0, Z["plat"], Z["plat"] + 1.25, nm + " edge collision")
        for _w0, _w1 in ((-NC_BOX, _g0), (_g1, NC_BOX)):
            if _w1 - _w0 > 0.05:
                S.box(_w0, _w1, NC_BACK_T, NC_BACK_T + 0.3, Z["plat"], Z["plat"] + 5.8, nm + " back wall collision")
        if _lin is not None and _g1 - _g0 > 0.05:
            S.box(_g0, _g1, NC_BACK_T, NC_BACK_T + 0.3, Z["plat"] + _lin, Z["plat"] + 5.8, nm + " back wall collision")
        for s_e in (-NC_BOX - 0.3, NC_BOX):
            S.box(s_e, s_e + 0.3, NC_PLAT_T0 - 0.2, NC_BACK_T, Z["plat"], Z["plat"] + 5.8, nm + " end collision")
        for a_, b_, c_, d_ in _minus((-NC_BOX, NC_BOX, NC_OUT_T - NC_B_OFF, NC_BACK_T + 0.3), _wl):    # (open over a well)
            S.box(a_, b_, c_, d_, Z["ceil"], Z["ceil"] + 0.4, nm + " ceiling collision")
        # the record: where a train stops (its middle at the platform's middle), the boarding strip and where riders step
        # out (r29b: clear of the stairs' foot and its turnstiles), the entrance (its stairs, booth, door: ENT)
        _kp = ENT.get("keep")                        # r31: and clear of the stairs' turned last flight and its gate
        _ss = min((k_ * 0.5 for k_ in range(-50, 51)),
                  key=lambda v_: (not (v_ < _g0 - 2.6 or v_ > _g1 + 2.6) or (_kp is not None and _kp[0] - 1.5 < v_ < _kp[1] + 1.5),
                                  abs(v_)))
        _bx, _by = S.xy(_ss, NC_PLAT_T0 + 1.2)
        _ex, _ey = S.xy(_ss, (NC_PLAT_T0 + NC_BACK_T) / 2.0)
        # r32: track B's train stands across from A's (the station's middle projected onto B's straight chord)
        _i0 = LN["st_edge"][_sid]
        _ab, _bb = LN["vertsB"][_i0], LN["vertsB"][(_i0 + 1) % len(LN["vertsB"])]
        _ub = _unitN((_bb[0] - _ab[0], _bb[1] - _ab[1]))
        _sB = LN["lenB"][_i0] + (S.O[0] - _ab[0]) * _ub[0] + (S.O[1] - _ab[1]) * _ub[1]
        NC_REC.append({"id": _sid, "line": LN["id"], "name": _snm, "th": _sth, "s": round(S.s_mid, 3), "sB": round(_sB, 3),
                       "yaw": round(S.yaw, 3),
                       "o": [round(S.O[0], 3), round(S.O[1], 3)], "u": [round(S.U[0], 6), round(S.U[1], 6)],
                       "n": [round(S.N[0], 6), round(S.N[1], 6)], "side": "out" if S.out else "in",
                       "platform": {"s0": -NC_PLAT_HALF, "s1": NC_PLAT_HALF, "t0": NC_PLAT_T0, "t1": NC_BACK_T, "z": Z["plat"]},
                       "board": [round(_bx, 3), round(_by, 3), round(Z["plat"], 3)],
                       "arrive": [round(_ex, 3), round(_ey, 3), round(Z["plat"], 3), round(heading_of(S.N), 2)],
                       "entrance": ENT, "vending": _vl, "sector": "NCS" + _sid[2:], "psd": _psd, "boards": _boards})
        # the station's sector (an oriented box round the platform, the lobby and the track)
        SECTORS.insert([s_["id"] for s_ in SECTORS].index("LX"), {
            "id": "NCS" + _sid[2:], "name": "NCART %s station" % _snm, "kind": "obox",
            "x": round(S.xy(0.0, 4.5 - NC_B_OFF / 2.0)[0], 3), "y": round(S.xy(0.0, 4.5 - NC_B_OFF / 2.0)[1], 3),
            "yaw": round(S.yaw, 3), "hx": NC_BOX + 0.5, "hy": 8.6 + NC_B_OFF / 2.0,
            "z0": Z["trough"] - 1.6, "z1": Z["ceil"] + 0.5})


    # ---- the tunnels: between the stations the line runs in a tunnel of its own -- the kit's walls (faced in), a slatted
    # roof and a dark lid over it, chord by chord (each piece 0.15 m longer at both ends: no slits at the bends) -- with
    # dim blue lamps every third chord. From a platform you look into a dark tunnel; nothing of the line shows anywhere else.
    p.folder("CP NCART %s tunnels (r29)" % LN["name"], LN["color"])
    _stch = set(LN["st_edge"].values())
    _tun, _ll = 0, 0
    _szT = (Z["tun_roof"] + 0.3 - (Z["trough"] - 1.6)) / 7.8
    # r32: one tunnel round both tracks -- each track's own wall on its far side (A's and B's chords: B's are offset, a
    # little longer or shorter), each its own roof and lid, the lamps on the walls
    _inB = LN["tB"] > 0                       # B inside the loop (the Ring and Resort Lines)
    for _i in range(len(LN["verts"])):
        if _i in _stch:
            continue
        C = _FrN(LN["verts"][_i], LN["verts"][(_i + 1) % len(LN["verts"])])
        CB = _FrN(LN["vertsB"][_i], LN["vertsB"][(_i + 1) % len(LN["vertsB"])])
        _sx, _sxB = (C.L + 0.3) / 6.0, (CB.L + 0.3) / 6.0
        if _inB:                              # A's outer wall, B's inner wall
            C.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, -0.15, -3.2, Z["trough"] - 1.6, scale=(_sx, 1.0, _szT),
                  name="ncart tunnel wall")
            CB.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, -0.15, 3.0, Z["trough"] - 1.6,
                   scale=(_sxB, 1.0, _szT), name="ncart tunnel wall")
        else:                                 # A's inner wall, B's outer wall
            C.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, -0.15, 3.0, Z["trough"] - 1.6, scale=(_sx, 1.0, _szT),
                  name="ncart tunnel wall")
            CB.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, -0.15, -3.2, Z["trough"] - 1.6,
                   scale=(_sxB, 1.0, _szT), name="ncart tunnel wall")
        C.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, -0.15, -3.0, Z["tun_roof"], scale=(_sx, 1.0, 1.0), name="ncart tunnel roof")
        CB.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, -0.15, -3.0, Z["tun_roof"], scale=(_sxB, 1.0, 1.0),
               name="ncart tunnel roof")
        C.lid(-0.15, C.L + 0.15, -3.2, 3.2, Z["tun_roof"] + 0.35, "ncart tunnel lid")
        CB.lid(-0.15, CB.L + 0.15, -3.2, 3.2, Z["tun_roof"] + 0.35, "ncart tunnel lid")
        _tun += 1
        if _tun % 3 == 1:
            C.light(C.L / 2.0, -2.7 if _inB else 2.7, Z["deck"] + 3.6, 260, 9, color=(0.35, 0.55, 1.0), name="ncart tunnel lamp")
            CB.light(CB.L / 2.0, 2.7 if _inB else -2.7, Z["deck"] + 3.6, 260, 9, color=(0.35, 0.55, 1.0),
                     name="ncart tunnel lamp")
            _ll += 2
    _logN("%s: tunnels: %d chords between the stations, %d lamps" % (LN["name"], _tun, _ll))
    LN["tunnel_chords"], LN["tunnel_lamps"] = _tun, _ll

    NC_LINES_BUILT.append(LN)

# ---- r29b: the train elevator joining the four lines (spurs under the south walkways, a shaft by the core)
exec(open("build29_ncart_lift.py").read())
# ---- r30: the floor under every track (the ride in the real train keeps the rider's body there)
exec(open("build30_ncart_floor.py").read())

# ---- r29b: the entrances are the stations' own now (build29_ncart_entr.py: stairs, booths, real doors); r29's staff
# doors on the walls and their lift lobbies are gone
NC_DOORS = []
# the casino's record follows (the world checks count its light bars, grilles and objects against it)
_cas_n = lambda n_: sum(1 for o_ in CASINO_P.added.values() if o_["Name"] == n_)
_cas_gone = [g_ for why_, gs_ in NCE["removed"] for g_ in gs_ if why_ in [s_[1] for s_ in NC_LINE_SPECS[0]["stations"]]]
NC_CASINO = {"booths": sum(1 for s_ in NCE["stations"].values() if s_["kind"] == "along" and s_["door"] and
                           s_.get("sector", "").startswith("NCE") and int(s_["sector"][3:]) <= 6),
             "lifts": sum(1 for s_ in NCE["stations"].values() if s_["kind"] == "along" and s_.get("lift")),
             "removed": len(_cas_gone), "light_bars_before": CAS20["light_bars"],
             "grilles_before": dict(CAS20["grilles"]).get("supply"), "meshes_before": (CAS20.get("objects") or {}).get("meshes")}
CAS20["light_bars"] = _cas_n("galleria casino light bar")
CAS20["grilles"]["supply"] = _cas_n("galleria casino supply grille")
CAS20["grilles"]["return"] = _cas_n("galleria casino return grille")
NC_CASINO["palms_before"] = CAS20["counts"].get("palms")             # a planter a booth made room for goes with its collision
CAS20["counts"]["palms"] = sum(1 for c_ in CASINO_P.collisions.values() if c_.get("Name") == "galleria casino planter collision")
CAS20["objects"] = {"meshes": len(CASINO_P.added), "elements": len(CASINO_P.elements), "collisions": len(CASINO_P.collisions),
                    "lights": CASINO_P.count["lights"]}
CAS20["ncart_doors"] = []
_logN("the casino: %d NCART booths, %d lifts; %d things made room (%s); %d light bars, %d supply and %d return grilles left (were %d, "
      "%d); %d meshes (were %s)" % (NC_CASINO["booths"], NC_CASINO["lifts"], len(_cas_gone), ", ".join(sorted(set(_cas_gone)))[:200],
                                     CAS20["light_bars"], CAS20["grilles"]["supply"], CAS20["grilles"]["return"],
                                     NC_CASINO["light_bars_before"], NC_CASINO["grilles_before"], CAS20["objects"]["meshes"],
                                     NC_CASINO["meshes_before"]))
_logN("entrances: %d stations (%s); floors cut: %d tiles (%d fillers, %d edge strips), %d collision boxes (%d pieces, %d edge "
      "strips); %d doors D%s..D%s" % (
    len(NCE["stations"]), ", ".join("%s %s" % (k_, v_["kind"]) for k_, v_ in sorted(NCE["stations"].items(), key=lambda kv: int(kv[0][2:]))),
    NCE_CUT["meshes"], NCE_CUT["fillers"], NCE_CUT["patches"], NCE_CUT["boxes"], NCE_CUT["box_pieces"], NCE_CUT["box_patches"],
    len(NCE["doors"]),
    NCE["doors"][0][1:] if NCE["doors"] else "-", NCE["doors"][-1][1:] if NCE["doors"] else "-"))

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
for _off, _rotN in ((3.6, 0.0), (-3.6, 180.0)):            # the tunnel's two walls, 3.6 m either side of the car's middle
    for _k in range(5):
        _sc = -12.0 + 6.0 * _k
        _wx, _wy = _rx + _rn[0] * _off + _ru[0] * _sc, _ry + _rn[1] * _off + _ru[1] * _sc
        p.mesh(MK % "wall_l600_h800_a", (_wx, _wy, _RZ - 2.0), yaw=(_mN.degrees(_mN.atan2(_ru[1], _ru[0])) + _rotN) % 360.0,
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

# ---- the trains (each game's props on the server's clock: shared/ncart.lua, client/ncart.lua): NC_TRAIN (r31: made
# before the stations -- their platform screen doors know where a standing train's doors are)
_logN("r31: platform screen doors at %d stations (%d doorways, %d glass runs, r34: %d transoms, the glass %.2f m high to the "
      "ceiling); the occluders go after the map boards (build5.py)" % (NC31_PSD["stations"], NC31_PSD["doorways"],
                                                                        NC31_PSD["glass"], NC31_PSD.get("transoms", 0), PSD_H))
p = _MAINN
R29_LAYOUT["ncart"] = {
    "file": os.path.basename(_ncart_path),
    "lines": [{"id": l_["id"], "name": l_["name"], "where": l_["where"], "color": l_["color"], "r": l_["r"],
               "loop": round(l_["loop"], 3), "trains": l_["trains"],
               "stations": [s_[0] for s_ in sorted(l_["stations"], key=lambda s_: s_[2])],
               "verts": [[round(x_, 3), round(y_, 3)] for x_, y_ in l_["verts"]],
               "vertsB": [[round(x_, 3), round(y_, 3)] for x_, y_ in l_["vertsB"]], "tB": l_["tB"],
               "loopB": round(l_["loopB"], 3), "troughsB": l_["troughsB"],
               "z": {k_: round(v_, 3) for k_, v_ in l_["z"].items()},
               "troughs": l_["troughs"], "tunnel_chords": l_["tunnel_chords"], "tunnel_lamps": l_["tunnel_lamps"]}
              for l_ in NC_LINES_BUILT],
    "stations": NC_REC, "entrances": {k_: {kk_: vv_ for kk_, vv_ in v_.items() if kk_ not in ("removed", "floor_cut")}
                                       for k_, v_ in NCE["stations"].items()},
    "seats": NC_SEATS, "casino": NC_CASINO,
    "ride": {"x": round(_rx, 3), "y": round(_ry, 3), "z": _RZ, "yaw": round(_ryaw, 2), "sector": "NCR"},
    "train": NC_TRAIN, "timing": {"speed": 20.0, "accel": 1.2, "dwell": 20.0, "doors_close": 4.0},
    "lift": NCL_REC,
    "lifts": NCL_LIFTS,             # r36: every station's entrance lift (build36_ncart_lifts.py; server/lifts.lua runs them)
    "floor": {k_: v_ for k_, v_ in NCF.items() if k_ != "lines"},
    "counts": {"troughs": _nt, "meshes": len(NCART_P.added), "elements": len(NCART_P.elements),
               "collisions": len(NCART_P.collisions), "doors": len(NCE["doors"]),
               "removed": sum(len(g_) for w_, g_ in NCE["removed"]), "floor_cut": dict(NCE_CUT)},
}
_logN("%d lines, %d stations, %d troughs; %d entrances with real doors; the ride car at %.1f deg r %.1f, %d seats; the "
      "project: %d meshes, %d elements, %d collision boxes" % (
          len(NC_LINES_BUILT), len(NC_REC), _nt, len(NCE["doors"]), NC_RIDE_TH, NC_RIDE_R,
          len(NC_SEATS), len(NCART_P.added), len(NCART_P.elements), len(NCART_P.collisions)))
