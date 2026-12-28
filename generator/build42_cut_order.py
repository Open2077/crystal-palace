# build42_cut_order.py (r42; exec'd by build5.py just before the project is saved): the station hull's cut boxes put in the
# order that leaves its main part the fewest vertices.
#
# The game takes at most 65,535 vertices in one part of a mesh. r42's boxes in the order the builds made them left 65,695
# (NCWE Studio's count), and the export refuses it; what they take away does not depend on their order, the triangles they
# leave do. The order was found by cut_order/cut_order.py; in it Studio counts 64,287 ("studio" in data/r42_cut_order.json:
# written there by hand after counting -- api.meshedit.select on the hull, part 0). A box the file does not know -- a later
# build's -- goes last, in the order it was made: count again then.
import importlib.util as _iu42
import json as _js42

_spec42 = _iu42.spec_from_file_location("cut_order", os.path.join("cut_order", "cut_order.py"))
_co42 = _iu42.module_from_spec(_spec42)
_spec42.loader.exec_module(_co42)
_ord42 = _js42.load(open(os.path.join("data", "r42_cut_order.json")))
_at42c = {k_: i_ for i_, k_ in enumerate(_ord42["order"])}
assert EXT["MeshEdit"]["Ops"] is CUTS
_new42 = [o_ for o_ in CUTS if _co42.key(o_) not in _at42c]
CUTS.sort(key=lambda o_: _at42c.get(_co42.key(o_), len(_at42c)))         # (a stable sort: the unknown ones keep their order)
R42["cut_order"] = {"boxes": len(CUTS), "unknown": len(_new42), "vertices": _ord42["vertices"], "gone": len(_at42c) - (len(CUTS) - len(_new42))}
R42["cut_order"]["studio"] = _ord42["studio"]["vertices"]
print("build42: the hull's %d cut boxes in the order of data/r42_cut_order.json (%d not in it: %s): %d vertices in the hull's main "
      "part by NCWE Studio's count of %s, of the game's 65,535" % (len(CUTS), len(_new42), "run cut_order/cut_order.py" if _new42 else "none",
                                                                  _ord42["studio"]["vertices"], _ord42["studio"]["date"]))
