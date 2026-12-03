"""uvcheck (r37.4): does each textured picture read the right way for someone in front of it?

  python3 uvcheck.py            # the studio's, the CCTV walls' and the monitoring wall's models (exit 1 on a fault)

The owner (2026-12-02): "the letters on the cctv in admin dome are backwards" -- r37.3's CCTV pictures were mirrored
(their u ran right to left for the viewer) and the Sky Studio's screens faced the wrong way (their fronts toward the
back glass). For every triangle of a textured material that stands upright (its normal within 70 degrees of level), this
finds the picture's own axes on the face (dP/du, dP/dv) and checks them against the viewer in front of the face (the
side its winding faces, which is the side the game draws): u must run to the viewer's right, v downwards. A face lying
flat (a table's print) is checked against `flat_up` when given (the picture's top toward that direction), else skipped.
check(mesh) -> list of faults; each fault names the material and what is wrong.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

Z = np.array([0.0, 0.0, 1.0])


def _axes(p, t):
    """dP/du and dP/dv of one triangle (positions p: 3x3, uvs t: 3x2); None if its uvs are degenerate."""
    E = np.stack([p[1] - p[0], p[2] - p[0]], axis=1)          # 3x2
    T = np.array([[t[1][0] - t[0][0], t[2][0] - t[0][0]],
                  [t[1][1] - t[0][1], t[2][1] - t[0][1]]])     # 2x2: columns are the edges' (du, dv)
    if abs(np.linalg.det(T)) < 1e-12:
        return None
    J = E @ np.linalg.inv(T)                                    # 3x2: [dP/du, dP/dv]
    return J[:, 0], J[:, 1]


def check(mesh, flat_up=None, only=None, facing=None):
    """facing: {material name part: the way its pictures must face} -- a picture facing away is a fault too."""
    faults = []
    for mname, (P_, N_, U_, T_, _) in mesh.parts.items():
        mat = mesh.mats[mname]
        if getattr(mat, "texture", None) is None or (only and not any(o in mname for o in only)):
            continue
        pos = np.concatenate(P_)
        uv = np.concatenate(U_)
        tri = np.concatenate(T_)
        want = next((np.array(v, float) / np.linalg.norm(v) for k, v in (facing or {}).items() if k in mname), None)
        bad, n_up, n_flat = 0, 0, 0
        why = ""
        for a, b, c in tri:
            p = pos[[a, b, c]]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            ln = np.linalg.norm(n)
            if ln < 1e-12:
                continue
            n /= ln
            ax = _axes(p, uv[[a, b, c]])
            if ax is None:
                continue
            du, dv = ax
            if want is not None and n @ want < 0.5:
                bad += 1
                why = "faces away from where it is seen (its front %s, wanted %s)" % (np.round(n, 2), np.round(want, 2))
                continue
            if abs(n[2]) < 0.94:                                  # upright (within 70 degrees of level)
                n_up += 1
                right = np.cross(-n, Z)                            # the viewer in front looks along -n
                right /= np.linalg.norm(right)
                if du @ right <= 0:
                    bad += 1
                    why = "u runs right to left for the viewer in front (mirrored)"
                elif dv @ Z >= 0:
                    bad += 1
                    why = "v runs upwards (upside down)"
            elif flat_up is not None:
                n_flat += 1
                up = np.array(flat_up, float)
                right = np.cross(up, n)                            # looking down on it along -n, its top toward `up`
                if du @ right <= 0 or dv @ up >= 0:
                    bad += 1
                    why = "a flat print turned or mirrored"
        if bad:
            faults.append("%s: %s (%d of %d faces)" % (mname, why, bad, n_up + n_flat))
    return faults


if __name__ == "__main__":
    import m_studio
    faults = []
    STUDIO_FACING = {"studio screen": (0, 1, 0), "studio media wall crest": (0, -1, 0), "studio pillar icon": (0, 1, 0.7),
                     "studio inside button icon": (1, 0, 0.7)}
    for key, m in m_studio.build_all().items():
        faults += ["%s %s" % (key, f) for f in check(m, facing=STUDIO_FACING)]
    try:
        import m_cctv
        mm = m_cctv.feed_mesh("cp_cctv_feed_test", b"\x89PNG", 1.12, 0.63)
        faults += ["cp_cctv_feed %s" % f for f in check(mm, facing={"picture": (0, 1, 0)})]
    except Exception as e:                                            # noqa: BLE001
        faults.append("m_cctv: %s" % e)
    for f in faults:
        print("FAULT", f)
    print("uvcheck: %d fault(s)" % len(faults))
    sys.exit(1 if faults else 0)
