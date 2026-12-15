# build41_speakers.py (r41; exec'd by build5.py after build41_shops.py -- design frame): the palace's speakers that hang
# inside a lift's portal.
#
# r36 planned the speakers (build36_audio.py) along the walls as they were then; r37 framed every lift landing with a
# portal (build37_frames.py: columns and a lintel 0.4 m out from the wall face) -- six speakers on the North Lift's and the
# Grand Lift's landing walls were left inside a portal's lintel (their cabinets 0.34 m into it, found by the r41 audit's
# box test). They hung on the shaft's face above the doors, where the portal's lintel now stands (2.8..4.0 m up, 0.4 m
# out): each now hangs on the face of the portal's nearer column, at the same height (the lintel's face carries the lift's
# sign; the shaft's face beside the portal is too narrow; two of them are the only speakers of the Head Admin Dome's
# landing hall, T2). The mesh in
# the lights project and the speaker in the layout's list (the music plays from the layout's speakers: shared/station.lua)
# move together.
import math as _m41s

_CAB41S = (0.17, (0.02, 0.37), (-0.40, 0.13))     # the cabinet round its plate: +-x, out of the wall, down and up (r36)
_portals41s = (globals().get("F37") or {}).get("portals") or []


def _in_portal41s(x, y, z, P_, tol=0.01):
    """Does the speaker's cabinet reach into the portal's columns or lintel (the portal's frame: x along the wall, y out of
    it, z up from the landing's floor)?"""
    a_ = _m41s.radians(P_["yaw"])
    dx_, dy_ = x - P_["x"], y - P_["y"]
    lx_, ly_ = dx_ * _m41s.cos(a_) + dy_ * _m41s.sin(a_), -dx_ * _m41s.sin(a_) + dy_ * _m41s.cos(a_)
    lz_ = z - P_["z"]
    dep_ = float((globals().get("SPEC37") or {}).get(P_.get("model"), {}).get("depth", 0.4))    # the model's depth (its params)
    cx_ = (lx_ - _CAB41S[0], lx_ + _CAB41S[0])
    cy_ = (ly_ + _CAB41S[1][0], ly_ + _CAB41S[1][1])
    cz_ = (lz_ + _CAB41S[2][0], lz_ + _CAB41S[2][1])

    def meets(a, b):
        return a[0] < b[1] - tol and b[0] < a[1] - tol
    if not meets(cy_, (0.0, dep_)):
        return False
    lo_, hi_ = sorted(P_["span"])
    if meets(cx_, (lo_, hi_)) and meets(cz_, (P_["lint0"], P_["H"])):
        return True                                    # in the lintel
    return any(meets(cx_, (min(c_), max(c_))) and meets(cz_, (0.0, P_["H"])) for c_ in P_["cols"])     # in a column


import re as _re41s

_boxes41s = []
for _prj41s in (_MAIN_P, CASINO_P, SKYPORT_P, globals().get("NCART_P"), globals().get("THEATER_P")):
    if _prj41s is None:
        continue
    for _c in _prj41s.collisions.values():
        _qr = _c["Transform"]["Rotation"]
        if abs(_qr["X"]) > 1e-6 or abs(_qr["Y"]) > 1e-6:
            continue
        _p = _c["Transform"]["Position"]
        _yw = _m41s.degrees(2.0 * _m41s.atan2(_qr["Z"], _qr["W"]))
        for _sh in _c.get("Shapes") or []:
            if _sh.get("IsMesh"):
                continue
            _he = _sh.get("HalfExtents") or _sh["Size"]
            _sp = _sh.get("Position") or {"X": 0, "Y": 0, "Z": 0}
            _a = _m41s.radians(_yw)
            _boxes41s.append((_c.get("Name") or "", _p["X"] + _sp["X"] * _m41s.cos(_a) - _sp["Y"] * _m41s.sin(_a),
                              _p["Y"] + _sp["X"] * _m41s.sin(_a) + _sp["Y"] * _m41s.cos(_a), _p["Z"] + _sp["Z"], _yw,
                              _he["X"], _he["Y"], _he["Z"]))


def _cab_hits41s(x, y, z, yaw):
    """The collision boxes reaching into a speaker's cabinet room (as the world checks sample it: r36's rule, its own
    wall's boxes and the floors' and ceilings' let be)."""
    a_ = _m41s.radians(yaw)
    ex_, ey_ = (_m41s.cos(a_), _m41s.sin(a_)), (-_m41s.sin(a_), _m41s.cos(a_))
    out_ = set()
    for nm_, bx_, by_, bz_, byw_, hx_, hy_, hz_ in _boxes41s:
        if abs(bx_ - x) > hx_ + hy_ + 1.0 or abs(by_ - y) > hx_ + hy_ + 1.0 or abs(bz_ - z) > hz_ + 1.0:
            continue
        if _re41s.search(r"(floor|ceiling|lid|roof|deck|landing)( filler| patch)? collision$", nm_):
            continue
        bb_ = _m41s.radians(byw_)
        if _re41s.search(r"(wall|glass|lintel|transom|side panel)( \w+)? collision$", nm_):
            ax_ = (_m41s.cos(bb_), _m41s.sin(bb_)) if hx_ >= hy_ else (-_m41s.sin(bb_), _m41s.cos(bb_))
            if abs(ax_[0] * ex_[0] + ax_[1] * ex_[1]) > _m41s.cos(_m41s.radians(8.0)) and \
                    abs((bx_ - x) * ey_[0] + (by_ - y) * ey_[1]) < min(hx_, hy_) + 0.06:
                continue
        for u_ in (-0.15, -0.075, 0.0, 0.075, 0.15):
            for v_ in (0.05, 0.13, 0.21, 0.29, 0.35):
                for w_ in (-0.38, -0.2, -0.02, 0.11):
                    px_, py_, pz_ = x + ex_[0] * u_ + ey_[0] * v_, y + ex_[1] * u_ + ey_[1] * v_, z + w_
                    dx_, dy_ = px_ - bx_, py_ - by_
                    lu_ = dx_ * _m41s.cos(bb_) + dy_ * _m41s.sin(bb_)
                    lv_ = -dx_ * _m41s.sin(bb_) + dy_ * _m41s.cos(bb_)
                    if abs(lu_) < hx_ - 0.005 and abs(lv_) < hy_ - 0.005 and abs(pz_ - bz_) < hz_ - 0.005:
                        out_.add(nm_)
    return out_


def _on_lintel41s(s_, P_):
    """The speaker on the face of the portal's nearer column, at the same height (design x, y, how far it moved); None if
    no column is wide enough for its cabinet or it would hang in something."""
    a_ = _m41s.radians(P_["yaw"])
    ca_, sa_ = _m41s.cos(a_), _m41s.sin(a_)
    dx_, dy_ = s_["x"] - P_["x"], s_["y"] - P_["y"]
    lx_, ly_ = dx_ * ca_ + dy_ * sa_, -dx_ * sa_ + dy_ * ca_
    lz_ = s_["z"] - P_["z"]
    dep_ = float((globals().get("SPEC37") or {}).get(P_.get("model"), {}).get("depth", 0.4))
    turn_ = abs(((s_["yaw"] - P_["yaw"]) + 180.0) % 360.0 - 180.0)
    cols_ = sorted((sorted(c_) for c_ in P_["cols"]), key=lambda c_: abs((c_[0] + c_[1]) / 2.0 - lx_))
    cols_ = [c_ for c_ in cols_ if c_[1] - c_[0] >= 2 * _CAB41S[0] + 0.04]
    if turn_ > 8.0 or not cols_ or not (-_CAB41S[2][0] <= lz_ <= P_["H"] - _CAB41S[2][1]):
        return None
    nx_ = (cols_[0][0] + cols_[0][1]) / 2.0          # the middle of the nearer column's face
    ny_ = dep_ + 0.004
    x_, y_ = P_["x"] + nx_ * ca_ - ny_ * sa_, P_["y"] + nx_ * sa_ + ny_ * ca_
    if any(_in_portal41s(x_, y_, s_["z"], Q_) for Q_ in _portals41s) or _cab_hits41s(x_, y_, s_["z"], s_["yaw"]):
        return None
    return x_, y_, _m41s.hypot(nx_ - lx_, ny_ - ly_)


_moved41s = []
for _s in R36_LAYOUT["speakers"]:
    _hit = next((P_ for P_ in _portals41s if _in_portal41s(_s["x"], _s["y"], _s["z"], P_)), None)
    if _hit is None:
        continue
    _where = _on_lintel41s(_s, _hit)
    if _where is None:
        raise SystemExit("build41_speakers: the speaker at %s does not fit on the portal's columns" % ((_s["x"], _s["y"], _s["z"]),))
    _nx, _ny, _d = _where
    for _oid, _o in list(LIGHTS_P.added.items()):
        _q = _o["Transform"]["Position"]
        if (_o.get("Name") or "").startswith("palace speaker") and max(abs(_q["X"] - _s["x"]), abs(_q["Y"] - _s["y"]),
                                                                      abs(_q["Z"] - _s["z"])) < 0.005:
            _q["X"], _q["Y"] = round(_nx, 4), round(_ny, 4)
            break
    else:
        raise SystemExit("build41_speakers: the speaker at %s has no mesh" % ((_s["x"], _s["y"], _s["z"]),))
    _moved41s.append({"from": [round(_s["x"], 3), round(_s["y"], 3), round(_s["z"], 3)], "to": [round(_nx, 3), round(_ny, 3)],
                      "by": round(_d, 3), "sector": _s["sector"], "lift": _hit["lift"]})
    _s["x"], _s["y"] = round(_nx, 3), round(_ny, 3)
R36_LAYOUT["r41_out_of_portals"] = _moved41s
print("build41: speakers out of a lift's portal onto its column's face: %d (%s)" % (
    len(_moved41s), ", ".join("%s %s by %.2f m" % (m_["lift"], m_["sector"], m_["by"]) for m_ in _moved41s) or "none"))
