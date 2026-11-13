# build5 space backdrop (exec'd inside build5.py, design frame): the starfield around the station, the Moon, and the
# Earth rebuilt from scaled MESHES (an entity node is not scaled in game).
# r6c: the Earth came in to 3000 m (radius 1700 m, 35 degrees across), its centre 5 degrees below the horizon, so it
# fills the north windows between the wheel rims and the view from the Sky Deck and the dome; five sunlight spot lights
# beyond the north rim, aimed at it and away from the station, light its face (the station is held at 01:00, when the
# game's own moonlight barely lights a planet). The Moon moved low into the SOUTH sky, so the new north rooms (hotel,
# food hall, arms market) have it in their windows. (An emissive limb ring was tried and dropped: NCWE draws that
# emissive sphere black beyond ~200 m, which would have put a black ring round the planet.)
STATION_C = (CX, CY, 3840.0)
SKY = "base\\environment\\decoration\\unique\\quest\\q201_q203\\"
SKY_STREAM = 30000.0           # metres: never streamed out while the station is in view
EARTH_R, EARTH_D, EARTH_EL, EARTH_AZ = 1700.0, 3000.0, -5.0, 0.0     # radius, distance, elevation, azimuth (0 = north)
MOON_R, MOON_D, MOON_EL, MOON_AZ = 190.0, 3600.0, 9.0, 195.0     # r6c: south, a little west


def sky_dir(az, el, d):
    a, e = math.radians(az), math.radians(el)
    return (STATION_C[0] + d * math.cos(e) * math.sin(a), STATION_C[1] + d * math.cos(e) * math.cos(a),
            STATION_C[2] + d * math.sin(e))


def sky_node(oid):
    node = p.added[oid]
    node["StreamingDistance"] = SKY_STREAM
    node["Occluder"] = {"Type": "None", "AutohideScale": 255}
    return node


fid = p.folder("Space backdrop")
by_name = {a.get("Name"): oid for oid, a in p.added.items()}
star = p.added[by_name["space_starfield"]]
star["Transform"] = transform(STATION_C, scale=6000.0)
sky_node(by_name["space_starfield"])
moon_pos = sky_dir(MOON_AZ, MOON_EL, MOON_D)
moon = p.added[by_name["space_moon"]]
moon["Transform"] = transform(moon_pos, yaw=35.0, pitch=10.0, scale=MOON_R / 0.492)
sky_node(by_name["space_moon"])
earth_pos = sky_dir(EARTH_AZ, EARTH_EL, EARTH_D)
EARTH_YAW, EARTH_PITCH = 205.0, -18.0
for path, app, radius, nm in ((SKY + "q201_q203_earth_globe.mesh", "q203_earth", EARTH_R / 0.495, "space_earth globe"),
                              (SKY + "q201_q203_earth_city_lights.mesh", "q203_lights", EARTH_R * 1.002 / 0.99, "space_earth city lights"),
                              (SKY + "q201_q203_earth_globe.mesh", "q203_atmosphere", EARTH_R * 1.012 / 0.495, "space_earth atmosphere")):
    oid = p.mesh(path, earth_pos, yaw=EARTH_YAW, pitch=EARTH_PITCH, scale=radius, app=app, name=nm, folder=fid)
    sky_node(oid)
# sunlight on the planet's face: five spot lights 950 m north of the axis (490 m beyond the rim, ~350 m off the
# planet), aimed at the Earth's centre and away from the station, at NCWE's limits (1,000,000 lm, 1000 m reach): they
# light the middle of the face the station sees. Whether the game lights a surface this far from the player with local
# lights can only be seen in game; aimed away from the station they light nothing else.
SUN_SPOTS = [(CX + dx, CY + 950.0, STATION_C[2] + dz) for dx, dz in ((0.0, 0.0), (-330.0, 180.0), (330.0, 180.0),
                                                                        (-330.0, -220.0), (330.0, -220.0))]
for SUN_SPOT in SUN_SPOTS:
    to_e = [earth_pos[i] - SUN_SPOT[i] for i in range(3)]
    sun_pitch = math.degrees(math.atan2(to_e[2], math.hypot(to_e[0], to_e[1])))
    sun_yaw = math.degrees(math.atan2(-to_e[0], to_e[1]))
    p.light(SUN_SPOT, 1.0e6, 1000.0, temp=5600, spot=True, yaw=sun_yaw, pitch=sun_pitch, inner=35, outer=50,
            name="space_earth sunlight", folder=fid)
# and one on the Moon's face, 450 m out from it towards the station
to_s = [STATION_C[i] - moon_pos[i] for i in range(3)]
d_ = math.sqrt(sum(v * v for v in to_s))
MOON_SPOT = tuple(moon_pos[i] + to_s[i] / d_ * 450.0 for i in range(3))
p.light(MOON_SPOT, 1.0e6, 1000.0, temp=5600, spot=True, yaw=math.degrees(math.atan2(to_s[0], -to_s[1])),
        pitch=math.degrees(math.atan2(-to_s[2], math.hypot(to_s[0], to_s[1]))), inner=30, outer=45, name="space_moon sunlight",
        folder=fid)
exterior = by_name.get("crystal_palace_exterior")
if exterior:
    p.added[exterior]["StreamingDistance"] = SKY_STREAM
SPACE_INFO = {"earth": earth_pos, "earth_radius": EARTH_R, "moon": moon_pos, "moon_radius": MOON_R,
              "sun_spots": SUN_SPOTS, "starfield_radius": 6180.0}
print("space: earth at %.0f %.0f %.0f (r %.0f, %.0f m from the station), moon at %.0f %.0f %.0f" % (
    earth_pos[0], earth_pos[1], earth_pos[2], EARTH_R, EARTH_D, moon_pos[0], moon_pos[1], moon_pos[2]))
