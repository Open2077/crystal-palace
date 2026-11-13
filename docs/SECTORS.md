# Crystal Palace sector map (r6c)

Every area of the palace has a short sector id. The id shows up in three places:

- the **server log** (`[crystal_palace] sector: player 3 L2 -> L1 Arrivals hall ...`, plus the `where:` line every minute),
- the **game's Open77 log** (`[resource:crystal_palace] [crystal_palace] sector L1 Arrivals hall ...`),
- in the world as small **blue plates** (L1, U2, W1, ...) beside the doors.

`/cp_where` answers the sector and coordinates for whoever types it; operators can type `/cp_debug` to get a
toast on every sector change.

The palace was built at x -15000 y -5000 (the *design frame*) and moved out into space by the shift
x +0 y +15500 z +11000. The game and the logs use world coordinates; the build scripts use the design frame.

| Id | Area | Where (design frame) | Notes |
|---|---|---|---|
| LB | Casino back office | angle -129..-124 deg, r 429..438, z 4040..4047 | staff only: a warning, logged |
| T2 | Head Admin Dome | r < 19 around (-15000.0, -5000.0), z 4425..4445 | glass dome, staff only: anyone without staff/admin is moved back to the Sky Deck |
| SH | Shuttle cabin | x -15002..-14970, y -5064..-5052, z 4415..4420 | inside the docked shuttle; flights start and end here |
| T3 | Sky Port gangway | x -15002..-14993, y -5052..-5022, z 4415..4420 |  |
| T1 | Sky Port and Sky Deck | x -15020..-14975, y -5022..-4978, z 4415..4424 | default arrival (`cp_go`) |
| C0 | Grand Lift | r < 5 around (-14996.2, -5000.0), z 3912..4435 | the lift cabin itself |
| C1 | Spoke walkway (casino ring) | x -15002..-14992, y -5420..-5002, z 4053..4066 |  |
| C2 | Spoke walkway (resort ring) | x -15002..-14992, y -5412..-5002, z 4190..4202 |  |
| C3 | Bridge to the Palace Cinema | x -15002..-14992, y -5232..-5002, z 3916..3924 |  |
| C4 | Bridge to the Galleria | x -15002..-14992, y -5258..-5002, z 4114..4122 |  |
| C5 | Bridge to the Sky Garden | x -15002..-14992, y -5232..-5002, z 4248..4256 |  |
| W1 | Palace Cinema | angle -100..-80 deg, r 230..263, z 3916..3952 |  |
| W2 | Galleria | angle -105..-75 deg, r 256..290, z 4114..4137 |  |
| W3 | Sky Garden | angle -105..-75 deg, r 230..263, z 4248..4278 |  |
| L4 | Nightclub | angle -150..-129 deg, r 410..438, z 4040..4066 |  |
| L2 | West casino | angle -129..-96 deg, r 410..438, z 4040..4066 |  |
| L1 | Arrivals hall | angle -96..-84 deg, r 410..438, z 4040..4066 | the old arrival hall |
| L3 | East casino | angle -84..-51 deg, r 410..438, z 4040..4066 |  |
| L5 | Sky Lounge | angle -51..-30 deg, r 410..438, z 4040..4066 |  |
| L6 | Terrarium | angle -30..-3 deg, r 410..438, z 4040..4066 |  |
| U4 | Hotel suites | angle -150..-117 deg, r 410..438, z 4188..4214 | the suites are private copies too |
| U3 | Spa | angle -117..-96 deg, r 410..438, z 4188..4214 |  |
| U1 | Resort lobby | angle -96..-84 deg, r 410..438, z 4188..4214 |  |
| U2 | Pool deck and Sky Bar | angle -84..-30 deg, r 410..438, z 4188..4214 |  |
| U5 | Staff area | angle -30..-12 deg, r 410..438, z 4188..4214 | staff only: a warning, logged |
| C6 | North Lift | r < 4 around (-15003.8, -4999.5), z 4049..4435 | the North Lift's cabin |
| C7 | North walkway (casino ring) | x -15008..-14998, y -4997..-4590, z 4053..4066 |  |
| C8 | North walkway (resort ring) | x -15008..-14990, y -4997..-4590, z 4190..4202 |  |
| L9 | Arms Market | angle 51..84 deg, r 410..438, z 4040..4066 | shooting range at the far end (51..57.5) |
| L7 | North Hall | angle 84..96 deg, r 410..438, z 4040..4066 |  |
| L8 | Food Hall | angle 96..129 deg, r 410..438, z 4040..4066 |  |
| U6 | Grand Hotel lobby | angle 84..96 deg, r 410..438, z 4188..4214 |  |
| HE | Grand Hotel east wing | angle -10..84 deg, r 410..438, z 4188..4197 | rooms 1-236 (private copies: see the hotel section) |
| HW | Grand Hotel west wing | angle 96..201 deg, r 410..438, z 4188..4197 | rooms 237-500 (private copies) |
| LX | Ring L (unbuilt stretch) | angle -180..180 deg, r 410..438, z 4040..4066 | parts of ring L nobody has built yet |
| UX | Ring U (unbuilt stretch) | angle -180..180 deg, r 410..438, z 4188..4214 | parts of ring U nobody has built yet |

Angles are measured about the rings' axis (design x -15000, y -5000), counter-clockwise from east; -90 is
south, where the Grand Lift's walkways run. Ring L is the casino ring (floor 4042), ring U the resort ring
(walk 4192), W1-W3 the wheel rims, T the top of the station.

## Grand Lift stops

- Palace Cinema -- floor 3918.0 (world z 14918.0)
- Casino Ring -- floor 4055.0 (world z 15055.0)
- Galleria -- floor 4116.0 (world z 15116.0)
- Resort Ring -- floor 4192.0 (world z 15192.0)
- Sky Garden -- floor 4250.0 (world z 15250.0)
- Sky Port - Sky Deck -- floor 4416.0 (world z 15416.0)
- Head Admin Dome (staff only) -- floor 4426.0 (world z 15426.0)

## North Lift stops

- Food Hall - Arms Market -- floor 4055.0 (world z 15055.0)
- Grand Hotel -- floor 4192.0 (world z 15192.0)
- Sky Port - Sky Deck -- floor 4416.0 (world z 15416.0)
- Head Admin Dome (staff only) -- floor 4426.0 (world z 15426.0)

## Grand Hotel rooms

- Grand Hotel east wing (HE): rooms 1-236, from the lobby end outwards, odd numbers on the glass side, even across the corridor
- Grand Hotel west wing (HW): rooms 237-500, from the lobby end outwards, odd numbers on the glass side, even across the corridor
- `/room` checks you in (the lowest free number) or takes you back to your room; `/room leave` checks out;
  `/room invite <id>` lets that player into your copy; `/room info` says which room you have.
- Every room is private: whoever walks into one gets a copy of it to themselves; the owner of a room and the
  people they invited share the owner's copy. The older suites (U4) are private copies too.

