"""The palace map's 3D view (r36): how gen_maps.py draws a level and how the game finds a point on its picture.

The owner (2026-12-01): "THE MAP - IMPROVE THE DETAIL TO BE 3D LOOKING". Each level is drawn as seen from the south,
looking north and down (an orthographic view tilted TILT_DEG from straight down), its heights stretched E times
(E: 1 on the small levels' close pictures, up to 3 on the rings' 1 km ones, so that a floor 13 m up still shows):

    u = x                                       (east, to the right)
    v = y cos t + (z - floor) E sin t           (north and up, up the picture)

A level's picture (PX x PX) shows u U0..U0+W and v V1-W..V1 (W: the level's square world box's side, as before r36). A
point the game knows (x, y, z) is on the picture at

    left % = (x - x0) / (x1 - x0) * 100
    top %  = (y1 - (y + (z - floor) * tilt)) / (y1 - y0) * 100

with x0, x1 = U0, U0 + W;  y1 = V1 / cos t;  y0 = (V1 - W) / cos t;  tilt = E tan t  -- the r29 formula (client/maps.lua)
with the picture's y box stretched by 1/cos t and the height term added: gen_station_lua.py emits these bounds and tilt
for each level (shifted), the client adds (z - floor) * tilt when it has the player's height.
"""
import math

PX = 1400                 # the pictures' side (pixels)
TILT_DEG = 42.0           # the view's tilt from straight down
AXIS_AT = 0.535           # the level's axis (on its floor) this far down the picture (room for the title over it)
ZOOM = {"dome": 0.62, "opera": 0.6}   # a level whose square box (r29: at least 40 m round the axis; the opera's sized
                                      # with the cinema's roof under it) leaves it small: drawn closer


def view(lv, cx, cy):
    """The 3D view of a map level (design frame): lv has "bounds" [x0, y0, x1, y1] (a square round the axis) and
    "floor". Returns the projection and the bounds and tilt the game uses (design frame: add the shift)."""
    b = lv["bounds"]
    w = float(b[2] - b[0]) * ZOOM.get(lv.get("id"), 1.0)
    ppm = PX / w                                       # pixels a metre
    e = min(3.0, max(1.0, 3.4 / ppm))                  # the heights' stretch
    t = math.radians(TILT_DEG)
    ct, st = math.cos(t), math.sin(t)
    u0 = (b[0] + b[2]) / 2.0 - w / 2.0
    v1 = cy * ct + AXIS_AT * w                         # the picture's top (v)
    return {"t": TILT_DEG, "ct": ct, "st": st, "E": round(e, 4), "u0": u0, "v1": v1, "w": w, "ppm": ppm,
            "floor": float(lv["floor"]), "tilt": round(e * math.tan(t), 6),
            "bounds": [round(u0, 3), round((v1 - w) / ct, 3), round(u0 + w, 3), round(v1 / ct, 3)]}


def project(vw, x, y, z):
    """A point (design frame) on the picture: u, v (metres in the picture's plane)."""
    return x, y * vw["ct"] + (z - vw["floor"]) * vw["E"] * vw["st"]


def depth(vw, x, y, z):
    """How far from the eye (bigger: further): north and low is far."""
    return y * vw["st"] - (z - vw["floor"]) * vw["E"] * vw["ct"]


def to_picture(vw, x, y, z=None):
    """Percent from the left and from the top, as the game computes it (client/maps.lua toPicture)."""
    b = vw["bounds"]
    yy = y + ((z - vw["floor"]) * vw["tilt"] if z is not None else 0.0)
    return (x - b[0]) / (b[2] - b[0]) * 100.0, (b[3] - yy) / (b[3] - b[1]) * 100.0


def metres_for_px(vw, px):
    """A height (z metres) that shows px pixels tall."""
    return px / (vw["E"] * vw["st"] * vw["ppm"])
