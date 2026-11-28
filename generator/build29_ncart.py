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

NC_R = 280.0                              # the line's radius (the trench's bottom)
NC_TROUGH_Z = 4096.725                    # the troughs' origin: bottom 4095.2 (over the trench everywhere), top 4098.25
NC_TROUGH_TOP = NC_TROUGH_Z + 1.525      # its deck (rays: 4098.25 at the sides, 4098.23 between the grooves at +/-1.375)
# the trains: the city's NCART unit (public_train: back + a + front, 20.75 m, nose on local +y). Rays 2026-11-27 on one
# placed alone: its floor 0.10 m over its pivot, the underframe down to -0.55 (1 m wide), the roof +3.41 (+3.85 at
# its fins), its sides +/-2.44 (2.51 at +0.5, 1.72 at 0.0, 2.58 at most)
NC_TRAIN_Z = NC_TROUGH_TOP + 0.58         # a train's pivot: the underframe 3 cm over the deck
NC_TRAIN_TOP = NC_TRAIN_Z + 3.85
NC_PLAT = NC_TRAIN_Z + 0.10               # the platform's top = the trains' floor
NC_CEIL = NC_PLAT + 5.7                   # the station's ceiling (the tiles' undersides)
NC_EDGE_MAX = 15.0                        # the polyline's chords between stations
NC_ST_LEN = 90.0                          # a station's straight chord (15 m troughs x 6)
NC_BOX = 36.0                             # the station's box: +/- 36 m along its chord from the middle
NC_PLAT_HALF = 30.0                       # the platform: +/- 30 m
NC_PLAT_T0 = 2.45                         # across: its edge 2.45 m in from the track's centre (the trains'
                                          # sides overhang it a little above the floor, as at a real platform)
NC_BACK_T = 8.5                           # the back wall's face
NC_OUT_T = -3.6                           # the wall behind the track
NC_LOBBY = (-6.0, 0.0, 8.7, 12.5)         # the lift lobby behind the back wall: s0, s1, t0, t1 (one 6 m wall bay)
NC_STATIONS = [("NC1", "Casino East", -66.0), ("NC2", "Table Games", -12.0), ("NC3", "Starlight Lounge", 42.0),
               ("NC4", "Cashier", 96.0), ("NC5", "Champagne Bar", 172.5), ("NC6", "Casino West", 240.0)]
NC_RIDE_TH, NC_RIDE_R = 135.0, 267.5      # the hidden car: at the loop's inside, between Cashier and Champagne Bar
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
assert NC_PLAT - 0.2 > NC_TROUGH_TOP and NC_CEIL - NC_TRAIN_TOP > 1.5, "the platform over the deck, the ceiling over the trains"
assert NC_TROUGH_Z - 1.6 + NC_MOUTH_UP + 6.91 - 1.0 > NC_TRAIN_Z + 3.0 + 0.05, "the trains clear the mouths' arches"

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


# ---- the line: a closed polyline on r 280 -- each station a 90 m chord, the arcs between them ~15 m chords
NC_HALF = _mN.degrees(_mN.asin(NC_ST_LEN / 2.0 / NC_R))       # a station chord's half-angle (9.25 deg)
_stN = sorted(NC_STATIONS, key=lambda s_: s_[2])
NC_VERTS = []                     # [(x, y)] round the loop, counter-clockwise (the trains' way)
NC_ST_EDGE = {}                   # station id -> the index of its chord's first vertex
for _i, (_sid, _snm, _sth) in enumerate(_stN):
    _nx = _stN[(_i + 1) % len(_stN)][2] + (360.0 if _i == len(_stN) - 1 else 0.0)
    NC_ST_EDGE[_sid] = len(NC_VERTS)
    NC_VERTS.append(P(_sth - NC_HALF, NC_R))
    _a0, _a1 = _sth + NC_HALF, _nx - NC_HALF                 # the arc to the next station's chord
    assert _a1 - _a0 > 20.0, ("stations too close", _sid)
    _n = int(_mN.ceil(_mN.radians(_a1 - _a0) * NC_R / NC_EDGE_MAX))
    for _k in range(_n):
        NC_VERTS.append(P(_a0 + (_a1 - _a0) * _k / _n, NC_R))
NC_LEN = [0.0]                    # arc length along the loop at each vertex
for _i in range(len(NC_VERTS)):
    _a, _b = NC_VERTS[_i], NC_VERTS[(_i + 1) % len(NC_VERTS)]
    NC_LEN.append(NC_LEN[-1] + _mN.hypot(_b[0] - _a[0], _b[1] - _a[1]))
NC_LOOP = NC_LEN[-1]
_logN("the loop: %d chords, %.1f m round (r %.1f), stations at %s" % (len(NC_VERTS), NC_LOOP, NC_R,
                                                                       ", ".join("%.1f" % s_[2] for s_ in _stN)))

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


def trough_chord(a, b, name="ncart trough"):
    """A run of 15 m troughs from a to b (design xy): the channel's local -y along a->b, scaled to fit."""
    L_ = _mN.hypot(b[0] - a[0], b[1] - a[1])
    n = max(1, int(_mN.ceil(L_ / 15.0 - 1e-6)))
    d = _unitN((b[0] - a[0], b[1] - a[1]))
    yaw = _mN.degrees(_mN.atan2(d[0], -d[1]))
    for k in range(n):
        o = (a[0] + d[0] * L_ * k / n, a[1] + d[1] * L_ * k / n)
        p.mesh(TROUGH, (o[0], o[1], NC_TROUGH_Z), yaw=yaw, scale=(1.0, L_ / n / 15.0, 1.0), name=name)
    return n


p.folder("CP NCART line (r29)", "#E8B04A")
_nt = 0
for _i in range(len(NC_VERTS)):
    _nt += trough_chord(NC_VERTS[_i], NC_VERTS[(_i + 1) % len(NC_VERTS)])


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

    def __init__(self, sid, name, th):
        i0 = NC_ST_EDGE[sid]
        _FrN.__init__(self, NC_VERTS[i0], NC_VERTS[(i0 + 1) % len(NC_VERTS)], mid=True)
        assert abs(self.L - NC_ST_LEN) < 1e-6
        self.id, self.name, self.th = sid, name, th
        self.s_mid = NC_LEN[i0] + NC_ST_LEN / 2.0                       # the platform's middle along the loop


# ---- the stations
NC_TUN_ROOF = NC_TROUGH_Z - 1.6 + NC_MOUTH_UP + 7.05      # the tunnels' slatted roof (its underside): over the mouths' arches
NC_REC = []
for _sid, _snm, _sth in NC_STATIONS:
    S = _StN(_sid, _snm, _sth)
    p.folder("CP NCART %s %s (r29)" % (_sid, _snm), "#E8B04A")
    nm = "ncart %s" % _snm.lower()
    _toN = (-S.N[0], -S.N[1])                                  # towards the track (from the back wall)
    # the platform: its concrete body (1 m; the end walkways' too) and the metro kit's tiles on it, edge to back wall
    for k_ in range(2):
        S.put(PLATFORM_BODY, (0.0, 6.0, -30.0, 0.0, 0.0, 1.0), 90, -NC_PLAT_HALF + 30.0 * k_, NC_PLAT_T0,
              NC_PLAT - 1.2, name=nm + " platform body")
    for s0_ in (-NC_BOX, NC_PLAT_HALF):
        S.put(PLATFORM_BODY, (0.0, 6.0, -30.0, 0.0, 0.0, 1.0), 90, s0_, NC_PLAT_T0, NC_PLAT - 1.2, scale=(1.0, 0.2, 1.0),
              name=nm + " platform body")
    _ty = (NC_BACK_T - NC_PLAT_T0) / 6.0

    def floor_tile(s0, t0, sy, what):
        S.put(MK % "floor_l600_a", KIT["floor_l600_a"], 0, s0, t0, NC_PLAT - 0.2, scale=(1.0, sy, 1.0), name=nm + " " + what)
        for ds_ in NC_FLOOR_SLOTS:
            S.put(MK % "floor_shield_closed_l600_a", KIT["floor_shield_closed_l600_a"], 0, s0 + ds_, t0 + 0.003 * sy,
                  NC_PLAT - 0.14, scale=(1.0, sy, 1.0), name=nm + " " + what + " cover")

    for k_ in range(12):
        floor_tile(-NC_BOX + 6.0 * k_, NC_PLAT_T0, _ty, "platform floor")
    # the yellow line along the edge (the game's road-marking paint as a decal)
    for k_ in range(12):
        x_, y_ = S.xy(-NC_BOX + 3.0 + 6.0 * k_, NC_PLAT_T0 + NC_EDGE_LINE[0])
        p._element(nm + " edge line", {"Kind": 4, "Resource": NC_LINE_DECAL, "ResourceExtension": ".mi"},
                   (x_, y_, NC_PLAT + 0.02), yaw=S.yaw, scale=(6.02, NC_EDGE_LINE[1], 0.3))
    # the lobby's floor; the back wall (the kit's walls show one face: +y, the piece turned to show it), the wall
    # behind the track
    floor_tile(NC_LOBBY[0], NC_LOBBY[2], (NC_LOBBY[3] - NC_LOBBY[2]) / 6.0, "lobby floor")
    floor_tile(NC_LOBBY[0], NC_LOBBY[2] - 0.2, 0.04, "lobby threshold")
    _bz = (NC_CEIL + 0.3 - (NC_PLAT - 2.6)) / 7.8                   # the back wall: from under the platform to the ceiling
    for k_ in range(12):
        s0_ = -NC_BOX + 6.0 * k_
        if abs(s0_ - NC_LOBBY[0]) < 1e-6:                         # the lobby's bay: the doorway (a door piece) faced
            for psi_, side_ in ((180, "back wall"), (0, "lobby wall")):   # both ways, plain beside it
                S.put(MK % "wall_door_single_l300_a", KIT["wall_door_single_l300_a"], psi_, s0_, NC_BACK_T, NC_PLAT,
                      name=nm + " %s door" % side_)
                S.put(MK % "wall_l300_a", KIT["wall_l300_a"], psi_, s0_ + 3.0, NC_BACK_T, NC_PLAT, name=nm + " " + side_)
            for s1_ in (s0_, s0_ + 3.0):
                S.put(MK % "wall_l300_a", KIT["wall_l300_a"], 180, s1_, NC_BACK_T, NC_PLAT + 3.8,
                      scale=(1.0, 1.0, (NC_CEIL + 0.3 - NC_PLAT - 3.8) / 3.8), name=nm + " back wall")
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0_, NC_BACK_T, NC_PLAT - 2.6,
                  scale=(1.0, 1.0, 0.333), name=nm + " back wall footing")
        else:
            S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0_, NC_BACK_T, NC_PLAT - 2.6,
                  scale=(1.0, 1.0, _bz), name=nm + " back wall")
        S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, s0_, NC_OUT_T - 0.2, NC_TROUGH_Z - 1.6,
              scale=(1.0, 1.0, 1.32), name=nm + " track wall")
    # the ceiling over the platform and the track
    for k_ in range(12):
        for t0_ in (NC_OUT_T, NC_OUT_T + 6.0):
            S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, -NC_BOX + 6.0 * k_, t0_, NC_CEIL, name=nm + " ceiling")
        S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, -NC_BOX + 6.0 * k_, NC_OUT_T + 12.0, NC_CEIL,
              scale=(1.0, 0.1, 1.0), name=nm + " ceiling")
    S.lid(-NC_BOX, NC_BOX, NC_OUT_T, NC_OUT_T + 12.6, NC_CEIL + 0.35, nm + " ceiling lid")
    S.lid(NC_LOBBY[0], NC_LOBBY[1], NC_LOBBY[2] - 0.2, NC_LOBBY[3] + 0.2, NC_PLAT + 3.8 + 0.35, nm + " lobby ceiling lid")
    # the ends (faced inwards): the tunnel's mouth over the track (raised NC_MOUTH_UP: the cars clear its arch), plain
    # beside it over the end walkway, a strip over the arch, a filler to the track wall; beyond each, 9 m of tunnel
    # (the chord runs straight to +/-45 m) so the trains come out of the dark
    for s_e, psi_e in ((-NC_BOX, -90), (NC_BOX, 90)):
        s0e = s_e - (0.2 if s_e > 0 else 0.0)
        S.put(MK % "wall_hole_h800_l600_a", KIT["wall_hole_h800_l600_a"], psi_e, s0e, -3.0, NC_TROUGH_Z - 1.6 + NC_MOUTH_UP,
              name=nm + " tunnel mouth")
        S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, 3.0, NC_PLAT - 2.6, scale=(0.95, 1.0, 1.08),
              name=nm + " end wall")
        S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, NC_OUT_T, NC_TROUGH_Z - 1.6 + NC_MOUTH_UP + 8.0,
              scale=(1.1, 1.0, 0.25), name=nm + " end wall")
        S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], psi_e, s0e, NC_OUT_T, NC_TROUGH_Z - 1.6,
              scale=(0.1, 1.0, 1.03 + NC_MOUTH_UP / 7.8), name=nm + " end wall")
        s0t = s_e if s_e > 0 else s_e - NC_STUB
        _sz = (NC_MOUTH_UP + 7.35) / 7.8                          # up to the tunnel's roof
        S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, s0t, -3.2, NC_TROUGH_Z - 1.6, scale=(NC_STUB / 6.0, 1.0, _sz),
              name=nm + " tunnel wall")
        S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0t, 3.0, NC_TROUGH_Z - 1.6, scale=(NC_STUB / 6.0, 1.0, _sz),
              name=nm + " tunnel wall")
        S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, s0t, -3.0, NC_TUN_ROOF, scale=(NC_STUB / 6.0, 1.0, 1.0),
              name=nm + " tunnel roof")
        S.lid(s0t, s0t + NC_STUB, -3.2, 3.2, NC_TUN_ROOF + 0.35, nm + " tunnel lid")
    # the lift lobby: walls round it (faced in), a ceiling, the lift's doors (two leaves) on its far wall
    s0_, s1_, t0_, t1_ = NC_LOBBY
    S.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, s0_, t1_, NC_PLAT, scale=(1.0, 1.0, 0.5), name=nm + " lobby wall")
    for s_w, psi_w in ((s0_ - 0.2, -90), (s1_, 90)):
        S.put(MK % "wall_l300_a", KIT["wall_l300_a"], psi_w, s_w, t0_ - 0.2, NC_PLAT, scale=(1.4, 1.0, 1.0),
              name=nm + " lobby wall")
    S.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, s0_, t0_ - 0.2, NC_PLAT + 3.8, scale=(1.0, 0.7, 1.0),
          name=nm + " lobby ceiling")
    _liftL = ((s0_ + s1_) / 2.0, t1_ - 0.13)
    for ds_ in (-0.76, 0.76):
        x_, y_ = S.xy(_liftL[0] + ds_, _liftL[1])
        p.mesh(NC_DOOR, (x_, y_, NC_PLAT), yaw=S.yaw % 360.0, name=nm + " lift door")
    xs_, ys_ = S.xy(_liftL[0], t1_ - 0.05)
    p.mesh(NC_SIGN, (xs_, ys_, NC_PLAT + 3.05), yaw=(S.yaw + 180.0) % 360.0, scale=0.45, name=nm + " lobby ncart sign")
    plate_text("TO CASINO", *S.xy(_liftL[0], t1_ - 0.08), NC_PLAT + 2.72, heading_of(_toN), scale=0.42, app=GLOW,
               name=nm + " lobby sign")
    # two turnstile gates across the lobby (the game's NCART gates); EXIT over the doorway on the platform's side
    for k_, ds_ in enumerate((-1.25, 1.35)):
        x_, y_ = S.xy((s0_ + s1_) / 2.0 + ds_, t0_ + 1.1)
        p._element(nm + " gate", {"Kind": 6, "Resource": NC_GATE, "Appearance": "default", "ResourceExtension": ".ent"},
                   (x_, y_, NC_PLAT), yaw=(S.yaw + 0.0) % 360.0)
    plate_text("EXIT", *S.xy((NC_DOORWAY[0] + NC_DOORWAY[1]) / 2.0, NC_BACK_T - 0.03), NC_PLAT + 3.3, heading_of(_toN),
               scale=0.8, app=GLOW, name=nm + " exit sign")
    S.light((s0_ + s1_) / 2.0, t0_ + 1.9, NC_PLAT + 3.4, 900, 7, temp=5200, name=nm + " lobby light")
    # the platform's furniture along the back wall: benches in pairs (facing the track), timetables, the route map, a
    # vending machine; NCART signs high on the wall; the station's name over the track in lit letters; the line board
    for s_b in NC_BENCHES:
        for ds_ in (-1.08, 1.08):
            x_, y_ = S.xy(s_b + ds_, NC_BACK_T - 0.33)
            p.mesh(NC_BENCH, (x_, y_, NC_PLAT), yaw=(S.yaw + 180.0) % 360.0, app="darkgrey_ep1", name=nm + " bench")
        S.box(s_b - 2.1, s_b + 2.1, NC_BACK_T - 0.65, NC_BACK_T, NC_PLAT, NC_PLAT + 1.0, nm + " bench collision")
    _vl = VEND_LOOKS[[s_[0] for s_ in NC_STATIONS].index(_sid) % len(VEND_LOOKS)]
    _vw, _vb, _vf = body(_vl)
    x_, y_ = S.xy(NC_VEND_S, NC_BACK_T - _vb - 0.03)
    p.entity(VEND, (x_, y_, NC_PLAT), yaw=heading_of(_toN), app=_vl, name=nm + " vending machine")
    S.box(NC_VEND_S - _vw / 2.0, NC_VEND_S + _vw / 2.0, NC_BACK_T - _vb - _vf - 0.03, NC_BACK_T, NC_PLAT, NC_PLAT + 2.0,
          nm + " vending machine collision")
    for s_g in (-18.0, 18.0):
        x_, y_ = S.xy(s_g, NC_BACK_T - 0.02)
        p.mesh(NC_SIGN, (x_, y_, NC_PLAT + 3.6), yaw=(S.yaw + 180.0) % 360.0, scale=0.8, name=nm + " ncart sign")
    for s_g in (-15.0, 15.0):
        plate_text(_snm.upper(), *S.xy(s_g, NC_OUT_T + 0.25), NC_TRAIN_TOP + 0.6, heading_of(S.N), scale=0.9, app=GLOW,
                   name=nm + " name sign")
    for s_t in NC_TIMETABLES:
        x_, y_ = S.xy(s_t, NC_BACK_T - 0.01)
        p._element(nm + " timetable", {"Kind": 6, "Resource": NC_TIMETABLE, "Appearance": "", "ResourceExtension": ".ent"},
                   (x_, y_, NC_PLAT + 1.9), yaw=(S.yaw + 90.0) % 360.0)
    x_, y_ = S.xy(NC_MAP_S, NC_BACK_T - 0.01)
    p._element(nm + " route map", {"Kind": 6, "Resource": NC_MAP, "Appearance": "default", "ResourceExtension": ".ent"},
               (x_, y_, NC_PLAT + 1.35), yaw=(S.yaw + 90.0) % 360.0)
    x_, y_ = S.xy(1.05, NC_OUT_T)                                # its board (local y -4.2..+2.1) centred on the middle
    p.mesh(NC_LINES, (x_, y_, NC_CEIL - 0.55), yaw=(S.yaw - 90.0) % 360.0, app="line_a", name=nm + " line board")
    # light: two rows down the platform, the track's side, the tunnel mouths' warning lamps
    for k_ in range(11):
        s_l = -NC_PLAT_HALF + 6.0 * k_
        S.light(s_l, 5.3, NC_CEIL - 0.25, 1200, 9, temp=5600, name=nm + " platform light")
        if k_ % 2 == 0:
            S.light(s_l, -0.5, NC_CEIL - 0.25, 700, 8, temp=5600, name=nm + " track light")
    for s_m in (-NC_BOX + 0.6, NC_BOX - 0.6):
        S.light(s_m, 0.0, NC_TRAIN_Z + 4.0, 300, 5, color=(1.0, 0.25, 0.15), name=nm + " mouth lamp")
    # collision: the platform and its walkways (one slab), the edge's waist rail (a train is boarded with E, not on foot),
    # the back wall either side of the doorway, the lobby, the ends, the ceiling
    S.box(-NC_BOX, NC_BOX, NC_PLAT_T0, NC_BACK_T, NC_PLAT - 1.2, NC_PLAT, nm + " platform collision")
    S.box(-NC_BOX, NC_BOX, NC_PLAT_T0 - 0.15, NC_PLAT_T0, NC_PLAT, NC_PLAT + 1.25, nm + " edge collision")
    S.box(-NC_BOX, NC_DOORWAY[0], NC_BACK_T, NC_BACK_T + 0.3, NC_PLAT, NC_PLAT + 5.8, nm + " back wall collision")
    S.box(NC_DOORWAY[1], NC_BOX, NC_BACK_T, NC_BACK_T + 0.3, NC_PLAT, NC_PLAT + 5.8, nm + " back wall collision")
    S.box(NC_LOBBY[0], NC_LOBBY[1], NC_LOBBY[2] - 0.3, NC_LOBBY[3], NC_PLAT - 1.0, NC_PLAT, nm + " lobby floor collision")
    S.box(NC_LOBBY[0], NC_LOBBY[1], NC_LOBBY[3], NC_LOBBY[3] + 0.3, NC_PLAT, NC_PLAT + 3.8, nm + " lobby wall collision")
    for s_w in (NC_LOBBY[0] - 0.3, NC_LOBBY[1]):
        S.box(s_w, s_w + 0.3, NC_LOBBY[2], NC_LOBBY[3], NC_PLAT, NC_PLAT + 3.8, nm + " lobby wall collision")
    S.box(NC_LOBBY[0], NC_LOBBY[1], NC_LOBBY[2], NC_LOBBY[3], NC_PLAT + 3.8, NC_PLAT + 4.1, nm + " lobby ceiling collision")
    for s_e in (-NC_BOX - 0.3, NC_BOX):
        S.box(s_e, s_e + 0.3, NC_PLAT_T0 - 0.2, NC_BACK_T, NC_PLAT, NC_PLAT + 5.8, nm + " end collision")
    S.box(-NC_BOX, NC_BOX, NC_OUT_T, NC_BACK_T + 0.3, NC_CEIL, NC_CEIL + 0.4, nm + " ceiling collision")
    # the record: where a train stops (its middle at the platform's middle), the boarding strip, the lobby's point
    # (in front of the turnstiles: E there takes the lift up; the lift down lands you there), where riders step out
    _bx, _by = S.xy(0.0, NC_PLAT_T0 + 1.2)
    _lx, _ly = S.xy(*NC_LOBBY_POINT)
    _ex, _ey = S.xy(0.0, (NC_PLAT_T0 + NC_BACK_T) / 2.0)
    NC_REC.append({"id": _sid, "name": _snm, "th": _sth, "s": round(S.s_mid, 3), "yaw": round(S.yaw, 3),
                   "o": [round(S.O[0], 3), round(S.O[1], 3)], "u": [round(S.U[0], 6), round(S.U[1], 6)],
                   "n": [round(S.N[0], 6), round(S.N[1], 6)],
                   "platform": {"s0": -NC_PLAT_HALF, "s1": NC_PLAT_HALF, "t0": NC_PLAT_T0, "t1": NC_BACK_T, "z": NC_PLAT},
                   "board": [round(_bx, 3), round(_by, 3), round(NC_PLAT, 3)],
                   "lift": [round(_lx, 3), round(_ly, 3), round(NC_PLAT, 3), round(heading_of(_toN), 2)],
                   "arrive": [round(_ex, 3), round(_ey, 3), round(NC_PLAT, 3), round(heading_of(S.N), 2)],
                   "doorway": list(NC_DOORWAY), "lobby": list(NC_LOBBY), "vending": _vl,
                   "sector": "NCS" + _sid[2:]})
    # the station's sector (an oriented box round the platform, the lobby and the track)
    SECTORS.insert([s_["id"] for s_ in SECTORS].index("LX"), {
        "id": "NCS" + _sid[2:], "name": "NCART %s station" % _snm, "kind": "obox", "x": round(S.xy(0.0, 4.5)[0], 3),
        "y": round(S.xy(0.0, 4.5)[1], 3), "yaw": round(S.yaw, 3), "hx": NC_BOX + 0.5, "hy": 8.6,
        "z0": NC_TROUGH_Z - 1.6, "z1": NC_CEIL + 0.5})

# ---- the tunnels: between the stations the line runs in a tunnel of its own -- the kit's walls (faced in), a slatted
# roof and a dark lid over it, chord by chord (each piece 0.15 m longer at both ends: no slits at the bends) -- with
# dim blue lamps every third chord. From a platform you look into a dark tunnel; nothing of the line shows anywhere else.
p.folder("CP NCART tunnels (r29)", "#E8B04A")
_stch = set(NC_ST_EDGE.values())
_tun, _ll = 0, 0
_szT = (NC_TUN_ROOF + 0.3 - (NC_TROUGH_Z - 1.6)) / 7.8
for _i in range(len(NC_VERTS)):
    if _i in _stch:
        continue
    C = _FrN(NC_VERTS[_i], NC_VERTS[(_i + 1) % len(NC_VERTS)])
    _sx = (C.L + 0.3) / 6.0
    C.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 0, -0.15, -3.2, NC_TROUGH_Z - 1.6, scale=(_sx, 1.0, _szT),
          name="ncart tunnel wall")
    C.put(MK % "wall_l600_h800_a", KIT["wall_l600_h800_a"], 180, -0.15, 3.0, NC_TROUGH_Z - 1.6, scale=(_sx, 1.0, _szT),
          name="ncart tunnel wall")
    C.put(MK % "ceiling_l600_b", KIT["ceiling_l600_b"], 0, -0.15, -3.0, NC_TUN_ROOF, scale=(_sx, 1.0, 1.0), name="ncart tunnel roof")
    C.lid(-0.15, C.L + 0.15, -3.2, 3.2, NC_TUN_ROOF + 0.35, "ncart tunnel lid")
    _tun += 1
    if _tun % 3 == 1:
        C.light(C.L / 2.0, -2.7, NC_TROUGH_TOP + 3.6, 260, 9, color=(0.35, 0.55, 1.0), name="ncart tunnel lamp")
        _ll += 1
_logN("tunnels: %d chords between the stations, %d lamps" % (_tun, _ll))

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
for _sid, _snm, _sth in NC_STATIONS:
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
    NC_DOORS.append({"station": _sid, "th": round(_best, 3), "x": round(_ix, 3), "y": round(_iy, 3), "z": C_F,
                     "heading": round(heading_of((-outw(_best)[0], -outw(_best)[1])), 2), "removed": len(_gone),
                     "door": [round(_dx, 3), round(_dy, 3), C_F, round(_dyaw, 2)]})
p = NCART_P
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
_RZ = NC_PLAT + 0.0                         # its floor: the platforms' height (the hull is 1.5 m under it here)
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
            "appearance": "on", "z": round(NC_TRAIN_Z, 3), "half_width": 2.58, "height": 3.85}
p = _MAINN
R29_LAYOUT["ncart"] = {
    "file": os.path.basename(_ncart_path), "r": NC_R, "loop": round(NC_LOOP, 3),
    "verts": [[round(x_, 3), round(y_, 3)] for x_, y_ in NC_VERTS], "z": {"trough": NC_TROUGH_Z, "deck": NC_TROUGH_TOP, "platform": NC_PLAT,
                                                                           "train": round(NC_TRAIN_Z, 3), "ceiling": NC_CEIL},
    "stations": NC_REC, "doors": NC_DOORS, "seats": NC_SEATS, "casino": NC_CASINO,
    "ride": {"x": round(_rx, 3), "y": round(_ry, 3), "z": _RZ, "yaw": round(_ryaw, 2), "sector": "NCR"},
    "train": NC_TRAIN, "timing": {"trains": 3, "speed": 16.0, "accel": 1.1, "dwell": 24.0, "doors_close": 4.0},
    "counts": {"troughs": _nt, "tunnel_chords": _tun, "tunnel_lamps": _ll, "meshes": len(NCART_P.added), "elements": len(NCART_P.elements),
               "collisions": len(NCART_P.collisions)},
}
_logN("%d troughs, %d tunnel lamps; stations %s; casino doors at %s (%d light bars/grilles moved out of their bays); the ride "
      "car at %.1f deg r %.1f, %d seats; the project: %d meshes, %d elements, %d collision boxes" % (
          _nt, _ll, ", ".join("%s %s" % (r_["id"], r_["name"]) for r_ in NC_REC),
          ", ".join("%.2f" % d_["th"] for d_ in NC_DOORS), sum(d_["removed"] for d_ in NC_DOORS), NC_RIDE_TH, NC_RIDE_R,
          len(NC_SEATS), len(NCART_P.added), len(NCART_P.elements), len(NCART_P.collisions)))
