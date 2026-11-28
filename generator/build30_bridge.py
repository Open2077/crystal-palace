# build30_bridge (r30; exec'd by build5.py after build14.py -- design frame): THE OPERA BRIDGE, from the North Lift's
# new first stop (3950, build6) north to the Holo Opera House (build30_theater.py builds the house). r30b: its glass tube
# runs right up to the house's hull and is sealed against it round the foyer's door ("remember we are in space"). Built
# this early so that build16's landing checks and glass, build20's door surrounds and build22's call panels see it like
# every other landing's walkway.
import math as _m30b
import sys as _sys30b

_sys30b.path.insert(0, os.path.join(os.path.dirname(os.path.abspath("build5.py")), "models"))
import th_geom as TG  # noqa: E402

_NL30B = LIFTS["North Lift"]
assert abs(_NL30B["stops"][0] - TH_Z) < 1e-6 and abs(TG.Z_REF - TH_Z) < 1e-9, (_NL30B["stops"], TH_Z, TG.Z_REF)
X_TH = door_point(_NL30B)[0]
Y_TH = CY + TG.V_C
p.folder("CP Opera bridge (r30)", "#D4AF37")
_NLS30 = SHAFTS["North Lift"]
BR30_Y0 = _NLS30["y1"]                          # the shaft's front (the lift's doors)
BR30_Y1 = Y_TH + TG.HULL_Y0                     # r30b: the hull's front face (the foyer's door opens through it)
BR30_X0, BR30_X1 = X_TH - TG.BRIDGE_W / 2.0, X_TH + TG.BRIDGE_W / 2.0
assert abs(TG.BRIDGE_W / 2.0 - OP_BRIDGE_HW) < 1e-9, "build12's portal was fitted to another width"
assert abs((BR30_Y0 - CY) - 4.01) < 0.05 and abs((BR30_Y1 - CY) - (TG.V_C + TG.HULL_Y0)) < 1e-6, (BR30_Y0 - CY, BR30_Y1 - CY)
walkway_y("Opera bridge", TH_Z, BR30_X0, BR30_X1, BR30_Y0, BR30_Y1, wall_h=4.6, lid_h=5.6, light_every=21.0,
          bill_every=999.0, neon_every=10.0)
runner(X_TH - RUN_W / 2.0, X_TH + RUN_W / 2.0, NL_MAT_Y, BR30_Y1, TH_Z, "Opera bridge red runner")
# it passes the stem's waist: the slot (r 33..48) between the stem's lower and upper flanks (survey: at r 33.7 the lower
# flank is at 3948.0, the upper at 3957.0) -- the bridge's floor box (from 3949.0) and lid (to 3955.6) stay clear
_WAIST30 = {"r": [33.7, 46.4], "lower_flank": [3948.0, 3940.0], "upper_flank": [3957.0, 3965.9]}
assert TH_Z - 1.0 > _WAIST30["lower_flank"][0] + 0.5 and TH_Z + 5.6 + 0.0 < _WAIST30["upper_flank"][0] - 1.0
R30B_LAYOUT = {"x": [round(BR30_X0, 3), round(BR30_X1, 3)], "y": [round(BR30_Y0, 3), round(BR30_Y1, 3)], "z": TH_Z,
                        "waist": _WAIST30}

# the bridge's start beside the shaft (it is wider than the shaft): glass from each side wall to the shaft's corner,
# flush with the shaft's front (as build12 closed every walkway's end). r30c: its face on the shaft's front plane, not
# 5 cm in front of it -- build12's portal columns stand on that plane past the shaft's corners (this bridge is 11 m
# wide: they mirror each other 3.5..4.1 m off the door's middle) and the glass's collision stood 5 cm into both
for (_xa, _xb) in ((BR30_X0, _NLS30["x0"]), (_NLS30["x1"], BR30_X1)):
    if _xb - _xa > 0.15:
        chord_wall((_xa, BR30_Y0), (_xb, BR30_Y0), TH_Z, [(GLASS, 4.6)], (0.0, 1.0), name="Opera bridge end glass",
                   coll_top=TH_Z + 5.6)
R30B_LAYOUT["end_glass"] = [[round(BR30_X0, 3), round(_NLS30["x0"], 3)], [round(_NLS30["x1"], 3), round(BR30_X1, 3)]]
