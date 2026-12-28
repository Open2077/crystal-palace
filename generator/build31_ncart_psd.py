# r31: NCART's platform screen doors and station boards -- exec'd by build29_ncart.py before its station loop (helpers the
# loop calls for every platform); and the NCART project's occluders, after it (nc31_occluders_off).
#
# The platform screen doors: "make sure you properly sync the trains doors between players with the rust server" (the
# owner, 2026-11-30) and the stairs that ran players into the train (2026-11-29). A glass screen along every platform's
# edge, its collision from the floor to 4.6 m (nobody walks, jumps or climbs onto the track), with a doorway where each
# passenger door of a standing train is (two per unit: the city train's back and middle parts, Studio previews of
# public_train_a_back / public_train_a, 2026-12-01). The doorways' sliding leaves are the game's own (client/ncart.lua):
# they open and close on the server's word about the train's doors (server/ncart.lua), so every player sees them move at
# the same moment. The doorways' collision stays shut: a train is boarded with E, not on foot.
#
# The station boards: the platform's two timetables were the game's NcartTimetable device, whose screen counts down on its
# own clock -- never our trains'. Now its body (monitor_device_c, the device's own housing) and its screen panel
# (monitor_device_c_screen_a, look "off") are plain meshes; each game puts its own panel over the near station's and
# draws the countdown of our trains on it (Open77.screens: client/ncart.lua).
#
# r34 (the owner, 2026-12-01): "the glass barrier needs to cover the carts fully wrapping around them" and "the ncart tv is
# now showing a black page". The glass now runs from the platform's floor to the station's ceiling along the whole platform
# (5.7 m: the cars, 3.75 m over the floor, behind glass from end to end, the station's end walls closing it round), a
# glass transom over every doorway from the leaves' top to the ceiling (the leaves stay the game's, 2.05 m, sliding on the
# server's word); its collision to the ceiling.
#
# r42 (the owner, 2026-12-28): "ncart station screens dont work right either they arent displaying the arrival and
# departure correctly". A game's own panel is a world screen, which only game build 2.5 can draw: on 2.51 the device's own
# countdown showed, never our trains'. The boards are now things, not screens: a wall board a line (models/m_board.py),
# with the line's stops and YOU ARE HERE at the station's own, and windows behind which each game rolls strips of
# numerals (client/ncart_board.lua). The device is gone.
import math as _m31p
import os as _os31p
import sys as _sys31p

PSD_T = 2.95                # the glass pane across the platform: 0.5 m in from the platform's edge (2.45), 0.37 m from a
                            # train's widest (2.58)
PSD_PANE = 0.206            # the Arasaka glass wall's pane is this far in front of its wall line (rays in NCWE Studio,
                            # 2026-12-01: the line at 2.80 put the pane at 2.594 -- 1.4 cm from a train); the mesh reaches
                            # 0.452 m back from the line: with the line at PSD_T + PSD_PANE, all of it beyond t 2.70
PSD_H = 5.70                # r34: the glass's height -- the platform's floor to the station's ceiling (Z["ceil"]: the
                            # ceiling kit's 0.3 m slab hides its top); r31: 2.20
PSD_OPEN_W = 2.60           # a doorway (the train's double doors: 2.4..2.5 m between their frames)
PSD_LEAF_H = 2.05           # the leaves (the game's: client/ncart.lua): two per doorway, 1.3 m each
PSD_TRANSOM_Z = 2.12        # r34: the glass over a doorway, from this far over the floor to the ceiling
PSD_COLL_TOP = 5.70         # the collision this far over the platform's floor (r34: to the ceiling; r31: 4.60)
PSD_LAMP_Z = 2.45           # a doorway's lamp (r31's: the glass's top + 0.25)
PSD_UNIT_DOORS = (-6.81, -0.39)     # a unit's two passenger doors, along its nose from its pivot (m)
_sys31p.path.insert(0, _os31p.path.join(_os31p.path.dirname(_os31p.path.abspath("build5.py")), "models"))
import m_board as _MB31  # noqa: E402
NC_BOARD_KEY = {"PL": "pl", "RL": "rl", "RS": "rs", "PH": "ph"}      # a line's board (m_board.LINES)
NC_BOARD_W = _MB31.W + 0.11                                         # its housing across (m), and its height
NC_BOARD_H = _MB31.H + 0.11
NC_BOARD_Z = 1.95                                                   # its middle over the floor: from 0.75 to 3.15 m, under the
                                                                    # NCART signs (their lower edge 3.25 m)
NC31_PSD = {"stations": 0, "doorways": 0, "glass": 0}
for _sp31 in NC_LINE_SPECS:                                         # a board prints its line's stops in the order round the loop: the trains'
    assert [s_.lower() for s_ in _MB31.LINES[NC_BOARD_KEY[_sp31["id"]]][2]] == [s_[1].lower() for s_ in sorted(_sp31["stations"], key=lambda s_: s_[2])], \
        ("models/m_board.py: the stops of %s are not the line's" % _sp31["name"])


def _nc31_line_point(LN, s):
    V = LN["verts"]
    n = len(V)
    cum = [0.0]
    for i in range(n):
        a, b = V[i], V[(i + 1) % n]
        cum.append(cum[-1] + _m31p.hypot(b[0] - a[0], b[1] - a[1]))
    s %= cum[-1]
    for i in range(n):
        if cum[i] <= s <= cum[i + 1]:
            a, b = V[i], V[(i + 1) % n]
            f = (s - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
            return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
    return V[0]


def psd_line_sign(LN, S):
    """+1 when the trains run along the station frame's +s (its U), -1 against it."""
    ax, ay = _nc31_line_point(LN, S.s_mid - 1.0)
    bx, by = _nc31_line_point(LN, S.s_mid + 1.0)
    d = (bx - ax) * S.U[0] + (by - ay) * S.U[1]
    assert abs(abs(d) - 2.0) < 0.05, ("ncart psd: the track is not straight through", S.name, d)
    return 1 if d > 0 else -1


def psd_doorways(LN, S):
    """Where a standing train's passenger doors are, in the station frame's s (its middle stands at the platform's
    middle: shared/ncart.lua's unitAt -- unit u's middle ((units - 1) / 2 - u) * pitch ahead of it, its pivot the
    (back - front) / 2 from there)."""
    T_ = NC_TRAIN
    pitch = T_["unit_len"] + T_["gap"]
    off = (T_["back"] - T_["front"]) / 2.0
    sg = psd_line_sign(LN, S)
    out = []
    for u in range(T_["units"]):
        sm = ((T_["units"] - 1) / 2.0 - u) * pitch
        for dy in PSD_UNIT_DOORS:
            out.append(round(sg * (sm + off + dy), 3))
    out.sort()
    for a_, b_ in zip(out, out[1:]):
        assert b_ - a_ > PSD_OPEN_W + 0.4, ("ncart psd: doorways overlap", S.name, out)
    assert all(abs(v_) + PSD_OPEN_W / 2.0 < NC_PLAT_HALF for v_ in out), ("ncart psd: a doorway off the platform", out)
    return out, sg


def psd_build(LN, S, z_p, nm):
    """The glass screen along the platform's edge, its doorways open (the leaves are the game's), its collision."""
    doors, sg = psd_doorways(LN, S)
    edges = [-NC_BOX]
    for d_ in doors:
        edges += [d_ - PSD_OPEN_W / 2.0, d_ + PSD_OPEN_W / 2.0]
    edges.append(NC_BOX)
    face = (S.N[0], S.N[1])                                    # towards the platform
    n_g = 0
    for i_ in range(0, len(edges), 2):
        a_, b_ = edges[i_], edges[i_ + 1]
        if b_ - a_ < 0.1:
            continue
        chord_wall(S.xy(a_, PSD_T + PSD_PANE), S.xy(b_, PSD_T + PSD_PANE), z_p, wall_rows(GLASS_RAIL, PSD_H, PSD_H), face,
                   name=nm + " platform screen", collision=False)
        n_g += 1
    # r34: over each doorway, glass from the leaves' top to the ceiling (the doorway's own width, flush with the screen)
    n_t = 0
    for d_ in doors:
        a_, b_ = d_ - PSD_OPEN_W / 2.0, d_ + PSD_OPEN_W / 2.0
        chord_wall(S.xy(a_, PSD_T + PSD_PANE), S.xy(b_, PSD_T + PSD_PANE), z_p + PSD_TRANSOM_Z,
                   wall_rows(GLASS_RAIL, PSD_H - PSD_TRANSOM_Z, PSD_H - PSD_TRANSOM_Z), face, name=nm + " platform screen transom",
                   collision=False)
        n_t += 1
    S.box(-NC_BOX, NC_BOX, PSD_T - 0.08, PSD_T + 0.08, z_p - 0.2, z_p + PSD_COLL_TOP, nm + " platform screen collision")
    # a lamp over each doorway, the line's colour, low (the doors' light)
    for d_ in doors:
        x_, y_ = S.xy(d_, PSD_T + 0.25)
        p.light((x_, y_, z_p + PSD_LAMP_Z), 160, 3.0, color=_hexE(LN["color"]), name=nm + " platform door lamp")
    NC31_PSD["stations"] += 1
    NC31_PSD["doorways"] += len(doors)
    NC31_PSD["glass"] += n_g
    NC31_PSD["transoms"] = NC31_PSD.get("transoms", 0) + n_t
    return {"t": PSD_T, "z": round(z_p, 3), "h": PSD_LEAF_H, "w": PSD_OPEN_W, "glassH": PSD_H, "transomZ": PSD_TRANSOM_Z,
            "doors": doors, "dir": sg, "span": [-NC_BOX, NC_BOX]}


def nc_board_at(lid, stop, x_, y_, z_, front, nm):
    """A line's departure board, its middle at x, y, z on the wall's face, its front along `front` (x, y), YOU ARE HERE on
    `stop` (a station's name): its record [x, y, z, yaw] (r42; until then the game's NCART timetable device)."""
    key = NC_BOARD_KEY[lid]
    stops = [s_.lower() for s_ in _MB31.LINES[key][2]]
    i_ = stops.index(stop.lower())                           # (a station the board does not name stops the build)
    yaw_ = heading_of(front) % 360.0
    p.mesh(custom29("cp_board_" + key), (x_, y_, z_), yaw=yaw_, name=nm + " departure board")
    f_ = _m31p.hypot(front[0], front[1])
    fx_, fy_ = front[0] / f_, front[1] / f_
    u_ = _MB31.stop_u(i_, len(stops))                        # to a reader's right: the board's -x
    p.mesh(custom29("cp_board_here"), (x_ - fy_ * u_ + fx_ * _MB31.FACE, y_ + fx_ * u_ + fy_ * _MB31.FACE, z_ + _MB31.STOP_Z), yaw=yaw_,
           name=nm + " departure board here")
    return [round(x_, 3), round(y_, 3), round(z_, 3), round(yaw_, 3)]


def nc_board(LN, S, stop, s_t, z_p, nm):
    """A station board on the platform's back wall at s_t, facing the track."""
    x_, y_ = S.xy(s_t, NC_BACK_T - 0.005)
    return nc_board_at(LN["id"], stop, x_, y_, z_p + NC_BOARD_Z, (-S.N[0], -S.N[1]), nm)


def nc_board_layout():
    """What the scripts know of a board (layout.ncart.board): its strips' windows in its own frame (metres; u to a reader's
    right, z up, y out of the wall), a numeral's cell, a state's, the strips' models."""
    return {"trackU": list(_MB31.TRACK_U), "digitU": dict(_MB31.DIGIT_U), "digitZ": _MB31.DIGIT_Z, "stateZ": _MB31.STATE_Z,
            "pitch": _MB31.PITCH, "spitch": _MB31.SPITCH, "yDigit": _MB31.Y_DIGIT, "yState": _MB31.Y_STATE,
            "w": round(NC_BOARD_W, 3), "h": round(NC_BOARD_H, 3), "face": _MB31.FACE,
            "strips": {"a": custom29("cp_board_strip_a"), "b": custom29("cp_board_strip_b")},
            "states": {"a": custom29("cp_board_state_a"), "b": custom29("cp_board_state_b")}}


def nc31_occluders_off(prj):
    """Every mesh of the NCART project: no occluder (the mesh's own default occludes; a train seen through a wall's
    occluder vanished -- the owner, 2026-11-29: "there are many occluders in the way of the train remove all")."""
    n_ = 0
    for o_ in prj.added.values() if isinstance(prj.added, dict) else prj.added:
        if isinstance(o_, dict) and o_.get("Occluder") != {"Type": "None", "AutohideScale": 255}:
            o_["Occluder"] = {"Type": "None", "AutohideScale": 255}
            n_ += 1
    return n_
