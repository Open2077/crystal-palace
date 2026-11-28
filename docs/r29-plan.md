# r29 plan (working notes)

The owner (2026-11-27): pool tables in the chill areas, a full map of the palace and its sectors with map boards round
the palace, an NCART rail system hidden in the casino's empty spaces (hidden entrances, turnstiles, platforms, a train
that pulls in and out, seated rides), a dome-shaped glass roof over the Sky Deck lobby (the Head Admin Dome raised to
make room), and a tall, detailed Christmas tree with lights and presents under it and a red train running round it.
Answers: NCWE Studio may be driven for this job; NCART = seated rides + a moving train; pool = playable 8-ball now;
one release.

## Survey (2026-11-27, NCWE Studio rays and the projects)

- Sky Deck (T1): floor 4416.0 (collision top 4415.5), round lobby r 33.0 (60 chords from 3 deg), wall 7 m to 4423.0,
  flat glass roof at 4423.0..4423.2 (main: 50 pieces, skyport: 470), its collision at 4423.6; docks at -90/30/150 deg.
  Lift core: North Lift x -15007..-15000.5, Grand Lift x -15000..-14993, West Lift x -15008..-15001.5 y -5003..-5009.5;
  Grand Lift and West Lift doors face east (+x). Free floor: the east side (x -14990..-14967, y -4993..-5013).
- Head Admin Dome (T2): floor 4426.0 (r 7..18.3), glass hemisphere R 18 (ribs, ring beams), cap at 4441.5 (r 8.9),
  server room 4434.0..4440.5 (r < 10.8) over both lifts' shafts (roofs 4433.95), stair r 10.7..13.4.
- The spire is the station mesh's (orbital_station_a, part 0): a 12-sided tube r ~7.9..8.2 round (-15000.1, -4999.8),
  from the dome's cap (the core cut's top, build12 Z_CUT1 = 4441.45) up to 4677.7. Nothing else over the deck up to
  800 m at r 20..30.
- Under the Galleria Casino (r 264..295, -75..255 deg, floor D2_Z 4116.0): the hull's floor at 4094.3..4097.1 (r 268:
  ~4096.5, r 280: ~4094.6, r 291: ~4096.5..4099.5) -- a void 17..21 m tall all round the ring, unseen from the casino.
- L5 Sky Lounge: 25 m wide, bar along the outer wall, sofa groups at the glass, open floor between.

## Decisions

1. Sky Deck dome (build29_dome.py, main project): the flat roof goes; a glass hemisphere R 33 about (axis, 4423.0)
   springs from the wall's top to the Head Admin Dome's floor rim (r 18.3 at 4450.46). The Head Admin Dome, the
   server room, the monitoring office, their furniture, lights, signs, doors and collision rise by DOME_RAISE = 25.0 m
   (ADMIN_Z 4426 -> 4451); the Grand and North Lift shafts carry on up 25 m (their dome stops 518 -> 543, 371 -> 396);
   the core cut's top rises 25 m (the spire's foot on the raised cap). Under the raised floor: a lit crown (the
   "lantern" seen from the deck). Sectors T2/T2S/T2M, layout.dome/admin_box, the monitoring/desks/CCTV points rise.
2. Christmas tree (build29_xmas.py + models/m_xmas.py, project crystal_palace_xmas): on the Sky Deck's east floor,
   round (-14978.5, -5003.0): a snowy dais r 7.2, a ~18 m tree (layered branches, baubles, garland, warm and coloured
   bulbs, a star), presents round its foot, a brass fence, a track r 6.0. The red train (loco, tender, 3 cars) and the
   bulbs' twinkle are props each game moves on the server's clock (client/xmas.lua; the terrarium's clock); real lights.
3. Pool (8-ball): game billiard tables in L5 Sky Lounge, L4 Nightclub, U2 Sky Bar, CN Cloud Nine and the casino's
   lounge (layout r29.pool) -> crystal_palace_games: server/pool.lua (deterministic physics, 8-ball rules, turns),
   client balls and cue as props, a top view on the table screen (aim, power, spin), logging, tests.
4. NCART (build29_ncart.py, casino project): a loop line in the void under the Galleria Casino (track at ~4097.5,
   r ~280), stations with platforms (the game's metro station kit), turnstiles, signs, timetables; entrances hidden in
   the casino (a stair down behind a plain door); trains each game runs on the server's clock; seated rides in a
   hidden car (the shuttle's method): announcer, motion, lights; out at the chosen station.
5. Maps: a map of every level and sector generated from the layout (docs/MAP.md + images), map boards (textured) at
   the lift landings, the Sky Deck, the ring halls, the casino and the NCART stations, each with a YOU ARE HERE marker;
   E at a board opens the full map in game (levels, sectors, lifts, NCART, you are here).
