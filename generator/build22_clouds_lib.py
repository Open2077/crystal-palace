# build22_clouds_lib.py (exec'd by build5.py before build20_casino.py -- design frame): CLOUD ROOFS.
#
# Clouds' own VIP roof (Japantown, q105_clouds_roof): its balloon clouds a..e, as a roof over a stretch of a ring. r21
# hung them in Cloud Nine on a 2.4 m grid, big ones 1.4..2.2x: drifts with sky between them (the owner, 2026-11-17: "the
# clouds need to be closer togethor put more togethor"). r22: a 2.0 m grid of big clouds 2.0..2.8x -- every one reaches
# into its neighbours -- and small ones in the gaps and under them; every cloud's whole width inside the room (the
# walls, the glass and the room's ends are never cut by a cloud). Used by Cloud Nine (build21_clouds) and the casino's
# VIP rooms (build20_casino's zone_salon, r22). r35: cloud_disc() -- a whole ring round the axis (the Sky Deck dome's
# crown, build35_dome_clouds). Deterministic: the caller's seeded generator.
import math as _m22c

CLOUDS = "base\\environment\\decoration\\unique\\quest\\q105\\q105_clouds_roof\\clouds_roof_ballons_%s.mesh"
# the balloons' own looks (asset_info): a default/var1/dollhouse_blue_light/combat, b default/dollhouse_pink_light,
# c default/var1/dollhouse_pink_light/combat, d default/combat, e default/dollhouse_pink_lighter
CLOUD_APPS = {"a": ("default", "var1", "dollhouse_blue_light"), "b": ("default", "dollhouse_pink_light"),
              "c": ("default", "var1", "dollhouse_pink_light"), "d": ("default",), "e": ("default", "dollhouse_pink_lighter")}
CLOUD_SIZE = {"a": (0.909, 1.07), "b": (0.814, 0.881), "c": (0.379, 0.373), "d": (0.223, 0.222), "e": (0.298, 0.3)}
CLOUD_DEPTH = {"a": 0.398, "b": 0.398, "c": 0.34, "d": 0.229, "e": 0.3}      # from the pivot down (e: centred, +-0.15)
CLOUD_TRIS = {"a": 4559, "b": 2877, "c": 542, "d": 500, "e": 720}          # asset_info: no LODs
CLOUD_LILAC = (0.78, 0.55, 1.0)


def _cloud_r(kind, scale):
    """Half the widest side of a cloud at this scale: turned any way, it stays within this of its pivot."""
    w, d = CLOUD_SIZE[kind]
    return 0.5 * _m22c.hypot(w, d) * scale


def cloud_roof(th0, th1, r0, r1, ceil, rng, name, spacing=2.0, big_scale=(2.0, 2.8), a_share=0.3, drop=(0.0, 0.45),
               small_n=(1, 1, 2), small_scale=(1.2, 2.0), small_drop=(0.1, 0.7), margin=0.08):
    """Clouds over th0..th1 (deg), r0..r1 (m), hanging from `ceil`. Returns the clouds [(kind, th, r, scale, z)] and
    the triangles they draw."""
    r_mid = (r0 + r1) / 2.0
    th_step = _m22c.degrees(spacing / r_mid)
    clouds = []

    def fits(kind, th, r, sc):
        rad = _cloud_r(kind, sc) + margin
        dth = _m22c.degrees(rad / max(r, 1.0))
        return r0 + rad <= r <= r1 - rad and th0 + dth <= th <= th1 - dth

    def shrink_to_fit(kind, th, r, sc):
        while sc > 0.6 and not fits(kind, th, r, sc):
            sc *= 0.9
        return sc if fits(kind, th, r, sc) else None

    th = th0 + th_step * 0.5
    while th < th1:
        r = r0 + spacing * 0.5
        while r < r1:
            tc = th + rng.uniform(-0.3, 0.3) * th_step
            rc = r + rng.uniform(-0.3, 0.3) * spacing
            big = "a" if rng.random() < a_share else "b"
            sc = rng.uniform(*big_scale)
            app = rng.choice(CLOUD_APPS[big])
            yaw = rng.uniform(0, 360)
            dz = rng.uniform(*drop)
            # pulled in from the walls and the glass when it would reach them, smaller only if that is not enough
            rad = _cloud_r(big, sc) + margin
            rc = min(max(rc, r0 + rad), r1 - rad)
            dth = _m22c.degrees(rad / rc)
            tc = min(max(tc, th0 + dth), th1 - dth)
            sc = shrink_to_fit(big, tc, rc, sc)
            if sc is not None:
                put({"path": CLOUDS % big}, tc, rc, ceil - dz, yaw_local=yaw, scale=sc, app=app, name=name)
                clouds.append((big, tc, rc, sc, ceil - dz))
                for _j in range(rng.choice(small_n)):
                    sm = rng.choice("ccdee")
                    ang = rng.uniform(0, 2 * _m22c.pi)
                    d_ = rng.uniform(0.6, 1.0) * sc
                    lx, ly = d_ * _m22c.cos(ang), d_ * _m22c.sin(ang)
                    s_sc = rng.uniform(*small_scale)
                    # where it lands (put's lx along the tangent, ly inwards)
                    r_s = rc - ly
                    t_s = tc + _m22c.degrees(lx / max(rc, 1.0))
                    if not fits(sm, t_s, r_s, s_sc):
                        continue
                    z_s = ceil - rng.uniform(*small_drop)
                    put({"path": CLOUDS % sm}, tc, rc, z_s, yaw_local=rng.uniform(0, 360), scale=s_sc,
                        app=rng.choice(CLOUD_APPS[sm]), lx=lx, ly=ly, name=name)
                    clouds.append((sm, t_s, r_s, s_sc, z_s))
            r += spacing
        th += th_step
    tris = sum(CLOUD_TRIS[c_[0]] for c_ in clouds)
    return clouds, tris


def cloud_disc(r0, r1, ceil, rng, name, spacing=2.4, big_scale=(2.4, 3.2), a_share=0.25, drop=(0.0, 0.3),
               small_n=(0, 1, 1), small_scale=(1.3, 2.1), small_drop=(0.15, 0.7), margin=0.1):
    """r35: clouds over a whole ring r0..r1 (m) round the axis, hanging from `ceil`: rings of big clouds `spacing` apart,
    each ring with its own count (the same spacing along it at every radius -- cloud_roof's one angular step would crowd
    the inner rings of a wide ring and thin the outer ones) and a turn of its own; small ones among them. Every cloud's
    whole width between r0 and r1. Returns the clouds [(kind, th, r, scale, z)] and the triangles they draw."""
    clouds = []

    def fits(kind, r, sc):
        rad = _cloud_r(kind, sc) + margin
        return r0 + rad <= r <= r1 - rad

    nring = max(1, int(round((r1 - r0) / spacing)))
    step_r = (r1 - r0) / nring
    for i in range(nring):
        r = r0 + step_r * (i + 0.5)
        n = max(3, int(round(2.0 * _m22c.pi * r / spacing)))
        dth = 360.0 / n
        ph = rng.uniform(0.0, dth)
        for k in range(n):
            tc = ph + dth * k + rng.uniform(-0.3, 0.3) * dth
            rc = r + rng.uniform(-0.3, 0.3) * step_r
            big = "a" if rng.random() < a_share else "b"
            sc = rng.uniform(*big_scale)
            app = rng.choice(CLOUD_APPS[big])
            yaw = rng.uniform(0, 360)
            dz = rng.uniform(*drop)
            # pulled in from the skirt and the ring beam when it would reach them, smaller only if that is not enough
            while sc > 0.6:
                rad = _cloud_r(big, sc) + margin
                rc_ = min(max(rc, r0 + rad), r1 - rad)
                if fits(big, rc_, sc):
                    rc = rc_
                    break
                sc *= 0.9
            if not fits(big, rc, sc):
                continue
            put({"path": CLOUDS % big}, tc, rc, ceil - dz, yaw_local=yaw, scale=sc, app=app, name=name)
            clouds.append((big, tc, rc, sc, ceil - dz))
            for _j in range(rng.choice(small_n)):
                sm = rng.choice("ccdee")
                ang = rng.uniform(0, 2 * _m22c.pi)
                d_ = rng.uniform(0.6, 1.0) * sc
                lx, ly = d_ * _m22c.cos(ang), d_ * _m22c.sin(ang)
                s_sc = rng.uniform(*small_scale)
                r_s = rc - ly                                   # put's lx runs along the tangent, ly inwards
                t_s = tc + _m22c.degrees(lx / max(rc, 1.0))
                if not fits(sm, r_s, s_sc):
                    continue
                z_s = ceil - rng.uniform(*small_drop)
                put({"path": CLOUDS % sm}, tc, rc, z_s, yaw_local=rng.uniform(0, 360), scale=s_sc,
                    app=rng.choice(CLOUD_APPS[sm]), lx=lx, ly=ly, name=name)
                clouds.append((sm, t_s, r_s, s_sc, z_s))
    tris = sum(CLOUD_TRIS[c_[0]] for c_ in clouds)
    return clouds, tris
