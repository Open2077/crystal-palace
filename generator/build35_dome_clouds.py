# build35_dome_clouds (r35; exec'd by build5.py after build30_cradles.py, before the shift -- design frame): CLOUD NINE'S
# CLOUDS IN THE SKY DECK DOME'S CROWN.
#
# The owner (2026-12-01): "add the cloud nine roof clouds to the skydeck glass dome roof at the top in the circle".
#
# The dome's crown (models/m_skydome.py, r29): where the glass ends (r 18.3, +27.46 over the springing) a ceiling closes
# it under the raised Head Admin Dome's floor -- a ring facing down at +27.85, from a white skirt round the shafts'
# opening (r 8.7) to a band round the glass's top edge (r 18.45), with gold and LED rings; the glass's crown ring beam
# sits inside the glass from r 17.84 down to +26.91. Cloud Nine's balloon clouds (Clouds' own VIP roof, q105_clouds_roof;
# build22_clouds_lib) now hang from that ceiling all round: rings of big clouds 2.4 m apart (each ring its own count:
# cloud_disc), 2.4..3.2x as big -- seen from 27 m below they read as Cloud Nine's 2.0..2.8x on a 2.0 m grid there -- and
# small ones among them, every cloud's whole width between the skirt and the ring beam (neither is cut by a cloud);
# lit from under in Cloud Nine's rose, lilac and sky. The LED rings at the rim stay in sight round them.
# They go in the Sky Port's project (the round deck's own package, r28): the station's world package stays as it is.
# Deterministic: a seeded generator.
import random as _rnd35

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath("build5.py")), "models"))
import m_skydome as _msd35  # noqa: E402

DC35_CEIL = SD_Z0 + _msd35.CEIL_Z - 0.012       # the clouds' tops: 12 mm under the crown's ceiling (as Cloud Nine's)
DC35_R0 = _msd35.CEIL_R0 + 0.15                 # clear of the skirt round the shafts' opening (r 8.7, 0.03 thick)
DC35_R1 = 17.80                                 # inside the glass's crown ring beam (its inner edge r 17.84)
assert abs(SD_Z0 - 4423.0) < 1e-6 and abs(_msd35.CEIL_Z - 27.85) < 1e-6 and abs(_msd35.CEIL_R0 - 8.7) < 1e-6
assert abs(_msd35.R_CROWN - SD_CROWN_R) < 1e-6 and abs(_msd35.R - SD_R) < 1e-6
# the ring beam's inner bottom corner (m_skydome.frame: 0.40 x 0.45 m, 0.30 inside the glass at the crown): r 17.84
_n35 = (_m29.cos(_m29.radians(_msd35.TH_C)), _m29.sin(_m29.radians(_msd35.TH_C)))
_beam35 = SD_CROWN_R - 0.30 * _n35[0] - 0.225 * _n35[0] - 0.2 * _n35[1]
assert DC35_R1 < _beam35 - 0.02, ("the clouds would reach the crown's ring beam", _beam35)

DC35 = {"ceiling": round(DC35_CEIL, 4), "r0": DC35_R0, "r1": DC35_R1, "spacing": 2.4, "big_scale": [2.4, 3.2]}
_MAIN35 = p
p = SKYPORT_P
p.folder("CP Sky Deck dome clouds (r35)", "#C8A2FF")
_clouds35, _tris35 = cloud_disc(DC35_R0, DC35_R1, DC35_CEIL, _rnd35.Random(3505), "sky deck dome cloud", spacing=2.4,
                                big_scale=(2.4, 3.2), a_share=0.25, drop=(0.0, 0.3), small_n=(0, 1, 1),
                                small_scale=(1.3, 2.1), small_drop=(0.15, 0.7))
DC35.update({"count": len(_clouds35), "big": sum(1 for c_ in _clouds35 if c_[0] in "ab"), "triangles": _tris35,
             "lowest": round(min(c_[4] - CLOUD_DEPTH[c_[0]] * c_[3] for c_ in _clouds35), 3),
             "reach": [round(min(c_[2] - _cloud_r(c_[0], c_[3]) for c_ in _clouds35), 3),
                       round(max(c_[2] + _cloud_r(c_[0], c_[3]) for c_ in _clouds35), 3)]})
assert 120 <= DC35["count"] <= 400, DC35
assert DC35["reach"][0] >= DC35_R0 and DC35["reach"][1] <= DC35_R1, DC35["reach"]
# the light under them: rose, lilac and sky in turn (Cloud Nine's), in two rings 2 m under the ceiling, off the crown's
# own spots (every 45 deg from PHI0_28 at r 15) and glows (between them at r 17.6)
_lk35 = 0
DC35["lights"] = []
for _r35, _n35l, _a035 in ((11.3, 12, 7.5), (15.6, 16, 11.25)):
    for _k in range(_n35l):
        _a = PHI0_28 + _a035 + 360.0 * _k / _n35l
        light(_a, _r35, DC35_CEIL - 2.0, 1100, 7.5, color=(ROSE21, LILAC, SKY21)[_lk35 % 3], name="sky deck dome cloud light")
        DC35["lights"].append([round(_a, 3), _r35])
        _lk35 += 1
p = _MAIN35
R29_LAYOUT["dome"]["clouds"] = DC35
_log29("the dome's crown: %d of Cloud Nine's clouds (%d big; %d triangles) from r %.2f to %.2f, hanging from %.3f down to "
       "%.3f; %d lights under them -- in the Sky Port's project" % (DC35["count"], DC35["big"], _tris35, DC35["reach"][0],
                                                                     DC35["reach"][1], DC35_CEIL, DC35["lowest"], _lk35))
