# r5c night lighting pass (exec'd by build5.py after build5_new.py, before the space backdrop and the shift).
# The station is now held at 01:00 for everyone on it, so these rooms lose the daylight that came in through
# the glass; the night preview showed the r5 rooms (terrarium, staff area, Sky Deck, shuttle cabin)
# darker than the older rooms. Lights only: nothing is moved, nothing collides.
p.folder("CP r5c night lighting", "#FFD27F")
NIGHT_LIGHTS = 0


def night(fn, *a, **k):
    global NIGHT_LIGHTS
    NIGHT_LIGHTS += 1
    return fn(*a, **k)


# L6 Terrarium: a sunlit canopy -- two rows of warm "sun" lights at canopy height, green fill under the palms
for k in range(11):
    th_ = TA0 + 1.5 + 2.4 * k                      # -28.5 .. -4.5
    for r_ in (418.5, 430.5):
        night(light, th_, r_, FL + 11.0, 3600, 20, temp=WARM_SUN, name="terrarium canopy sun")
for k in range(6):
    th_ = TA0 + 2.7 + 4.8 * k
    night(light, th_, 424.5, FL + 4.0, 900, 12, color=GREEN, name="terrarium green fill")

# U5 Staff area: corridor lights between the existing ones, two more per room
for k in range(4):
    th_ = min(-28.0 + 4.5 * k + 2.25, SA1 - 1.0)
    night(light, th_, 432.0, FU + SH_ - 0.5, 1200, 11, temp=4000, name="staff corridor light")
for (s0, s1, kind) in ROOMS:
    for t in (0.25, 0.75):
        night(light, s0 + (s1 - s0) * t, 418.5, FU + SH_ - 0.5, 1300, 10, temp=4000, name="staff room light")

# T2: r6 replaced the office with the glass dome, which carries its own lights (build5_new.py)

# Sky Deck (the arrival): downlights under the glass roof, around the shaft hole
for i in range(3):
    for j in range(3):
        x = DX0 + (DX1 - DX0) * (i + 0.5) / 3.0
        y = DY0 + (DY1 - DY0) * (j + 0.5) / 3.0
        if HX0 - 1.0 <= x <= HX1 + 1.0 and HY0 - 1.0 <= y <= HY1 + 1.0:
            continue                                # the Grand Lift shaft
        night(p.light, (x, y, DECK_Z + 6.6), 3000, 15, temp=4300, name="sky deck downlight")

# Shuttle cabin: cool reading lights over both seat blocks
for lx in (-30.0, -24.0, -18.0, -12.0):
    for ly in (-2.2, 2.2):
        x, y = sh(lx, ly)
        night(p.light, (x, y, SZ0 + CABIN_H - 0.35), 500, 5.5, temp=4500, name="shuttle reading light")

print("r5c night lighting: %d lights" % NIGHT_LIGHTS)
