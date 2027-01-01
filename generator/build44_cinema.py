# build44_cinema.py (r44; exec'd by build5.py -- design frame): THE PALACE CINEMA'S SEATS.
#
# A player (2026-12-31): "Fix sofa seating alignment / clipping". The cinema was where it showed: its seats were lounge sofas
# 3.54 m wide, each turned to face the middle of the screen -- up to 81 degrees out of its row, in rows 1.6 m deep: two in
# three ran into the sofa beside or behind them and into the steps. In their place: the game's own cinema seats
# (shops\cinema\cinema_seat.mesh, 0.94 x 1.10 m), one a person, every one facing the middle of the screen; along a row they
# stand as far apart as their turn needs (side by side where the row faces the screen, one behind the other with room for
# one's legs where it runs towards it), so that none touches another, the step behind or the edge in front.
# In the opera's project (crystal_palace_theater.ncwe): the main one is close to Studio's 64 MiB. build44_seats.py makes each
# a place to sit and splits its solid box into back and seat.
import math as _m44c

CINSEAT = "base\\environment\\decoration\\furniture\\shops\\cinema\\cinema_seat.mesh"
_CW44, _CB44, _CF44 = 0.472, 0.723, 0.377                   # half its width, its back and its arms from its pivot (+y: its front)
_LEGS44 = 0.50                                              # a sitter's legs before it
_old44 = [k_ for k_, o_ in p.added.items() if o_.get("Name") == "cinema seat"]
_oldc44 = [k_ for k_, c_ in p.collisions.items() if c_.get("Name") == "cinema seat collision"]
assert len(_old44) == len(_oldc44) > 300, (len(_old44), len(_oldc44))
for _k in _old44 + _oldc44:
    p.delete(_k)
_svf = THEATER_P.folder_id
THEATER_P.folder("CP r44 Cinema seats", "#E35D6A")


def _turn44(th_, r_):
    """how far the screen's middle lies off the way a row faces there (degrees; +: counter-clockwise)"""
    x_, y_ = P(th_, r_)
    return (_m44c.degrees(_m44c.atan2(SC_Y - y_, SC_X - x_)) - th_ + 180.0) % 360.0 - 180.0


_seats44c, _rows44c = [], []
for _k in range(CIN_ROWS):
    _r0, _z = CIN_LAND + _k * CIN_RD, row_z[_k]
    for _side, _from, _to in ((1, CIN_AISLES[1][1], CIN_AISLES[2][0]), (-1, CIN_AISLES[1][0], CIN_AISLES[0][1])):
        _n, _prev = 0, None
        _s = _m44c.radians(abs(_from + 90.0)) * (_r0 + 0.8) + 0.62   # along the row from the room's middle (m)
        _end = _m44c.radians(abs(_to + 90.0)) * (_r0 + 0.8) - 0.95      # (a turned seat's back reaches out further)
        while _s <= _end:
            _th = -90.0 + _side * _m44c.degrees(_s / (_r0 + 0.8))
            _d = abs(_turn44(_th, _r0 + 0.8))
            _a = _m44c.radians(_d)
            # its back clear of the step behind, whatever its turn
            _r = _r0 + 0.07 + _CB44 * _m44c.cos(_a) + _CW44 * _m44c.sin(_a)
            _d = _turn44(_th, _r)
            _x, _y = P(_th, _r)
            _yaw = _th + _d - 90.0
            THEATER_P.mesh(CINSEAT, (_x, _y, _z), yaw=_yaw, name="cinema seat")
            _c, _sn = _m44c.cos(_m44c.radians(_yaw)), _m44c.sin(_m44c.radians(_yaw))
            THEATER_P.box((_x + 0.17 * _sn, _y - 0.17 * _c, _z + 0.45), (0.9, 1.05, 0.9), yaw=_yaw, name="cinema seat collision")
            _seats44c.append((_x, _y, _z, _yaw, _k))
            _n += 1
            # the next one: clear of this one's side, or of its legs
            _a = _m44c.radians(abs(_d))
            _side_by = (2 * _CW44 + 0.03) / max(0.05, _m44c.cos(_a))
            _in_file = (_CB44 + _CF44 + _LEGS44) / max(0.05, _m44c.sin(_a))
            _s += min(_side_by, _in_file)
        _rows44c.append(_n)
THEATER_P.folder_id = _svf


def _hit44(a, b, grow=-0.02):
    """do two seats touch (their boxes, two centimetres smaller)?"""
    def box(q):
        t_ = _m44c.radians(q[3])
        rx, ry = (_m44c.cos(t_), _m44c.sin(t_)), (-_m44c.sin(t_), _m44c.cos(t_))
        m_ = (_CF44 - _CB44) / 2.0
        return (q[0] + ry[0] * m_, q[1] + ry[1] * m_), rx, ry, _CW44 + grow / 2, (_CF44 + _CB44) / 2.0 + grow / 2
    (ca, ax, ay, aw, al), (cb, bx, by, bw, bl) = box(a), box(b)
    d_ = (cb[0] - ca[0], cb[1] - ca[1])
    for u_ in (ax, ay, bx, by):
        ra = abs(ax[0] * u_[0] + ax[1] * u_[1]) * aw + abs(ay[0] * u_[0] + ay[1] * u_[1]) * al
        rb = abs(bx[0] * u_[0] + bx[1] * u_[1]) * bw + abs(by[0] * u_[0] + by[1] * u_[1]) * bl
        if abs(d_[0] * u_[0] + d_[1] * u_[1]) > ra + rb:
            return False
    return True


_touch44 = [(a_, b_) for i_, a_ in enumerate(_seats44c) for b_ in _seats44c[i_ + 1:i_ + 140]
            if abs(a_[0] - b_[0]) < 1.7 and abs(a_[1] - b_[1]) < 1.7 and _hit44(a_, b_)]
assert not _touch44, ("cinema seats in one another", len(_touch44), _touch44[:2])
for _q in _seats44c:
    _t = _m44c.radians(_q[3])
    for _u, _v in ((-_CW44, -_CB44), (_CW44, -_CB44), (-_CW44, _CF44), (_CW44, _CF44)):
        _rr = _m44c.hypot(_q[0] + _u * _m44c.cos(_t) - _v * _m44c.sin(_t) - CX, _q[1] + _u * _m44c.sin(_t) + _v * _m44c.cos(_t) - CY)
        assert CIN_LAND + _q[4] * CIN_RD + 0.02 < _rr < CIN_LAND + (_q[4] + 1) * CIN_RD + 0.01, ("a cinema seat out of its row", _q, _rr)
R44 = globals().get("R44") or {}
R44["cinema"] = {"mesh": CINSEAT, "seats": len(_seats44c), "rows": _rows44c}
print("build44: the cinema: %d sofas that ran into one another out, %d cinema seats in %d rows in (%d to %d a side), each facing the screen's middle, none touching another"
      % (len(_old44), len(_seats44c), CIN_ROWS, min(_rows44c), max(_rows44c)))
