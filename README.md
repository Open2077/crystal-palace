<p align="center">
  <img src="docs/images/hero.jpg" alt="Crystal Palace: an orbital luxury station for Open77 servers" width="100%">
</p>

<h1 align="center">Crystal Palace</h1>

<p align="center">
  <b>An orbital luxury station for Cyberpunk 2077 multiplayer on Open77.</b><br>
  Fly up from the NCX Spaceport, dock at the Sky Port, and spend the night in a 500-room hotel above the Earth.
</p>

<p align="center">
  <img alt="Open77" src="https://img.shields.io/badge/Open77-2.50.0%2Bop77.223-0b1220?style=flat-square&labelColor=3ee6ff&color=0b1220">
  <img alt="Cyberpunk 2077" src="https://img.shields.io/badge/Cyberpunk%202077-2.5%20%2B%20Phantom%20Liberty-0b1220?style=flat-square&labelColor=fcee0a&color=0b1220">
  <img alt="World" src="https://img.shields.io/badge/world-1.0.42%20%2B%20casino%201.0.12%20%2B%20lights%201.0.13%20%2B%20skyport%201.0.11%20%2B%20ncart%201.0.12%20%2B%20xmas%201.0.4%20%2B%20theater%201.0.5%20(r45)-0b1220?style=flat-square&labelColor=ff40be&color=0b1220">
  <img alt="Resource" src="https://img.shields.io/badge/crystal__palace-0.45.0-0b1220?style=flat-square&labelColor=8affc1&color=0b1220">
  <img alt="Games" src="https://img.shields.io/badge/crystal__palace__games-1.5.0-0b1220?style=flat-square&labelColor=8affc1&color=0b1220">
  <img alt="Tests" src="https://img.shields.io/badge/tests-5048%20passing-0b1220?style=flat-square&labelColor=8affc1&color=0b1220">
  <a href="LICENSE"><img alt="Licence" src="https://img.shields.io/badge/licence-MIT-0b1220?style=flat-square&labelColor=ff8ac1&color=0b1220"></a>
</p>

---

The Crystal Palace is Cyberpunk 2077's orbital luxury station, built out as a full multiplayer destination for
[Open77](https://github.com/Open2077) servers. The station hangs in space about 24 km from Night City, with the Earth
filling the windows. Inside its two habitat rings are casinos with bars on every floor, a nightclub, a spa, a pool
deck with pool bars, a rainforest terrarium on moss, between living walls, with snakes, iguanas, rock-banked ponds and a waterfall, a food hall, a Phantom Liberty-style arms market
with a shooting range, a Snow Realm alpine resort under a glass roof, with falling snow, igloos, an ice bar and hot tubs, the 500-room
Grand Hotel, a 150 ft cinema, forty two-floor penthouse mansions round the cinema's level, eight staff residences
round the spire under the Sky Deck, staff offices, and a glass-domed Head Admin office at the very top, with an
Arasaka server room over its lifts and a monitoring office whose video wall shows every sector, and under the cinema a
staff-only maintenance level built into the station's core. Vending machines (Brendan, the
city's talking AI vending machine, among them), food stands and Corpo Plaza's benches and ad stands furnish it,
refreshment bars with stocked shelves serve every level, paintings and sculptures hang and stand in its rooms (a
full gallery of them in the Galleria), red carpet runners lead along its walkways, Corpo Plaza's giant
holographic fish swim round the rings outside the windows, and the pools hold real water. Every player who joins the
server starts aboard the NCX ship docked at its Sky Port, and a shuttle flies between the station and the NCX
Spaceport, the way Songbird travels. Walk into any area and its name comes up on screen. Every doorway has a real door: press the interact key
and it slides open for everyone there. Down in Night City, a door that asks for a skill the players' fresh characters
don't have opens with F for everyone around. In the Galleria Casino and ring L's casino halls every one of the 253
game tables plays: walk up to a free seat, press E, and the camera moves in on the felt for blackjack, Texas hold'em,
roulette, craps or baccarat, dealt by the server and played with casino chips, by your own hand on the table: no panel, no
buttons on the screen (r45). Behind the nightclub, Cloud Nine is a
VIP lounge under a roof of the game's balloon clouds, and the Galleria Casino's three VIP rooms have cloud roofs of
their own, with doors and tables for VIP members. Accent strip lights glow all through the palace, each area in its
own colour: along the foot of the halls' walls and glass, under the lips of the bars and counters, on every stair's
nosing and along the railings. At the Sky Port lies the NCX ship -- Orbital Air's rocket from the NCX Spaceport, full
size, with the shuttle cabin's Space Force One seats inside it -- and arrivals walk out through Cynosure's airlock
doors under Orbital Air's signs, past NCX's departures board and the spaceport's Moon and Mars holograms. And Brendan
talks back -- out loud: press E at a Brendan machine for a joke, a free drink in your hand or a chat, or just talk to
him in the chat, and everyone near hears him say it. The Sky Deck's gate is an airlock: press F at it and steam
fights its way out of the door's crevices while the announcer says the pressure is stabilizing, then it opens for everyone --
"Operation completed. Operation completed. Welcome to the Crystal Palace." -- and seals again behind you. Arasaka,
Militech and the European Space Agency, the corporations that built the palace, have their names on the Sky Deck's
lift core. From outside it is the game's own finished orbital station, its rings plated anew round the rooms that
are really in them; inside, its walls are marble and bronze, panelling and plate, and moving walkways carry you over the long
bridges (r44). Night City's animated billboards and neon signs hang in its halls, and down in the city everybody sees the rocket
stand, leave and land at NCX's Tycho terminal (r45).

Twelve resources make it work:

| Resource | Version | What it is |
|---|---|---|
| `crystal_palace_world` | 1.0.42 | The station itself, an [NCWE](#editing-the-world) world (71,582 placed meshes, 3,963 lights, 355 entities, 724 doors, 31 effects, 24 particle systems and 4 decals, 5 sound emitters, 21,963 collision boxes, 8 elevators). r44: **its hull gone to `crystal_palace_skyport`** and finished there, its flat wall modules replaced or panelled over, every sofa's box split into its back and its seat, the cinema's sofas out ([how](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44)). Until r43 with the station's own hull cut out of every room and walkway, round the lifts and out of the penthouse level, the Snow Realm and the maintenance level, and 17 models and 3 effects made for it (r15: igloos, snowmen, pines, snowy peaks, the ice bar, hot tubs, fire pits, the rotunda's glass vault, red Arasaka server racks; falling snow, steam, fire). r25: **the NCX ship** at the Sky Port (Orbital Air's rocket from the NCX Spaceport, the cabin inside it), **Cynosure's round doors** at its hatch and the Sky Deck's gate, **Orbital Air** at the gate and on 32 billboards, **NCX's boards and holograms** on the Sky Deck ([how](#the-ncx-ship-and-the-round-doors)). r26: **Arasaka, Militech and the European Space Agency** on the Sky Deck's lift core ([how](#the-sky-decks-airlock-and-the-corporations)). r26b: **the round doors' bulkheads sealed** round the door's bore (no see-through at their edges). r27: **Cynosure's airlock doors** at the gate and the ship's hatch instead, each in a thick industrial bulkhead ([how](#the-sky-ports-airlock-doors)). r28: the Sky Deck's square walls and dock 1's gangway left it for `crystal_palace_skyport` (the gate moved 11 m out to the round deck's wall). r28b: **13 security cameras** round the palace for the CCTV (with the checkpoints' six, [how](#the-palaces-cctv)), the video wall's six CCTV screens labelled. r28c: **the West Lift**, a third lift in the main core: its shaft against the North Lift's back, six landings with their entrances ([how](#lifts)); the CCTV screens' labels numbered left to right. r29: the Sky Deck's glass dome, the Head Admin Dome 25 m higher, the palace map's boards. r30: **the Opera bridge** from the North Lift's new first stop to the Holo Opera House ([how](#the-holo-opera-house-r30)), **the Sky Port's docking berths** round the three ships ([how](#the-sky-ports-docking-berths-r30)); r31: the station's hull cut out of NCART's train elevator -- its spurs, bays and shaft ([how](#ncart-smooth-rides-doors-screens-sounds-and-seats-r31)); r32: the cut follows the Ring and Resort spurs' later climb ([how](#ncarts-two-tracks-r32)); r36: the Medbay's open ward taken out for its rooms (in the casino's package), the Palace Core's signs moved up over its catwalks, the trees gone from the penthouse walkways, the maintenance level's security screens turned to the room, no occluder on any mesh round the NCART stations ([how](#the-owners-r36-list-r36)); r37: **the dome's DJ booth** where the audio console stood -- a stage with the DJ's counter, a truss with three screens and four moving heads, two PA stacks -- and **every opening framed**: each lift landing one frame round its door, the Grand, North and West Lifts' portals, the landings' glass posts, the lifts' shafts clad in a plain panel ([how](#r37-the-dj-booth-each-places-sound-every-opening-framed-r37)). The server preloads it as the required mod `crystal_palace_world-assets` (10.5 MB). The Open77 launcher installs it before the game starts. r37.2: every staircase closed (a solid frame made for each: stringers carrying glass and a handrail, risers, a soffit; the server room's spiral stair solid), the arrivals hall's refreshment bar out of the NCART lift's walkway, the desk monitors facing their chairs, no gold rods in the Head Admin Dome, its lounge out of the palm ([how](#r372-walkways-clear-staircases-closed-desk-monitors-turned-mp3-and-mp4-the-phone-off-r372)). r37.3: the Head Admin Dome's DJ booth gone (to the Sky Studio), **the CCTV walls' pictures** (each of the twelve screens its camera's picture in its own model, fixed to the wall), the Food Hall's televisions on drop rods over its counters and kiosks, VANTA//OS's consoles in place of the operators' and the security desk's monitors, the Sky Deck's map board under the Christmas tree gone, the resort's main pool and jacuzzis gone (the long infinity pool stays), no NCWE shaft in a lift's doorway, no occluder on glass or round a lift (16.1 MB) ([how](#r373-the-sky-studio-the-casinos-falls-the-food-halls-vendors-seats-vantaos-and-orbital-air-r373)). r41: the placement sweep (1,362 things put back out of walls and floors), the bedrooms' wardrobes in their bedrooms ([how](#r41-the-palace-gone-over-two-clothing-stores-the-table-games-felts-vantaos-smoother-ncart-r41)). r45: the security desks' **VANTA//OS consoles**, 64 black billboards out, and in a file of its own beside it **the walking map** NPCs find their way by ([how](#r45-the-rocket-seen-from-night-city-your-hand-on-the-tables-vantaos-the-citys-billboards-a-walking-map-r45)). |
| `crystal_palace_casino` | 1.0.12 | r20: **the Galleria Casino**, a world package of its own (NCWE Studio opens projects of at most 64 MiB and the station is at 61): 1.5 km of casino all round the Galleria's ring -- 1,536 slot machines, 209 game tables, three stocked bars, 57 lounges, 184 chandeliers, four prize supercars and the station's hologram in both foyers. r21: the roulette layouts and baccarat felts on the tables, the cashier's showcase (every chip, card, die and puck the games use: this package carries the 98 models made for them) and **Cloud Nine**. r22: **the VIP rooms** -- the Platinum Room, High Limit and the Private Salon -- with glass 6.4 m high, a roof of balloon clouds over each (1,636 in all) and a glass double door each that opens for VIP members. r36: **the Medbay's rooms** -- eight patient rooms, a supplies room, a pharmacy store, an equipment store and an operating theatre -- and **the Palace Core's engineering** -- catwalks 6 and 12 m up, a ring round the reactor, ladders, a lift, a crawl duct, pipes venting steam, ducts, fans and data panels ([how](#the-owners-r36-list-r36)). r37: the Palace Core lift's three landings framed, its shaft clad ([how](#r37-the-dj-booth-each-places-sound-every-opening-framed-r37)). 16,767 placed meshes, 644 lights, 2,792 collision boxes; preloaded as the required mod `crystal_palace_casino-assets` (3.9 MB). r37.2: the Palace Core's second valve manifold out of the NCART Palace Core lift's door. r37.3: **25 infinity water falls** along the casino's glass (a granite monolith with a gold lip, the game's waterfall pouring into a lit basin, uplights, its sound) (4.0 MB) ([how](#r373-the-sky-studio-the-casinos-falls-the-food-halls-vendors-seats-vantaos-and-orbital-air-r373)). r41: **two clothing stores** (Atelier Crystal in the Galleria, Maison Orbitale in the Grand Hotel's lobby) and the table games' new felts ([how](#r41-the-palace-gone-over-two-clothing-stores-the-table-games-felts-vantaos-smoother-ncart-r41)). r44: its models in real surfaces, its halls' outer walls designed, its sofas' boxes split ([how](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44)). r45: the plates and the reels of the tables and the slot machines. |
| `crystal_palace_lights` | 1.0.13 | r24: **the accent strip lights**, a world package of its own (the station's project is at 61.3 of NCWE Studio's 64 MiB): 5,994 strips (r25: the Sky Deck gate's moved to its round door, four at the ship's hatch; r27: the eight at the two doors on the airlock bulkheads' faces, the gangway's sides cut short of them; r28: the square deck's 22 gone with its walls, the gate's four moved out with it; r28c: 13 cut back round the West Lift's shaft and its entrances, 7 pieces kept), 34 km of the game's own thin neon line (the Orbitron sign font's, stretched to length), along the foot of the walls and glass of the halls, walkways, bridges, promenades and corridors, under the lips of the bars and counters, on every stair's nosing and along the railings, each area in its own colour in the font's dim and mid looks (a subtle glow), and 108 small glows at the counters' feet. Planned from the world as built ([how](#the-accent-lights)). r36: **the palace's 997 speakers**, corners first, close under the ceilings, for the palace's music ([how](#the-owners-r36-list-r36)). r37: **the sliding doors' portals** (685, collision on their pockets) and **the storefronts' frames** (36) ([how](#r37-the-dj-booth-each-places-sound-every-opening-framed-r37)). Preloaded as the required mod `crystal_palace_lights-assets` (0.6 MB). r37.2: the arrivals hall's counter lines moved with its bar. r37.3: the step lines of the resort's main pool and jacuzzis gone with them (16). r41: six speakers out of the lift portals' lintels. r44: its door portals and storefront frames in worn steel and bronze. r45: **125 of the city's animated billboards** in cases of their own and **22 neon signs** ([how](#r45-the-rocket-seen-from-night-city-your-hand-on-the-tables-vantaos-the-citys-billboards-a-walking-map-r45)). |
| `crystal_palace_skyport` | 1.0.11 | r28: **the round Sky Deck and its three docks**, a world package of its own: the deck a perfect circle of 33 m round the lift core (its glass wall in 54 chords, 16 columns, the floor and a frameless glass roof out to it), dock 1's gangway and gate (moved 11 m out to the circle), **docks 2 and 3** -- dock 1 turned 120 and 240 degrees: each an NCX ship with its shuttle cabin and 44 seats, its gangway and both Cynosure airlock doors -- and at each dock **an NCX-style arrival checkpoint** between the gate and the deck: three of Arasaka's security gates as scanners, lockers between them, queue lanes, a sign band (SECURITY to the arrivals, ARRIVALS / DOCK n to the deck) and **a staff desk** beside it ([how](#the-round-sky-deck-and-its-checkpoints)). 2,056 placed meshes, 135 lights, 528 collision boxes; preloaded as the required mod `crystal_palace_skyport-assets` (0.7 MB). r35: **Cloud Nine's clouds** (218 of its balloon clouds and 28 lights under them) in the Sky Deck dome's crown ([how](#ncart-paced-the-domes-clouds-candy-canes-and-bows-r35)). r37.2: the checkpoint desks' monitors facing the desks' chairs. r37.3: **the Sky Studio** (a staff-only glass studio with the DJ booth, on the deck facing the lifts) and **the checkpoints framed** -- each glass side a framed partition, a red light curtain in every scanner gate (1.4 MB) ([how](#r373-the-sky-studio-the-casinos-falls-the-food-halls-vendors-seats-vantaos-and-orbital-air-r373)). r41: floor slabs cut back out of the walls (the placement sweep). r44: **the station outside** -- 24 parts of the game's own finished orbital station, five plated ring hulls round the palace's rooms, a belt of lit screens round either big ring, an apron under the docked ships --, **the 4,458 designed walls** of the whole palace, **the ten moving walkways** with their hum, the nine surface sheets the palace's own models wear, **the Terrarium's moss** (its gardens' floor and its living walls), the seats' lower boxes: 7,364 placed meshes, 163 lights, 3,425 collision boxes (16 MB) ([how](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44)). r45: **the rocket's own files** (`crystal_palace_parts.archive`): the ship, its engines, its trail, for everybody to see ([how](#r45-the-rocket-seen-from-night-city-your-hand-on-the-tables-vantaos-the-citys-billboards-a-walking-map-r45)). |
| `crystal_palace_ncart` | 1.0.12 | r29: **NCART**, a world package of its own (r31: platform screen doors along every platform, the ring stations' stairs turned along the platform, the timetables made boards each game draws on, the bays' track on the lift table, no occluders; r34: the platform glass from the floor to the ceiling with a transom over every doorway, the game's own NCART timetable devices back under each game's boards): four hidden lines and 24 stations under the palace's floors, their tunnels, the stations' platforms, the entrances' staircases and booths, the train elevator ([how](#ncart-r29)); r30: **the ride floor** under every track, spur and bay, for the ride in the real train ([how](#ncart-riding-in-the-real-train-r30)); r32: **a second track beside every loop** (track B, 6 m across from the platforms' track, with its own troughs, tunnel walls and ride floor), the Ring and Resort spurs level until they are clear of it ([how](#ncarts-two-tracks-r32)); r36: **a lift down to every platform** instead of the stairs (24), no door standing out in a hall, the station offices' desks turned round and the offices dressed, the planters solid, no occluders round the stations ([how](#the-owners-r36-list-r36)); r37: **the 24 platform lifts' landings framed**, their shafts clad ([how](#r37-the-dj-booth-each-places-sound-every-opening-framed-r37)). Preloaded as the required mod `crystal_palace_ncart-assets` (0.9 MB). r37.2: the station offices' desk monitors facing their chairs. r37.3: no NCWE shaft in the platform lifts' doorways, no occluder round them. r41: floor slabs cut back out of the walls (the placement sweep). r44: its stations' and shafts' walls designed, its models in real surfaces, its lobbies' sofas to sit on. |
| `crystal_palace_xmas` | 1.0.4 | r29: **Christmas on the Sky Deck**, a world package of its own: the 18 m tree, presents, candy canes, nutcrackers, baubles, snow ([how](#christmas-on-the-sky-deck-r29)); r35: the candy canes' stripes true spirals, ribbon bows on the canes and presents ([how](#ncart-paced-the-domes-clouds-candy-canes-and-bows-r35)); r36: the train's tunnel big enough for it ([how](#the-owners-r36-list-r36)). Preloaded as the required mod `crystal_palace_xmas-assets` (4.6 MB). r37.2: the giant baubles under the dome's crown hang from its ceiling (their gold cords stood 1.8 m up out of the Head Admin Dome's floor above it). r44: its models in real surfaces (wood, lacquer, glass, gold). |
| `crystal_palace_theater` | 1.0.5 | r30: **the Holo Opera House**, a world package of its own: the foyer, the round hall, seats in the stalls, four balcony tiers and eight boxes, the stage for a 30 m hologram, the hull outside ([how](#the-holo-opera-house-r30)); r36: every seat solid, an aisle down the middle of the stalls (8,970 seats), the doorways' floors closed, a lift in each tower to the four tiers instead of the stairs, statues and more dressing in the foyer ([how](#the-owners-r36-list-r36)); r37: the towers' lifts' landings framed, their shafts clad ([how](#r37-the-dj-booth-each-places-sound-every-opening-framed-r37)). Preloaded as the required mod `crystal_palace_theater-assets` (2.5 MB). r37.3: every seat's collision a back and a low seat, so a sitter sits on the seat, not above it ([how](#r373-the-sky-studio-the-casinos-falls-the-food-halls-vendors-seats-vantaos-and-orbital-air-r373)). r44: **the cinema's seats** -- 1,164 of the game's cinema seats in 15 rows, each facing the screen, in the place of 426 sofas that ran into one another ([how](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44)). |
| `crystal_palace_games` | 1.5.0 | r21: **the table games**, server and client Lua with a table screen: blackjack, Texas hold'em, roulette, craps and baccarat at all 253 tables (209 in the Galleria Casino, 44 standing tables in ring L's halls), dealt and settled by the server, played with **casino chips** (a wallet per player in the resource's own store: 10,000 to start, a daily top-up at the cashier's window; the server's money is never touched). E at a free seat sits you down: the table camera frames the felt, the cards, chips, wheel, ball and dice are drawn on the table, and the screen has a button and a key for every bet and decision. r22: the VIP rooms' 17 tables seat VIP members only. r36: **slot machines** -- the Galleria's 1,536 machines play four games (NEON SEVENS, CRYSTAL FORTUNE, COMBAT ZONE, NIGHT CITY JACKPOT with one progressive jackpot for all its machines), scatters and free spins in chips; pool's shots play again ([how](#the-owners-r36-list-r36)). r41 (1.4.0): **felts that fit their tables** (blackjack's two shapes, baccarat on the whole table, roulette's layout on its glass board), the cards on the felt, poker's places clear of the dealer's tray, dice 2.2 times their size that tumble, the roulette dolly on the winning stack ([how](#r41-the-palace-gone-over-two-clothing-stores-the-table-games-felts-vantaos-smoother-ncart-r41)). r45 (1.5.0): **no screen any more: your hand on the felt** -- chips from your own stacks, brass plates for the moves, the cue drawn with the mouse, real reels ([how](#r45-the-rocket-seen-from-night-city-your-hand-on-the-tables-vantaos-the-citys-billboards-a-walking-map-r45)). |
| `crystal_palace` | 0.45.0 | Server and client Lua: the join spawn (r26b: in the NCX ship's cabin; r28: in turn in the three docks' cabins), **area names on screen** as you walk in (`/cp_zones`), shuttle travel with seats, landings that are watched until the player stands, the space sky, 116 debug sectors (the Snow Realm's, the Staff Residences', the maintenance level's, Cloud Nine's and the VIP rooms' among them), staff-only areas (the dome, its server room and monitoring office, the Staff Residences, the maintenance level), **the VIP rooms** (r22: their doors open for VIP members, and a guest who gets in is walked back out to the casino floor), the **live staff monitor** (`/cp_monitor`: who is in which sector, every 3 seconds, in a panel on screen), the Grand Hotel's private rooms, the station's lifts shared by everyone (one lift for all players instead of one per game; r28c: eight, the West Lift among them), **the doors shared by everyone** (a door one player opens opens in every game in the same place; staff doors locked for guests), **Night City's doors that ask for a skill** (r19, r19b: press F at one and it is forced open for everyone near), **the Terrarium's animals** (r23: three snakes and four iguanas that every game makes and moves by the server's clock, so every player sees them in the same place; `/cp_terrarium`), **Brendan talks** (r25: E at any of the 16 Brendan machines opens his menu -- a joke, a free drink in your hand, a chat, or type anything -- and he answers what is said in the chat next to him, in the chat and in a speech bubble over the machine; r26c: **out loud**, every line heard at his machine by everyone near; r26d: on the speakers the game uses, on every PC; `/brendan`, [how](#brendan)), **the Sky Deck's airlock** (r26: F at its round door cycles it for everyone in the place -- steam out of its holes, the announcer, then the door opens with "Operation completed. Operation completed. Welcome to the Crystal Palace." and seals again, the sounds in step with the door, r26b: each game playing them itself, the announcer as the station's PA on both sides of the door; r26d: on the game's speakers; r27: Cynosure's airlock door, the steam out of its crevices; r28: each dock's gate; `/cp_airlock`, [how](#the-sky-decks-airlock-and-the-corporations)), **the Sky Port's arrival checkpoints** (r28: walk in through a scanner gate and you are scanned -- the gate's light sweeps, the scanner sounds in every game near, SCAN COMPLETE -- and the scan is listed for staff at the checkpoint desks and in `/cp_monitor`; scan and log, nobody is stopped; three shuttles, one at each dock; `/cp_scanners`, [how](#the-round-sky-deck-and-its-checkpoints)), **the palace's CCTV** (r28b: 16 cameras round the palace live on six screens of the Head Admin Dome's video wall for staff in the dome, through Open77's remote camera service; r28b.1: a game that cannot draw them is cut off them at once instead of being dropped by the server; r28b.2: **the CCTV view** -- E at the dome's CCTV screens puts any camera full screen in any game, the player's own view at its lens; `/cp_cctv`, [how](#the-palaces-cctv)), **a player sent off the station by anything else given back to Night City** (r28c.1: an admin's `/send` or a respawn after a death kept them in the station's bucket, where nothing of the city answered them -- a ripperdoc's chair said "Get closer to the chair."; [how](#travel)), and detailed logging. r29: NCART's trains and seated rides, the palace map (`/palacemap`), the Christmas train and lights. r30: **NCART's ride in the real train** ([how](#ncart-riding-in-the-real-train-r30)), the North Lift's opera stop with its two points ([how](#the-holo-opera-house-r30)). r30.1: the ride in the train steady (no wobble at the start or in the lift, the body kept still while the car stands) and its end safe (a skip no longer drops the rider under the palace), the view measured in the log. r31: NCART smooth (the body moved by the rider's game every frame), the doors on the server's word with platform screen doors, the station boards' countdown and the car's screens, the game's own NCART sounds, a seat for every rider ([how](#ncart-smooth-rides-doors-screens-sounds-and-seats-r31)). r33: **NCART in Night City** -- the game's own network shared by every player: six lines on the city's own rails, one train each on the server's clock, a card and a stop list at every station, journeys with changes, the ride in the train ([how](#ncart-in-night-city-r33)). r32: **NCART's two tracks** -- one train on each track of every palace loop, the far track's boarded like any other ([how](#ncarts-two-tracks-r32)). r34: NCART smooth at a low frame rate, the boards never black ([how](#ncart-smooth-at-a-low-frame-rate-boards-never-black-glass-to-the-ceiling-r34)). r35: the ride paced at a low frame rate, the trains, the platform doors' leaves and the sound emitters kept instead of spawned ([how](#ncart-paced-the-domes-clouds-candy-canes-and-bows-r35)). r36: **a spawn menu** instead of a fixed spawn, **the palace's music** (staff set a YouTube link and a volume per sector, floor or for the whole palace: `/cp_music`, the dome's audio console; `/palacemusic`), the opera's seats, the NCART car onto another line by itself (no wait, no black screen), the city NCART's riders set down outside the gates and the stop chosen shown, the base game's quest tracker, radioport, NCART gates and trains off (`/cp_vanilla`), the maintenance level's CCTV wall, the Christmas train's props kept, **the 3D map** ([how](#the-owners-r36-list-r36)). r37: **the DJ booth's three screens** (what plays, the visualizer, the palace's places; `/cp_djbooth`) and **each place's sound** (an equalizer and a room for the palace, a floor or a sector: `/cp_music <place> fx <sound>`) ([how](#r37-the-dj-booth-each-places-sound-every-opening-framed-r37)). r37.1: **the booth's screens drawn the TV rooms' way** (Open77.media on props the server hides in the screens; the world screens for a game without it; every game's screens in the server's log) and **the deck** -- skip, back and a queue per place, the server moving every game on together when a song ends (`/cp_music <place> queue <link>`, `skip`, `back`) ([how](#r371-the-dj-booths-screens-never-black-the-deck-skip-back-and-a-queue-r371)). r37.2: **mp3 and mp4 links** for the palace's music next to YouTube's (`/cp_music <place> <link to the file>`) and **the base game's phone off** -- no calls or texts from the base game's characters (`/cp_vanilla`) ([how](#r372-walkways-clear-staircases-closed-desk-monitors-turned-mp3-and-mp4-the-phone-off-r372)). r37.3: **the Food Hall's vendors** (`/cp_food`), **seats on every bench and stool** (`/cp_seats`), **Orbital Air's flights to the palace** from NCX (`/cp_flights`), **VANTA//OS's consoles** placed (`/cp_vantaos`), purchases through the RP framework's money, the Sky Studio staff only, the opera's seats fixed ([how](#r373-the-sky-studio-the-casinos-falls-the-food-halls-vendors-seats-vantaos-and-orbital-air-r373)). r41: **the clothing spots** -- a wardrobe at the two stores' fitting rooms, the Resort & Spa's changing room, the staff lockers and every home's master suite (Open77's wardrobe; on a server with opx_infinity its own fitting room: `deploy/opx/clothing_spots.lua`; `/cp_clothing`), VANTA//OS's consoles take E again (the CCTV's prompt stands back from them), NCART smoother (S-shaped speed ramps, frame pacing) ([how](#r41-the-palace-gone-over-two-clothing-stores-the-table-games-felts-vantaos-smoother-ncart-r41)). r44: **the moving walkways carry you** (`client/walkways.lua`, `/cp_walkway_client`), and every sitter sits where the seat is: on 2,720 sofas, armchairs and cinema seats too ([how](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44)). r45: **the rocket on its mount in Night City, leaving and landing, for everybody**; new area names; web pages only while somebody looks at them ([how](#r45-the-rocket-seen-from-night-city-your-hand-on-the-tables-vantaos-the-citys-billboards-a-walking-map-r45)). |
| `open77_vantaos` | 0.2.0 | r37.3: **VANTA//OS**, [Open2077/open77_vantaos](https://github.com/Open2077/open77_vantaos) (MIT, its `LICENSE` beside it): a shared cyberpunk desktop on a console, one operator at a time, E to use it, the others watch. Copied with two changes (`CRYSTAL_PALACE.md`): its console stands on the palace's desks (no desk of its own) and it starts with the server. `crystal_palace` places five consoles through it; it needs Open77's `open77_worldui`. Its screen draws on game 2.5 ([how](#r373-the-sky-studio-the-casinos-falls-the-food-halls-vendors-seats-vantaos-and-orbital-air-r373)). r45 (0.2.0): **a desktop that works on game 2.51**: consoles that are part of the world, the desktop over the picture while one sits there, the palace's own program ([how](#r45-the-rocket-seen-from-night-city-your-hand-on-the-tables-vantaos-the-citys-billboards-a-walking-map-r45)). |
| `open77_ncart` | 1.2.1 | r42: **NCART in Night City** as a resource of its own: the city's six lines, one networked system every player shares -- smooth rides, seats, standing and walking in the car, departure boards. Copied from its own repository (open77-ncart) by `deploy/tools/vendor_ncart.py`, with three settings of the palace's (`CRYSTAL_PALACE.md`); `crystal_palace`'s own copy of the city's trains stands back while it runs ([how](#r42-the-rocket-ride-ncart-smooth-end-to-end-the-boards-tell-the-time-doorways-clear-r42)) |
| `open77_ncart_city` | 1.0.1 | r42: its stations' **departure boards** in Night City, an NCWE world package: the game's own timetable devices give way to boards that show the trains' real times, and ducts, a scaffold and a handrail are out of the trains' way |

The repository also carries **the televisions**, `resources/open77_media` (0.1.4): the TV rooms' resource -- a television is a prop with a web page on its screen -- copied from the open77-tv repository with its tests. The deploy kit does not install it ([how](#the-televisions-open77_media-r372)).

## Contents

- [Gallery](#gallery)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
  - [Option A: one-click from Windows (recommended)](#option-a-one-click-from-windows-recommended)
  - [Option B: the kit, by hand on the Linux server](#option-b-the-kit-by-hand-on-the-linux-server)
  - [Option C: fully manual](#option-c-fully-manual)
  - [Check that it worked](#check-that-it-worked)
  - [Updating and rolling back](#updating-and-rolling-back)
  - [What players need](#what-players-need)
- [Playing: commands](#playing-commands)
- [The table games](#the-table-games)
- [Permissions (ACL)](#permissions-acl)
- [Configuration](#configuration)
- [Where everything is](#where-everything-is)
- [How it works](#how-it-works)
- [Logs and troubleshooting](#logs-and-troubleshooting)
- [Editing the world](#editing-the-world)
- [Tests](#tests)
- [Repository layout](#repository-layout)
- [Known limits and what still needs an in-game check](#known-limits-and-what-still-needs-an-in-game-check)
- [Version history](#version-history)
- [Credits and legal](#credits-and-legal)

## Gallery

**r45**, renders made outside the game (the desktop is the program itself):

| | | |
|:---:|:---:|:---:|
| <img src="docs/images/gallery/r45-rocket.jpg" width="280"><br>The rocket, as all of Night City sees it leave NCX's Tycho terminal | <img src="docs/images/gallery/r45-blackjack.jpg" width="280"><br>Blackjack by your own hand: chips on the felt, the moves as brass plates on the rim | <img src="docs/images/gallery/r45-slots.jpg" width="280"><br>The four slot machines, with real reels |
| <img src="docs/images/gallery/r45-vanta-desk.jpg" width="280"><br>A security console, VANTA//OS waiting | <img src="docs/images/gallery/r45-vanta-desktop.jpg" width="280"><br>VANTA//OS: the palace's own program with its 19 cameras | <img src="docs/images/gallery/r45-food-hall.jpg" width="280"><br>Night City's billboards in the Food Hall |

**r44**, in renders made outside the game with its own models and textures (the palace's light and exposure are the game's only
in the game):

| | | |
|:---:|:---:|:---:|
| <img src="docs/images/gallery/r44-station.jpg" width="280"><br>The station from outside, before the Earth | <img src="docs/images/gallery/r44-hull-and-adverts.jpg" width="280"><br>The hull from close by: plates, windows, the belts of adverts | <img src="docs/images/gallery/r44-rings.jpg" width="280"><br>Its five rings from the side |
| <img src="docs/images/gallery/r44-from-above.jpg" width="280"><br>From above: the dish under the slats | <img src="docs/images/gallery/r44-docks.jpg" width="280"><br>A docked rocket at the Sky Port | <img src="docs/images/gallery/r44-resort-lobby.jpg" width="280"><br>The resort's lobby: marble and bronze |
| <img src="docs/images/gallery/r44-walkway.jpg" width="280"><br>A moving walkway on a long bridge | <img src="docs/images/gallery/r44-casino.jpg" width="280"><br>The east casino | <img src="docs/images/gallery/r44-galleria.jpg" width="280"><br>The Galleria |
| <img src="docs/images/gallery/r44-terrarium.jpg" width="280"><br>The Terrarium: the walk between moss and living wall | <img src="docs/images/gallery/r44-living-wall.jpg" width="280"><br>The living wall: moss in steel frames, ferns in its troughs | <img src="docs/images/gallery/r44-terrarium-end.jpg" width="280"><br>Its end wall, towards the Snow Realm |
| <img src="docs/images/gallery/r44-cinema.jpg" width="280"><br>The Palace Cinema: 1,164 cinema seats | <img src="docs/images/gallery/r44-promenade.jpg" width="280"><br>The penthouses' promenade | <img src="docs/images/gallery/r44-sky-garden.jpg" width="280"><br>The Sky Garden |

**Before r44**, and everything r44 left as it was. Where a picture shows a wall, a chair or the hull, it shows the old one.

Rendered in NCWE Studio's editor viewport (the last two rows: r37's DJ booth, its screens' layouts and the frames round the lifts' doors): Arasaka, the European Space Agency and Militech on the Sky Deck (the last
row) on the current build (r26), the NCX ship, the sky entrance and Orbital Air (the row before), the Sky Port's
gangway, the Sky Deck and the ship's cabin aisle on r25, the accent lights on r24, the
Terrarium on r23, the Sky Port Cafe, a lift landing's glass and the shuttle cabin on r16; the Snow Realm, the Staff
Residences, the server room, Palace Operations, the Penthouse Rotunda and the views of the lifts on the cinema level on
r15, the other areas on r13 and r14. Rooms are shown in the
editor's night preview, with the shadows lifted a little because the preview has no eye adaptation; views out into
space are in its day preview, where the holo fish and the hull show. The editor draws no glow, draws glass milky or
dark and leaves the paintings' canvases plain, so the game's own lighting, reflections and eye adaptation look
richer in game. It draws the spaceport's holograms as solid globes and leaves the arrivals board's
holographic screen plain (both are holograms in game).

| | | |
|:---:|:---:|:---:|
| <img src="docs/images/gallery/station-in-orbit.jpg" width="280"><br>The station in orbit: holo fish round its rings, the Moon behind | <img src="docs/images/gallery/sky-port.jpg" width="280"><br>Sky Port gangway (r25): a red carpet from the NCX ship to the Sky Deck's round door, Orbital Air either side | <img src="docs/images/gallery/sky-deck-spawn.jpg" width="280"><br>Where every player starts: the Sky Deck, NCX's Moon and Mars holograms (r25), the Grand Lift |
| <img src="docs/images/gallery/shuttle-cabin.jpg" width="280"><br>Shuttle cabin (Space Force One seats) | <img src="docs/images/gallery/arrivals-hall.jpg" width="280"><br>Arrivals hall, the west casino beyond | <img src="docs/images/gallery/north-lift.jpg" width="280"><br>The North Lift's entrance on the Sky Deck |
| <img src="docs/images/gallery/lift-lobby.jpg" width="280"><br>A Grand Lift entrance on the casino walkway, call panel by the door | <img src="docs/images/gallery/lift-atrium.jpg" width="280"><br>The lift atrium: the slim shafts rising out of the glass rotunda on the cinema level | <img src="docs/images/gallery/airlock-gate.jpg" width="280"><br>The airlock gate on the cinema bridge: the glass rotunda and the Grand Lift beyond |
| <img src="docs/images/gallery/casino-floor.jpg" width="280"><br>West casino floor | <img src="docs/images/gallery/casino-bar.jpg" width="280"><br>A casino glass bar by the window | <img src="docs/images/gallery/casino-glass-bar.jpg" width="280"><br>A casino glass bar, stocked |
| <img src="docs/images/gallery/holo-fish.jpg" width="280"><br>Giant holo fish round the rings, seen from an east casino window | <img src="docs/images/gallery/holo-fish-rings.jpg" width="280"><br>A holo fish swimming between the rings and the hub | <img src="docs/images/gallery/terrarium.jpg" width="280"><br>The Terrarium (r23): the waterfall's rock cliff over the rock pool; the falling water shows only in game |
| <img src="docs/images/gallery/sky-lounge.jpg" width="280"><br>Sky Lounge | <img src="docs/images/gallery/food-hall.jpg" width="280"><br>Food Hall | <img src="docs/images/gallery/arms-market.jpg" width="280"><br>Arms Market |
| <img src="docs/images/gallery/red-carpet.jpg" width="280"><br>A red carpet down the resort walkway | <img src="docs/images/gallery/walkway-rest-stop.jpg" width="280"><br>A walkway rest stop: vending on the red carpet | <img src="docs/images/gallery/sky-deck-vending.jpg" width="280"><br>Vending on the Sky Deck, Brendan in the middle |
| <img src="docs/images/gallery/resort-lobby.jpg" width="280"><br>Resort lobby: the ring elevator and the way to the spa | <img src="docs/images/gallery/pool-water.jpg" width="280"><br>Real water in the infinity pool | <img src="docs/images/gallery/pool-bar.jpg" width="280"><br>Pool bar on the resort deck |
| <img src="docs/images/gallery/sky-bar.jpg" width="280"><br>The Sky Bar | <img src="docs/images/gallery/spa.jpg" width="280"><br>The spa's lap pool | <img src="docs/images/gallery/staff-office.jpg" width="280"><br>Staff office |
| <img src="docs/images/gallery/hotel-lobby.jpg" width="280"><br>Grand Hotel lobby: a sculpture and a painting | <img src="docs/images/gallery/grand-hotel-corridor.jpg" width="280"><br>Grand Hotel corridor | <img src="docs/images/gallery/grand-hotel-room.jpg" width="280"><br>A Grand Hotel room, holo fish outside the window |
| <img src="docs/images/gallery/palace-cinema.jpg" width="280"><br>Palace Cinema: stadium seating | <img src="docs/images/gallery/galleria-sculpture.jpg" width="280"><br>A crane sculpture in the Galleria, holo fish outside | <img src="docs/images/gallery/sky-garden.jpg" width="280"><br>Sky Garden |
| <img src="docs/images/gallery/penthouse-rotunda.jpg" width="280"><br>The Penthouse Rotunda: glass walls and a glass vault round the lifts, sealed to all four bridges | <img src="docs/images/gallery/penthouse-lobby-bridge.jpg" width="280"><br>The Penthouses' lobby: the north bridge meets the glass by the GRAND LIFT sign, no gap | <img src="docs/images/gallery/penthouse-lobby.jpg" width="280"><br>The Penthouses' lobby, across from the cinema |
| <img src="docs/images/gallery/penthouse-promenade.jpg" width="280"><br>The penthouse promenade: the hub through the glass, a mansion door every 8 degrees | <img src="docs/images/gallery/penthouse-great-room.jpg" width="280"><br>A Gold Empire mansion: the two-storey great room | <img src="docs/images/gallery/penthouse-gallery.jpg" width="280"><br>A Midnight Violet mansion from the master suite: supercar, dining for ten, the stair |
| <img src="docs/images/gallery/penthouse-master-suite.jpg" width="280"><br>A Konpeki White master suite, glass onto space | <img src="docs/images/gallery/penthouse-supercar.jpg" width="280"><br>An Arasaka Noir hall: the supercar on its dais | <img src="docs/images/gallery/penthouse-pool.jpg" width="280"><br>A Jade Garden mansion: the indoor pool along the glass, the Milky Way outside |
| <img src="docs/images/gallery/snow-realm-doorway.jpg" width="280"><br>From the Terrarium into the Snow Realm | <img src="docs/images/gallery/snow-realm.jpg" width="280"><br>The Snow Realm: pines, ice crystals and igloos under the peaks | <img src="docs/images/gallery/snow-realm-igloo.jpg" width="280"><br>An igloo of carved snow blocks, lit from inside |
| <img src="docs/images/gallery/snow-realm-hot-tubs.jpg" width="280"><br>A snowman by the steaming hot tubs | <img src="docs/images/gallery/snow-realm-fire-lounge.jpg" width="280"><br>A fire lounge in the snow: four sofas round the fire pit | <img src="docs/images/gallery/snow-realm-ice-bar.jpg" width="280"><br>The Ice Bar |
| <img src="docs/images/gallery/staff-residences-lobby.jpg" width="280"><br>The Staff Residences' lobby: chandeliers, the concierge desk, glass onto space | <img src="docs/images/gallery/staff-residences-promenade.jpg" width="280"><br>The staff promenade round the spire: a residence door every 40 degrees | <img src="docs/images/gallery/staff-residence.jpg" width="280"><br>A Staff Residence (Gold Empire): the great room |
| <img src="docs/images/gallery/staff-residence-pool.jpg" width="280"><br>An Arasaka Noir residence: the indoor pool along the glass | <img src="docs/images/gallery/call-panel.jpg" width="280"><br>A ring elevator's call panel in its niche | <img src="docs/images/gallery/ring-elevator.jpg" width="280"><br>Glass ring-elevator shaft between the rings |
| <img src="docs/images/gallery/head-admin-dome.jpg" width="280"><br>Head Admin Dome (staff only) | <img src="docs/images/gallery/server-room-stairs.jpg" width="280"><br>The staircase up to the server room, under the dome | <img src="docs/images/gallery/server-room.jpg" width="280"><br>The server room: red Arasaka racks, the command desk |
| <img src="docs/images/gallery/server-room-command-desk.jpg" width="280"><br>The server room's command desk: three screens between the racks | <img src="docs/images/gallery/monitoring-office.jpg" width="280"><br>Palace Operations: one screen per sector, four operator desks | <img src="docs/images/gallery/palace-operations-wall.jpg" width="280"><br>The video wall up close: every sector labelled, the operator desks below |
| <img src="docs/images/gallery/sky-port-cafe.jpg" width="280"><br>The Sky Port Cafe: stocked shelves, stools, its name in lights | <img src="docs/images/gallery/lift-landing-glass.jpg" width="280"><br>A Grand Lift landing: glass panes in metal posts beside the door, the shaft lit inside | <img src="docs/images/gallery/shuttle-cabin-aisle.jpg" width="280"><br>The ship's cabin (r25): down the aisle to Orbital Air on the screen |
| <img src="docs/images/gallery/accent-lights-casino-bar.jpg" width="280"><br>Accent lights (r24): a west casino island bar, magenta under its lips, gold at the foot of the wall | <img src="docs/images/gallery/accent-lights-server-stair.jpg" width="280"><br>Accent lights (r24): blue on every step of the server room's stair | <img src="docs/images/gallery/accent-lights-platinum-room.jpg" width="280"><br>Accent lights (r24): gold along the foot of the Platinum Room's glass |
| <img src="docs/images/gallery/ncx-ship.jpg" width="280"><br>The NCX ship (r25): Orbital Air's rocket from the NCX Spaceport, docked at the Sky Port | <img src="docs/images/gallery/sky-port-gate.jpg" width="280"><br>The sky entrance (r25): Cynosure's round door, Orbital Air over SKY PORT, NCX's departures board | <img src="docs/images/gallery/orbital-air-billboard.jpg" width="280"><br>Orbital Air on a walkway billboard (r25), the accent lights along the floor |
| <img src="docs/images/gallery/sky-deck-arasaka.jpg" width="280"><br>Arasaka over the GRAND LIFT (r26): what arrivals see as the round door opens | <img src="docs/images/gallery/sky-deck-esa.jpg" width="280"><br>The European Space Agency on the lift core's east face (r26) | <img src="docs/images/gallery/sky-deck-militech.jpg" width="280"><br>Militech on the lift core's north face (r26), the North Lift beside it |
| <img src="docs/images/gallery/dj-booth.jpg" width="280"><br>The Head Admin Dome's DJ booth (r37): the DJ's counter, the truss with its three screens and four moving heads, the PA stacks (the screens light up in game) | <img src="docs/images/gallery/dj-booth-screens.jpg" width="280"><br>The booth's screens (r37): what plays, the visualizer and the palace's places (their layouts drawn in Chromium, demo data) | <img src="docs/images/gallery/grand-lift-portal.jpg" width="280"><br>A Grand Lift portal (r37): chamfered columns with their light lines, the sign band, the landing's frame round the door |
| <img src="docs/images/gallery/opera-lift.jpg" width="280"><br>An opera tower's lift (r37): one frame round the door, the call panel in its jamb | <img src="docs/images/gallery/ncart-hall-lift.jpg" width="280"><br>An NCART hall's platform lift (r37), framed the same way | <img src="docs/images/gallery/lift-shafts.jpg" width="280"><br>The lifts' shafts in the core (r37): plain panels where the wall module's ledges were |

## Features

**A player's wishes** (r44, `crystal_palace` 0.44.0), from the single-player palace's page, passed on by the server owner
(2026-12-31: "take as much time as you need you have to nail the realism textures okay and fix everything"):
- **The station from outside is finished**: the game's own finished parts -- dish, slats, mast, tanks, docking
  rings -- and five plated ring hulls round the rooms that are really there, in the place of its grey, untextured stand-in;
  and round the two big rings belts of bright screens, as in the game's key art: the palace's own adverts and the game's
  running ones.
- **Designed walls**: 4,458 of them, each drawn for its place (marble halls with bronze ribs, panelled salons, hotel rooms and
  corridors, the clinic, the markets, the workshops, the plated shafts), in the place of one flat panel used 12,945 times;
  and every model of the palace's own wears a real, worn surface.
- **Moss all round the Terrarium** (the owner: "add moss all around the terrarium to"): a carpet over its gardens, cushions in
  green, gold and the rust red of sphagnum, moss on its ponds' rocks; and its long grey wall is a living wall now, 200 m of moss in
  steel frames, 22 m high, ferns in its troughs.
- **Moving walkways** on the ten long bridges and spokes, as in an airport: 5,344 m of belt at up to 5 m/s, keep right. Stand
  still and glide, or walk on and be there in half the time.
- **Everybody sits on the seat**, not in its back: on the benches, the stools, in the opera, at the casino's tables -- and on
  **2,720 sofas, armchairs and cinema seats** that were only to look at before. The **cinema** has 1,164 cinema seats.
  ([how](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44)).

**The owner's r37.6 list** (r37.6, `crystal_palace` 0.38.0), from the server owner (2026-12-03):
- **Proper collision**: the Sky Studio's glass, counter, PA stacks, control post, media wall and chairs are solid --
  each game tries the game's own glass for real collision and uses the one that is (the r37.5 fence still holds where
  none is), with solid boxes hidden in the rest.
- **Everything works with it down in its pit** as up on the deck: the DJ booth's panel (E at the DJ's spot), its music,
  its three screens, its guard.
- **Its own place to play music**: the panel opened in it is on the Sky Studio -- a song set there plays in it, up or
  down, at full volume.
- **A glass door** that slides open for anyone near it, and **six chairs** along its side walls (E sits down)
  ([how](#r376-the-sky-studio-solid-a-glass-door-chairs-and-everything-down-in-its-pit-r376)).

**The owner's r37.5 list** (r37.5, `crystal_palace` 0.37.0), from the server owner (2026-12-02):
- **Down with the DJ inside**: E at the control post inside the Sky Studio (by the DJ's counter; staff) takes it
  down with whoever is in it -- they ride down into its pit, a room under the deck, and up again the same way.
  Nobody is left under the deck (anyone else down there: E at the post walks them out).
- **Solid**: its glass, counter, PA stacks and media wall keep players out -- in and out by the doorway only; its
  glass is the game's own window glass in its frame.
- **Its screens live again** the way the TV rooms draw (the server's props ride the studio up and down), and **the
  visualizer's 40 bars dance** to the music.
- **44 of Cloud Nine's clouds** under its ceiling, with two glows
  ([how](#r375-the-sky-studio-rides-with-its-dj-solid-real-glass-live-screens-dancing-bars-r375)).

**The owner's r37.4 list** (r37.4, `crystal_palace` 0.36.0), from the server owner (2026-12-02):
- **The Sky Studio rises out of the Sky Deck's floor** (staff: E at the white call point by its door, or `/cp_studio up`)
  and sinks back into its pit, its roof the deck's white floor again -- each game draws it and moves every part of it
  in the same frame on the server's clock. **Larger** (12.0 x 7.6 m, 3.7 m inside), **Cloud Nine's clouds** under its
  ceiling, its **three screens live** (world screens: the page in each panel's own material, low resolution, riding the
  studio; its still pictures, now facing the room, where a game cannot draw them).
- **Every screen of the monitoring wall shows**: each of its 94 sector screens its sector (one low-resolution sheet).
- **The CCTV pictures read the right way round** (r37.3's were mirrored).

**The owner's r37.3 list** (r37.3, `crystal_palace` 0.35.0), from the server owner (2026-12-02):
- **The Sky Studio**: the DJ booth out of the Head Admin Dome, in a glass studio in a steel frame on the Sky Deck --
  staff only (anyone else is walked back out). r37.3 stood it on the deck, wrongly saying the game could not move it
  (the owner's game is 2.50); r37.4 raises it out of the floor.
- **The CCTV walls** show each camera's picture in the screen's own model, fixed to the wall.
- **The resort's pools** gone but the long infinity pool; **25 infinity water falls** round the Galleria Casino.
- **Every lift's doorway clear** (NCWE's invisible shaft walls off), **no occluders** on glass or round the lifts,
  **the arrival checkpoints framed** with red scanner lines in every gate, no map board under the Christmas tree.
- **The Food Hall's vendors**: a menu at each of the six booths, paid with the RP framework's money, stock and prices
  set by staff; televisions over the counters and stools to sit at.
- **Seats that sit**: every bench and stool (E), the opera's seats on the seat instead of above it.
- **VANTA//OS** on the operators' desks and the security desk.
- **Orbital Air's desk at NCX**: book a flight, scan your hand, watch the launch (r40: Orbital Air's own rocket lifting off
  from NCX's launch mount), arrive seated in a docked shuttle
  ([how](#r373-the-sky-studio-the-casinos-falls-the-food-halls-vendors-seats-vantaos-and-orbital-air-r373)).
- **Two clothing stores** (r41): Atelier Crystal in the Galleria and Maison Orbitale in the Grand Hotel's lobby -- glass
  pavilions with rails of clothes, display tables, mannequins in the windows, a cash desk and three fitting rooms -- and
  a wardrobe at the Resort & Spa's changing room, the staff lockers and every penthouse's and staff residence's master
  suite ([how](#r41-the-palace-gone-over-two-clothing-stores-the-table-games-felts-vantaos-smoother-ncart-r41)).
- **The rocket ride** (r42): `/shuttle` and the flights booked at NCX fly in Orbital Air's rocket itself -- a window seat
  in its cabin, the countdown on the launch mount, lift-off over Night City, orbit round the palace, the docking at the
  Sky Port, and the same way down again to a landing on the mount. Friends who board in time fly along; from the ground
  everybody sees the launch and the landing ([how](#r42-the-rocket-ride-ncart-smooth-end-to-end-the-boards-tell-the-time-doorways-clear-r42)).
- **NCART smooth end to end** (r42), in the palace and in Night City: the cars run on a smoothed way, the view keeps its
  place in the seat to the millimetre, G stands you up to walk through the car, the mouse looks round, riders see each
  other seated and standing (with an Open77 that has framed placements); every station's boards show its trains' real
  times; nothing stands in the tracks' way.
- **Doorways clear** (r42): nothing hangs, stands or leans in any doorway, lift landing or walkway of the palace.

**The owner's r37.2 list** (r37.2, `crystal_palace` 0.34.0), from the server owner (2026-12-02):
- **mp3 and mp4 links** for the palace's music, next to YouTube's: every game plays the file itself, in step; an mp4
  its browser cannot decode goes through the game's own decoder. Queued, skipped and named on the DJ booth's screens
  like a video.
- **The base game's phone off**: no more calls and texts from the base game's characters -- its HUD row hidden, and a
  client mod that brings the base game's missions back told by its own switch to hand them back.
- **Every staircase closed** (no seeing through a stair's frame from any angle), **the lifts' walkways clear**, **the
  desk monitors facing their chairs**, no gold rods in the Head Admin Dome, its lounge out of the palm
  ([how](#r372-walkways-clear-staircases-closed-desk-monitors-turned-mp3-and-mp4-the-phone-off-r372)).
- **The televisions** (`resources/open77_media`, the TV rooms' resource) in this repository, with their tests.

**The DJ booth's screens never black; skip, back and a queue** (r37.1, `crystal_palace` 0.33.0), from the server owner
(2026-12-02):
- **The booth's three screens drawn the way the TV rooms draw their televisions** (Open77.media: each screen's page on a
  small prop the server hides in the screen), the world screens kept for a game without it; a screen no way can draw
  says so on screen, and every game's screens -- which way each draws, live or why not -- are in the server's log. Up
  anywhere on the dome's floor.
- **The deck**: at the booth's panel (or `/cp_music`) staff **skip** to the playlist's next track or the queue's next
  link, go **back**, **queue** links to play after the song that plays, take one out or empty the queue; the server
  moves every game on to the next song together when a song ends. What comes next is on the booth's middle screen.

**The DJ booth, each place's sound, every opening framed** (r37, `crystal_palace` 0.32.0, world 1.0.34,
`crystal_palace_casino` 1.0.5, `crystal_palace_lights` 1.0.7, `crystal_palace_ncart` 1.0.6, `crystal_palace_theater`
1.0.2), from the server owner (2026-12-02):
- **The Head Admin Dome's DJ booth**: a club stage where the audio console stood -- the riser with its steps, the DJ's
  counter with two players, the mixer, a laptop, monitors, headphones and a mic, a truss with four moving heads throwing
  coloured spots on the floor, two PA stacks. **Three working screens** on the truss (Open77 NativeUI): in the middle
  what plays (LIVE, the title, the artist, the time, the place, the volume, who set it), on the left the visualizer (40
  bars and their reflection, rings on the beat), on the right the palace's places (what plays in each, its sound and its
  volume; yours marked). Staff press E at the DJ's spot for the music's panel, as before.
- **Each place's sound**: staff give the palace, a floor or a sector a sound at the booth (the panel's "Set sound") or
  with `/cp_music <place> fx <sound>` -- Flat, Club, Grand hall, Walkway, Lounge, Casino, Opera house, Spa, Old radio:
  an equalizer (bass, mid, treble) and a room's echo; each sector has its default (the dome, the nightclub and Cloud
  Nine Club, the opera Opera house, the casinos Casino, the spa Spa, ...). Heard once a server's Open77 gives pages
  sound effects (proposed to Open77 with this release; until then the music plays as it is and the visualizer follows
  the music's state).
- **Every opening framed**: each lift landing (91) one model round its door, the Grand, North and West Lifts' portals
  (20) with chamfered columns, a lintel with the sign and a cove light, the landings' glass posts (124) clean mullions,
  every sliding door (685) a portal in a wall made thick round it with its pockets and head, every storefront (36) a deep
  surround, the lifts' shafts (6,133 wall pieces) clad in a plain panel -- no stacked strips, squashed pillars or
  floating trims left.

**The owner's r36 list: the opera's seats and lifts, NCART's lifts, the Medbay's rooms, the Palace Core, the palace's
music, slot machines, a spawn menu and a 3D map** (r36, `crystal_palace` 0.31.0, `crystal_palace_games` 1.3.0, world
1.0.33, `crystal_palace_casino` 1.0.4, `crystal_palace_lights` 1.0.6, `crystal_palace_ncart` 1.0.5,
`crystal_palace_theater` 1.0.1, `crystal_palace_xmas` 1.0.2), from the server owner's list of 2026-12-01:
- **The Holo Opera House**: every seat solid (E at a seat sits you in it), an aisle down the middle of the stalls (8,970
  seats), the doorways' floors closed, a lift in each tower up to the four tiers instead of the stairs, statues on
  plinths, palms and paintings in the foyer.
- **NCART**: a lift down to every platform instead of the stairs (24, run by the server for everyone), no door sticking
  out into a hall, the station offices' desks turned round to their chairs and the offices dressed, the planters solid, no
  occluder on any mesh round a station; the ride onto another line no longer stops at "waiting for Penthouse Line next"
  and a black screen -- the car backs onto that line by itself and runs on, express or coupled behind its train; in
  Night City the rider is set down outside the station's gates, and the stop shown is the one chosen.
- **The Medbay**: eight patient rooms (a hospital bed, monitor, IV pump and stand, curtain, chair, wardrobe and TV in
  each), a supplies room, a pharmacy store, an equipment store and an operating theatre behind twelve doors.
- **The Palace Core**: the working core of a ship -- catwalks 6 and 12 m up on rods, a ring round the reactor, five
  ladders and a lift to both levels, a crawl duct with a vent chamber and its exhaust fan, pipe runs, risers and
  manifolds venting steam, overhead ducts, fans and twelve data panels.
- **The palace's music**: 997 speakers in the corners, close under the ceilings; staff set a YouTube link and a volume
  for the whole palace, a floor or a sector at the Head Admin Dome's audio console (E) or with `/cp_music`, and
  everyone there hears it in step; `/palacemusic` sets your own volume.
- **Slot machines**: the Galleria's 1,536 machines play four games -- NEON SEVENS, CRYSTAL FORTUNE, COMBAT ZONE and
  NIGHT CITY JACKPOT, whose progressive jackpot is one for all its machines -- with scatters and free spins, in casino
  chips. **Pool**: a shot plays again (the table's loop died at the first); Cloud Nine's table has a rail to rest the
  cues on and lamps hanging from its ceiling.
- **A spawn menu** after joining or making a character: pick where to start (Esc stays where you are).
- **The base game's pieces off**: the quest tracker ("Welcome to Paradise"), the radioport, the base game's NCART gates,
  and its trains on this server's city rails, for every player.
- **The maintenance level's security office**: its screens face the room and show the palace's cameras; **the
  penthouse walkways** (by the cinema and the staff penthouses) without their trees; **the Christmas train's tunnel**
  big enough for it, the train's props made once and kept instead of made and removed as players come and go.
- **A 3D map**: every level seen in 3D -- floors with their walls, the walkways at their heights, the lifts' shafts,
  NCART's pins, the opera's tiers -- with the marker where you stand ([how](#the-owners-r36-list-r36)).

**NCART paced at a low frame rate; Cloud Nine's clouds in the dome; candy canes and bows** (r35, `crystal_palace`
0.30.0, `crystal_palace_skyport` 1.0.2, `crystal_palace_xmas` 1.0.1), from the server owner: "still isnt looking right
at lower fps it is like stuttering", "add the cloud nine roof clouds to the skydeck glass dome roof at the top in the
circle", "fix the candy cains having pixelated stripes around it" and "fix the bowties not looking like bowties on the
candy canes and presents":
- **The ride paced**: each frame moves the car about the same distance however unevenly the game's frames come (80 ms,
  300 ms, 80 ms...), never more than 0.8 s off the server's clock; the trains, the platform doors' leaves and the
  trains' sound emitters are made once and kept (parked far out of sight between uses) instead of spawned and removed
  as the car passes them; the platform effects' step no longer fails on the board's clock.
- **Cloud Nine's clouds in the Sky Deck dome's crown**: 218 of Cloud Nine's own balloon clouds fill the ring at the top
  of the glass dome, lit from under in its rose, lilac and sky.
- **Candy canes** with smooth stripes that are true spirals (the giant ones and the dais's little ones), and **real
  ribbon bows** -- two satin loops, a knot and notched tails -- on the canes, the giant presents and every present under
  the tree ([how](#ncart-paced-the-domes-clouds-candy-canes-and-bows-r35)).

**NCART: smooth at a low frame rate, boards never black, glass to the ceiling** (r34, `crystal_palace` 0.29.0,
`crystal_palace_ncart` 1.0.4), from the server owner: "the glass barrier needs to cover the carts fully wrapping
around them", "the ncart tv is now showing a black page" and "when riding in cart it still is shaking around on this
laptop on low fps optimize it so it stays smooth on low fps":
- **Glass from the floor to the ceiling** along every platform: the cars are behind glass end to end, a glass transom
  over every doorway, the station's end walls closing it round; the doors' leaves slide as before.
- **Never a black board**: each station board is the game's own NCART timetable again, and each game puts its own
  countdown over it only once its picture is really there -- watched, the NativeUI page swapped for a web page if it
  draws nothing, and if the game never draws either the station's own boards stay (logged); the car's screens the same.
- **Smooth rides at a low frame rate**: the car turns smoothly on the train elevator's spurs (it stepped 5.8 degrees at
  a time), the front window view no longer shakes on the curves (the view's place on the body never moves while the
  train runs), and any frame the game draws a metre or more off the car is logged with what the ride was doing
  ([how](#ncart-smooth-at-a-low-frame-rate-boards-never-black-glass-to-the-ceiling-r34)).

**NCART's two tracks** (r32, `crystal_palace` 0.28.0, `crystal_palace_ncart` 1.0.3, world 1.0.32), from the server
owner: "the server is spawning multiple cars on the same track we cant have that add another track alongside the
current to deffreinatiate between the two":
- **A second track beside every loop**: track B runs 6 m across from the platforms' track (A) all the way round each
  of the four lines, in the same tunnel, with its own troughs, walls, lights and ride floor.
- **One train on each track**: train 1 on A, train 2 on B, half a lap apart, on the server's clock -- no two trains
  ever share a track. B's train stands across from A's at every station (the far track) and is boarded with E from
  the platform like any train; the platform screen doors open for the near track's train only.
- **The far track said everywhere**: the station boards and the platform's prompt say FAR TRACK, the stop list marks
  another line's stations as the near track's train's -- the train elevator's spur meets track A, so a ride to another
  line takes the near track's train (asked from the far track's, the server says when the near track's comes).
- The Ring and Resort Lines' train elevator spurs cross track B on the level and only climb once clear of it
  ([how](#ncarts-two-tracks-r32)).

**NCART in Night City** (r33, `crystal_palace` 0.27.0), from the server owner: "implement this networked ncart system
to the games map in night city so the base game ncart sync between players as a full system and it uses the same track
as it the one that goes all the way around the city":
- **The game's own network, one for everyone**: the 19 stations and the rails of the game's own NCART, read from the
  installed game -- six lines, one train each, on the server's clock, so every player sees the same train in the same
  place: the **City Loop** round the city (11 stations), the Watson, Santo Domingo, Pacifica, Arasaka and Kabuki Lines.
- **At a station**: a card in its hall or on its platform says which lines call and when their trains come; E opens the
  stop list -- every station, the time to it, where to change.
- **Journeys with changes**: the server plans the earliest arrival (up to four trains), keeps you a seat in each (56 a
  train), puts you in the train when it stands at your station and sets you down in the hall at your stop -- where the
  game's own NCART does; at a change you wait for the next train.
- **The ride**: as in the palace (r31): your own game moves you with the car every frame, the view at your seat (V: the
  aisle, the front window, outside), the car's interior round you, the game's own NCART sounds; E twice to your stop.
  `/citycart <station>` rides from where you stand ([how](#ncart-in-night-city-r33)).

**NCART: smooth rides, doors on the server's word, screens, sounds and seats** (r31, `crystal_palace` 0.26.0,
`crystal_palace_ncart` 1.0.2, world 1.0.31), from the server owner: "there are things in the way of the railcart
system path", "make the train ride sikly smooth and stop the train floor from vibrating", "the ncart train spirals up
and down when going up or down the ncart elevator", "the staircase ... players are able to go down the stair case and
hit the train fix give them a turn", "there are many occluders in the way of the train remove all", "make sure there
are proper seating for each player", "get the ncart tv to sync with the countdown time with the train", "get the
actual base game ncart sfx audio and use for the train" and "make sure you properly sync the trains doors between
players with the rust server":
- **Smooth**: the rider's own game moves the body with the car every frame and the view rides on the body (no more
  2-second hops by the server); the server watches and takes over if the game cannot ([how](#ncart-smooth-rides-doors-screens-sounds-and-seats-r31)).
- **The train elevator**: no more spinning in the lift (the car runs tail first down the other spur instead); the
  track rides with the car on the lift table; the station's hull cut out of every spur, bay and the shaft.
- **The platforms**: a glass **platform screen door** along every platform's edge, its sliding doors opening and
  closing with the train's doors -- on the server's word, at the same moment in every game; the ring stations'
  stairs turn along the platform at the bottom; no occluders anywhere in NCART.
- **Screens**: the station timetables show our trains' real countdown (next train, its doors, the one after); the
  screens inside the car show the next stop and the time to it.
- **The game's own NCART sounds**: the trains' running sound, the doors, the ride inside, the stop list.
- **A seat for every rider**: 28 a car, 56 a train; a full train says so and the next one is taken.

**NCART's ride in the train, fixed** (r30.1, `crystal_palace` 0.25.1), from the server owner: "while im riding
the view is bobbing" and "if i skip ahead it teleports me and i start falling in space underneath the palace":
- **No more wobble**: the screen's drunk effect at the doors and in the train elevator is gone; the body that carries
  the ride is set 1 cm over the ride floor (it dropped 5 cm every 2 s) and is no longer moved while the car stands.
- **A safe end** (arrived or E twice): the screen goes black and the view lets go first; the body is made seen and
  solid again while still held, then moved to the platform and let go only once it stands there, and that landing is
  watched and put back if it sinks (r30 let go of a body still non-solid: it fell through the floor).
- **The view measured**: every 10 s the log says how far the game's camera was off the place set for it, the jumps
  and whether they came right after a move of the body ([how](#ncart-riding-in-the-real-train-r30)).

**The Holo Opera House, NCART in the real train, the Sky Port's docking berths** (r30, world 1.0.30, the new
`crystal_palace_theater` 1.0.0, `crystal_palace_ncart` 1.0.1, `crystal_palace` 0.25.0), from the server owner: "i need to
build a area where a giant richard knight size hologram can walk/dance around comfortably that is like a theater area
with giant rowes and levels and balconys for seating", "add some braces for support to the 3 rocket ship shuttles at
the top of skydeck then finish the rail system fully" and "make the docking station for the shuttles look more over
all like a docking station":
- **The Holo Opera House**, north of the core: the North Lift's new first stop and a sealed glass bridge to its door,
  a marble foyer, a round hall under a painted dome, 9,227 seats in the stalls, four horseshoe balcony tiers and eight
  boxes, and a stage 54 m wide and 40 m high for a 30 m hologram ([how](#the-holo-opera-house-r30)).
- **NCART: ride in the real train** -- the view in the car as it runs through the stations and tunnels, four views,
  the change of trains at the train elevator, the body carried along on a new floor under every track
  ([how](#ncart-riding-in-the-real-train-r30)).
- **A docking berth for each ship**: five hydraulic launch clamps from the station's dish to the boosters, two service
  towers with hydraulic swing arms and booms holding top clamps, signs, floodlights and beacons -- every one touching
  the ship at one end and the palace at the other ([how](#the-sky-ports-docking-berths-r30)).

**The West Lift** (r28c, world 1.0.28, lights 1.0.4, `crystal_palace` 0.23.0), from the server owner: "lets add 3rd
elevator to the main elevator core":
- **A third lift in the main core**: its shaft stands against the North Lift's back, beside the Grand Lift, in the same
  Arasaka panels with lit corner lines, from under the cinema up to the Head Admin Dome's floor.
- **The Grand Lift's six public stops** -- the Palace Cinema and the Penthouses, Casino Ring, Galleria, Resort Ring,
  Sky Garden and the Sky Port / Sky Deck -- waiting at the Sky Deck, so the arrivals have two lifts down.
- At every landing an entrance like the others (WEST LIFT over the doors, amber lights, a landing mat), glass either side
  of the doors and the call panel in its niche; shared by everyone like the other lifts ([how](#lifts)).

**The palace's CCTV** (r28b, world 1.0.27, `crystal_palace` 0.21.0), from the server owner: "add cameras around the
whole crystal palace that link to the admin dome screens build that properly":
- **16 security cameras round the palace** -- at the three arrival checkpoints, on the Sky Deck, in the Galleria, the
  Palace Cinema, the Sky Garden, both casinos, the Sky Lounge, the Terrarium, the Snow Realm, the Arms Market, the Food
  Hall, the Grand Hotel's lobby and on the pool deck by the Sky Bar -- each an Arasaka corpo camera on a wall or a
  column, looking down into its area.
- **Live on the Head Admin Dome's video wall**: six screens in the middle of the monitoring office's wall, CCTV 1..6,
  show the cameras live, drawn by Open77's remote camera service in the games of staff standing in the dome and nobody
  else's. While someone watches, the six cycle round all the cameras (one screen moves on every 10 s: a camera is up
  for a minute and back 100 s later); staff at the operator desks pin a camera to a screen (`/cp_cctv pin CAM07 1`) and
  let it go again (`/cp_cctv unpin 1`); the live staff monitor names what each screen shows.

**The round Sky Deck, three docks and the arrival checkpoints** (r28, world 1.0.26, lights 1.0.3, the new
`crystal_palace_skyport` 1.0.0, `crystal_palace` 0.20.0), from the server owner: "the sky deck needs arrival entrance and
desk for staff and checkpoints like ncx spaceport has with scanners that scan the arrival players maybe extend the lobby
out some also i need 1 or 2 more shuttles and entrances around the lobby skydeck for arrivals same as we got it now maybe
clone it and extend off what we have make it wrap around in a perfect circle around the skydeck lobby":
- **The Sky Deck is a perfect circle** of 33 m round the lift core: its glass wall in 54 chords with 16 columns, floor
  and a frameless glass roof out to it; the square deck's floor and roof stay in its middle. Its benches face space
  between the docks; the vending machines, Brendan, the snack stand, the planters and the trash cans stand against the
  new wall.
- **Three docks, 120 degrees apart** -- dock 1 where it was (its gate moved 11 m out to the circle), docks 2 and 3 its
  copies turned about the station's axis: each with an NCX ship and its shuttle cabin (44 seats), the gangway, both of
  Cynosure's airlock doors (the deck's gate is an airlock at every dock) and the signs.
- **An NCX-style arrival checkpoint at each dock**, between the gate and the deck: three of Arasaka's security gates as
  scanners, lockers between them, queue lanes of posts and ropes, red hatching at the gates, cameras, a sign band over
  the gates -- SECURITY to the arrivals, ARRIVALS / DOCK ONE (TWO, THREE) to the deck -- and **a staff desk** beside it
  (a dark marble counter with two screens, a keyboard and a chair).
- **The scanners scan the arrivals.** Walking in through a gate from the gangway's side scans you: the gate's scan light
  sweeps, the scanner sounds in every game near (a sweep and a two-note "clear"), and you get SCAN COMPLETE. Every scan
  is logged and listed for staff: standing behind a checkpoint desk turns the live staff monitor on, with the latest
  scans over the sectors (so does `/cp_monitor` anywhere). Scan and log only: nobody is ever stopped. `/cp_scanners`
  for operators.
- **Three shuttles**: a flight down boards the cabin of the dock nearest you; flights up take the docks in turn; joiners
  start in the three docks' cabins in turn.

**Getting there**
- **Everyone starts on the station.** A player who joins the server is placed on the Sky Deck ("Here", facing the
  Grand Lift's entrance) in the station's routing bucket, with a welcome message. A character resource that first
  puts the character back where it left (opx_infinity does) is waited out: the move comes once the player is alive
  and standing still, and a later placement by another resource (a new character's spawn menu) is undone.
- `/shuttle` flies the rocket ride (r42, [how](#r42-the-rocket-ride-ncart-smooth-end-to-end-the-boards-tell-the-time-doorways-clear-r42)):
  from NCX Spaceport (the terminal, the gate at the end of the bridge, or the launch pad) up to the Sky Port, from
  anywhere on the station down to NCX. A game that cannot fly it (no scripted cameras or props, the palace's world
  package missing) goes the way it was before: the player sits down in a seat of the docked cabin (the game's Space Force
  One seats) for a 33-second launch told in messages, or for the 31 seconds down, and lands **inside the NCX Spaceport
  terminal**, by the Orbital Air desk facing the Main Hall. `/cp_shuttle` is the same command, for servers where another
  resource owns `/shuttle`.
- **Landings are watched.** After every move across the map the player is watched for 12 seconds: a body that
  sinks through a floor the game has not streamed in yet is put straight back on its mark, and landings do not
  hurt meanwhile.
- The **Sky Port**: a docking bay with a gangway and airlock, opening onto the **Sky Deck**, the station's arrival
  plaza, enclosed in full-height glass with Arasaka bands and columns. r25: the NCX ship lies docked along it
  (Orbital Air's rocket, the cabin inside it), and a round vault door closes each end of the gangway. r26: the one
  onto the Sky Deck is an **airlock** ([how](#the-sky-decks-airlock-and-the-corporations)), and the
  corporations that built the palace have their names on the deck's lift core: **Arasaka** over the GRAND LIFT, **the
  European Space Agency** and **Militech**.

**Getting around**
- **Grand Lift**: the central lift, stopping at the maintenance level (staff only, r18), the Palace Cinema and the
  Penthouses, Casino Ring, Galleria, Resort Ring, Sky Garden, Sky Port / Sky Deck and the Head Admin Dome.
- **North Lift**: a second central lift so a full server doesn't queue at one door. It stops at the Food Hall /
  Arms Market, Grand Hotel, the Staff Residences (staff only, r15), Sky Port / Sky Deck and the Head Admin Dome.
- **West Lift** (r28c): a third lift in the main core, its shaft against the North Lift's back beside the Grand Lift,
  so the Sky Deck's arrivals have two lifts down. It stops at the Grand Lift's six public stops -- the Palace Cinema and
  the Penthouses, Casino Ring, Galleria, Resort Ring, Sky Garden and Sky Port / Sky Deck -- and waits at the Sky Deck.
- Spoke walkways and spoke lifts out to both rings, and ring elevators between the lower and upper rings.
- **One lift for everyone** (0.6.0). A lift in Cyberpunk runs in each player's own game, so on its own one player
  calls the Grand Lift and only their game sees it come. The server now takes every station lift over (Open77's
  network elevators): everyone near a lift sees the same cabin, the same trip and the same doors, and a button
  press is a request to the server. The players' games tell the server which lifts they see; it learns each lift's
  engine hash from them and keeps it for the next start. See [Lifts](#lifts).
- Every lift has a **modelled shaft**. The Grand Lift and the North Lift each run in their own **slim shaft** of
  Arasaka wall panels with lit corner lines, from the cinema up to the Head Admin Dome, standing free in an open
  atrium where the station's grey core column used to be (r13); r28c's West Lift runs in a third, from the cinema up
  to the dome's floor. Every one of their 17 landings has an **entrance**: two columns, a lintel with the lift's name and a light line under it, and a dark landing mat; the
  walkways run straight up to the doors. The spoke lifts stand in their own blocks, and the ring elevators run in
  glass tubes between the rings. Every landing's **call panel** sits in a recessed niche beside the door, clear of
  the shaft walls. r22: nothing covers a call button any more: the entrances' columns stand outside the panels, the
  common lifts' door posts beside them, and the landings' trash cans away from them, at all 23 landings (29 with r28c's West Lift). The cinema bridge keeps its **airlock gate** before the Grand Lift.

**Ring L (lower)**: the nightclub; the **west and east casinos**, with island bars and glass bars (6 more bars per
casino floor in r9) and a staff-only **back office** (MANAGER, SECURITY, CASH, STAFF); the **arrivals hall**; the
**Sky Lounge**; the **Terrarium**, an Arasaka Tower-style rainforest with ponds of real water and slatted bridges,
where (r23) a Burmese python and two emerald tree boas slither round the gardens and four iguanas dart about and bask,
the ponds have rocky banks with plants leaning over the water and fish in it, and a waterfall pours down a rock cliff
into the rock pool by the outer wall;
the **North Hall**; the **Food Hall** (sushi, ramen, tacos, steakhouse, noodles, cafe); and the **Arms Market**,
with Dogtown weapon stalls, Kurtz tents, black-market neon and a shooting range. Every bar on the station is
stocked: bottles on the back-bar shelves, tumblers on the top shelves, glasses on the counters.

**Ring U (upper)**: the hotel suites, the spa, the resort lobby, the **pool deck** (an infinity pool against the
glass, a main pool, a lap pool, jacuzzis and hot tubs, every one with steps down into **real water**, the game's own
pool-water surface) with **two pool bars** and the **Sky Bar**, the staff area, and the **Grand Hotel**: 500
numbered rooms in two wings off a lobby, every one a private copy (see [the hotel](#the-grand-hotel)).

**On bridges off the Grand Lift**: the **Palace Cinema** (a 150 ft screen over 15 rows of stadium seating that
climb away from it, aisles of lit steps), the **Galleria** and the **Sky Garden**.

**The Penthouses** (r14), on the cinema's level, for the corporate elite and open to every player:
- **Forty two-floor mansions** round the rim, from the cinema's east end round to its west end, each about 32 m
  wide at its door and 38 m at its glass and 40 m deep, on two floors (about 2,800 m2). Every one is furnished: a
  hall with a **supercar on a lit dais** (the game's own Caliburn, Shion or Type-66 showroom cars), a **two-storey
  great room** under a giant chandelier with a fireplace lounge, a grand piano and palms, **dining for ten** under its
  own chandelier, a **kitchen** with an island and bar stools, a **home bar**, a billiard table, a **floating
  staircase** up to the gallery, a study, a **master suite** with a rain shower behind a screen, wardrobes and a
  wall of glass onto space, **two more bedrooms**, paintings, sculptures and 15 or more lights. Three looks in five
  have an **indoor pool** of real water along the glass (24 pools), the others a sky lounge. r22: the staircase's top
  step runs onto a landing on the gallery floor, with glass down the stairs' open side: nowhere to fall through.
- **Five looks**: Arasaka Noir, Konpeki White, Gold Empire, Jade Garden and Midnight Violet (floors, walls, light,
  rugs, beds, sculptures and the car).
- The **promenade** in front of them, 6 m wide: a red carpet, palms and benches, lights every 3 degrees, and glass
  onto the station's hub (the hull's inner skin is cut away behind it). Every door has gold pylons and its number
  plate (`PH 07`); since r17 a real door stands where the curtain of light was. The cinema's cross-aisle opens onto
  it at both ends.
- The **lobby**, across the hub from the cinema: THE PENTHOUSES over the reception, a reflecting pool, three
  chandeliers, two lounges, crane sculptures and paintings.
- **Three new bridges** from a deck round both lift shafts at the Grand Lift's first stop (now `Palace Cinema -
  Penthouses`): north to the lobby, east and west to the promenade (south is the cinema bridge).

- **Sealed in glass** (r15): the deck round the lift shafts at their stop is now the **Penthouse Rotunda**, glass
  from the floor to 6 m on all four sides under a glass vault on gold ribs that rises to the shafts, joined flush to
  the four bridge tubes, and every bridge meets the promenade's and the lobby's glass through an opening exactly its
  own size (r14's north opening was set 2.5 m off the bridge, which left a gap to fall through by the GRAND LIFT sign).

**The Snow Realm** (r15), ring L between the Terrarium and the Arms Market (-3° to 51°), a luxury alpine resort:
- **Real snow**: a snow floor of drifts the whole length of the room, snowy peaks against the outer wall, and
  **falling snow** (17 emitters, flakes drifting down from 20 m, fading in and out with distance).
- **Six igloos** of carved snow blocks, each with an entrance tunnel, a fur rug, a table with champagne and a lamp;
  **twelve snowmen** with top hats and scarves; **forty snowy pines**; ice crystal clusters and glowing snowflakes.
- The **Ice Bar**: a 21 m counter of glowing ice with nine stools, a back bar of 108 bottles and tall tables.
- Three **hot tubs** of real water with steam, teak loungers and champagne; two **fire lounges**, four sofas
  round a fire pit with flames, smoke and embers.
- Moonlight, blue fill and 24 lanterns; doorways 8 m wide from the Terrarium and the Arms Market.

**The Staff Residences** (r15), staff only, round the spire under the Sky Deck (a North Lift stop of their own):
- **Eight two-floor residences** of 40° each round a promenade, in the Penthouses' five looks: a supercar on a dais
  in the hall, a two-storey great room with a fireplace, a grand piano and a chandelier, dining for ten, a kitchen
  with an island, a home bar, billiards, a study with three screens, an indoor pool, a floating staircase, a master
  suite and two bedrooms. r22: the staircase lands on the upper floor, with glass down both sides.
- A **lobby** with a concierge desk under two chandeliers, a promenade with palms and benches, and a bridge from
  the North Lift. Anyone without staff rights is taken back to the Sky Deck.

**At the top**: the **Head Admin Dome**, a glass sphere over the Sky Deck for staff only, with the Head Admin
office (r22: its round floor whole, the gaps where the lifts' landings met it filled), and (r15):
- The **server room** on a new platform over the dome's lifts: 68 red Arasaka server racks in four rows, a command
  desk with three screens and a console, under the dome's glass; a **sweeping staircase** of 40 steps with red light
  along its glass railings climbs to it round the lift shafts.
- The **monitoring office** (Palace Operations): a curved **video wall** with a lit screen for every one of the
  station's sector IDs (97 since r18), each labelled with its ID and name, over **four operator desks**. At a desk the
  **live staff monitor** comes on by itself (see below).

**Everywhere**: Night City-style 3-screen ad stands, neon, ambient walkway lights and billboards; the station
holds a permanent night sky (stars and the galaxy, the Earth, the Moon) instead of Night City's daylight. The Earth,
the Moon and the sphere of stars are CDPR's own space backdrop from the endings, rebuilt as full-size meshes (r12b):
the game hides a mesh at the distance its own size gives it, so the small quest meshes scaled up on their nodes
were hidden in game.

**Furnished** (r12): 69 vending machines, the game's own VendingMachine device in 19 brand looks (Cirrus, Nicola,
Chromanticore, Moonchies, Holobites, Tiancha and more), in the arrivals hall, the North Hall, the resort and hotel
lobbies, the Food Hall, the pool deck, the spa, the staff break room, the Galleria, the Sky Garden, the cinema, the
Sky Deck and at rest stops along every walkway and bridge; **Brendan**, the city's talking AI vending machine, in 16
of those places; snack, souvenir and coffee stands; and pieces from **Corpo Plaza**: its benches, its digital ad
stands and ficus trees.

**Holo fish, art and red carpets** (r13):
- **Ten giant holographic fish**, Corpo Plaza's own, swim round the station outside the rings, in view of the
  windows of the casinos, the nightclub, the Sky Lounge, the Food Hall, the Arms Market, the pool deck and the hotel
  wings. They swim between the rings and the hub at the height of the windows, and the box each fish's loop fills
  stays clear of the rings' hull, the hub's rims and the walkways, so none swims into the station.
- **Art**, kept sparse for a high-end corporate look: 25 paintings in gold frames, each with a picture light, 9
  sculptures on lit plinths (Arasaka, crane and exotic pieces) and two sets of posters in the Arms Market, one to four
  pieces per room (mostly two or three) in 17 rooms, from the arrivals hall to the Head Admin Dome.
- **Red carpet runners** (9 runs, about 2.4 km) along the walkways, the bridges and the Sky Port's gangway, from the
  shuttle door across the Sky Deck to the Grand Lift.

**Clear paths** (r12, r13): the station's own grey hull mesh is cut out of every room of both rings, every walkway
and bridge, the cinema, Galleria and Sky Garden, the gangway and the shuttle cabin, and (r13) the whole core round
the lifts, from the bottom of the shafts to the dome, (r14) the penthouse level and the view from its promenade, and
(r15) the Snow Realm (341 NCWE cut boxes; the export ships an edited copy of the hull), so no stray hull face blocks a
path or a view.

**Finishing touches** (r16), from the server owner's list:
- **Refreshment bars** on every level that had none: the **Sky Port Cafe**, and bars in the arrivals hall, the
  resort and hotel lobbies, the Penthouses' lobby, the Galleria and the Sky Garden. Each has four shelf units
  stocked with about 70 bottles, 90 cans and 50 snacks, glasses and snacks on its counters, stools all round, a
  lamp, and its name in lights over a dark board.
- **Glass and metal at every lift landing**: beside each door of the Grand Lift, the North Lift and the spoke
  lifts, glass panes in metal posts with a kick plate and a lit trim, the shaft lit inside behind them (16
  landings); the two big shafts lined inside, so the walls no longer show through from the cabin; small holes in
  the floors round the landings closed (11), and every door checked for an open edge (none).
- **Collision on the furniture**: 6,115 sofas, chairs, stools, beds, tables, planters, palms, kiosks and the like
  that players walked through are now solid (8,033 pieces checked; small things such as bottles, lamps and rugs
  left alone).
- **Trash cans** (244: by the benches, at the lift landings, the bars and along the promenades), an **air
  conditioner** over the head of every bed that has a wall behind it (596), and **air vents** high on the halls'
  long walls (126).
- **The nightclub**: the Pyramid club's hologram dance floor (the pyramid one in the middle) and spotlight beams,
  two of the Horus club's laser rigs, light-beam cones and coloured spots from the ceiling.
- **The Galleria as a gallery**: 13 paintings in gold frames with picture lights along its outer wall, hung where
  the wall is bare (clear of the ad screens, the neon, the stands and the vending machines), and 9 sculptures on
  plinths down the hall.
- **The resort's staff area lived in**: mugs, staplers and tape on the desks, archive boxes, a coffee machine in
  the break room, a towel cart and boxes of supplies.
- **Fixes**: the TV poles that stood inside the U2 pool bar's back-bar and in the casino's staff room moved clear;
  the resort's STAFF ONLY sign on the staff gate's lintel instead of in mid-air; the shuttle cabin's view to the
  back cleared (10 hull pieces cut); red runners on the four bridges that had none.
- **Area names on screen** (0.9.0): walking into an area shows its name at the top of the screen for a few seconds
  (the area, the part of the palace, STAFF ONLY where staff guard it; a Grand Hotel room shows its number), not
  again for the same area within 45 s. `/cp_zones off` turns it off for your game.

**Doors** (r17), from the server owner's list:
- **A real door in every doorway**, 700 of them, the game's own Door devices: a sliding door for each of the Grand
  Hotel's 500 rooms; framed sliding doors for the casino suites, the back offices, the staff rooms, the server room,
  the Penthouses' and the Staff Residences' front doors and their 96 bedrooms, the saunas and the cinema's side
  doors; and **glass storefronts** in the big openings (the gates between the ring's sections, the Sky Deck gate,
  the lobbies, the bridge mouths): a glass sliding door in the middle, glass panels either side and a glass transom
  above, so the opening is closed but you still see through. Doorways were made the doors' height (2.45 m) where
  they were taller, with a lintel or a transom above; the Penthouses' and Staff Residences' light curtains are gone.
- **One door for everyone** (0.10.0): press the interact key and the door slides open in your game; the server
  opens it in every game in the same place (a hotel room's private copy is a place of its own) and shuts it again
  5 s after it opened, once nobody stands in the doorway. **Staff doors** (the staff area, the casino's back office,
  the Staff Residences, the server room) stay locked in a guest's game; staff open them, and a door staff opened is
  open for everyone until it shuts. See [Doors](#doors).
- **A glass roof over the Snow Realm**: 108 panes on 37 beams over the whole realm, 21.7 m up, above the snowfall.

**The maintenance level** (r18), from the server owner's list: staff only, built into the station's grey core 10 m
under the cinema level, the **Grand Lift's lowest stop** (`Maintenance (staff only)`, its eighth). The lift's shaft
runs 10 m further down in the same Arasaka panels, with glass and metal beside its door and a call panel in its
niche; the hull is cut out of the level (one cut box) and the old lift pit under the cinema level is gone.
- The **lift lobby**: MAINTENANCE over the lift, a red STAFF ONLY sign, fuse boxes, a security camera. A **corridor**
  runs south from it with light strips in the ceiling and the floor, lamps, fuse boxes and security panels, a
  camera and a wet-floor sign, and a sign over each door.
- The **security office**: a wall of 12 camera screens under a SECURITY sign, a desk with three monitors and a chair,
  three security consoles with chairs, security panels and fuse boxes on the wall, three weapon lockers, a camera.
- The **server room**: two rows of six red Arasaka server racks in red light, a control console, a wall of fuses,
  two electrical cabinets and a POWER sign.
- The **janitor closet**: two supply shelves of steel buckets and cleaning bottles, a utility sink, a mop bucket
  with its mop, brooms and a mop against the wall, a brush and dustpan, buckets and a wet-floor sign.
- The **restroom**: three toilet stalls, three urinals with dividers, two washbasins under four mirrors, a towel rail.
- The **showers**: four showers between glass screens, two shower cabins, lockers, a bench, towels and towel racks.
- **Staff only**, like the dome: its five doors are locked in a guest's game, and a guest who gets down there (the
  lift goes to every floor for everyone) is taken straight back to the Sky Deck. Its own sector, `MT`, with a
  screen of its own on the dome's video wall.

**Night City's doors that ask for a skill** (r19, 0.12.0; r19b, 0.12.1), from the server owner's list. Open77 starts every player
as a fresh level-1 character, every attribute at its minimum (Body 3), and gives a server no way to raise it; its
client unlocks the city's doors, but a door that asks for a skill check (Force Open: Body 6 and up, or Technical
Ability) offers only that check, so it stayed shut for every player.
- **Press F at the door.** The force key (F by default, the interact key, so the game's own interaction still
  happens; rebindable under **Pause > Settings > KEY BINDINGS**): at a shut door within 3 m that the game leaves shut,
  the player's game asks the server, and the server forces it open in the game of everyone in the same place within
  80 m, the player's included. A player who comes near in the next 10 minutes sees it open too.
- **r19b: forced the way /forcedoor forces it, and checked.** In r19 the server said "Door forced open." the moment it
  agreed, and each game sent only the quest force-open; in game (2026-11-15) the notice came and the door stayed shut.
  Now each game goes step by step and reads the door back after each step: the game's own unlock and open (what
  open77_forcedoor's `/forcedoor` sends, the way the owner saw open such a door), a reset and the same again, the
  quest force-open, a quest close-and-open (for a door the game's records call open while it stands shut on screen),
  and last the door moved 3 m down into the floor, out of the doorway. Each game reports what came of it; the player
  is told then ("Door forced open.", "That door would not open: it was moved out of the way.", "This door could not
  be forced."), and the way that worked goes first in every game told after.
- **r19b: the two cases r19 let through.** Pressed again within 20 s at a door the game says it opened (the game's
  records say open, the player still stands before a shut door: seen in game, `LocKey#2136`), the door is forced all
  the same. At something with no door controller that is named like a door (a scenery door, what `/forcedoor` drops
  into the floor), it is moved into the floor in that player's game (only that game can find it;
  `ncDoors.staticDoors = false` leaves those alone). Never a person, a car, a lift or a vending machine.
- **Left alone**: the palace's own doors (they keep their rules: staff doors stay locked for guests), lift doors,
  sealed doors, and the places and doors the config excludes (`ncDoors.exclude`). `ncDoors.locked = false` forces only
  unlocked doors; `ncDoors.permissions` limits it to some players; `/cp_ncdoors off` turns it off at once.
- It does not raise anyone's level or attributes: Open77 offers no way to do that from a server (see
  [Known limits](#known-limits-and-what-still-needs-an-in-game-check)).

**For operators**: 102 named debug sectors (every area has an ID such as `L3` or `HE`), staff-only areas enforced
by the ACL, the **live staff monitor** (r15: `/cp_monitor`, or sit at an operator desk in the dome: a panel on the
right of the screen lists every occupied sector and who is in it, refreshed every 3 seconds, with a red ALERT for
anyone in a staff area without the rights), a log line for every move, sector change, check-in and failure, and a
deploy kit that backs up, checks and puts the server back by itself if anything goes wrong.

**The Galleria Casino** (r20, `crystal_palace_casino` 1.0.0), from the server owner's list: "a huge high end corporate
luxury super detailed fully furnished casino all the way around the galleria ring". The Galleria fills 30 degrees of
the D2 rim; the casino fills the other 330, a hall 1.5 km long, 29 m wide and 8.5 m high (under the hull's inner band),
standing in the rim's hollow without a cut in the hull. Through glass doors in both of the Galleria's end walls (doors
D706 and D707, open to everyone) a red carpet runs door to door under chandeliers, between light pylons and light
strips, through twenty zones: two foyers (the station's hologram, a sculpture, a concierge desk, palms), four slots
halls (rows of slot-machine banks and a prize supercar on a dais in each), table games in pits (roulette, blackjack,
craps, the dealers' side to the pit, a carpet under it), a poker room and a baccarat room, the Diamond Bar, the Gold
Bar and the Champagne Bar (island bars stocked like the palace's), the Starlight Lounge with its piano, the Platinum
Room, High Limit and a Private Salon behind glass, a sportsbook (three video walls, rows of armchairs, a bar), the
cashier's cage. Along the glass: lounges and benches facing the view. On the outer wall: pilasters, light bars,
paintings, neon signs, and the palace's ventilation (r20: a supply main between the pilasters all round, supply and
return grilles, slot diffusers in the ceiling). Its own sector, `W2C`, with the screen ring L's unbuilt stretch gave
it on the dome's video wall, and a travel point (`casino`) in the east foyer.

**The table games** (r21, `crystal_palace_games` 1.0.0), from the server owner's list: real, working blackjack, poker
and the other table games, played end to end, with cards and chips made for them, buttons that answer at once, and a
proper view of the table a player steps into at the press of a key, the way GTA Online's casino does it. All 253
tables play: 209 in the Galleria Casino and 44 in ring L's two casino halls, where the players stand at the table.
Blackjack (87 tables), Texas hold'em (52: the Poker Room and the Platinum Room among them), roulette (55), craps (35)
and baccarat (24, the Baccarat room), each by its real rules (see [The table games](#the-table-games)), each table with
its limits (the Platinum Room, High Limit and the Private Salon play high). The server deals and settles every hand;
the chips are the casino's own **casino chips**, never the server's money: 10,000 for every player to start with, and
once a day the cashier's window tops a short wallet back up. The cards, chips, dealer button, roulette ball, dice and
pucks are models made for the games (98 of them; the spinning roulette wheel is the game's own), and the felt prints
too: a European roulette layout on every roulette table and a punto banco felt on the baccarat tables. The cashier's
counter shows them all.

**Cloud Nine** (r21), from the server owner's list: ring L's last unbuilt stretch (186 to 210 degrees, behind the
nightclub) is the club's VIP lounge, with Clouds' own VIP roof from Japantown for a ceiling: 1,876 of the game's
balloon clouds (its five shapes, in their default, pink and blue looks) in 720 drifts under a dark ceiling 7 m up,
lit from below in rose, lilac and blue. A host desk at the door, an island bar in the middle, plush lounges on rugs,
view lounges along the glass onto the hub, tall tables, a piano stage at the far end, CLOUD NINE in neon on the outer
wall and over its door. The way in is a door in the nightclub's end wall by the DJ stage (D708, open to everyone).
Its own sector, `CN`; the dome's video wall shows it on the nightclub's screen. r22: the clouds hang close together
(2,359 of them: a 2 m grid of big clouds, 2 to 2.8 times their size, each reaching into its neighbours, with small
ones between and under them), and the door moved off the window: it opens between the glass and the DJ stage, 2 m
clear of each (r21: 15 cm from the glass).

**The VIP rooms** (r22), from the server owner's list: the Galleria Casino's Platinum Room, High Limit and Private
Salon have clouds for a roof. Their glass goes up to 6.4 m (3 m before, with collision to the top), and over each
hangs a roof of Clouds' balloon clouds like Cloud Nine's (1,636 in all), lit from below in gold, rose and lilac; the
chandeliers made way for them. Each room has a glass double door (D709 to D711) that opens for VIP members (the ACL
permission `crystal_palace.vip`; staff and admins too) and its own sector (`VP`, `VH`, `VS`, guard `vip`): a guest
who gets in anyway is walked back out to the casino floor in front of the door. Their 17 tables seat VIP members only.
The dome's video wall shows them on the casino's screen.

**Accent strip lights** (r24), from the server owner: "add some accent and strip lights throughout the palace". 6,016
strips of the game's own thin neon line (34 km of it), each area in its own colour, in the font's dim and mid looks for
a subtle glow:
- **Floor edges**: along the foot of the walls and glass of the halls, walkways, bridges, promenades and corridors,
  stopping at the doorways and at whatever stands against the wall (3,601 lines).
- **Bars and counters**: under the lip of every bar, back-bar, food and service counter and of the desks built as
  counters (the Galleria Casino's concierge desks and cashier counters, Cloud Nine's host desk, the Medbay's
  reception), on each face open to the room, with a small glow at the foot (515 lines, 108 glows).
- **Stairs**: every step's nosing -- the mansions' and the Staff Residences' stairs, the server room's, the cinema's
  aisles, the pools' and hot tubs' steps (1,322).
- **Railings**: along the top of every railing and glass balustrade (578).
- **The colours**: cyan on the walkways, the bridges, the Sky Deck and the arrival halls; gold in the casinos, the
  Galleria and the VIP rooms, their bars magenta; magenta in the nightclub; violet in the Sky Lounge and Cloud Nine;
  green in the Terrarium and the Sky Garden; ice blue in the Snow Realm; red in the Arms Market, the Palace Core and the
  cinema; warm in the Food Hall and the Grand Hotel; teal in the resort and the Medbay; blue in the staff areas; each
  mansion and staff residence in its theme's colour (Arasaka Noir red, Konpeki White cyan, Gold Empire gold, Jade
  Garden green, Midnight Violet violet). The hotel's rooms and suites, the crew's cabins and the mansions' rooms get
  no floor lines (private): only their stairs, railings and bars are lit.

**The NCX ship, the round doors, Orbital Air and NCX** (r25), from the server owner: "add more orbital air signs and
add one to the sky entrance add some ncx spaceport assets there ... add the cynosure bunkers sealed circle doorlock
doors to the sky port entrance where arrivals will go through when arriving from spaceship ... the current spaceship
doesnt look like the in game space ship i was asking for the one from the ncx spaceport ... model the interior of one
with the nusa chairs like the current interior is":
- **The NCX ship**: the game's own Orbital Air rocket from the NCX Spaceport (Phantom Liberty's launcher: the core
  stage with its red capsule bay, the three-booster cluster, the Orbital Air livery), full size (about 170 m), docked
  along the Sky Port where the space shuttle stood: lying down, its nose to the west and its livery towards the Sky
  Deck. The shuttle's cabin -- its 44 Space Force One (NUSA) seats, walls, floor, screen and lights -- is inside the
  rocket's core section, where the hull is a clean round 8.7 to 11.8 m in radius: NCWE cuts clear the rocket out of
  the cabin and of the passage to the gangway. Floodlights on its hull, its red bay lit, nav lights and a beacon.
  `/shuttle` boards and docks here as before.
- **Cynosure's round doors**: Phantom Liberty's sealed Cynosure core vault door (the round lock-ring door in its
  frame) where arrivals walk from the ship to the station -- at the hatch across the gangway by the ship (door D712,
  new) and at the Sky Deck's gate (D028, a glass storefront before). Each stands in a bulkhead that closes the
  gangway's whole section round an octagonal opening: the arrivals face the lock rings, the deck the door's green disc.
  They open like every station door (the interact key, for everyone there).
- **Orbital Air**: the airline's lit sign over the gate's SKY PORT letters (facing the deck) and either side of the
  round door (facing the arrivals in the gangway), on the cabin's screen and its wall, and on every third portrait
  billboard of the walkways, bridges and rings (32 of 96: a dark panel over the ad, the lit sign on it).
- **NCX Spaceport on the Sky Deck**: the spaceport's departures board (its timetable lists the Crystal Palace) and
  arrivals board by the gate, where two ad stands stood, and its Moon and Mars holograms over the deck's two plinths,
  where two sculptures stood.

**Brendan talks** (r25, `crystal_palace` 0.17.0), from the server owner: "make the ai vending machine brenden talk and
respond for jokes and drinks etc and casual chat". At any of the 16 Brendan machines:
- Walk up and a prompt floats over him ("Talk to Brendan", E). **E** opens his menu: **a joke**, **a free drink**
  (Nicola, Spunky Monkey, Chromanticore or a Broseph Ale: the can or bottle in your hand, three sips; one every 90 s),
  **a chat**, or a box to type anything to him. Bye or Esc closes it, and so does walking away.
- **Or just talk to him** in the chat within 5 m: with his name in it, alone with him, or while you are talking with
  him, he answers -- greetings, jokes, how he is, who he is, the palace, space, Night City, Orbital Air, money, food,
  love, insults and compliments, the time, a drink.
- He answers in the chat of the players near him (as "Brendan") and in a speech bubble over the machine that everyone
  within 30 m sees; the menu shows his line too -- and since r26c he **says it out loud** (below). 181 lines written
  for the palace, never the same one twice in a row for a player.
- `/brendan [joke | drink [name] | <anything>]` talks to the nearest one; operators have `/cp_brendan`.

**Cynosure's airlock doors** (r27, world 1.0.25, lights 1.0.2, `crystal_palace` 0.19.0), from the server owner: "fix
the sky decks doorlock doors you didnt pick the right airlock doors from cynosure phantom liberty its the one where v
sees a memory of songbird signing up for the nusa with rosland myers thatscene in that little airlock chamber also the
airlock steam isnt properly aligning with door way and crevice fix", and "also do two of those doors i belive they are
normal rectangles doors with airlocks and big industrail looking":
- **Both of the Sky Port's doors -- the Sky Deck's gate (D028) and the ship's hatch (D712) -- are Cynosure's airlock
  door** (`q305_airlock_doors.ent`: the rectangular sliding door of the little airlock chamber in Cynosure, where V
  sees Songbird's memory), in place of r25's round core door. Each stands in Cynosure's whole assembly, copied piece
  by piece where Cynosure has it round its door: the door walls on both faces, the frames, four hoods, four air
  conditioners, two panels with their screens, a lamp, 27 screw panels, the CAUTION and warning signs, the ground
  vapour and the cold smoke, and amber lights over the door -- a bulkhead 1.1 m thick across the 8 m gangway.
- **It fits the gangway**: the walls cut to its 3.6 m glass roof, the hoods shortened and the outer air conditioners
  lowered under it; walls out to the glass, a cap at each glass side and one over the top, so nothing shows through
  (the world checks look every 2.5 cm across both faces); collision round the doorway (the bulkhead either side, the
  jambs, over the door). The gate is turned to face the gangway, as the hatch does: their chamber faces look at each
  other with the airlock chamber -- the gangway -- between them.
- **The steam comes out of the door's own crevices**, measured with rays in NCWE Studio: a 6 cm groove up each side of
  the leaf (four jets in each) and a recessed band over and under it (three in each), on both faces -- 28 jets, each in
  its groove and blowing out of the face (a little towards the leaf up the sides, down over it, up under it), in six
  groups an eighth of a second apart; the release bursts out of all 28, and the seal's puff comes out of the bands over
  and under the leaf. r26's 18 jets sat on circles round the round door's bore.
- **Cynosure's own vapour** over the doorway (two on each face, where Cynosure has them over its door) from the ask
  until the release is over.
- The door slides in about 3 s (the round door took 6.4 s): the seal's clunk lines up with that until a game has timed
  it. The accent strips at both doors are on the bulkheads' faces, the gangway's side strips stop short of them; the
  Orbital Air signs over the gate are on its gangway face.

**Heard on the game's speakers** (r26d, `crystal_palace` 0.18.3), from the server owner: "i cant hear brenden
talking", and, told that a Windows sound setting would do it: "that isnt a proper fix the voice should play by defualt
without users having to set custom windows settings".
- **Brendan's voice and the airlock's sounds play with Web Audio on Brendan's own page** (his menu's WebUI page:
  `web/audio.js` next to `web/brendan.js`), which plays where the game's sound plays -- as the in-game TVs do -- on
  every PC, with nothing to set. Until r26c they played with Open77's package audio (`Play3DSound`, `Play2DSound`),
  which shares the voice chat's mixer and plays to Windows' default *communications* device: on a PC where that is not
  the speakers the game uses (the owner's laptop) none of it was heard, though his game played every line.
- Each game works out where the sound is ten times a second: Brendan full within 2.5 m of his screen and fading out by
  16 m, the airlock's machine full within 4 m and gone at 40 m, each panned to the side it is on from the camera; the
  announcer as the station's PA, as before.
- No second page: every WebUI page is a whole browser (as much memory as a full-screen menu, one of the server's 32
  page slots), so the palace's sounds share Brendan's. A station list without his machines gets a small page of its own
  (`web/audio.html`).
- Open77's package audio stays the fallback, line by line: a game without WebUI, before the page says it is ready,
  while the page's Web Audio waits for a click on it (the first click on Brendan's menu starts it), or a clip the page
  could not fetch or decode (that line starts again at once with the package audio; after three failures in a row the
  page is left alone). Every step is in the player's game log (`[crystal_palace] audio: ...`).

**Brendan speaks** (r26c, `crystal_palace` 0.18.2), from the server owner: "breden is supposed to speak i cant hear him
he is only responding in text fix ... he needs to be as similar to base game bredan as possible", and after hearing
Windows' own voice: "he sound like a robot the voice needs to be smooth".
- **Every line he says is spoken**: the game of everyone within 16 m of the machine plays it from his screen (full
  within 2.5 m, fading out by 16 m), the same words as his bubble and the chat; the bubble stays up while he speaks.
- **His voice** (r43): made with [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M), an open voice model, two of its men's voices
  mixed (`generator/voice_pack.py`: 181 lines, 14.5 minutes, 7.0 MB of clips in the resource; it imitates no one). Its licence
  (Apache 2.0) allows any use; r26c's voice, one of Microsoft Edge's, had no such licence. The game's own Brendan voice is the game's
  recorded audio: it cannot be copied into the server's files, Open77 has no way to play the game's dialogue lines,
  and his voice actor is not imitated.
- **As close to the game's Brendan as possible**: the machines are the game's own Brendan vending machine, and his
  lines are rewritten in his manner -- polite, earnest and curious, a drink first, a vending machine who loves a
  conversation and wonders about being a machine -- all written for the palace (none is the game's dialogue). They
  name no player and no number (the voice is made once, ahead); each drink has its own lines.

**The Sky Deck's airlock and the corporations** (r26, `crystal_palace` 0.18.0, world 1.0.23), from the server owner:
"add esa logos for european space agency and arasaka and militech logos around the skydeck to show the corp part of
making the palace also make sure the circle airlock door at the sky deck works with a real circle door and when its
activated pressure releases and steam flows from the circle holes fighting to stabilize the pressure also make a voice
like the cynosure bunker that says pressure stabilizing wait a second etc ... operation completed operation completed
welcome to the crystal palace":
- **Press F (or the interact key) at the Sky Deck's round door** (D028, r25's Cynosure vault door). It does not just
  open: the lock lets go, steam fights its way out of the holes round the door's lock ring and its bore (Phantom
  Liberty's own Cynosure steam jets, 18 of them, starting in six groups an eighth of a second apart), the vent hisses,
  and after a chime the announcer says "Pressure differential detected. Pressure stabilizing. Please wait."
- **Then it opens for everyone at once**: the clamps release with a rush and a last burst out of every hole, and the
  announcer says "Operation completed. Operation completed. Welcome to the Crystal Palace." to arrivals coming up the
  gangway from the ship, or "Operation completed. Operation completed. Have a safe flight." to players leaving from
  the deck.
- **It stays open 14 s** (r26: 8.5 s; the door takes about 6.4 s to open in the game), then seals once the doorway
  is clear: the lock bites with a clunk and a puff of steam over the bore.
- **In step for everyone there**: the server starts the sounds and the steam for every game in the place within 40 m
  and opens and shuts the door for all of them, the release on the door's first move and the seal's clunk on its last
  (the players' games time the door and tell the server). r26b: each game plays the sounds itself on the server's cue
  -- the machine at the door (full volume within 4 m), the announcer as the station's PA.
- **The announcer** is a woman's voice (r43: Kokoro's as well) processed into a station's public address (a man's ships
  too: `airlock.voice = "michael"`); the vent, the release and the seal are made for the palace.
- **Arasaka, Militech and the European Space Agency** on the three faces of the Sky Deck's lift core that face the
  deck, each with a light of its own: Arasaka's emblem and name, lit red, over the GRAND LIFT portal, the first thing
  arrivals see through the round door; "ESA" over "EUROPEAN SPACE AGENCY" in the station's own letters, neon blue, on
  the east face; Militech's emblem and name on the north face, by the North Lift.
- Operators: `/cp_airlock [status | cycle D028 [depart] | on | off]`.

**r26b: the spawn in the ship, the airlock's voice in the gangway, the round doors sealed** (`crystal_palace` 0.18.1,
world 1.0.24), from the server owner, after walking it in game: "fix the air lock doors edges where the wall connects
to it they arent connecting and you can see through to the other side", "make this the new spawn point on join for
players", "when i walk through the second airlock door from the shuttle i cant hear the voice from inside the airlock
walkway chamber i can only hear it when i step through airlock door to the skydeck", "fix all do all properly":
- **Every player who joins starts in the NCX ship's cabin** at the Sky Port, at the front by Orbital Air's wall (the
  owner's own point), and walks out through the ship's hatch and the Sky Deck's airlock.
- **The airlock's sounds are played by each game** on the server's cue: the announcer as the station's PA -- no
  direction, full volume within 12 m of the door on either side and fading out by 40 m, so it is the same in the
  gangway as on the deck -- and the vent, the release and the seal at the door. Each game decodes the clips when its
  player first comes within 60 m of the airlock and logs every sound it plays and how (`[crystal_palace] airlock:`:
  playing, from its decoded cache, or the decoder's error). `airlock.audio = "server"` is r26's way.
- **The round doors' edges are sealed.** The bulkheads round both Cynosure doors (the Sky Deck's gate and the ship's
  hatch) left a ring between the door's bore and the wall's octagonal opening, 3 cm wide at its sides and 12 cm at its
  corners, where the other side showed through past the back of the door's frame. A collar of 24 plates on each face
  of each bulkhead now closes it, and the deck's face has the slanted corners the gangway's had.
- **The doors no longer move by themselves.** A game took a door's old state, read just after its own command and
  before the door started to move, for its player's move: it told the server "this player shut it" a tenth of a
  second after the server opened a door (the server shut it again) and "opened it" right after the airlock shut (the
  server cycled it again). A door a game moves is now in transit until it has moved; and the server drops a game's
  report against its own change of the airlock while that change settles.
- **The seal lands on the real door**: the games measured the Cynosure door at 6.3 to 6.6 s each way; r26 cut the
  seal's timing at 6 s and started from 1.2 s; it now starts from 6.4 s and follows what the games measure up to 15 s.

## Requirements

**Server**
- An Open77 dedicated server, 2.50.0+op77.x. Tested end to end on **2.50.0+op77.223**, the real server binary in a
  copy of the server (r28.1: also with that server published as one executable, as op77.258 ships).
- The **ArchiveXL** resource, **1.28.0 or newer**, listed in `resources.load`. The world package needs it.
- **`requiredMods`** in `server.jsonc` with `"enabled": true` **and `"unsecured": true`**. The palace's own packages are
  plain data, but ArchiveXL, which puts them into the game, is a RED4ext plugin: Open77 lets a server hand out a plugin it has
  not reviewed only in its unsecured mode. Without it the server refuses the ArchiveXL resource at start and the worlds that
  need it. The server list marks such a server UNSECURED and each player confirms it once before joining. The deploy kit
  does not touch this setting.
- The **routing-bucket API** (`Open77.routingBuckets`, with `setPlayer`) for private hotel rooms. Without it the
  station still works and the hotel says so in the log.
- For the airlock's sounds and steam (r26): Open77's **package audio** (`Play3DSound`, the resource's own files) and
  **effects registry** (`Open77.effects`), both in 2.50.0+op77.223. Without them the door still cycles and opens for
  everyone, silently or without steam, and the deploy kit warns.
- For the CCTV (r28b): Open77's **remote camera service** (`open77_remote_camera`, a system resource in the server's
  `resources/system`, experimental in Open77), loaded. The deploy kit lists it in `resources.load` when the server
  has it and does not load it. Without it the dome's CCTV screens stay dark; nothing else depends on it.
- For the Food Hall and Orbital Air to take payments (r37.3, r39): an RP framework with money exports --
  **opx_infinity** by default (`config.money`). A player pays with **Eddies or Bank** (their choice in the menu, each
  balance shown). opx_infinity takes money only for the resources in its `EXPORTS.WRITERS` (its `config/server.lua`,
  empty as shipped): add `crystal_palace = true` there. At every start the palace checks it without touching anyone's
  money and logs `money: opx_infinity: writes ADMITTED` or `writes REFUSED (export.callerDenied) -- add ...`;
  `/cp_money` asks again. Until it is admitted every purchase is refused and nothing is taken or handed out.
- For the deploy kit: Linux with systemd, `bash`, `python3`, `curl`, `sha256sum`, `tar`, and `sudo` for the person
  deploying.

**Players**
- Cyberpunk 2077 **2.5 with Phantom Liberty**. The world uses Phantom Liberty assets: the Dogtown weapon stalls,
  the Kurtz tents, the shuttle's Space Force One seats and more.
- The **Open77 launcher**. It downloads and installs the station's packages before the game starts: r45's are
  `crystal_palace_world-assets` 21.1 MB, `_skyport` 15.9, `_casino` 8.2, `_xmas` 7.4, `_theater` 5.4, `_ncart` 1.8, `_lights` 0.9,
  and Night City's NCART boards (`open77_ncart_city-assets`) 4.4: 65 MB.

**For the Windows one-click runners**: Windows 10/11 with the **OpenSSH Client** (Settings, System, Optional
features).

## Installation

The code: `git clone https://github.com/Open2077/crystal-palace.git` (its home since r28c; an older clone moves with
`git remote set-url origin https://github.com/Open2077/crystal-palace.git`).

The palace is under the [MIT License](LICENSE): run it on a server of your own, change it, build on it. What of it is the game's or
other people's is in [NOTICE.md](NOTICE.md).

Every way below ends the same: the five resources in the server's `resources/` folder, all listed in
`resources.load` after `archivexl`, and a restart while **nobody is connected**. A restart drops everyone, and
a running game can't load a new world package anyway.

> **The server starts its resources one after another and stops at the first one that fails to start.** A broken
> station would keep every resource listed after it down. The deploy kit watches for exactly that and puts the
> server back. If you install by hand, read the log right after the restart.

### Option A: one-click from Windows (recommended)

1. **Build the kit** from the repository root (Linux, WSL or Git Bash):

   ```bash
   bash deploy/build-kit.sh
   # -> dist/cp-kit.tgz and dist/cp-kit.tgz.sha256
   ```

   The script checks that the world package matches its export manifest, checks Lua syntax (when `luac` is
   installed) and writes `SHA256SUMS` into the kit. `deploy.sh` refuses a kit whose files don't match it.

2. **Copy** `dist/cp-kit.tgz` and `dist/cp-kit.tgz.sha256` into `deploy/windows/`, next to the `.bat` files.

3. **Tell the runners where your servers are.** Copy `deploy/windows/servers.example.json` to
   `deploy/windows/servers.json` and fill it in: the SSH host and user, and for each server its folder and
   systemd unit. A `name` is optional and only used in messages. `servers.json` is in `.gitignore`, so your
   server details never go into the repository.

   ```json
   {
     "host": "your.server.example.com",
     "user": "your-ssh-user",
     "staging": { "name": "Staging", "target": "/opt/open77-staging", "unit": "open77-staging" },
     "live":    { "name": "Live",    "target": "/opt/open77-live",    "unit": "open77-live" }
   }
   ```

4. **Double-click** one of these:

   | Runner | What it does |
   |---|---|
   | `Deploy-CrystalPalace-Staging-then-Live.bat` | **Recommended.** Deploys to the staging server first, then to the live server, but only if staging passed every check. |
   | `Deploy-CrystalPalace-Staging.bat` | The staging server only. |
   | `Deploy-CrystalPalace-Live.bat` | The live server only. |

5. **Type your password** when asked: once for the upload, once for the login, once for `sudo` (sudo usually
   remembers it for the second server). Live runs ask you to type `LIVE` first. Nothing is stored, and the
   runners never see your password: `scp`, `ssh` and `sudo` ask for it themselves.

6. Read the output. `== all done ==` and a green **DONE** line mean every server passed. Each run leaves a log
   next to the runner (`deploy-<where>-<time>.log`). The full server-side log is in `/var/log/crystal-palace/`.

Parameters override `servers.json` (`-Server`, `-User`, `-StagingTarget`, `-StagingUnit`, `-LiveTarget`,
`-LiveUnit`, or `-Config` for another file). `-DryRun` prints the exact remote command without connecting:

```powershell
powershell -ExecutionPolicy Bypass -File deploy\windows\Deploy-CrystalPalace.ps1 -Where Both -DryRun
powershell -ExecutionPolicy Bypass -File deploy\windows\Deploy-CrystalPalace.ps1 -Where Live `
  -Server your.server.example.com -User your-ssh-user -LiveTarget /opt/open77-live -LiveUnit open77-live
```

### Option B: the kit, by hand on the Linux server

```bash
bash deploy/build-kit.sh                               # on your machine
scp dist/cp-kit.tgz user@your-server:/tmp/cp-kit.tgz
ssh -t user@your-server
rm -rf /tmp/cp-kit && mkdir -p /tmp/cp-kit && tar -xzf /tmp/cp-kit.tgz -C /tmp/cp-kit
sudo bash /tmp/cp-kit/deploy.sh /opt/open77-live open77-live     # <server folder> <systemd unit>
```

What `deploy.sh` does. Every step goes to `/var/log/crystal-palace/deploy-<time>.log`:

1. **Checks.** The kit matches `SHA256SUMS`. The unit exists and runs from the folder. ArchiveXL is there, listed,
   and new enough. `crystal_palace` declares no dependency (players' games refuse one, and that blocks every
   join). It logs the server's name, game port, slots and version.
2. **Nobody-connected guard.** It asks the server's public query endpoint how many players are on, and stops
   with nothing changed if it isn't 0.
3. **Backup.** It copies `server.jsonc` and any earlier `crystal_palace*` folders to
   `<server>/.crystal-palace-backup/<time>/`, along with a copy of `rollback.sh`.
4. **Install.** It copies the five resources in (each with the earlier copy's `data/` folder: `crystal_palace`'s
   is the lifts' learned hashes, `crystal_palace_games`' is every player's casino chips) and adds them to
   `resources.load` as a text edit, so comments and formatting stay. Then it validates the new configuration with
   the server's own `--check-config`, run the way the service runs the server (`tools/checkconfig.py`): the same
   binary, the same arguments, working directory and environment. From r28.1 that binary can be the server's own
   executable: Open77 2.50.0+op77.258 is published as one, `Open77.Server`, with no `Open77.Server.dll` beside it.
   r28b: when the server has Open77's remote camera service (`open77_remote_camera`) but does not load it, the kit
   lists it too, for the CCTV (step 1 says what it found; an `!open77_remote_camera` rule is left alone).
5. **Restart and verify.** The server must be listening. All five resources must start, with the station's start line
   (`started 0.19.1: build r27 ... 110 sectors`), the hotel line (`500 rooms ... bucket read yes, bucket move yes`),
   the lifts line (`lifts: 7 station lifts, network elevators on ...`), the sky line, the join spawn line
   (`join spawn: on -- every joiner starts at Here ...`), the shuttle line
   (`shuttle: /shuttle and /cp_shuttle open to everyone ...`) and the staff monitor's line
   (`monitor: /cp_monitor for staff ...`) and the doors' line, with as many doors as the kit's station list has
   (`doors: 712 door(s) on the station ...`) and, from r19, the Night City doors' line (`ncdoors: Night City's doors
   that ask for a skill: on ...`), and (r21) the table games' line, with as many tables as the kit's table list has
   and all five games loaded (`crystal_palace_games 1.1.0 (tables r22): 253 tables (17 for VIP members), 1113 seats,
   20 cashier windows; games: baccarat, blackjack, craps, poker, roulette`; a game whose script failed is named
   `MISSING`; r22: as many VIP tables as the kit's list has; r36: the slot machines count as tables -- the kit's table
   list and its machines together, `1796 tables` with 1536 machines -- and `slots` is among the games), and (r22) the
   guards line: every guarded sector has its guard's settings (one without would be open to everyone) and the VIP
   rooms' guard holds the kit's three rooms
   (`guards: crew 1 (eject), dome 3 (eject), ..., vip 3 (out)`), and (r23) the Terrarium's line with the kit's
   snakes and iguanas, and (r25) Brendan's line with as many machines as the kit's station list has (`brendan: on --
   16 machines, ... chat listening`; `off` or a chat not listening is a warning), and (r26) the airlock's line with
   as many airlocks as the kit's config has (`airlock: on -- 1 door(s): D028 sky deck gate ...`; `off` is a warning,
   and so is a server without effects: the door then cycles without steam; r26b: it says who plays the sounds). Before
   the restart it prints what the airlock and the Sky Port's doors did on that server since it last started (r27: and
   the steam's jets out of the door's crevices, from the airlock's line). (r28b) The CCTV's start line must name as
   many cameras and screens as the kit's station list has (`cctv: on -- 16 camera(s): ...; 6 screen(s) on the monitoring
   office's video wall; service open77_remote_camera (running)`); its set-up line follows (`16 of 16 camera(s) made;
   6 of 6 screen(s) ...`); a remote camera service this run listed in `resources.load` must have started (else
   everything is put back) and may join the set sent to players' games; a server without the service is a warning
   (the screens stay dark), not undone.
   It reports
   (r24) each world package
   the server serves as a required mod, which should be the kit's zip (a warning if not), and the server's
   required-mods line. There must be
   no script errors and no failed resource start, at least as many resources running as before, and no new
   resources sent to players' games other than `crystal_palace` and `crystal_palace_games`.
6. **Anything off** puts the backup back, restarts, counts the running resources again and exits 1.

Optional environment variables: `CP_WAIT_SECONDS` (default 300), `CP_LOGDIR`, `CP_DOTNET` (default
`/opt/dotnet/dotnet`; the config check uses it only when the server is stopped and has no `Open77.Server`
executable), `CP_QUERY_URL`, `CP_SYSTEMCTL`, `CP_JOURNALCTL`.

### Option C: fully manual

1. Copy `resources/crystal_palace_world/`, `resources/crystal_palace_casino/`, `resources/crystal_palace_lights/`,
   `resources/crystal_palace/` and `resources/crystal_palace_games/` into the server's `resources/` folder (on an
   update, keep each one's `data/` folder: the lifts' hashes and the players' casino chips).
2. Add them to `resources.load` in `server.jsonc`, after `archivexl`:

   ```jsonc
   "resources": {
     "load": [
       // ... what is already there ...
       "archivexl",
       "crystal_palace_world",
       "crystal_palace_casino",
       "crystal_palace_lights",
       "crystal_palace",
       "crystal_palace_games"
     ]
   }
   ```

3. When nobody is connected: `sudo systemctl restart <unit>`.
4. Read the log right away and look for the lines in the next section. If `[ERR] Automatic resource start
   failed` shows up, take the five folders out again and restart. Every resource after the failed one is down.

### Check that it worked

These lines appear in the server log after a good start (`journalctl -u <unit>` or the unit's log file):

```text
[INF] Resource 'crystal_palace_casino' preloads 'dist/crystal-palace-casino.zip' as required mod 'crystal_palace_casino-assets' (3523201 bytes, sha256=12ce91c6...)
[INF] Resource 'crystal_palace_lights' preloads 'dist/crystal-palace-lights.zip' as required mod 'crystal_palace_lights-assets' (232859 bytes, sha256=abc1a88d...)
[INF] Resource 'crystal_palace_world' preloads 'dist/crystal-palace-world.zip' as required mod 'crystal_palace_world-assets' (9801188 bytes, sha256=e225dc55...)
[INF] [resource:crystal_palace] [crystal_palace] hotel: 500 rooms in 2 wings, room copies in buckets 7701-8200, private copies from 9001 (server APIs: bucket read yes, bucket move yes, sky per bucket yes)
[INF] [resource:crystal_palace] [crystal_palace] lifts: 7 station lifts, network elevators on: each is adopted in bucket 77 once a game on the station sees it (match within 3.5 m), its hash kept in Open77.kvp
[INF] [resource:crystal_palace] [crystal_palace] lifts: Grand Lift (8 floors) point 1/2 the Sky Deck end z 15192.0: Maintenance (staff only) OUT of reach (284 m), Palace Cinema - Penthouses riders only (kept within 23 m), Casino Ring in within 178 m, ...
[INF] [resource:crystal_palace] [crystal_palace] lifts: Grand Lift (8 floors) point 2/2 the Palace Cinema end z 15130.0: Maintenance (staff only) in within 37 m, Palace Cinema - Penthouses in within 75 m, ...
[INF] [resource:crystal_palace] [crystal_palace] lifts: North Lift (5 floors) point 1/1 mid-shaft z 15240.5: Food Hall - Arms Market in within 127 m, Grand Hotel in within 220 m, Staff Residences (staff only) in within 164 m, ...
[INF] [resource:crystal_palace] [crystal_palace] doors: 712 door(s) on the station (r26b); a door shuts again 5.0 s after it opened once the doorway is clear; reports count within 4.0 m (one against the server's own change of an airlock while it settles is dropped: the door still moving in that game); staff doors: 44
[INF] [resource:crystal_palace] [crystal_palace] ncdoors: Night City's doors that ask for a skill: on -- a player at a shut door the game leaves shut presses F to force it open, for every game in the same bucket within 80 m (remembered 10 min); reach 3.0 m; locked doors: forced too; scenery doors: moved aside for the player; 20 request(s) a minute; excluded: 0 place(s), 0 door(s); who: everyone; /cp_ncdoors
[INF] [resource:crystal_palace] [crystal_palace] terrarium: 0.19.1: the animals' clock answers the games (crystal_palace:terrarium:clock); the Terrarium's animals: 3 snakes, 4 iguanas
[INF] [resource:crystal_palace] [crystal_palace] brendan: on -- 16 machines, 181 lines in 29 topics, 4 drinks (one per 90 s), the menu within 3.2 m, chat listening (heard within 5.0 m, told within 14.0 m), bubbles within 30 m; voice: 181 of 181 lines spoken (Kokoro, an open voice model: am_puck 0.6 and am_fenrir 0.4, at speed 0.88, 14.5 min), played at the machine by each game within 16 m of the machine (full within 2.5 m)
[INF] [resource:crystal_palace] [crystal_palace] brendan: machines: B01 cinema vending, B02 arrivals vending, B03 food hall vending, B04 north hall vending, B05 C1 rest stop, ...
[INF] [resource:crystal_palace] [crystal_palace] airlock: on -- 1 door(s): D028 sky deck gate (arrivals from its back, 18 jets); opens 5.68 s after the ask, the line 0.8 s after it opens, holds open 14.0 s; voice heart; sounds each game's own (cues to the games within 40 m: the machine at the door, the announcer as the station's PA, full within 12 m) (audio/airlock_vent.mp3, audio/airlock_pressure_heart.mp3, audio/airlock_release.mp3, audio/airlock_welcome_heart.mp3, audio/airlock_departure_heart.mp3, audio/airlock_seal.mp3); steam Open77.effects (ep1\fx\quest\q305\cerberus\q305_cerberus_steam_jet.effect); the door moves in 6.4 s (config, until the games time it)
[INF] [resource:crystal_palace] started generation=1
[INF] [resource:crystal_palace_casino] started generation=1
[INF] [resource:crystal_palace_games] started generation=1
[INF] [resource:crystal_palace_lights] started generation=1
[INF] [resource:crystal_palace_world] started generation=1
[INF] Required mods: 8 declared, digest=..., enabled=True, unsecured=True.
[INF] [resource:crystal_palace] [crystal_palace] monitor: /cp_monitor for staff (crystal_palace.staff, crystal_palace.admin, command.cp_go); the list every 3.0 s; on at 4 operator desk(s) within 2.5 m: 1 -15010.6 10508.6 15426.0; ...
[INF] [resource:crystal_palace] [crystal_palace] lifts: 2 of 7 lifts adopted at start (nobody on the station: each at its start floor); the rest wait for a game on the station to see them
[INF] [resource:crystal_palace] [crystal_palace] shuttle: /shuttle and /cp_shuttle open to everyone; down from anywhere on the station; cabin radius 12 m, cancelled after 2 looks outside; a failed landing is tried 1 more time
[INF] [resource:crystal_palace] [crystal_palace] shuttle: seats on -- 44 seats, the chair posture 0.40 m in front of each seat's pivot and 0.05 m above the floor, third person while seated
[INF] [resource:crystal_palace] [crystal_palace] join spawn: on -- every joiner starts at Here (-14996.3 10439.8 15416.0 heading 91.8) in bucket 77, SH Shuttle cabin; once alive and still 1.5 s (not before 2.5 s after the gate), up to 8 tries, guard 10 s, placements undone for 10 min, up to 3 put-backs; lines mirrored to the player's game log: yes; 0 player(s) already on the server left alone
[INF] [resource:crystal_palace] [crystal_palace] started 0.19.1: build r27, station centre -15000.0 10500.0 14840.0 (radius 2600), 110 sectors, bucket 77, Sky Port -14997.5 10484.0 15416.0, NCX -3576.3 383.4 32.1
[INF] [resource:crystal_palace] [crystal_palace] guards: crew 1 (eject), dome 3 (eject), maintenance 1 (eject), residences 11 (eject), staff 2 (warn), vip 3 (out)
[INF] [resource:crystal_palace] [crystal_palace] ncx: flights down land at NCX terminal -3576.3 383.4 32.1 heading 89.8; /shuttle flies up within 120 m of: NCX terminal -3576.3 383.4 32.1, NCX gate -2380.0 365.0 31.3, NCX pad -3847.2 383.6 27.3
[INF] [resource:crystal_palace] [crystal_palace] landing guard: on -- after a move across the map a player who sinks more than 3 m below the mark is put back on it for 12 s (up to 3 times), fall damage off meanwhile: yes
[INF] [resource:crystal_palace] [crystal_palace] station sky set by the server: bucket 77 at 01:00, clock stopped, weather sunny
[INF] [resource:crystal_palace_casino] [crystal_palace_casino] NCWE world "Crystal Palace - Galleria Casino" is installed by the launcher before the game starts.
[INF] [resource:crystal_palace_games] [crystal_palace_games] crystal_palace_games 1.1.0 (tables r22): 253 tables (17 for VIP members), 1113 seats, 20 cashier windows; games: baccarat, blackjack, craps, poker, roulette
[INF] [resource:crystal_palace_lights] [crystal_palace_lights] NCWE world "Crystal Palace - Accent Lights" is installed by the launcher before the game starts.
[INF] [resource:crystal_palace_world] [crystal_palace_world] NCWE world "Crystal Palace" is installed by the launcher before the game starts.
```

In game, an operator can type `/cp_status` and read the summary in the server log (it lists the last 30 joins).
Every join is logged step by step as `join:` lines, and the same lines go to the joining player's own game log
(`[crystal_palace] server: join: ...` in the Open77 client log), so a join can be read from either side. A normal
join on a server with a character resource reads: the gate opened, the character resource's kill and respawn
(`life dead ... weapon opx_infinity:placement`, `respawnpending`, `recovering`, `alive`), `moving them to Here`,
`placed at Here`. `gave up after 3 put-backs` means something keeps moving joiners: switch that resource's join
placement off, or set `spawn.onJoin = false` if you would rather keep theirs. The deploy kit also prints the last
join lines of the running server before it restarts it.

### Updating and rolling back

- **Updating** works the same as installing: build a new kit and run it. Each deploy makes its own backup, and the
  resources' `data/` folders (the lifts' hashes, the casino chips) come along to the new version.
- **Rolling back**: `Rollback-CrystalPalace-Staging.bat` or `Rollback-CrystalPalace-Live.bat` undoes the newest
  deploy on that server. `server.jsonc` comes back byte for byte if nobody edited it since. If someone did, only
  the Crystal Palace entries are taken out. The installed folders move into the backup, so nothing is deleted (an
  undo that takes `crystal_palace_games` away moves the players' chips, its `data/`, into the backup with it -- also
  what the server writes there as it lets go of the games -- so copy that `data/` folder back before a later deploy
  to keep them). An undo that puts an earlier `crystal_palace_games` back puts back its `data/` as it was at that
  deploy: the chips won and lost since then stay in the backup (`removed-<time>/crystal_palace_games/data`); to keep
  them, copy that `data/` folder over `resources/crystal_palace_games/data` while the server is stopped.
  Run it again to step back one more deploy. On the server itself:

  ```bash
  sudo bash <server>/.crystal-palace-backup/<time>/rollback.sh <server> <unit> <server>/.crystal-palace-backup/<time>
  ```

### What players need

Nothing new to install by hand. After the server restart, players **restart their game from the Open77
launcher**. The launcher downloads the station's eight packages (r45: 65 MB in all) and installs them before
Cyberpunk starts. A game that was already running can't load a new world package.

**If it runs slowly** (r45, measured on a laptop with 8 GB of graphics memory): the palace itself ran at about 50 frames a second
there, hall after hall. It falls to 7 to 16 and stays there once the graphics card's memory is full, and on an 8 GB card Cyberpunk
with ray tracing nearly fills it alone. What helps, in this order: **ray tracing off** (Settings, Graphics); closing what else
draws with the card (a browser, Discord's clips, a second game, NCWE Studio); texture quality Medium; then a fresh start of the game,
because what was pushed out of the card's memory does not come back by itself. A server's other resources count too: each web page
one of them keeps open holds 62 MB at 2560 x 1600.

## Playing: commands

| Command | Who | What it does |
|---|---|---|
| `/shuttle` | everyone | At NCX Spaceport (within 120 m of the terminal, the gate or the pad): fly up to the Sky Port. Anywhere on the station: fly down to the NCX terminal. r42: in the rocket itself -- the mouse looks round, **V** changes the view (the window, the cabin, outside), **E** at the end stands you up, E twice on the way skips to the end. 20 s cooldown. |
| `/cp_shuttle` | everyone | The same as `/shuttle` (for servers where another resource owns `/shuttle`). |
| `/ncart <station>`, `/citycart <station>` | everyone | Ride NCART from the platform (the palace) or the station (Night City) you are at; **E** there opens the stop list. In the train: **V** changes the view (your seat, the aisle, the front window, outside), **G** stands you up and sits you down again (W A S D walks the car, SHIFT faster), the mouse looks round, E twice skips to your stop. |
| `/cp_rocket` | operators (ACL `command.cp_rocket`) | r42: the rocket ride -- the flights under way, who sits where, the counts -- in the server log and on screen. |
| `/cp_ship`, `/cp_launchpad` | everyone, in their own game | r45: the rocket as your game draws it, and the launch mount in Night City (the ship that stands there, the launches and landings seen) -- in the game's log. |
| `/cp_walker` | operators (ACL `command.cp_walker`) | r45: somebody appears where you stand on the station and follows you, over the walking map: the way to see whether NPCs can walk here. Again: they go, and the log (and a note on your screen) says how far you and they walked. They go by themselves after 10 minutes. |
| `/vos_client` | everyone, in their own game | r45: VANTA//OS's console -- the nearest one, its page, the last time it was used -- in the game's log. |
| `/cp_walkway_client` | everyone, in their own game | r44: the moving walkways -- what carries you, your own pace, how the last ride went -- in the game's log. |
| `/cp_city`, `/ncart_status` | the server console | r42: who runs Night City's NCART: the palace's own copy (`cp_city`) or `open77_ncart` (`ncart_status`: every line's train, the journeys, the counts). |
| `/room` | everyone | On the station: check in to the Grand Hotel (the lowest free room number), or go back to your room. |
| `/room leave` | everyone | Check out. |
| `/room invite <id>` / `/room uninvite <id>` | everyone | Let a player into your room's copy (up to 8 guests), or take them off the list. |
| `/room visit <id>` | everyone | Go to the room of a player who invited you. |
| `/room info` | everyone | Your room, your guests, and where you stand. |
| `/cp_where` | everyone | Your sector, position and bucket (also logged). |
| `/cp_zones` | everyone | Area names on screen off or on for your own game (`/cp_zones off` / `on`; on by default). |
| `/cp_monitor` | staff | The live staff monitor on or off: who is in which sector of the palace, every 3 seconds, in a panel on the right of the screen (`/cp_monitor on` / `off` say which). It also comes on by itself at the operator desks in the dome's monitoring office and goes off when you walk away. In the server console it writes the list to the log. |
| `/cp_go` | operators | Teleport to the Sky Deck. |
| `/cp_back` | operators | Teleport to the NCX terminal (where the shuttle lands). |
| `/cp_status` | operators | Writes a full report to the server log: every player's position and sector, recent moves, shuttles, hotel, the players left behind (r28c.1: put back, failed, being counted). |
| `/cp_debug` | operators | Toggles a toast each time your sector changes. |
| `/cp_rooms` | operators | Writes the hotel's state to the server log: who has which room, guests, bucket moves, failures. |
| `/cp_spawn [id]` | operators | Places a player (you, or player `id`) at the join spawn now. |
| `/cp_spawn on` / `off` | operators | Switches the join spawn on or off until the next restart (`spawn.onJoin` is the lasting switch). |
| `/cp_seat [seat] [forward] [up]` | operators | Sits you in a shuttle seat for a minute (the nearest free one, or e.g. `4B`), with the seat posture `forward`/`up` metres from the seat's pivot: to see how it fits and tune `shuttle.seats.forward`/`up`. `/cp_seat off` stands you up. |
| `/cp_lifts` | operators | Writes the station's lifts to the server log: which are adopted (elevator id, hash and where it came from), where each stands, its trips, and in which players' games it shows synced. |
| `/cp_lifts call <lift> <floor>` | operators | Sends a lift to a floor from the server (lifts: `grand`, `north`, `spoke`, `ring`, `north_spoke_1`, `north_spoke_2`, `north_ring`; floors from 0 at the bottom). Two players near it must both see it go: the test for the sync. |
| `/cp_lifts forget <lift\|all>` | operators | Drops a lift's learned hash and releases it; the next game that sees it reports it again. |
| `/cp_doors` | operators | Writes the doors to the server log: how many of each kind, which are open in which bucket and for how long, and the counts (opened, closed, refused, carried, held). |
| `/cp_doors open <door>` / `/cp_doors close <door>` | operators | Opens or shuts one door for everyone in your place (from the console: the station's bucket). A door by its id (`D028`) or its name (`sky deck gate`, `room 273`, `PH07 entrance`). An opened door shuts again by itself like any other. |
| `/cp_doors find <words>` | operators | Lists up to 20 doors whose name has those words, with where each is and how far from you. |
| **F** at a shut Night City door | everyone | r19: a door that asks for a skill (Force Open: Body 6 and up) and stays shut is forced open for everyone near. r19b: still shut on screen after the game "opened" it? Press F again within 20 s. A scenery door (no door controller) is moved into the floor for you. The key is rebindable (**Pause > Settings > KEY BINDINGS**, "Force a shut door open (Night City)"). |
| **E** at a free seat of a game table | everyone | r21: sit down and play (the prompt names the game and the table's limits). At the table the mouse is your hand ([The table games](#the-table-games)); **V** changes the camera, **Backspace** (or Esc) stands up. The key is rebindable (**Pause > Settings > KEY BINDINGS**, "Casino: sit at a table / the cashier"). |
| **E** at the cashier's window | everyone | r21: once a day (UTC), a wallet under 10,000 casino chips is topped back up to 10,000. |
| `/chips` | everyone | Your casino chips, and whether the cashier can still top you up today. |
| `/cp_tables` | staff (`command.cp_tables`) | The open tables in the server log (game, room, phase, chips on the table, who sits where) and the house's totals. `/cp_tables reset <id>` stops a table's round and gives every chip on it back; `/cp_tables find` names the table nearest to you; `/cp_tables pose <chair\|stool\|stand> <forward> <up>` tries another seat posture offset until the restart. |
| `/cp_chips <id> [set\|add\|take <n>]` | admins (`command.cp_chips`) | A player's casino chips: shows them, or sets, adds or takes (logged with who did it). |
| **E** at a Brendan vending machine | everyone | r25: Brendan's menu: a joke, a free drink in your hand, a chat, or type anything to him; Bye or Esc closes it. The key is rebindable (**Pause > Settings > KEY BINDINGS**, "Brendan: talk to the vending machine"). In a game without WebUI, E says hello and he answers in the chat. |
| `/brendan [joke \| drink [name] \| <anything>]` | everyone | r25: talks to the nearest Brendan (within 4.7 m): a joke, a drink (`/brendan drink nicola`, `spunky`, `chromanticore`, `broseph`), or anything else you say. |
| `/cp_brendan [status \| on \| off]` | operators (`command.cp_brendan`) | r25: Brendan's state in the server log and on screen (machines, chat listening, asks, answers, drinks); `on` / `off` until the restart (`brendan.enabled` is the lasting switch). |
| **F** (or the interact key) at the Sky Deck's gate (r27: Cynosure's airlock door) | everyone | r26: the airlock cycles for everyone there: steam and the announcer, then the door opens ("Welcome to the Crystal Palace" for arrivals from the gangway, "Have a safe flight" for players leaving) and seals again 14 s later (r26: 8.5 s). Pressed again while it cycles: "The airlock is cycling -- stand by." F is the key of Night City's doors (rebindable: **Pause > Settings > KEY BINDINGS**, "Force a shut door open (Night City)"). |
| `/cp_airlock [status \| cycle <door> [depart] \| on \| off]` | operators (`command.cp_airlock`) | r26: the airlock's state in the server log (asks, cycles, sounds, jets, the games' timings of the door); `cycle D028` runs an arrival's cycle in your place (from the console: the station's), `cycle D028 depart` a departure's; `off` makes the airlocks ordinary doors until the restart (every game told; `airlock.enabled` is the lasting switch). `/cp_doors open D028` still opens it at once (with the release). |
| `/cp_scanners [status \| list \| on \| off \| test <dock> [gate] \| effect <path>]` | operators (`command.cp_scanners`) | r28: the Sky Port's checkpoints: their state and counts in the server log, the latest scans (`list`), scanning off or on until the restart, a test scan at a dock's gate (the light, the scanner, the readout), or another effect for the gates' scan light until the restart (`effect ep1\\fx\\...\\x.effect`). |
| `/cp_cctv [status \| list \| pin <camera> [screen] \| unpin [screen \| all]]` | staff in the Head Admin Dome (`crystal_palace.staff`, `crystal_palace.admin` or `command.cp_go`) | r28b: the CCTV: its state (and the wall as each watcher's game draws it) in the server log and on screen, the cameras (`list`), a camera kept on a screen (`pin CAM07 1`, a camera by its id, number or a word of its name; without a screen, the one it is on or the first not pinned) until `unpin`. |
| `/cp_cctv watch [camera \| next \| prev]`, `/cp_cctv leave` | staff in the dome; operators anywhere | r28b.2: the CCTV view -- a camera full screen (its id, number or a word of its name; the one watched last by default), the next or the previous one, or out. The keys: E at the CCTV screens (watch / leave), LEFT / RIGHT, BACKSPACE. |
| `/cp_cctv [next \| cycle <seconds> \| on \| off \| clear [id]]` | operators (`command.cp_cctv`) | r28b: the next screen moves on now; a screen moves on every `seconds` (3..600) until the restart; the CCTV off (screens and cameras removed, grants taken back) or on again until the restart (`cctv.enabled` is the lasting switch); r28b.1: `clear` lets a game the loop breaker kept off the feeds (one player, or all) try again. |
| `/cp_ncdoors` | operators | Night City's forced doors in the server log: requests, forced, refused by reason, the games told, the doors remembered. `/cp_ncdoors list` lists the remembered doors (the 20 newest), `/cp_ncdoors on` / `off` turns forcing on or off at once (every game is told), `/cp_ncdoors clear` forgets the remembered doors. |
| `/cp_music` | staff (`crystal_palace.staff`, `crystal_palace.admin` or `command.cp_go`) | r36: the palace's music panel (also E at the DJ's spot in the dome). From the console: `cp_music <all\|floor:<id>\|sector:<id>> <link\|stop\|clear\|volume <0-100>>`; r37: `... fx <sound\|none>` gives the place its sound (`flat`, `club`, `hall`, `walkway`, `lounge`, `casino`, `opera`, `spa`, `radio`); r37.1: `... queue <link>` (after the song that plays; nothing playing: now), `... skip` (or `next`: the playlist's next track, else the queue's next link), `... back` (or `prev`: the track before, else this song from its start), `... unqueue <n>`, `... clearqueue`; `cp_music status` writes the settings, the queues, the last song changes and the DJ booth's props and reports to the log. r37.2: a `<link>` may be a direct https link to a sound or film file (mp3, m4a, aac, ogg, opus, wav, flac, mp4, m4v, webm, mov). |
| `/palacemusic [on\|off\|0-100]` | everyone | r36: your own volume for the palace's music, or off. |
| `/cp_seats` | operators (ACL `command.cp_seats`) | r37.3: the seats in the server log -- how many, who sits where. E at a bench or a stool sits you down (E again stands up); `/cp_seats_client` writes your game's side to its log. |
| `/cp_food [status\|open <venue>\|close <venue>\|stock <venue> [n]]` | operators (ACL `command.cp_food`) | r37.3: the Food Hall's vendors -- their stock, prices and sales in the log; open or close a venue; stock one up. Staff stock and price at a venue's menu (E at its order point: the staff tab). |
| `/cp_flights` | operators (ACL `command.cp_flights`) | r37.3: Orbital Air's bookings and the last flights in the server log. E at the desk in NCX books a flight. |
| `/cp_vantaos [place]` | operators (ACL `command.cp_vantaos`) | r37.3: VANTA//OS's consoles -- how many stand; `place` places them again through `open77_vantaos`. |
| `/cp_clothing [status\|spots\|opx]` | operators (ACL `command.cp_clothing`) | r41: the clothing spots -- which wardrobe this server has (Open77's, opx_infinity's or none) and why, what was opened and refused; `spots` lists them; `opx` prints them in opx_infinity's `SPOTS` form (the palace's bucket) in the server console. |
| `/cp_clothing_client` | everyone | r41: your game's side of the clothing spots (what the server said, the nearest spot) in your game's log. |
| `/cp_vanilla [census]` | everyone | r36: writes to your game's log which of the base game's pieces are off here (the quest tracker, the radioport, the metro gates' prompts, the base game's trains and the watch for them; `census`: a look round for the base game's trains); r37.2: the phone's line -- its HUD row, the missions mod's switch, its sets, reads and failures. |
| `/cp_djbooth` | everyone | r37: writes the DJ booth's screens to your game's log: each screen (NativeUI or web page, live or not), where the bars come from, the counts. r37.1: each screen's way (media on its prop, or the world screen and its source) and verdict, also on screen. |

## The table games

`crystal_palace_games` (r21). Every game table of the palace plays: the Galleria Casino's 209 (the table pits all
round the Galleria's ring, the Poker Room, the Baccarat room, the Platinum Room, High Limit, the Private Salon) and
the 44 in ring L's west and east casino halls, where you play standing. The 17 tables of the VIP rooms (r22: the
Platinum Room, High Limit, the Private Salon) seat VIP members only (`crystal_palace.vip`, or staff); anyone else is
told "This table is for VIP members."

**Sitting down.** Walk up to a free seat: within 1.5 m a prompt names the game, the room and the table's limits.
Press **E**. You sit down (or step up to the rail in ring L's halls) and the camera moves in on the felt. At a poker table the
plates first ask for your buy-in (20 to 100 big blinds; the rest of your chips
stay in your wallet). The plate **STAND UP**, **Backspace** or Esc stands you up; walking away, a teleport or leaving the server stands you
up too, and whatever is still on the table comes back to you (a hand already in play is finished first, by the rules:
blackjack hands stand, a poker hand folds, and a craps pass line bet with the point on is lost: it is a contract bet).

**Your hand on the table** (r45: there is no screen of buttons any more). Seated, the mouse is your hand on the felt. Your chips
lie before you, one little stack of each kind (1, 5, 25, 100, 500, 1K and 5K); the next one hangs over the box you point at: **click**
puts it down, **right click** takes back, the **wheel**, **1** to **7** or a click on a stack changes the chip. A first chip on an
empty spot goes down as at least the table minimum. The moves are **brass plates on the table's rim** -- DEAL, HIT, STAND, SPIN, ROLL,
FOLD ... -- and only those you can play right now lie there; a click presses one down. Roulette's layout and the craps table answer on every
spot. **V** changes the camera: your seat, the whole table, the dealer's side, a wide shot, and a free camera (drag with the right
mouse button, the wheel zooms); the roulette wheel and the dice get their own close-up when they roll. What is written is small: the
numbers by the chips and the cards, the dealer's words. Other players see the cards, chips, wheel and dice on the table too, from up
to 22 m away. The keys below go on working for whoever likes them better.

| Game | Tables | The rules | Keys |
|---|---|---|---|
| Blackjack | 87, four seats | Six decks, reshuffled at three quarters. The dealer stands on soft 17; blackjack pays 3 to 2; insurance against an ace pays 2 to 1 (the dealer peeks under an ace or a ten). Double on any two cards, also after a split; split pairs up to four hands, split aces get one card each. | **B** bet the chosen chip, **Space** or **Enter** deal, **R** rebet, **X** clear, **H** hit, **S** stand, **D** double, **P** split, **I** / **N** insurance or not |
| Texas hold'em | 52, up to seven | No limit; the blinds 25/50 in the Poker Room and the Baccarat room, 100/200 in the Platinum Room and the Private Salon. The minimum raise is the last raise, and a short all-in does not reopen the betting; side pots; the best five of seven at the showdown. 25 s to act: the clock checks or folds, and twice in a row sits you out. | **F** fold, **C** check or call, **R** raise (the wheel: how much), **A** all in, **O** / **I** sit out or back, **T** top up between hands |
| Roulette | 55, three seats | European, single zero. Straight up 35 to 1, split 17, street 11, corner 8, the trios and first four, six line 5, dozens and columns 2 to 1, red or black, odd or even, 1-18 or 19-36 even money (zero loses those). The bets close 25 s after the first one, or when everyone at the table has pressed Spin. | click the layout; **Space** or **Enter** spin, **U** undo, **X** clear, **R** rebet, **D** double |
| Craps | 35, four seats | Pass and don't pass (don't pass bars 12), odds behind the line at true odds (3, 4 and 5 times), the field (2 pays double, 12 triple), place 4 to 10, the hard ways, any seven, any craps. The shooter rolls until a seven-out; then the dice pass to the next player. | click to bet, right-click to take a bet down; **Space** or **Enter** roll, **G** give the dice to the next player |
| Baccarat | 24, the Baccarat room | Punto banco from eight decks with the third-card tableau; banker pays 95 for 100, a tie 8 to 1, a player or banker pair 11 to 1; the road of the last 60 coups. | **P** / **B** / **T** bet on player, banker or tie, **Space** or **Enter** deal, **R** rebet, **X** clear |

**Casino chips.** The casino plays for its own chips, never the server's money: every player starts with 10,000. Once
a day (UTC) the cashier's window -- the cashier's cage, with a window every 2 m along its counter -- tops a wallet
under 10,000 back up to 10,000 (**E** at the window). `/chips` shows how many you have. Your chips stay with your
account from one session to the next (the server keeps them; every update carries them over).

**Pool** (seven tables): point to aim; hold the button, draw the cue back with the mouse and let go: that is the stroke; the wheel raises or
lowers the tip (follow, draw), **A** and **D** turn the cue by a hair. **Slot machines** (1,536): the plates on the ledge are the stake
(**-**, **+**), AUTO and SPIN, the reels in the window turn, **V** looks at what each symbol pays.

## Permissions (ACL)

Open77 has one source of rights: the server ACL (`acl.jsonc`, written by Warden's **Players, Rights** and
**Access** pages, or by hand).

| Permission | Lets a player |
|---|---|
| `command.cp_go`, `command.cp_back`, `command.cp_status`, `command.cp_debug`, `command.cp_rooms`, `command.cp_spawn`, `command.cp_seat`, `command.cp_lifts`, `command.cp_doors`, `command.cp_ncdoors`, `command.cp_brendan`, `command.cp_airlock`, `command.cp_walker` | Use the operator commands. `command.cp_go` also counts as staff for the areas below. |
| `crystal_palace.staff` | Into the staff area (`U5`), the casino back office (`LB`), the Head Admin Dome (`T2`, with its server room `T2S` and monitoring office `T2M`), the Staff Residences (`SR`, `SL`, `SP`, `SR1` to `SR8`) and the maintenance level (`MT`, r18); and the live staff monitor (`/cp_monitor`, the operator desks). |
| `crystal_palace.admin` | The same areas and the monitor. The config also has an admin-only level (`guards.admin`), but no sector uses it. |
| `crystal_palace.vip` | r22: Into the Galleria Casino's VIP rooms (the Platinum Room `VP`, High Limit `VH`, the Private Salon `VS`): their glass doors open for them and their 17 tables seat them. Staff (`crystal_palace.staff`, `crystal_palace.admin`, `command.cp_go`) get in too. |
| `command.cp_tables` | r21: `/cp_tables`, the table games' staff command (the platform checks the permission before the command runs). |
| `command.cp_chips` | r21: `/cp_chips`, an admin's view and change of a player's casino chips. |

Without one of these, a player who walks into the **Head Admin Dome** (its server room and monitoring office
included), the **Staff Residences** or the **maintenance level** is taken back to the Sky Deck, and `/cp_monitor` is
refused. A player in the
**staff area** or the **casino back office** is warned and logged. A player without `crystal_palace.vip` (or staff
rights) who gets into a **VIP room** (r22) is walked back out to the casino floor in front of its door. The doors into all of these areas (r17) follow
the same rights: they are locked in the game of a player without them, and open for everyone once staff open them.

A role you can paste into `acl.jsonc` (then give it to a principal with `"role": "palace-staff"`):

```jsonc
"roles": [
  { "name": "palace-staff", "permissions": [ "crystal_palace.staff" ] },
  { "name": "palace-vip", "permissions": [ "crystal_palace.vip" ] },
  { "name": "palace-admin", "permissions": [ "crystal_palace.admin", "command.cp_go", "command.cp_back",
                                              "command.cp_status", "command.cp_debug", "command.cp_rooms",
                                              "command.cp_spawn", "command.cp_seat", "command.cp_lifts",
                                              "command.cp_doors", "command.cp_ncdoors", "command.cp_brendan",
                                              "command.cp_airlock", "command.cp_walker", "command.cp_tables", "command.cp_chips" ] }
]
```

## Configuration

Everything you are likely to change is in `resources/crystal_palace/shared/config.lua`.
`shared/station.lua` holds where things are. It is generated with the world, so don't edit it by hand (see
[Editing the world](#editing-the-world)).

| Setting | Default | Meaning |
|---|---|---|
| `bucket` | `77` | The station's own routing bucket: players on the station only see each other. |
| `environment` | 01:00, `sunny` | The space look. Clock stopped at 1 a.m. with a clear sky, so the game draws a black sky with stars, the Earth and the Moon. Players' games hold it themselves. Servers with a per-bucket environment set it as well. |
| `spawn.onJoin`, `spawn.point` | `true`, Here in the NCX ship's cabin (r26b; r11 to r26: on the Sky Deck) | Every player who joins starts at `point` (x, y, z, heading), in the station's bucket when the point is on the station. `false`: no join spawn; a player who quit on the station only gets the station's bucket back. |
| `spawn.settleMs`, `spawn.afterGateMs`, `spawn.waitMaxMs` | 1500, 2500, 180000 | The move comes once the joiner is alive and has stood still `settleMs`, never sooner than `afterGateMs` after the gate opened (another resource's placement goes first), and is given up after `waitMaxMs` (a player who stays down is left to the revive rules). |
| `spawn.retries`, `spawn.retryMs` | 8, 2000 | A move that fails is tried again once the player is alive and still. |
| `spawn.guardMs`, `spawn.placementWatchMs`, `spawn.placementKills`, `spawn.maxReplace` | 10000, 600000, `placement`, `join_spawn`, `playerstate:restore`, 3 | A teleport off the station by something else within `guardMs` of the spawn is undone; until `placementWatchMs` after the gate, a placement by another resource (a scripted kill whose weapon contains one of `placementKills`, such as `opx_infinity:placement`) is undone once it has landed. A real death, an admin move and the player's own `/shuttle` are left alone. |
| `spawn.fallbackMs`, `spawn.mirrorToPlayer` | 15000, `true` | A joiner whose `onPlayerReady` never arrives is taken after being ready and alive this long; every join line also goes to the player's own game log. |
| `ncx.arrival` | the NCX Spaceport terminal by the Orbital Air desk (-3576.30, 383.35, 32.12, heading 89.8) | Where the flight down lands, and `/cp_back`. The height matters: the point must be just above the ground the game has there (the terminal floor is z 31.93). |
| `ncx.boardPoints`, `ncx.boardRadius` | the gate at the end of the bridge, the ep1 launch pad; 120 m | `/shuttle` flies up within `boardRadius` of the arrival or any of these points (each has a `name`, used in the logs and the hint players get there). |
| `landing.guardMs`, `landing.dropM`, `landing.nearM`, `landing.maxPins`, `landing.fallShield` | 12000, 3 m, 8 m, 3, `true` | After a move across the map, a player who sinks more than `dropM` below the mark within `nearM` of it is put back on it (up to `maxPins` times) during `guardMs`; with `fallShield`, landings do not hurt meanwhile (only when fall damage was on: another resource's setting is left alone). |
| `shuttle.seats` | on, profile `chair`, 44 seats, forward 0.40 m, up 0.05 m, third person | The cabin's seats (rows from the nose, `A`/`D` at the windows, `B`/`C` on the aisle) and where the platform's chair posture goes from each seat's pivot. While seated the game shows the player in third person. `enabled = false`: flights run standing. |
| `rocket.enabled`, `rocket.shuttle`, `rocket.booked`, `rocket.seen` | all `true` | r42: the rocket ride; whether `/shuttle` and the booked flights fly it; whether everyone in Night City sees the ship on NCX's mount, its launches and landings (r45: the whole ship, from the whole city). Off: the shuttle as below. |
| `rocket.countdownS`, `rocket.undockS`, `rocket.joinS` | 20, 16, 8 s | r42: from boarding to the lift-off, or to the undocking on the way down; who boards the same way until `joinS` before it leaves flies along (44 seats). |
| `rocket.standS`, `rocket.stepOutS`, `rocket.ackMs`, `rocket.watchM`, `rocket.watchMisses`, `rocket.animate` | 90 s, 30 s, 15000, 450 m, 5, `true` | r42: without E, the rider is stood up (docked) or steps out (landed) after this long; a game that has not said it flies by `ackMs` goes the old way; a body this far from the ship this many seconds in a row ends the ride; riders seen by each other in their seats (an Open77 with framed placements). |
| `ncart.seats`, `ncart.walk`, `ncart.viewSync` | 3 a bench (24 a car), on, 1 | r42: the seats on the car's own benches, how riders are shown to each other (`animate`, `profile`, `clip`, `standProfile`), standing and walking in the car (G), and how the view is kept in step with the car as the game draws it. |
| `shuttle.command`, `shuttle.aliases`, `shuttle.cooldownMs` | `shuttle`, `cp_shuttle`, 20000 | The command word, other names for it, and the per-player cooldown. |
| `shuttle.boardAnywhere`, `shuttle.boardSectors` | `true`; `T1`, `T3`, `SH` | `/shuttle` flies down from anywhere on the station; with `false`, only from the Sky Deck, gangway and cabin. |
| `shuttle.cabinRadius`, `shuttle.cabinMisses`, `shuttle.landRetries` | 12 m, 2, 1 | During a flight, this close to the cabin counts as aboard; the flight is cancelled after this many looks in a row outside; a failed landing is tried again this many times. |
| `shuttle.up` / `shuttle.down` | 7 and 6 steps | The flight script: seconds after boarding, the message, an optional screen effect. |
| `guards.dome` / `guards.residences` / `guards.maintenance` / `guards.staff` | eject / eject / eject / warn | Who may stay where (any permission listed is enough), and what happens to everyone else. `guards.admin` (eject, admins only) is there for a sector you mark admin-only. |
| `guards.vip` (r22) | out | The VIP rooms: `crystal_palace.vip` (or staff) may stay; anyone else is walked back out to the point outside the room's door (`out`: the sector's own `out` point in `station.lua`). `doorText`, `message` and `who` are what a locked door says, what the walked-out player reads and how the log names who it lets in. `crystal_palace_games`' `config.vip` (its `shared/config.lua`) is the same list for the VIP rooms' tables. |
| `monitor.permissions` | `crystal_palace.staff`, `crystal_palace.admin`, `command.cp_go` | Who may see the live staff monitor. |
| `monitor.everyMs`, `monitor.deskRadius` | 3000, 2.5 m | How often the list is rebuilt and sent; how close to an operator desk turns the monitor on. |
| `monitor.maxNames`, `monitor.maxRows` | 8, 24 | Names listed per sector (then "+n more"); sectors listed (the busiest beyond that, the rest summed up). |
| `monitor.fallbackMs`, `monitor.logEveryMs` | 10000, 60000 | A game without NativeUI gets the list as a notification at most this often (and only when it changed); a summary line in the server log at most this often while anyone watches. |
| `hotel.command` | `room` | The hotel's command word. |
| `hotel.roomBucketBase` | `7700` | Room *n*'s shared copy is bucket 7700 + *n* (7701 to 8200). |
| `hotel.privateBucketBase` | `9000` | Player *p* alone in someone else's room, or in a suite, is in bucket 9000 + *p*. |
| `hotel.maxInvites`, `hotel.sweepMs` | 8, 1000 | Guests per room; how often everyone's position is checked against the rooms. |
| `lifts.enabled` | `true` | The server adopts the station's lifts so every player sees the same one. `false`: every game runs its own copy, as before 0.6.0. |
| `lifts.list` | the world's 8 lifts (r28c: the West Lift) | Each lift's place, floors, start floor and speed (the world's own: the tests check they match `crystal_palace.ncwe`), its floor names for the log, and `anchors`: the height of the point Open77 sends its state from. `engine = "0x..."` pins a lift's hash (the log prints every hash it learns). |
| `lifts.matchM` | 3.5 m | A lift a game reports is a station lift when it stands this close (across) to one. |
| `lifts.holdMs`, `lifts.restMs` | 8000, 30000 | The Grand Lift's point moves at most every 8 s, and goes back to the Sky Deck end after 30 s with nobody near either end. |
| `lifts.waitWarnMs`, `lifts.toPlayer` | 10000, `true` | A game within reach of a lift that still does not show it after this long is logged; lift lines about a player's game also go to that game's own log. |
| `doors.closeAfterMs`, `doors.clearRadius` | 5000, 1.4 m | An open door shuts again this long after it opened, once nobody stands within `clearRadius` of the middle of its opening. |
| `doors.reach`, `doors.reportsPerSecond` | 4 m, 6 | A game's "my player opened it" counts when the player stands this close to the door's middle; more reports a second from one game are refused. |
| `doors.settleMs` | 0 (off) | r26b: a game's report against the server's own change of a door within this is taken for the door still moving in that game and dropped. Off for ordinary doors (a player may open one again the moment it shut); an airlock always has it: its measured opening or closing and `airlock.settleMarginMs`. |
| `doors.carryRadius` | 3 m | A player who changes bucket this close to an open door (a hotel room's door, into or out of the room's own copy) takes it along: it opens in the new place too. |
| `doors.autoOpen`, `doors.autoRadius` | none, 2.5 m | Kinds of doorway whose doors open by themselves when a player who may pass walks up, and stay open while someone stands within `autoRadius`: e.g. `autoOpen = { gate = true, passage = true }` (kinds: `hotel room`, `suite`, `office`, `staff room`, `server room`, `home`, `bedroom`, `sauna`, `cinema`, `gate`, `passage`). |
| `doors.command`, `doors.tickMs`, `doors.logEveryMs` | `cp_doors`, 250, 60000 | The operator command; how often the server looks at the open doors; a summary line at most this often (only when something happened). |
| `ncDoors.enabled`, `ncDoors.key` | `true`, `F` | r19: forcing Night City's doors that ask for a skill, and the force key's default (each player can rebind it; a new default reaches the games when they rejoin). |
| `ncDoors.staticDoors` | `true` | r19b: a scenery door (no door controller, named like a door) is moved 3 m down into the floor in the pressing player's game; `false` leaves those alone. |
| `ncDoors.reach`, `ncDoors.shareRadius`, `ncDoors.rememberMs` | 3 m, 80 m, 600000 | The player stands this close (across, and within 3 m up or down) to the door; the games of the players within `shareRadius` of the door, in the same bucket, open it too, and so do those who come within it in the next `rememberMs`. |
| `ncDoors.locked`, `ncDoors.permissions`, `ncDoors.perMinute` | `true`, everyone, 20 | Whether a door the game still has locked is forced too (`false`: only shut, unlocked doors); who may force doors (a list of permissions, any one is enough); how many requests a minute one player may make (and never two within half a second). |
| `ncDoors.exclude` | none | Places (`{ x, y, z, r, name }` spheres, world coordinates) and door ids (`"0x..."`, as the log prints them) where nothing is forced. |
| `ncDoors.command`, `ncDoors.logEveryMs` | `cp_ncdoors`, 60000 | The operator command; a summary line at most this often (only when something happened). |
| `brendan.enabled`, `brendan.chat` | `true`, `true` | r25: Brendan talks; `chat = false`: he answers his menu and `/brendan` only. |
| `brendan.talkRadius`, `brendan.hearRadius` | 3.2 m, 5 m | The prompt and E work this close to a machine (the server takes asks from up to 1.5 m further); a chat line said this close is heard. |
| `brendan.tellRadius`, `brendan.bubbleRadius`, `brendan.bubbleMs` | 14 m, 30 m, 7000 | His lines go into the chat of the players this close; the bubble over the machine is shown to the games this close, for this long. |
| `brendan.talkingMs`, `brendan.replyGapMs` | 90000, 1200 | After he answers a player, they are talking with him this long (he answers what they say without his name); at most one chat answer to a player this often. |
| `brendan.drinkCooldownMs`, `brendan.asksPerSecond` | 90000, 4 | One free drink per player this often; menu asks a second from one player (more are refused). |
| `brendan.voice`, `brendan.voiceRadius`, `brendan.voiceFull`, `brendan.voiceVolume`, `brendan.voiceHeight` | `true`, 16 m, 2.5 m, 1.0, 1.45 m | r26c: he speaks every line: the games within `voiceRadius` of the machine play it (full volume within `voiceFull`), from `voiceHeight` over the machine's foot (his screen); `voice = false`: bubbles and chat only. |
| `brendan.command`, `brendan.adminCommand`, `brendan.author`, `brendan.color`, `brendan.logEveryMs` | `brendan`, `cp_brendan`, `Brendan`, gold, 60000 | The commands; how his chat lines are signed and coloured; a summary line at most this often (only when something happened). His lines are in `server/brendan_lines.lua` (topics, the drinks and the words that pick a topic). |
| `airlock.enabled`, `airlock.doors` | `true`, `{ D028 = { arrive = "front" } }` | r26: the airlocks: a station door and the side arrivals come from (r27: `front`, the door's forward side, its chamber face -- the gangway; `back` the other; an ask from the other side is a departure). `false`: the door is an ordinary door again. The ship's hatch D712 can be one too (`D712 = { arrive = "back" }`: arrivals come out of the ship on its back, and then cycle twice). |
| `airlock.voice` | `heart` | The announcer (r43): `heart` (a woman's voice) or `michael` (a man's); both ship. |
| `airlock.openBeatMs`, `airlock.releaseDelayMs`, `airlock.voiceAfterOpenMs`, `airlock.holdOpenMs` | 250, 150, 800, 14000 (r26: 8500) | The door opens this long after the pressure line's last word (5.68 s after the ask); the release sound starts this long after the open goes out (the games' doors start to move then); the welcome or safe-flight line this long after the open; the door shuts this long after it opened, once the doorway is clear (the line ends about 6.9 s after the open). |
| `airlock.closeAnimMs`, `airlock.openAnimMs` | 3000, 3000 (r27: Cynosure's sliding airlock door; r26b: 6400; r26: 1200 and none) | How long the door takes to shut until its lock bites (and to open), until a player's game has timed it: the seal's clunk is lined up with it (then with the median the games measured, up to 15 s). |
| `airlock.audio`, `airlock.paRadius` | `client`, 12 m | r26b: `client`: each game within `hearRadius` plays the sounds on the server's cue (`client/airlock.lua`, logged in the game), the announcer as the station's PA, full volume within `paRadius` of the door on either side; `server`: r26's way, the server's `Play3DSound` (a server without it uses the cues). |
| `airlock.settleMarginMs` | 2500 | r26b: a game's report against the server's change of an airlock is dropped for the door's opening or closing time and this. |
| `airlock.hearRadius`, `airlock.fullRadius` | 40 m, 4 m | The sounds reach this far, the machine's at full volume within `fullRadius`. |
| `airlock.reach`, `airlock.asksPerSecond`, `airlock.busyNoteMs` | 4 m, 3, 2500 | An ask counts this close to the door, on its level; more asks a second from one game are ignored; "The airlock is cycling" told to a player at most this often. |
| `airlock.sounds`, `airlock.steam` | the resource's clips, Cynosure's steam jet | The clips (file, length, where the words end, volume; the seal's clunk) and the steam: the effect; r27: the door's crevices (`sides`, `top`, `bottom`: where each groove or band is in the door's own frame -- across from its middle, up from its floor, how deep -- how many jets and which way they lean; the world checks hold them to the measured door), Cynosure's `vapour` over the doorway, the doorway's middle (`centreUp`, where the machine's sounds play); the six groups, how long the pressure jets, the release burst and the seal's puff (`sealSeams`) last. |
| `airlock.command`, `airlock.logEveryMs` | `cp_airlock`, 60000 | The operator command; a summary line at most this often (only when something happened). |
| `cctv.enabled`, `cctv.provider`, `cctv.command` | `true`, `open77_remote_camera`, `cp_cctv` | r28b: the palace's CCTV, the Open77 service that draws it, its command. The cameras and the wall's screens are in `shared/station.lua` (`cctv`), generated with the world. |
| `cctv.permissions`, `cctv.sectors` | staff, admin, `command.cp_go`; `T2`, `T2M`, `T2S` | Who may watch, and where: a player with one of the permissions in one of the sectors (the Head Admin Dome) is granted every camera; the grants are taken back as they leave. |
| `cctv.cycleMs`, `cctv.accessMs`, `cctv.retryMs`, `cctv.logEveryMs` | 10000, 1000, 15000, 60000 | While anyone watches, a screen moves on this often; how often the dome is looked at; without the service, how often to try again; the wall in the log this often while anyone watches. |
| `cctv.breakLoops`, `cctv.loopWindowMs`, `cctv.loopMax` | `true`, 1000, 24 | r28b.1: the loop breaker -- more than `loopMax` answers from one game to the camera service within `loopWindowMs` while it holds the grants: they are taken back and that game gets no feeds until it rejoins ([how](#the-palaces-cctv)). |
| `cctv.view.enabled`, `.localM`, `.moveTimeoutMs`, `.showTimeoutMs`, `.maxMs`, `.hideVoice`, `.asksPerSecond` | `true`, 150, 30000, 10000, 3600000, `true`, 8 | r28b.2: the CCTV view -- a camera this close to the player is watched from where they stand; a body move that never answers is let go; the game must show a camera within the timeout; the view ends after an hour; the body by a far camera leaves proximity voice; requests from one game beyond the rate are dropped ([how](#the-palaces-cctv)). |
| `cctv.screenRadius`, `cctv.range`, `cctv.model`, `cctv.depthM` | 30 m, 120 m, `surface`, 0.02 m | The screens are drawn for a watcher within this distance; each camera's render range; the service's frameless display over each wall screen, this far in front of it. |
| `log.whereEveryMs`, `log.sectorChanges` | 60000, true | A position line per player on the station each minute; a line for each sector change. |
| `leftBehind.enabled`, `leftBehind.worldBucket`, `leftBehind.everyMs`, `leftBehind.sightings` | `true`, 0, 2000, 2 | r28c.1: a player off the station in one of the palace's buckets -- moved there by something else: an admin's `/send`, a respawn -- is put back in Night City's bucket `worldBucket` once `sightings` looks in a row, `everyMs` apart, have seen them so ([how](#travel)). `worldBucket` is the bucket the server's world is in (opx_infinity: `ENTRY.BUCKET.WORLD`, 0 as shipped). |
| `music.effects.presets`, `music.effects.sectors`, `music.effects.default` | nine sounds; the sectors' defaults; `walkway` | r37: each place's sound -- an equalizer (`eq`: `low`, `mid`, `high`, dB, -12..12) and a room (`room`: `mix`, `size`, `damping`, 0..1). Staff give the palace, a floor or a sector one (the booth's panel, `/cp_music <place> fx <id>`); a place without one takes its sector's default here, then `default`. A preset's `id` (letters, digits and `_`, 24 at most) is what the panel and the command use. Heard where a game's WebUI applies page sound effects. |
| `music.consoleRadius` | 1.8 m | E opens the music's panel this close to the DJ's spot at the dome's booth (r36: the console). |
| `djBooth.enabled`, `djBooth.near`, `djBooth.far`, `djBooth.dz` | `true`, 45 m, 55 m, 14 m | r37: the DJ booth's three screens come up for a player this close to the stage (within `dz` of its floor) and go down past `far` (r37.1: anywhere on the dome's floor; r37: 32, 38, 8 m). |
| `djBooth.media`, `djBooth.world` | `true`, `true` | r37.1: the screens drawn first the TV rooms' way (Open77.media on the server's props); the world screens for a screen that way cannot draw (`false`: not that way). |
| `djBooth.anchorModel`, `.anchorBack`, `.anchorDrop`, `.anchorStreaming` | `sign.arrow.left`, 0.059 m, 0.05 m, 90 m | r37.1: the props the server makes for the screens' pages (`server/djbooth.lua`): a sign 8 x 10 cm, this far behind each picture's plane and down (inside the screen's back box), streamed to games this close. |
| `music.maxQueue`, `music.endGraceMs` | 50, 1500 | r37.1: links a place's queue holds; the next song this long after a song's length (as the games tell it). |
| `music.maxFileLinkLength` | 600 | r37.2: the longest link to a sound or film file taken (a file's site can give long links; a YouTube link: `music.maxLinkLength`, 300). |
| `djBooth.media`, `djBooth.world` | `false`, `false` | r37.3: nothing drawn over the Sky Studio's screens (their pictures are its model's own, fixed to the frame); `true` on a server whose games are on 2.5 brings r37.1's pages and r37's world screens back. |
| `djBooth.media`, `djBooth.world` | `true`, `true` | r37.5: the TV rooms' way again (live), its three props riding the Sky Studio (made in its pit while it is down, moved with it); the world screens for a game that cannot draw that way. |
| `djBooth.media`, `djBooth.world` | `true`, `true` | r37.6: the same, and down in its pit too -- the screens shown to a player in its pit with it (the server's props went down with it; a world screen's panel is made at its height), to nobody else; none while it rides. |
| `studio.riseMs`, `.lowerMs`, `.clearMs`, `.callRadius`, `.startUp` | 9000, 9000, 2500, 2.2 m, `false` | r37.4: the Sky Studio's rides; before it sinks from the call point, everyone inside walked out and this long; E at the call point this close; the resource starting with it up. |
| `studio.near`, `.dz`, `.clouds`, `.barsNear`, `.permissions`, `.command` | 160 m, 60 m, `true`, 40 m, staff, `cp_studio` | r37.4: each game draws it this close (and within `dz` in height), Cloud Nine's clouds under its ceiling; r37.5: the visualizer's bars dance this close; who may call it and ride it (the call point, the control post inside, the command). |
| `guards.studio` | out | r37.3: the Sky Studio (sector `STU`) is staff only: anyone else is walked back out to the deck in front of it. |
| `studio.glassMeshes`, `studio.solidModel` | (the list in `client/studio.lua`), `crate.cargo` | r37.6, optional: the game's glass meshes each game tries for real collision, in order (`{ name, mesh, mn, mx, thin }`: the mesh's own box and its thin axis) -- the first solid one becomes the studio's glass; the model the hidden solid boxes are made of (a curated alias or a mesh with collision). |
| `money.provider`, `money.account` | `opx_infinity`, `cash` | r37.3: what the Food Hall and the flights are paid with: the RP framework's exports (`GetMoney`, `RemoveMoney`, `AddMoney` for a refund, `AddItem` for the food). opx_infinity takes money only for the resources in its `EXPORTS.WRITERS` (its `config/server.lua`): add `crystal_palace` there. `none`: everything free. `money.freeWithoutProvider` (`false`): free while the framework is not running. |
| `seats.reach`, `seats.benchProfile`, `seats.stoolProfile` | 2.0, `chair`, `barsit` | r37.3: a bench or stool this close is taken (E); the postures (on the floor under the seat). |
| `food.menus`, `food.startStock`, `food.permissions` | six menus, 20, staff | r37.3: each venue's dishes (label, price, the item handed over), a new dish's stock, who stocks and prices. The stock and prices are kept in the resource's store. |
| `flights.desk`, `flights.classes` | NCX, 250 / 750 / 2000 | r37.3: Orbital Air's desk, its classes and prices, `flights.cooldownMs` 30000, `flights.refundOnFail` true. |
| `vantaos.enabled`, `vantaos.resource` | `true`, `open77_vantaos` | r37.3: VANTA//OS's consoles placed through that resource (tried again every 15 s until it runs). |
| `clothing.provider`, `clothing.reach`, `clothing.kinds`, `clothing.staffPermissions` | `auto`, 2.5 m, all four, staff | r41: who opens the wardrobe at a clothing spot: `auto` -- opx_infinity running: its own fitting room at its own spots (paste `deploy/opx/clothing_spots.lua`'s lines into its `config/clothing.lua` SPOTS, or capture them with `/opx.clothing.add`); else `open77_wardrobe_ui` running: a card at each spot, E opens Open77's wardrobe; else nothing. `opx`, `open77` or `none` set it. `kinds.home = false`: no card in the homes. The staff lockers' spot is for `staffPermissions`. |
| `vanilla.phone` | `false` | r37.2: the base game's phone. `false`: its HUD row hidden (calls, texts) and a client mod that brings the base game's missions back told to hand them back (its own switch, the quest fact `opx_quests_off`, set in each game through `Open77.rtti`); `true`: the phone left to the game (the switch given back to what it was). |
| `walker.command`, `walker.template`, `walker.distance`, `walker.minutes`, `walker.logEveryMs` | `cp_walker`, `civilian_female_relaxed_01`, 2.5 m, 10, 10000 | r45: who follows an operator over the walking map (`record = "Character...."` takes the template's place), how far behind, how long at most, how often the log says where the two are. |
| `djBooth.brightness`, `djBooth.barsHz` | 1.25, 15 | The screens' glow (1: the game's own screens); the visualizer's bars this many times a second. |

Pick bucket numbers that no other resource on your server uses (for example, a character-selection screen that
parks players in buckets of their own).

## Where everything is

The station's rings sit around a vertical axis at **x -15000, y 10500**. Angles are measured counter-clockwise
from +X. The maintenance level is at z 14908 (r18), the cinema's level (and the Penthouses) at z 14918, the lower
ring's floor at z 15042, the upper ring's at z 15192, and the Sky Deck at z 15416.
`/cp_debug` shows the sector IDs in game. The full table is in [`docs/SECTORS.md`](docs/SECTORS.md).

| Where | Sectors |
|---|---|
| Arrival | `T1` Sky Port and Sky Deck, `T3` Sky Port gangway, `SH` Shuttle cabin, `T2` Head Admin Dome (z 15426) with `T2S` Server Room (on the platform at z 15434) and `T2M` Monitoring office (116° to 204°) |
| The Staff Residences (z 15395) | `SR` the bridge from the North Lift, `SP` promenade (r 36 to 42), `SL` lobby (70° to 110°), `SR1` to `SR8` residences, 40° each from 110° round to 70° |
| The maintenance level (z 14908) | `MT`: the lift lobby, the corridor, the security office, the server room, the janitor closet, the restroom and the showers, south of the Grand Lift (r18) |
| Lifts and walkways | `C0` Grand Lift, `WL` West Lift (r28c), `C6` North Lift, `C1` to `C5` spoke walkways and bridges, `C7`/`C8` north walkways |
| Bridges off the Grand Lift | `W1` Palace Cinema, `W2` Galleria, `W3` Sky Garden; `W2C` the Galleria Casino, all round the Galleria's ring (r20) |
| The Penthouses (z 14918) | `CD` lift deck, `C9` north bridge, `CE`/`CW` east and west bridges, `PP` promenade (-75° to 255°), `PL` lobby (86° to 94°), `PH01` to `PH40` mansions, 8.05° each (`PH01` from -75°, `PH20` to 86°, `PH21` from 94°, `PH40` to 255°) |
| Ring L (z 15042) | `L4` Nightclub (-150° to -129°), `L2` West casino (-129° to -96°) with `LB` back office, `L1` Arrivals hall (-96° to -84°), `L3` East casino (-84° to -51°), `L5` Sky Lounge (-51° to -30°), `L6` Terrarium (-30° to -3°), `L10` Snow Realm (-3° to 51°), `L9` Arms Market (51° to 84°), `L7` North Hall (84° to 96°), `L8` Food Hall (96° to 129°), `MB` Medbay (129° to 141°), `RC` the Palace Core (141° to 171°), `CQ` Crew quarters (171° to 186°), `CN` Cloud Nine (186° to 210°, r21) |
| Ring U (z 15192) | `U4` Hotel suites (-150° to -117°), `U3` Spa, `U1` Resort lobby, `U2` Pool deck and Sky Bar (-84° to -30°), `U5` Staff area (-30° to -12°), `HE` Grand Hotel east wing (-10.5° to 84°), `U6` Grand Hotel lobby (84° to 96°), `HW` west wing (96° to 201°) |

## How it works

### Travel

`/shuttle` puts the player in the shuttle cabin and plays the flight script as notifications with screen effects.
At the end, the player is moved to the destination with a fade and into the right routing bucket: 77 on the
station, 0 in Night City. Every move is logged with its outcome and its time in milliseconds, failures with their
reason. A move across the 22 km between Night City and the station gets a 30-second settle budget, and a player
who arrives after the platform gave up on the move still counts as arrived.

The **join spawn** starts when the platform's readiness gate opens for a player. The platform moves only a
player who is **alive**, and a character resource such as opx_infinity puts the character back where it left at
that same moment, with a scripted kill and a respawn: the player is dead, then respawning, then recovering (until
their game acknowledges it -- 17 seconds on a slow first load), and only then alive. So the join spawn waits until
the player is alive and has stood still for 1.5 seconds (never sooner than 2.5 seconds after the gate), then
moves them to Here with a fade (r26b: in the NCX ship's cabin at the Sky Port, the owner's point; r11 to r26 on the
Sky Deck); a move that fails is tried again the same way. For 10 seconds afterwards a
teleport off the station by something else is put back, and for 10 minutes after the gate another resource's
placement (the platform announces every death with its cause and weapon: `opx_infinity:placement`,
`freeroam:join_spawn`, `playerstate:restore`) is undone once it has landed. A real death, an admin move
(`opx_infinity:tp`, `open77_admin:tp`) and the player's own `/shuttle` are left alone. Every step is logged
(`join:` lines) with its timing, on the server and in the player's own game log. With the join spawn switched off
(`spawn.onJoin = false`), a player who logs off on the station comes back where they stood, in the station's
bucket, or in a private copy of the room if they stood in a hotel room.

**Left behind** (r28c.1). A player who leaves the station by anything but the palace's own moves -- an admin's `/send`
(opx_infinity's `Server.Place` respawns a player in the bucket they are in), a respawn at a hospital after a death on
the station, another resource's teleport -- used to stand in Night City still in the station's bucket (77), where
nothing of the city was theirs: not the players there, not the crowds and traffic of a server that fills only its world
bucket, not anything that checks the bucket (a ripperdoc's chair answered "Get closer to the chair." to a player sitting
in it). Every 2 seconds the server now looks for players off the station in one of the palace's buckets -- the
station's, a hotel room's, or their own private copy (another player's number in that range is some other resource's
bucket, and is left alone) -- and one it sees so on two looks in a row, alive and not on one of the palace's own moves
(a flight, the join spawn placing them, a landing being watched) or watching the CCTV, is put back in Night City's
bucket where they stand (`leftBehind` in the config). Each one is logged as `left behind:` lines -- seen, put back with
the bucket read back afterwards, or FAILED with the reason and tried again on every look -- in the server log and in the
player's own game log, and `/cp_status` counts them.

**Seats.** Each flight takes a free seat (row 4 first, aisle seats before windows), boards the player into the aisle
beside it and sits them down with the platform's chair posture (`Open77.animations.playAt`, profile `chair`); the
game holds third person while seated and gives the player's own view back when they stand up. The flight down
stands them up at touchdown, a moment before the landing; the flight up stands them up when docked. A seat the
platform refuses for a moment (right after the move into the station's bucket it answers `player_unavailable`) or a
posture the game could not start is tried again, up to 4 times a flight; a player who stands up on their own is left
standing. No free seat, or a server without the posture: they fly standing in the aisle, as before.

**Landings.** The platform holds a body on its mark until the game reports it standing, but a floor that streams
in later than that, or a mark the body cannot stand on, drops the player through the world. So for 12 seconds
after every move across the map the server watches the player's height: one who sinks more than 3 m below the
mark, near it, is put back on it at once (up to 3 times), and fall damage is off meanwhile. Each landing ends with
one `landing:` line (`stood`, `walked off`, `moved away`, or the put-backs it took), and the player's game logs where
it stood for the first 8 seconds (`[crystal_palace] landing: +1.00 s at ...`). r10 and r11 landed at z 29.6 at the
NCX gate, 1.6 m inside the bridge deck under the road, which is what dropped players under the map there.

### The space sky

Night City has a day/night cycle and weather. Space doesn't. Every game on the station holds its own clock at 01:00
with a clear sky, so there is no sun and no cloud, and the game draws a black sky with the starfield. The station
package adds an Earth 1.7 km in radius 3 km away, a Moon, and spot lights that throw sunlight onto the Earth. On
servers with a per-bucket environment API, the server sets the same sky for bucket 77 too.

### Sectors

`shared/station.lua` describes the station as 110 sectors (r22; the penthouse lift deck alone is six boxes round the
shafts): rings by angle, radius and height, plus boxes and cylinders. The first match wins. Each player's game works
out its own sector and reports changes to the server, which logs them, runs the staff guards and feeds the hotel. The
debug toasts (`/cp_debug`) show the same thing.

### Area names

`client/zones.lua` and `ui/zone.rml` (0.9.0). When the player's game moves into another sector it shows the
sector's name at the top of the screen for 4.5 seconds with NativeUI (Open77 clients from op77.212): the area
(`Galleria`, `Room 123` in the Grand Hotel), the part of the palace under it (`GALLERIA LEVEL`, `RING U / GRAND
HOTEL`) and a red STAFF ONLY tag in the areas staff guard. Walking back and forth over a boundary does not repeat
it: an area shows again only after 45 seconds. A game without NativeUI shows the game's own side notification
instead (at most one every 8 seconds). `/cp_zones off|on` switches it for that game; every name shown is logged as
`[crystal_palace] zones:` in the player's game log.

### The Grand Hotel

Rooms 1 to 236 are in the east wing and 237 to 500 in the west wing. Odd and even numbers face each other across
the corridor. "Private copy" means routing buckets:

- The room's **owner and their invited guests** share bucket `7700 + room`.
- **Anyone else** who walks into a room, and anyone in an old **suite**, gets bucket `9000 + player id`. They are
  alone there and see no one.
- **Corridors and the rest of the station** are bucket 77.

The world is the same for everyone. Only who sees whom changes. A sweep checks positions every second, and
sector reports move players at once. Disconnecting releases the room and the player's invitations.

### The live staff monitor

`server/monitor.lua` and `client/monitor.lua` (0.8.0). Every 3 seconds the server sorts everyone it has a position
for into the station's sectors (its own positions, not what the games report) and sends the list to every staff
member watching: the time, how many players are online and aboard, how many sectors are occupied, and one row per
occupied sector in the station's own order with its ID, its name, its head count and who is there (up to 8 names,
then "+n more"). A sector a guard watches is marked; a player in one without the rights is an **ALERT** (shown with a
`!` before the name, and counted at the top) until the guard has moved them out or, in the warn-only areas, for as
long as they stay.

The player's game draws the list with NativeUI (`ui/monitor.rml`, Open77 clients from op77.212): a black glass panel
on the right of the screen with a red edge, in the Open77 design system's fonts. `/cp_monitor` turns it on and off
anywhere; standing within 2.5 m of one of the four operator desks under the monitoring office's video wall turns it
on by itself, and walking away turns it off, unless the player turned it on with the command (a player who turns it
off at a desk keeps it off until they have left the desks). A game without NativeUI tells the server, which sends
the list as a notification instead (at most every 10 seconds, and only when it changed). Typed in the server
console, `/cp_monitor` writes the list to the log. Every watcher on and off is logged with the reason and how long
they watched, and while anyone watches a summary line goes to the log once a minute
(`monitor: 1 watching (player 3); 9 online, 6 aboard, 3 in Night City, 4 sector(s), 0 alert(s): T1 2, L10 3, ...`).

### Lifts

The lifts are NCWE elevators: the Grand Lift (8 stops: the maintenance level since r18), the North Lift (6 stops: the
Staff Residences since r15, the Holo Opera House since r30), the West Lift (r28c: 6 stops, the Grand Lift's public ones), two north spoke lifts, a spoke lift and two ring elevators. They are part of the world package. NCWE puts each lift's call panel on the wall beside
its landing door; the shaft walls have a window cut around every panel with a recessed niche behind it, so all 29
panels can be seen and used. The Grand Lift and the North Lift run side by side in two shafts of about 7 by 6.2 m
each, 521 m tall (the Grand Lift's 10 m more since r18, down to the maintenance level), with a lit line up every corner; the station's core is cut away round them as a 16-sided column
66 m across, with a floor laid at its bottom and a lit white cap at its top, under the spire.

**The West Lift** (r28c, `generator/build28c.py`) is a third lift in the core: the Grand Lift's type, speed and
floor names, its six public stops (the maintenance level and the dome stay the Grand Lift's), waiting at the Sky
Deck. Its shaft (6.2 by 7 m, 513 m tall, from a plinth under the cinema's landing to the underside of the dome's
floor) stands against the North Lift's back, 1.49 m west of the Grand Lift's, its doors facing east onto the
walkways' ends, the bridges, the Sky Deck and the cinema bridge. Each landing has what the others have: the panel
niches, the glass either side of the doors, a surround, an entrance (WEST LIFT over the doors, amber lights, a
landing mat), a sill flush with the floor; the floors, decks, roofs and walkway ends it stands in were cut back round
it, the trash cans in its way moved, and the accent lines under it cut back. Its cabin is sector `WL`, right after
the Grand Lift's. One thing was left: the cinema rotunda's glass vault (r15's model) still crosses its shaft about 6
to 13 m over the cinema landing, where the cabin passes it in a third of a second.

**One lift for everyone** (0.6.0, `server/lifts.lua`, `client/lifts.lua`). A game runs its own copy of every lift:
before 0.6.0, one player called a lift and only their game saw it move. Open77's network elevators share a lift
once the server **adopts** it: the server then owns the lift's state in the station's bucket (where it stands, a
trip with its target, the doors), every game near the lift shows that state with the game's own lift (its motion,
sound and doors), and a button press becomes a request to the server, which starts the trip for everyone. A lift is
adopted by its engine hash, which only a game can read, so:

1. Every game on the station looks at the lifts around it every 2 seconds (`Open77.elevators.nearby`, which lists a
   lift within 300 m of the foot of its shaft) and at the server's lifts it has (`Open77.elevators.all`), and sends
   both to the server when something changed, and every 10 seconds anyway.
2. The server takes a reported lift as one of the eight when the player stands in the station's bucket within 300 m
   of it, it stands within 3.5 m (across) of a configured lift and it has that lift's floor count; then it adopts
   it, at the floor that game shows, and keeps the hash (`Open77.kvp`, in the resource's `data/` folder, which the
   deploy kit carries over to the next version). At the next start the lifts it knows are adopted at once.
3. From the games' lists the server logs, once per player and lift, that the lift is synced in that game; a game
   within reach that has not received it after 10 seconds, or that got it but has no lift with that hash loaded, is
   logged with what to do. A hash that turns out wrong (the world rebuilt) is replaced by the one the games keep
   seeing at that place, as long as no game ever showed the old one synced.

Open77 sends a lift's state to the games within 225 m of one point and keeps sending it up to 275 m. Each lift is
adopted at a point on its shaft from which its landings are in reach; the start lines list every landing. The Grand
Lift's shaft is 518 m tall (r18), too tall for one point, so it has two: the Resort Ring (the Casino Ring up to the
Sky Deck in reach; the Palace Cinema and the Dome kept for riders) and 62 m lower (the maintenance level up to the
Sky Garden in reach). It sits at the first and moves to the second while players come back towards the cinema's or
the maintenance level's landing and nobody is near its top two (r28c: the West Lift, 513 m, has two the same way: the
Resort Ring, with the Casino Ring up to the Sky Deck in reach, and 62 m lower for the cinema's landing); it moves only while it stands still, and goes back
after 30 seconds with nobody near either end. A ride from the top end straight down to the maintenance level leaves
the 275 m for its last 9 m, and one from the bottom up to the Sky Port for its last 11 m: the game finishes the trip
on its own, and the lift is shared again once the riders move the point.

### Doors

A Cyberpunk door is a device in each player's own game: on its own, a door one player opens stays shut in
everyone else's game. r17 puts the game's own Door devices into the world package (NCWE door elements: the game's
door templates as entity nodes with their `DoorController` state, interactive, shut, sliding, with no automatic close
of their own) and `crystal_palace` 0.10.0 and later keeps them in step (`server/doors.lua`, `client/doors.lua`):

1. Every game on the station looks at the doors around its player four times a second (Open77's door API,
   permission `world.doors`) and matches each to the station's door list by its place (`shared/station.lua`,
   generated with the world: 712 doors since r25, the round hatch D712 by the ship the newest, each with an id, a
   name, a kind, its pivot, the middle of its opening, its size and, for a staff door, its guard; 44 of them are
   guarded: the staff doors and, r22, the VIP rooms' three, which open for VIP members).
2. A door that moved in a game while the server has it the other way, with the player standing at it, was moved by
   that player: the game reports it (`crystal_palace:doors:report`) and leaves it as the player left it. The server
   checks that the player stands within `doors.reach` of the door, on its level (r18: a player above or below it is
   told so in the log, not "m away"), on the station, and for a staff door holds the guard's rights, then opens it in
   every game of that routing bucket. A report it refuses is answered to that game
   alone ("keep it shut"), which shuts it again; no answer within 2 s and the game follows the server.
3. `doors.closeAfterMs` after it opened, once nobody stands in the doorway, the server shuts it in every game.
4. A game that says hello (at start, and whenever its player arrives on the station) or whose player changes bucket
   gets the open doors of its bucket and which staff doors it may open; the others stay locked in that game, so a
   guest gets no "Open". A player who walks through a hotel room's door into or out of the room's own copy takes the
   open door along.
5. Everything is logged as `[crystal_palace] doors: ...`: in the server log every open, close, refusal and carry and
   a summary each minute; in each game's Open77 log the first doors it found and every change it made and why. A
   game without Open77's door API says so once and keeps the doors working in that game alone.
6. (r26) A game shows a change the server sends at once, not at its next look, so a door moves with the sounds the
   server plays for it. The Sky Deck's gate is an airlock: the server cycles it before it opens
   ([below](#the-sky-decks-airlock-and-the-corporations)).
7. (r26b) A door a game moves is in transit until it has moved and come to rest that way (seen moving, or 0.6 s after
   the command), at most its opening time (the game's own `openingTime`, or what the game measured) and 1.5 s: no
   report and no second command meanwhile; a door that came to rest that way and moves again is the player's. r26's
   games read the door's old state just after their own command, before it started to move, and took it for the
   player's move. The server's own guard: a game's report against its change of an airlock while that change settles
   (the door's measured opening or closing and 2.5 s) is dropped and that game told the door's state again.

### Night City's doors

`server/ncdoors.lua` and `client/ncdoors.lua` (r19, 0.12.0; r19b, 0.12.1). Open77 enters the world on a fresh level-1 character
for every player and session (its client flushes the character's development), and its Lua API lets a resource read
and set health and stamina but not attributes or the level. Its client also unlocks the city's doors (a world access
sweep), which leaves one kind shut: a door that asks for a skill check offers only that check, and a Body 3
character fails every one of them.

1. The force key is a key mapping (`input.actions`) that only observes, so the game's own interaction runs as usual.
   When it is pressed, the game looks at the door under the crosshair (`Open77.doors.aimed`): a shut door of the
   city within `ncDoors.reach`, not a lift door, not sealed, not on the station. It gives the game half a second; a
   door the game opened itself (an ordinary door) is left to it, and one it left shut is asked for
   (`crystal_palace:ncdoors:force`, with the door's id, place, name, lock and kind `door`). r19b: a door the game's
   records call open, pressed again within 20 s, is asked for as `stuck`; nothing with a door controller under the
   crosshair, the game looks again with `Open77.doors.aimedAny` and asks for an entity named like a door (door, gate,
   shutter, hatch; never a person, a vehicle, a lift) as `static`.
2. The server checks the request against its own view: the player's position (not the game's word), within reach
   and on the door's level; not on the station or in a palace bucket; not a lift door, not sealed, not excluded;
   the permission when one is set; and at most `perMinute` requests a minute. A refusal goes back to that game
   alone, with a notice where it helps ("Too far from the door.", "Doors can't be forced here.").
3. An accepted door is sent to the game of every player in the same routing bucket within `shareRadius`, the
   requester's included, and remembered for `rememberMs`: every 2 seconds the server sends it to a player who came
   within `shareRadius` since (once per forcing).
4. Each game forces it step by step (r19b), reading the door back (`Open77.doors.state`) 0.7 s after each step:
   `toggle` (`Open77.doors.unlock(id)` and `open(id)`, no force: the game's own actions, what `/forcedoor` sends),
   `reset` (`reset(id)`, then the same), `quest` (`setLocked(id, false, true)`, `setOpen(id, true, true)`: the
   quest-authority force-open, all r19 did), `reopen` (`setOpen(id, false, true)` then `setOpen(id, true, true)`), and
   `sink` (`sink(id, 3)`: the door 3 m down into the floor). A `stuck` door starts with `reopen`, a `static` one is only
   sunk, in the requester's game. A door not streamed in there yet is looked for every second for a minute. Door ids
   are the engine's persistent ids, the same in every game.
5. Each game reports the outcome (`crystal_palace:ncdoors:result`: opened or not, the step that did it, the steps
   tried, what it read last). The server logs every report, tells the requester the outcome (not before), keeps the
   step that worked and sends it with the door to every game told after, so they start with it; a requester's game
   that has not reported 10 s on is logged once (an older client, or it left).
6. Logged as `[crystal_palace] ncdoors: ...`: in the server log every forced door (who, where, the bucket, how far,
   locked or not, the kind, how many games), every game's report, every refusal with its reason, the late arrivals,
   the forgotten doors and a summary each minute (with the reports by step); in each game's Open77 log every press
   (also at nothing door-like: what was under the crosshair), each step with the door's state read back, the
   outcome, and every failure.

### The Terrarium's animals

r23 (`crystal_palace` 0.16.0, `client/terrarium.lua`, `server/terrarium.lua`). Three snakes and four iguanas live in the
Terrarium (sector L6): a Burmese python slithering along the outer garden beside the walk, an emerald tree boa round
its own patch of the inner garden, another crossing the walk round the big ramon tree, and iguanas by the gate, between
the east pond and the glass, and in the far garden. They are not in the world package: every player's game makes them
itself, as Open77 local props (permission `world.props`; nobody else's game sees them), while its player is within 3
degrees, 6 m (and 4 m in height) of the Terrarium, and takes them away again beyond 5 degrees / 10 m. Where each
animal is follows from the server's clock alone, so every player sees every animal in the same place at the same
moment:

1. **The clock.** A game near the Terrarium asks the server for its clock (`crystal_palace:terrarium:clock`, at most
   one answer a second per player) with its own time, keeps the answer with the shortest round trip and asks again
   every 5 minutes while its player stays. The animals come out with the first answer, or after 4 s on the game's own
   clock (logged), and move to the server's when its answer comes.
2. **A snake** is 12 props: the frames of its flipbook (`generator/models/m_snake.py`: the body lying in each of 12
   phases of the wave it slithers with; the python 2.4 m, the boas 1.7 m, custom models in the world package). Its head
   moves round a closed loop at its speed (0.22 to 0.30 m/s) and lies still for a third of every cycle (90 to 120 s), at
   a moment drawn from the snake's seed and the cycle's number, so it stops somewhere else each time. The frame for the
   distance d its head has travelled, `round(12 d / wavelength) mod 12`, lies at the head, turned from its tail to its
   head: the wave stands still on the ground while the snake moves through it, the way a real snake's body follows its
   head. The other frames wait 2.5 m under the floor where they were last shown.
3. **An iguana** is one prop, the game's iguana: darts of 0.5 to 2.4 m at about 2 m/s round its own polygon (a quick
   turn first), a pause of a few seconds after each and a long bask every few darts. Its whole round is drawn once from
   its seed, so it repeats and every game agrees where it is.
4. **The routes** were made for the Terrarium as it stands (`generator/plan_terrarium_routes.py`, from the map the build
   reads off it: tree trunks, palms, bins, poles, rocks, the lounge, the lamps, the ponds and the walk) and every build
   checks them again (`generator/build23.py` with `generator/terrarium_lib.py`): every point of a snake's loop and of its
   body clear of all of them, its body never far from its curve, the snakes 1.6 m apart, the iguanas 1 m off every
   snake's loop and only one snake (S3) on the walk. A build whose Terrarium changed under a route stops and says which.

![The Terrarium's animals: their routes at true scale](docs/images/terrarium-animals.png)

Each game logs `[crystal_palace] terrarium: ...`: the clock, the animals made and removed, every failure (once a minute
at most), and a summary with where every animal is every two minutes in the Terrarium; `/cp_terrarium` writes it into
the game's log at once. The server logs each player's first question and a summary every 10 minutes. Animals farther
than 40 m from the player move ten times a second, the nearer ones every frame.

### The Terrarium's ponds and waterfall

r23 (`crystal_palace_world` 1.0.21, `generator/build23.py`, `generator/waterfall_cliff.py`), made after the jungle pond and
waterfall in Arasaka Tower (the game's own, measured in NCWE Studio):

(r44 laid [moss all round](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44) them.)

1. **The ponds.** The water was already the game's (r12: copies of a city pool's water patch, the look Arasaka Tower's
   own jungle pond wears); what made the 31 pond cells read as swimming pools was round it. Now the water is to the
   brim (5 cm under the garden) and as flat as the tower's pond (its scale z 0.1); the beds and the banks are the
   garden's own dark matte floor (no tiles); the teal lights under the water are gone; the game's jungle rocks
   (`desert_rocks_set_a`, look `jungle`) lie along every bank half in the water, fewer along the glass (none reach
   through it), with the jungle plants of the tower's pond (philodendrons, xate, malva, grass) leaning over the water,
   stones out in the water and five rings of the game's aquarium fish just under it. Every rock has a collision box,
   and the animals keep off them.
2. **The waterfall.** The old one (a combat zone waterfall sheet scaled down from the ceiling) is gone. A cliff of the
   game's jungle rocks stands against the outer wall over the rock pool, from the pool's floor to the ceiling: big
   flat-faced blocks either side, between them a notch whose back steps out as it goes down, staying 1.6 m behind the
   falling water, boulders round the foot, ferns and philodendrons on the ledges (57 rocks, 20 plants, 45 collision
   boxes). The water is the game's own Arasaka Tower jungle waterfall: its fall and foam (`q113_waterfall_big`,
   `q113_waterfall_big_foam`) on a stone lip 18.75 m over the pool and the surface where it lands
   (`q113_waterfall_surface`) 6.51 m out, set exactly as they are in the tower. Its sound is the game's waterfall
   emitters at the fall's foot (a dark roar, 30 m; the splash, 15 m), and the tower jungle's birds call over the canopy
   (three emitters, 50 m), all copies of the game's own sound nodes.

NCWE Studio draws neither particles nor the water's surface: the cliff, the banks and the rocks were checked there, the
falling water and the sound only show in the game.

### The accent lights

r24 (`crystal_palace_lights` 1.0.0, `generator/build24.py`, `generator/lights24.py`). The strip is the game's own neon
line: the Orbitron sign font's thin line (`city_deco_font_orbitron_mesh_line_thin_c`, 0.728 m long, 3 cm deep, 4 cm
high), whose looks are the city's neon colours in dim and mid variants. Stretched along its length it is an LED line
of any length, and it has no collision. `lights24.py` plans every line from the world as built, after every other
builder has run, from the wall modules, the treads, the counters' meshes and every collision box of the palace's and
the casino's projects:

1. **Floor edges.** The foot of the walls is read off the modules every builder lays (the Arasaka wall and glass-wall
   modules; which plane each side of them shows was measured in Studio): the bottom row of each wall that faces a
   room, where there is floor right in front of its face. Every other collision box cuts the line where it stands
   against the wall (columns, counters, machines, planters, partitions, door frames); a doorway is a gap in the wall;
   a line stops where its floor ends (a mezzanine's edge) and is not drawn on a face another wall stands against.
   Pieces are 0.6 to 12 m long, on the floor against the face.
2. **Counters.** Counters built of the game's bar counter, market counter, the ice bar and the lab table are lit from
   their meshes (measured in Studio: the collision boxes round them are rougher); the others (the food hall's
   counters, the casinos' glass bars, the back-bars) from their collision boxes. Pieces side by side merge into one
   run. A line runs under the top's lip (4.5 cm down) along each face open to the room -- not against a wall, not
   buried in another box, with floor in front -- and a small light (90, 2.2 m, no shadows) stands 0.3 m in front of it
   near the foot: one per counter, one per ~10 m on the long bars (at most four). Tables used as desks, floating-top
   desks and the kiosks (boxed whole, roofs and all) are left dark.
3. **Stairs.** Every step's tread as laid (the Arasaka floor tile, the pool kit's floor): the line at its nosing, on the
   side that faces down the stair, 2 mm under the tread's top.
4. **Railings.** The top of every railing and glass balustrade's collision box, cut where something stands on it.
5. **Colours** by sector (`lights24.AREA`), the mansions and staff residences by their theme (`lights24.THEME`), in the
   font's subdued looks (`dim`, `blue_dim`, `blue_mid`, `orange_mid`, `yellow_dim`, `pink_mid`, `empathy_mid`,
   `empathy_green_mid`, `dark_green`, `red_low`). The hotel's rooms and suites (only their corridors are public), the
   crew's cabins and the mansions' rooms get no floor lines.
6. **A project of its own.** NCWE Studio opens projects of at most 64 MiB and the station's is at 61.3, so the strips
   go into `world/crystal_palace_lights.ncwe` ("Crystal Palace - Accent Lights", 3.6 MiB, a folder per area), built
   and shifted with the station and exported as `crystal_palace_lights`: a third package the server preloads. Nothing
   in the station's or the casino's project changed.

### The NCX ship and the round doors

r25 (`crystal_palace_world` 1.0.22, `generator/build25.py`).

1. **The ship** is the game's Orbital Air rocket (`ep1\vehicles\special\orbital_air_rocket`): its chassis, booster
   and livery meshes placed as the rocket's entity places them, at its tail (z 0 of its own frame), rolled 90 degrees
   so that it lies down: its length runs west, its top up, its livery north towards the deck. Its core section (rocket
   z 100 to 132 m) is a clean round hull 8.7 to 11.8 m in radius (measured with rays in NCWE Studio), exactly the
   cabin's length, so the cabin stayed where it was and the rocket was laid round it, its axis 7.5 m over the cabin's
   floor. Three NCWE cut boxes on the chassis (no jambs, every LOD) clear the cabin, the airlock passage to the gangway
   and the one fin that pointed down at the Staff Residences' roof; the clearances were measured with rays (the booster
   cluster 1.0 m over the residences' roof, the engine bells 0.9 m over the station's hull, the hull 0.69 m clear of
   the cabin's floor edges). The space shuttle's ten hull pieces and five lights are gone.
2. **The round doors** are the Cynosure core door (`ep1\items\quest\q305__cynosure_core_door.ent`) as the game's
   Door devices the palace's doors are (r17): synced by `server/doors.lua` like every other (station list: D028 the
   Sky Deck's gate, D712 the ship's hatch, kind `gate`, fitting `round`). The bore's centre is 0.95 m over the floor
   (its bottom 0.14 m under it: the floor runs through), its radius 1.09 m. The bulkhead round it is Arasaka wall
   panels, two back to back, round an octagonal opening of 1.12 m apothem with four slanted corner panels, wall
   collision to the opening's edges and the bore left clear (checked: no static collision in it). r27: both are now
   Cynosure's airlock door ([how](#the-sky-ports-airlock-doors)).
3. **Orbital Air** is the airline's own lit sign (`corporation_b_orbital_air.mesh`). Its digital billboards
   (`digital_billboard_*_orbital_air.mesh`) are not used: their screen wears `digital_billboards_rating_temp.mi`, a
   placeholder the game's ad system replaces at run time; placed as plain meshes they show it (seen in Studio). On the
   billboards the sign stands on an Arasaka panel laid over the frame's face. The gate's header got its back face: it
   had one face, and from the gangway its letters showed through it mirrored.
4. **NCX**: the spaceport's info boards (`spaceport_info_board_b` with its upright `departures` timetable;
   `spaceport_info_board_a` with `arrivals_vertical`, a hologram, on its base) and its holograms (`moon_holo`,
   `mars_holo`, at 0.75 scale over the plinths, lit from below). Board a's other looks were checked in Studio: its
   `departures` and `default` are the landscape timetable on its side, `horizontal` is blank.

### Brendan

r25 (`server/brendan.lua`, `server/brendan_lines.lua`, `client/brendan.lua`, `web/brendan.*`); r26c: his voice
(`server/brendan_voice.lua`, `audio/brendan/`, `generator/voice_pack.py`). The machines are the 16 Brendan vending
machines of the world (r12), listed in the station list (`brendans`, B01 to B16).

1. **The prompt**: within 3.2 m of a machine the game shows a native card over it ("Talk to Brendan", E;
   `Open77.anchors`). **E** (a rebindable key mapping) opens the menu: a transparent WebUI page that takes the mouse
   and keyboard while it is open. It opens only once the page has said it is ready (a menu that may not draw never
   takes the keyboard), and closes on Esc, Bye, walking 5 m away or a minute with no choice.
2. **Every choice only asks the server** (`crystal_palace:brendan:ask`). The server checks the player is within reach
   of that machine (4.7 m, as its own position snapshots say), at most 4 asks a second, and answers: a line picked from
   the topic (`brendan_lines.lua`: 181 lines, r26c: in the manner of the game's own Brendan, no name or number to fill
   in; a shuffled bag per player and topic so a line never comes twice in a row).
3. **The chat**: `Open77.chat.onMessage` hears every accepted chat line. A line said within 5 m of a machine is
   answered when it names Brendan, when the speaker is alone with him, or while the speaker is talking with him (the
   menu open, or an answer in the last 90 s); its words pick the topic (first match in `brendanTopics`). One answer a
   player every 1.2 s.
4. **His answer** goes into the chat of the players within 14 m in the same bucket (`Open77.chat.send`, author
   Brendan, gold), to every game within 30 m as a speech bubble over the machine (a native card for 7 s), and to the
   asker's menu.
5. **A drink** is `Open77.animations.sequence` on the player: the can (`Items.crowd_soda_can_a`) or the bottle
   (`Items.crowd_bottle_i_beer`) held, sipped three times over about 20 s (`drink_walk` / `bottle_walk` between
   `hold_item_walk`), the item the animation's own (gone when it ends). One per player every 90 s; a refusal is logged
   with the platform's reason and the player is told.
6. **His voice** (r26c): every line has its clip (`server/brendan_voice.lua`, generated with the clips: the line's id
   `<topic>_<nn>`, `audio/brendan/<id>.mp3`, its length and the SHA-1 of the text it was spoken from -- the tests fail
   a line changed without a new clip). The speech bubble carries it to every game within 30 m; each game within 16 m
   plays it at the machine (`Play3DSound` at his screen, 1.45 m up: full within 2.5 m, silent at 16 m), a new line at
   the same machine cutting the one he is still saying, and logs it
   (`brendan: B16 says greet_03 (audio/brendan/..., 4.21 s) ... -- handle 7`, its decoder state 0.4 s in, a line that
   has not ended in time, one too far off, a minute's summary). The clips are declared with
   `files { "audio/brendan/*.mp3" }`: the server expands the glob into the signed resource set, so a joining game has
   them before its scripts start. The voice (r43): `generator/voice_pack.py make` has the open voice model say every line of
   `server/brendan_lines.lua`, trims the silence, cuts the rumble, adds a touch of presence and gentle levelling (no robot
   effect), -17 LUFS, mono mp3 64 kb/s at 24 kHz; `install` puts the clips in place and writes the voice file.
7. **Where it plays** (r26d, `client/audio.lua`, `web/audio.js`): `client/brendan.lua` hands his page to the palace's
   sound module (`CrystalPalace.sound.adopt`), which `client/brendan.lua` and `client/airlock.lua` call exactly as they
   called Open77's natives (`play3D`, `play2D`, `state`, `destroy`). Once the page says it is ready with its Web Audio
   running (`audio:hello`), a sound is sent to it (`audio:play`: an id, `open77://crystal_palace/<file>` and its path
   relative to the page, the gain, the pan); the page fetches and decodes the clip once and keeps it, plays it through
   a gain and a stereo panner, and answers its state (`playing`, its length, `cached`, `via open77` or `relative`;
   `ended`, `stopped`, or the error). Ten times a second the module works out the gain from the player's distance
   (full within `minDistance`, silent at `maxDistance`, linear) and the pan from the camera's left and right (never
   harder than 0.8 into one ear), and sends a change (`audio:update`); a released line still playing is stopped
   (`audio:stop`). Its handles are strings (`w12`): the log says where each line plays (`-- handle w12, the palace's
   page`). The fallback is Open77's package audio (r26c's way): no WebUI, the page not ready or its Web Audio not
   running (a browser may want a click on the page first: any click or key on it starts it, `audio:context`), a line
   the page could not play (started again at once natively, its handle following the native sound), and three such
   failures in a row (the page is no longer used). A page restored by the WebHost says hello again: what it was
   playing is marked stopped.

### The Sky Deck's airlock and the corporations

r26 (`server/airlock.lua`, `client/doors.lua`, `audio/`, `generator/build26.py`); r26b (`client/airlock.lua`,
`generator/build26b.py`); r27 (Cynosure's airlock door, its crevices' steam: [below](#the-sky-ports-airlock-doors)).

1. **The ask.** The doors' snapshot (r17) names the airlocks. In a game on the station the airlock door's own opening
   is turned off (`Open77.doors.setInteractionAllowed`), so F at it, or the game's interact, asks the server for a
   cycle (`crystal_palace:airlock:request`; one ask per press); a door that moved in a game anyway is reported as
   before and comes to the same ask (that game is told to keep it shut). The server checks that the asker stands
   within 4 m of the door on its level in a palace bucket, at most 3 asks a second, and that the door is shut and not
   cycling already, and tells which side they came from: the gangway is an arrival (r26: the lock rings' side; r27:
   the door's front, its chamber face).
2. **Pressure.** At once, for every game in the bucket: the vent and the announcer's pressure line (r26b: a cue to
   every game in the bucket within 40 m, which plays it itself -- see 5; r26: `Play3DSound` at the bore, the server's
   timeline), and the steam: Phantom
   Liberty's Cynosure steam jet (`q305_cerberus_steam_jet.effect`, `Open77.effects.create`), one per hole, its +Z
   turned out of the hole and a little outwards -- nine round the lock ring on the gangway's side (1.25 m round the
   bore), nine round the bore's rim on the deck's side (1.12 m), none in the floor -- in six groups of three started
   125 ms apart, so they fight rather than pulse together, all venting until just after the door opens. r27: 28 jets
   in the door's crevices instead, and Cynosure's vapour over the doorway ([below](#the-sky-ports-airlock-doors)).
3. **Open.** When the line's last word has been said and a beat (5.68 s after the ask, with either
   voice), the server opens the door for everyone (`server/doors.lua`); 150 ms later the release sound and a burst
   out of all 18 holes (r27: all 28 crevice jets) for 3.2 s; 0.8 s after the open, the welcome or the safe-flight
   line.
4. **Seal.** The door stays open 14 s (r26: 8.5 s; the door itself takes about 6.4 s to open in the game), then
   shuts once the doorway is clear. The seal sound is started so that its clunk (0.84 s into the clip) lands when the
   lock bites: each game times the door after it moves it (50 ms steps, `crystal_palace:airlock:timing`, with the
   door's own fields) and the server lines the clunk up with the median of what the games measured, up to 15 s
   (`closeAnimMs`, 6.4 s, until one has; r26 cut it at 6 s while the games measured 6.3 to 6.6 s; r27: 3.0 s, the
   sliding door); a puff from the three holes over the bore on each face goes with it (r27: from the bands over and
   under the leaf, both faces).
5. **The sounds** are the resource's own files (`audio/*.mp3`, mono, in the manifest's `files`; the games fetch
   them with the resource): the announcer's lines spoken by an open voice model (r43, Kokoro: a woman's
   voice; a man's as the other) and made into a public address -- a chime before each line, a little room, the second "Operation
   completed." a touch lower than the first -- and the vent, the release and the seal synthesized for the palace.
   r26b: the server sends each game in the bucket within 40 m a cue (`crystal_palace:airlock:cue`: the clip, its
   length and volume, the door's bore and facing) the moment a sound starts, and the game plays it (`client/airlock.lua`,
   permission `audio.play`): the announcer as the station's PA (`Play2DSound`, no direction, full within 12 m of the
   door, fading to nothing at 40 m), the machine at the bore (`Play3DSound`, full within 4 m). With r26's sounds on
   the server's timeline the owner heard no announcer in the gangway between the ship's hatch and the door, only on
   the Sky Deck. Each game decodes the six clips ahead (allocated paused and silent, one at a time, then let go) when
   its player first comes within 60 m of the airlock, looks at each sound 0.4 s in and lets its handle go when it is
   done (the platform allows 16 a resource).
6. **Logged** as `[crystal_palace] airlock: ...`: the start line (the doors, the timings, the voice, who plays the
   sounds, the effect API), every ask and what came of it (`CYCLING ... it opens in 5.68 s`, `cycling already`, `open
   already -- nothing to cycle`, `REFUSED ... away (reach 4.0)`), each sound (r26b: `cue #12 pressure (...) to 3
   game(s) in bucket 77: player 1 (1.9 m), ...`), the jets, the open, the seal and where its clunk lands, the games'
   timings, a summary each minute when something happened; in each game's Open77 log the clips decoded ahead and every
   cue it played (`airlock: cue #12: D028 pressure (...) as the PA (2D) at volume 1.00, 1.9 m from the door on its
   back -- handle 3`, then `0.4 s in: playing, cached=true, ...` or the decoder's error).
7. **The corporations** (`generator/build26.py`) are on the three faces of the Grand Lift's shaft that face the deck:
   Arasaka's sign (`corporation_d_arasaka.mesh`, its emblem over its name, in its lit red look) over the GRAND LIFT
   portal on the south face, facing the round door; "ESA" over "EUROPEAN SPACE AGENCY" in the station's Konpeki
   letters (neon blue) on the east face, reading left to right for the deck's east half; Militech's emblem and name
   (the logo from the game's VR tutorial) on the north face. Each stands a few millimetres off its panel, clear of the
   portal's lintel, the shaft's roof collar and the deck's glass roof beams (the build and the world checks measure
   all three), with a light in front of it.
8. **The bulkheads sealed** (r26b, `generator/build26b.py`). r25's bulkhead round each Cynosure door stops at an
   octagon 1.12 m from the bore's centre (1.21 m at its corners), round a bore of 1.09 m: in NCWE Studio a ray from the
   gangway through that ring passed the wall and ended on the back of the door's frame, which the game does not draw.
   Both faces of both bulkheads now carry a collar of 24 plates (the Arasaka wall panel, 1.6 cm deep), each a
   15-degree sector's rectangle from 1.08 m to 1.32 m, alternate plates 2.0 and 2.8 cm proud of the wall so their
   overlaps never share a plane, and the deck's face the four slanted corners the gangway's had; no collision (the way
   through the bore is as it was). The build asserts, and the world checks recompute from the project's own
   transforms, that every point 1.09 to 1.30 m from the bore's centre is covered on both faces and that the bulkhead's
   whole face round the door is wall, corner or collar. In NCWE Studio 384 rays square to the wall through the ring
   (1.09 to 1.26 m from the bore's centre, all round, both sides of both doors) now end on the collar, 348 of them, or
   on the door's frame in front of it (the deck's side at 1.26 m); none passes the wall.

### The Sky Port's airlock doors

r27 (`crystal_palace_world` 1.0.25, `crystal_palace_lights` 1.0.2, `generator/build27.py`; `server/airlock.lua`,
`shared/config.lua`).

1. **The door** is Cynosure's airlock door, `ep1\quest\main_quests\q305\entities\q305_airlock_doors.ent` (a Door
   device that slides sideways), found in NCWE Studio in the little airlock chamber of Cynosure's Section 3 where V
   sees Songbird's memory. Its whole assembly there was taken with its relative transforms: the door walls on both
   faces (the techpanel wall with a door opening), the frames, the hoods, the air conditioners, the panels with their
   screens, the lamp, 27 screw panels, the CAUTION and warning decals, the ground vapour and the cold smoke from the
   air conditioners. Both Sky Port doors are built from it: D028 the Sky Deck's gate, its outer face in the deck's
   wall line and its chamber face to the gangway (turned 180 degrees), and D712 the ship's hatch 3 m short of the ship,
   its chamber face to the gangway too. The station list (`shared/station.lua`, build r27) has each door at its pivot,
   1.49 m wide and 2.57 m high, fitting `airlock`.
2. **The bulkhead**: the gangway is 8 m wide under a glass roof 3.6 m over its floor, so the walls are cut to 3.6 m,
   the hoods shortened and the outer face's air conditioners lowered 8.5 cm (the build asserts every top stays under
   3.53 m); four more walls run each face out to the glass, a cap stands at each glass side from face to face and one
   over the top. The world checks sample both faces every 2.5 cm from the floor to the roof and find a wall at each
   point but the doorway. Collision: the bulkhead either side, the jambs and over the door; the way through is clear.
   r25's round door, its octagonal bulkhead, r26b's collars, the airlock lights and the gangway's roof beam at the gate
   are gone (the build counts what it deletes).
3. **The crevices**, measured with rays in NCWE Studio (`r27.airlock.door` in the layout): the leaf is 1.37 m wide,
   its face 0.107 m off the door's plane; a 6 cm groove runs up each side of it, 0.715 m from the middle, its bottom
   0.073 m off the plane, from 0.25 to 2.25 m over the pivot (which stands 0.072 m over the floor); a recessed band runs
   over the leaf (2.42 m) and under it (0.09 m), 0.50 m either side of the middle, 0.053 m deep; the jambs stand
   0.745 m out. The same on both faces.
4. **The steam** (`server/airlock.lua`, config `airlock.steam`): each jet is placed in the door's own frame -- across,
   up from its floor, depth on its face -- and turned out of that face (the effect's +Z onto the direction): four up
   each groove, leaning 0.15 towards the leaf (the jambs stand right beside the grooves), three along each band, down
   over the leaf and up under it; 14 a face, 28 in all, dealt into six groups so that each group has jets on both
   faces. The seal's puff is the two bands on both faces (12). Cynosure's vapour (`d_freezer_vapour_side.effect`, two
   over its door's outer face) is put on both faces here, the front's turned half round the door, from the ask until
   the release is over. The machine's sounds play at the doorway's middle (1.25 m up).
5. **The strips and signs** (`crystal_palace_lights` 1.0.2): the four accent strips at the foot of each door sit on
   the face they face, the gangway's side strips stop 2 cm short of the bulkheads (the hatch's are split in two by
   it); the arrivals' Orbital Air signs are on the gate's chamber face.
6. **Logged**: the start line counts the jets (`28 jets: 16 up the sides, 6 over and 6 under the leaf, both faces; 4
   vapour`) and says the steam comes `out of the door's crevices`; each cycle `Cynosure's vapour over the doorway on
   both faces in bucket 77: 4 of 4`, `28 steam jet(s) fighting at the door's crevices`, the release's 28 and the
   seal's `puff from 12 jet(s) over and under the leaf`; the deploy prints the jets from the start line.
7. **In every game** (r27b, `crystal_palace` 0.19.1, `server/doors.lua`, `client/doors.lua`, config `doors.slow`). From
   the server owner: "the airlock doors need to sync with clients rn when 1 client open one it doesnt visually show for
   the other". In the owner's game on 2026-11-19 the door took 5.4 s to slide (not r27's guessed 3.0 s), stayed busy
   half way after a command twice (that game's next look read it open and skipped the server's next change), and the
   hatch, an ordinary station door, was shut by the server 5 s after it opened -- before it had finished opening -- and
   the game's hello reached a server that did not know its bucket yet, so its snapshot held none of the open doors.
   The two Sky Port doors are now *slow doors*: every change has a revision; the server tells it again 3, 7 and 12 s
   on to each game within 80 m that has not shown it yet (a game that missed the message, or whose door did not move);
   each game shows every change of a slow door whatever its last look said, sees a door that never started moving 1.5
   s after its command and shows it again, tells a door still not at rest that way 4 s past its opening time again
   (up to three times), and tells the server when it came to rest that way, or why not
   (`crystal_palace:doors:shown`). The server logs every game's answer and, 16 s after each change, one line:
   `doors: D028 sky deck gate open (rev 3), 16 s on: shown in 2 of 2 game(s) (player 1: open in 5.6 s; player 2:
   open in 7.1 s, told again 1 time(s) by itself); NOT shown in 0; no word from 0`. A game's hello that comes before
   its bucket is known gets the doors when it is. The hatch stays open 12 s (or what the games measured and 4 s) once
   its doorway is clear, and a game's report against the server's change of a slow door settles 8 s. Tested end to
   end with the real server and client scripts and three games on one clock with those faults
   (`tests/doors_e2e.py`); each fix taken away in turn makes it fail.

### The round Sky Deck and its checkpoints

r28 (`crystal_palace_skyport` 1.0.0, `crystal_palace_world` 1.0.26, `crystal_palace_lights` 1.0.3,
`generator/build28.py`; `server/scanners.lua`, `client/scanners.lua`, `server/monitor.lua`, `server/shuttle.lua`,
`server/spawn.lua`, `shared/config.lua`).

1. **The circle.** The deck's square walls, columns, roof beams, benches and edge lights go (the station's project);
   the square's floor and glass roof stay. The wall is a circle of r 33 about the station's axis (60 chords from 3
   degrees, the gates' spans left open, 54 glass-wall pieces of 1.95 m and up); between the square and the circle the
   floor is laid in strips no more than 0.30 m off the circle (298 of them, with their undersides and collision) and the
   roof over them is clear glass without frames (the Arasaka glass module's frames read as a pergola over strips that
   narrow). Every 0.25 m inside the circle is floored (checked as built).
2. **The docks.** Dock 1's gate (its airlock door, bulkhead, header and signs) moves 11 m out to the circle; its
   gangway is rebuilt (19 m, gate to ship) in the Sky Port's project, and everything of dock 1 -- the ship with its cuts,
   the cabin and its 44 seats, both airlock doors with Cynosure's dressing, the gangway, the checkpoint, the desk, the
   strips, the signs and lights, 437 objects -- is turned 120 and 240 degrees about the axis for docks 2 and 3 (their
   doors D713/D714 and D715/D716, their sectors SHB/T3B and SHC/T3C, oriented boxes). The ships stand clear of the
   station: rays in NCWE Studio down every cabin and gangway, and the same profile under each ship as under dock 1's.
3. **The checkpoint** (dock 1's frame: u out from the axis along the dock, w across it): three
   `arasaka_security_gate_a` frames (bottom and top) at u 26.6, w -2.95 / 0 / 2.95, their openings 1.1 m wide; two
   lockers in each gap between them; queue posts with ropes from the gates to u 32 (the lanes); red hatching at the
   outer gates; a dark floor; glass walls along w +-4 from the gate to u 25.6 (the gangway's glass carried in); the sign
   band over the gates -- two boards 0.24 m apart, closed under and at the ends, SECURITY on the arrivals' face and
   ARRIVALS / DOCK n on the deck's, each in Orbitron letters set by their widths -- with two cameras; and the staff desk
   (Arasaka's marble reception counter) at u 21..24, w 6.2..7.0, its front to the lanes, the staff's place behind it at
   w 7.75. The layout (`world/crystal_palace.layout.json` r28) carries each dock's gates, its checkpoint's frame and its
   desk: `shared/station.lua`'s `skyport`.
4. **Scanning** (`server/scanners.lua`). Every 150 ms the server compares each player's position with the last: a step
   that crosses a checkpoint's gate plane from the gangway's side, within a gate's opening (and 15 cm of slack), on the
   deck's floor, is a scan -- one per player and checkpoint per 20 s; a step longer than 8 m is a teleport, not a walk;
   a crossing between gates is logged, not scanned; a walk out is counted. A scan: the gate's scan light (the prologue's
   Arasaka security gate scan, `base\fx\quest\q000\q000_sec_gate_scan.effect`, Open77.effects for 2.5 s, turned with the
   gate; `/cp_scanners effect` tries another), the cue to every game within 28 m (`client/scanners.lua` plays
   `audio/checkpoint_scan.mp3` at the gate with Web Audio on the palace's page, full within 3 m: a sweep and a two-note
   chime, synthesized by `generator/sounds/make_scan_sound.py`), the readout, a log line, and the scan kept (40) for the
   desks and the monitor.
5. **The desks** (`server/monitor.lua`). The staff's place behind each checkpoint desk (2.6 m) is a desk of the live
   staff monitor like the dome's operator desks: staff there get the panel, which now lists the checkpoints' six latest
   scans (time, name, dock and gate, CLEAR) over the sectors.
6. **Three shuttles, the spawn** (`server/shuttle.lua`, `server/spawn.lua`). Each dock's cabin and seats are dock 1's
   turned with the dock (132 seats); a flight down boards the cabin of the dock nearest the player, flights up take the
   docks in turn (the next with a free seat); aboard is any cabin's sector. The join spawn's point turned with each dock
   gives three spots, which joiners take in turn (`config.spawn.docks`).

### The palace's CCTV

r28b (`server/cctv.lua`, `server/monitor.lua`, `client/monitor.lua`, `ui/monitor.rml`, `shared/config.lua`'s `cctv`;
`crystal_palace_world` 1.0.27, `generator/build28b.py`).

1. **The cameras.** 16, one per area: the three checkpoints (the camera on each checkpoint's sign band, r28), the Sky
   Deck (on a column of its round wall), the Galleria, the Palace Cinema, the Sky Garden, the West and East Casinos, the
   Sky Lounge, the Terrarium, the Snow Realm, the Arms Market, the Food Hall, the Grand Hotel's lobby and the pool deck
   with the Sky Bar. Each is Arasaka's indoor corpo security camera on a wall or a column (13 new ones in the station's
   world package), turned to look down into its area. The layout (`world/crystal_palace.layout.json` r28b) carries each
   lens's pose -- 0.65 m ahead of the camera's body and 0.25 m under its bracket, so the camera never films itself -- and
   `shared/station.lua`'s `cctv.cameras` its position, yaw, pitch and field of view (70 to 72 degrees). Every view was
   looked at in NCWE Studio from its lens (open space before it, no wall, glass or plant across it).
2. **The screens.** Six screens in the middle of the monitoring office's video wall (its fourth row, where the
   penthouse cameras PH13..PH18 were), labelled CCTV 1..6 with LIVE under each, numbered the wall's way (from the right,
   as the rest of it). `cctv.screens`: each screen's middle, its normal into the room and its size (1.12 x 0.63 m).
3. **The feeds.** Open77's remote camera service (`open77_remote_camera`, a system resource that comes with the server;
   experimental in Open77) makes each camera a render camera (key `cp_CAM01`.., in the palace's bucket) and lays a
   frameless display over each wall screen, 2 cm in front of it, showing one camera at 640 x 360. The watcher's own game
   draws it, without taking the player's view; a game draws at most eight such cameras at once.
4. **Who sees them.** Staff (`cctv.permissions`) in the Head Admin Dome (`cctv.sectors`): every second the server looks
   at who is in the dome; a staff member who walks in is granted every camera and the service presents the six screens
   to their game (within 30 m); the grants are taken back when they walk out, drop or lose the permission. Nobody else's
   game draws anything: a remote camera costs a game a render of the scene, and only the watchers pay it.
5. **The cycle and the pins.** While anyone watches, one screen moves on every 10 s to the next camera not on the wall,
   so each screen changes every minute and each of the 16 cameras is up for a minute and off the wall for 100 s; with
   nobody watching the wall holds still. `/cp_cctv pin <camera> [screen]` keeps a camera on
   a screen (the cycle skips it; a camera on another screen swaps places) until `/cp_cctv unpin [screen | all]`. The live
   staff monitor (`/cp_monitor`, the operator desks) lists the wall: each screen's camera.
6. **The service coming and going.** Without the service (not in `resources.load`, or stopped) the CCTV logs why and
   tries again every 15 s; when the service starts or restarts, the cameras and screens are made again and the staff in
   the dome granted again. The deploy kit looks for the service before it changes anything: running, it is left as it
   is; on the server but neither running nor in `resources.load`, the kit lists it (and puts everything back if it does
   not start; an undo takes it out again); excluded by an `!open77_remote_camera` rule, listed but not running, or not on
   the server at all, it is left alone with a WARNING (the screens stay dark; nothing else depends on them).
7. **The log.** `cctv:` lines: the start line (the cameras, the screens, the service's state), the set-up (made or
   refused, and why), every watcher granted and taken back with the reason and how long they watched, every pin and
   move, and once a minute while anyone watches the wall and each watcher's screens as their game reports them (drawn,
   pending, or why not).
8. **The loop breaker** (r28b.1, 0.21.1). A game that cannot draw a remote camera -- an Open77 client whose remote
   camera renderer is off says `Remote Camera secondary-view renderer disabled` in its log when it starts -- has each
   screen's binding removed the moment it is made, and the camera service (0.3.0) presents it again at once: the game
   answers "lost", is presented again, answers again, six screens at a time, as fast as the network carries it, and the
   server drops it for flooding (`network_event_rate_limit`) a few seconds after it walked into the dome. That is what
   dropped the owner the day r28b went in. The service's answers from each game (`open77:remoteCamera:present-result`
   and `present-lost`) reach every resource that listens for them; `server/cctv.lua` counts them per game, and a game
   that sends more than `cctv.loopMax` (24) within `cctv.loopWindowMs` (1 s) while it holds the CCTV's grants has them
   taken back at once, which ends the loop. It is not granted again until it rejoins (or `/cp_cctv clear <id>`), its
   player is told why, and the log says `cctv: LOOP BROKEN for player N (...)` with the counts and the reasons the game
   gave. A working game sends six answers as it walks in and one each time a screen moves on.
9. **The CCTV view** (r28b.2, 0.22.0; `server/cctv_view.lua`, `client/cctv.lua`, `ui/cctv.rml`). The wall's feeds need
   the watcher's Open77 client to make a second render of the scene, and a client whose renderer is off cannot (an
   Open77 client whose renderer hooks know Cyberpunk 2.31 only, on the game's 2.50, logs `Remote Camera secondary-view
   renderer disabled: Cyberpunk 2.31 signature mismatch`). The CCTV view needs none: the player's own view goes to the
   camera's lens with Open77's scripted camera (`camera.script`), so every game sees the cameras, live.
   - **Watching.** In the monitoring office the CCTV screens carry a prompt, "Watch the CCTV" (E). E (or
     `/cp_cctv watch [camera]`) opens the view on the camera watched last (CAM01 the first time); LEFT / RIGHT go to
     the previous / next camera, E or BACKSPACE leaves (all four rebindable: Pause -> Settings -> Key bindings). The
     overlay (`ui/cctv.rml`, NativeUI) shows the camera, its area, REC, a running clock and the keys; the player's own
     avatar is off their screen meanwhile (`players.local.visibility`) and the area-name banner holds still. Staff in
     the dome (`cctv.permissions` in `cctv.sectors`); operators (`command.cp_cctv`) from anywhere.
   - **The body.** Open77 renders what is streamed round the player's body, not the lens, and refuses a scripted camera
     more than 250 m from it. A camera within `cctv.view.localM` (150 m) of where the player stands -- from the dome,
     the Sky Port's four -- is watched from there, the body held still (`players.life.freeze`). For a further one the
     body goes to that camera's body spot (`shared/station.lua`'s `cctv.cameras[n].body`; `generator/cctv_bodies.py`
     finds them in the finished world: on the floor by the camera, room for a standing body, out of its picture, in
     its own area, clear of doors, Brendan, the lifts' landings and the checkpoints): hidden from every other game
     (`players.life.visibility`, its nameplate too), non-solid (`players.life.ghost`), out of proximity voice
     (`voice.manage`; radios keep working) and held still. Leaving brings it back where it stood (the platform's
     teleport, faded) and gives back visibility, solidity and proximity voice as they were. The guards and the hotel
     leave a body the view put by a camera alone.
   - **Every end.** The game says it shows each camera (or why not: the scripted camera refused, the platform took it,
     another resource holds the view); a camera the game cannot show, a view taken from it, a game that does not
     answer within 10 s, a move that does not land, an hour, a drop or the palace stopping ends the view, the body
     brought back. Open77 itself gives a body back its visibility, solidity and movement on a death, a drop or this
     resource stopping.
   - **The log.** `cctv view:` lines: the start line (cameras, body spots, the local radius), every start and refusal
     with its reason, every camera shown (from where the player stands or with the body at its spot), every move of
     the body (from where to where, how long), every end with its reason, how long it lasted and how many cameras;
     `/cp_cctv status` adds the view's counts. In the game's Open77 log `cctv:` lines: the start line (the camera API,
     the overlay, the keys), each camera shown with how far the body is from the lens, every refusal and loss.

### The table games

`crystal_palace_games` (r21, 1.0.0) is a resource of its own, sent to the players' games (client scripts, no
dependency) next to `crystal_palace`.

1. **The tables** are generated with the world: `generator/build21_games.py` writes every table into the layout and
   `generator/gen_games_lua.py` writes `shared/tables.lua` from it -- each table's place and turn, its game, its limits
   and tier, its seats (where a player sits or stands and which way they face) and where things go on its felt (the
   bet circles, the hands, the dealer's row, the shoe, roulette's cells, craps' boxes, the poker seats' cards and
   stacks, the pot), measured in NCWE Studio from straight-down shots of each table model -- and the 20 cashier's
   windows.
2. **The server is the dealer.** A table someone sits at or walks up to gets its own round thread on the server
   (`server/blackjack.lua`, `poker.lua`, `roulette.lua`, `craps.lua`, `baccarat.lua`, with the rules in
   `shared/rules.lua`): it shuffles real decks (Fisher-Yates), deals, runs the bets and the turns with their clocks,
   draws the roulette number and the dice, and settles. A player's game only asks (`cp_games:sit`, `cp_games:act` with
   a bet or a decision, `cp_games:leave`, `cp_games:cashier`), at most 15 times a second (with a short burst); the
   server checks each ask against its own state -- that the player sits at that table and stands within 4 m of the
   seat, that it is their turn, the table's limits, their chips -- and answers a refusal with the reason. It sends each table's state to its
   players and to the games within 22 m that follow it (a poker player's hole cards only to that player, the dealer's
   hole card only once it is turned), at most ten times a second while something changes.
3. **The chips.** A bet moves chips from the wallet onto the table (held there by the server); the settlement pays
   back from them or the house keeps them. Every move is logged with its reason and the balance after it, and the
   books always balance: the wallets, plus the chips on the tables, plus what the house won, make every chip handed
   out. Getting up, leaving the server, `/cp_tables reset` and a server stop give back what is still on the table.
   The wallets are kept in the resource's own store (`Open77.kvp`, in `data/`), one record per player account.
4. **The player's game** (`client/main.lua`, `client/camera.lua`, `client/props.lua`) shows the prompt at a free seat
   and at the cashier's windows (**E**, a key mapping), sits the player down (the server starts the posture:
   `Open77.animations.playAt` with the chair, bar-stool or standing profile at the seat), holds them still while
   seated (no walking, weapons or quick items), puts the table camera up (`Open77.camera`: the seat, the table, the
   dealer, wide and free views, blended into each other) and draws the play on the felt with local props
   (`Open77.props`: at most 230 of the resource's 256 at once, the player's own table first, then the nearest): the
   cards dealt out of the shoe, the chips on their spots, the dealer button, the roulette wheel turning and the ball
   dropping into the drawn pocket, the dice thrown down the craps table. r45: the HTML page with its buttons is gone. The player
   plays on the table itself (`client/felt.lua`: the pointer through the camera onto the felt, the chips, the plates, the cue;
   `client/reels.lua`: the slot machines' reels; `shared/rails.lua`: where at every seat the plates and the chips lie and where the
   eye is, worked out by `generator/rails45.py`); the few words and numbers are NativeUI (`ui/table.rml`).
5. **Logged** as `[crystal_palace_games] ...`: in the server log every sit and stand (with the posture), every bet,
   decision and refusal, every deal and settlement with the cards, every chip move with the balance, the cashier, the
   commands, and a summary of the house every 5 minutes (`summary: 3 table(s) open, 5 player(s) seated, ...; staked
   ..., paid back ... (house +...)`); in each game's Open77 log what that game showed and asked, and why.

### NCART (r29)

From the server owner: "NCART rail with full trains and a working rail system, hidden in empty spots, with hidden
entrances", then "connect the levels", "real staircase down with real doors" and "make the track go underneath the
walkway inbetween levels". The world's part is its own NCWE package, `crystal_palace_ncart`
(`generator/build29_ncart*.py`); the running part is `crystal_palace`'s `shared/ncart.lua`, `server/ncart.lua`,
`client/ncart.lua` and `ui/ncart.rml`.

1. **Four lines, 24 stations**, each a closed loop round the palace's axis in a void under a floor: the Palace Line
   under the Galleria Casino (6 stations), the Ring Line under the casino ring (7), the Resort Line under the resort
   ring (6) and the Penthouse Line under the penthouses (5). A station is a metro kit platform 60 m long with its
   ceiling, benches, timetables, the city's route map, a vending machine, its name over the track in lit letters and
   the tunnel's mouths at both ends; the tunnels between stations are dark.
2. **The trains** run on the server's clock (`server/clock.lua` answers each game's question for it): every line's
   trains (two of the city's NCART units coupled) go round at 20 m/s, stop 20 s at every station and keep an even
   spacing (`shared/ncart.lua` is the timetable, the same on both sides). A game draws only the trains near its
   player (props, lights on, no collision).
3. **Riding**: on a platform while a train stands there, **E** (or `/ncart <station>`) opens the station picker
   (`ui/ncart.rml`, NativeUI); the player sits in a car -- a hidden car in its own dark tunnel inside the Palace
   Line's loop, the shuttle's method -- for the train's real time between the two stations times 0.5 (20 to 110 s),
   then stands up on the destination's platform. A ride to another line goes by **the train elevator**: the four
   lines' spurs run under the south walkways to a lift shaft by the core, which takes the train from line to line.
4. **The entrances** (24, a real staircase and a real door each, doors D717..D740 in the palace's door list): the
   ring lines' stairs run straight out from the platform to a booth against the ring's outer wall; the casino's to a
   booth against the casino's glass; Grand Hotel East and West come up in halls at the wings' far ends; **the
   Penthouse Line's** (r29b) rise in a shaft at the platform's end -- ten flights in two lanes either side of a
   spine wall, behind the hub's inner wall -- into a penthouse unit that is now the station's hall (units 3, 12, 21,
   30 and 37: the unit's real front door on the promenade, NCART's signs inside and out, a lounge and an office in
   glass, benches facing the stars, a map board). The door at the foot of every staircase opens onto the platform,
   the turnstiles in front of it, EXIT over it.
5. **Logged** as `[crystal_palace] ncart: ...`: the server's start line (`ncart: 0.24.0: 4 lines, 24 stations, ...;
   the train elevator joins 4 lines`), every ride (who, from, to, how long, the train), every refusal and why; each
   game's own lines in its Open77 log (the trains it drew, the prompt, the picker, the ride). `/cp_ncart` (server) and
   `/cp_ncart_client` (a game) print the state. Settings: `config.ncart`.

### The palace map (r29)

One picture a level (8 levels; r30: 9, with the opera's; drawn from the build's layout by `generator/gen_maps.py`: every sector with its name,
the walkways and bridges, the lifts, NCART's entrances in their line's colour, the map boards), in
`ui/maps/*.png` and `docs/MAP.md`. 27 map boards stand round the palace (two in every walkway and bridge, two on the
Sky Deck, one in each Penthouse Line hall; r30: 29, two on the Opera bridge): in front of one a prompt says **Palace map - E**; **E** opens the map
(`ui/map.rml`, NativeUI) at the player's level with a marker where they stand; UP/DOWN or a click shows another
level, ESC (or E) closes it, walking away closes it. `/palacemap` opens it anywhere on the station. Logged as
`[crystal_palace] map: ...`; `/cp_map` prints the state. r36: the pictures are 3D -- each level seen from the south,
looking north and down, its floors with their walls, the walkways at their heights, the lifts' shafts, NCART's pins,
and the marker stands where the player is, a walkway 13 m up included ([how](#the-owners-r36-list-r36)).

### Christmas on the Sky Deck (r29)

From the server owner: "a big detailed christmas tree with lights, presents and a moving red train", then "giant
candy canes and nutcrackers" and "make the sky deck look more like christmas". A package of its own,
`crystal_palace_xmas` (`generator/build29_xmas.py`, the models in `generator/models/m_xmas.py` and `m_xmas2.py`):
an 18 m tree on a round dais on the Sky Deck's east floor, presents under it, a brass fence, a toy station and a
snowy tunnel on the track; giant candy canes, nutcrackers and presents round it, baubles hanging from the dome,
snow falling under it and coloured lights round its wall. **The train** (a red 4-4-0, its tender, a gondola full of
presents, a lit coach and a caboose; r29b: rebuilt in detail -- spoked wheels, trucks, rods, a real cab, railings,
wreaths) and **four light strands** (red, green, blue, gold) are each game's props (`client/xmas.lua`): the train
goes round at 1.15 m/s on the server's clock (every game sees it at the same place), the strands switch in
patterns. Logged as `[crystal_palace] xmas: ...`; `/cp_xmas` prints the state.

### Pool (r29)

Seven pool tables in the chill areas (P01..P07: the Sky Lounge, the nightclub, Cloud Nine and the Private Salon's
VIP table), with brass lamps and cue stands, played as 8-ball through `crystal_palace_games` (1.2.0): the server
simulates every shot (`shared/pool.lua`: the balls, the cushions, the pockets, spin) and runs the rules
(`server/pool.lua`: the break, turns, fouls, ball in hand, practice), the players' games replay it on the felt. r45: the cue is in your
hand, drawn back and let go with the mouse ([how](#r45-the-rocket-seen-from-night-city-your-hand-on-the-tables-vantaos-the-citys-billboards-a-walking-map-r45)).

### The Holo Opera House (r30)

From the server owner: "a area where a giant richard knight size hologram can walk/dance around comfortably that is
like a theater area with giant rowes and levels and balconys for seating like you would see in the old days" and
"the hologram is 30m tall i think"; then "the outside of the opera house needs to be hidden ... blends in with the
rest of the palace", "maybe move it closer to the elevator core" and "the entrance to the opera house isnt enclosed
fix remember we are in space". A package of its own, `crystal_palace_theater` (`generator/build30_theater.py`, the
models in `generator/models/m_theater.py`, every size in `th_geom.py`); the bridge, the lift's stop and the sectors
are the palace's.

1. **Where**: north of the core, in the hollow over the Penthouse bridges (the cone under the Casino Ring above). The
   North Lift's new first stop, **Holo Opera House** (14950), opens onto **the Opera bridge**: an 11 m glass tube
   through the slot in the stem's waist, 56.6 m north to the house's door, sealed against its hull (sector `OB`).
2. **The house** (sector `OH`): a marble foyer with gilded pilasters, three chandeliers, two bars and four lounges; two
   stair towers to every tier; a round hall (42 m) under a painted dome with a great chandelier; **9,227 seats** --
   5,011 in the stalls on a cone falling 4 m to the stage, 4,128 in four horseshoe balcony tiers, 88 in eight boxes
   by the stage.
3. **The stage**: a gilded proscenium 54 m wide and 40 m high, the stage 34.5 m deep to a starfield cyclorama, the
   house curtain tied back. **The hologram's spot** is the layout point `opera_stage` (the acting area's middle,
   facing the hall): 40 m clear over it, nothing solid over the whole stage (the world checks probe 9,180 points).
4. **Outside**: a hull of the station's own kind (light-grey plating, dark ribs, light-blue window bands as the
   rings', a dark underside with a strip of light as the core's spool), braced to the ring by trusses: where it shows,
   it looks like the rest of the station.
5. The North Lift's shaft is now 501 m tall: it has two points like the Grand Lift -- it rests at the Sky Deck end,
   and a player on the Opera bridge or in the foyer pulls it 78 m down to the opera end (r30c: the Grand Lift and the
   West Lift, side by side with it, are no longer held at their cinema ends by the opera's crowd). The palace map has
   the opera's level (9 levels) and two boards on the bridge (29 boards); the dome's video wall shows the opera house
   on ring U's unbuilt stretch's screen (`OH`, the bridge sharing it).

### NCART: riding in the real train (r30)

From the server owner: "Ride in the real train" and "Full tracks and tunnels". `config.ncart.ride = "train"` (the
default; `"car"` is r29's hidden car):

1. A rider rides **in the train itself** -- its last car, every station on the way, the train's real time. The
   player's game puts its view in its own copy of the car's interior (a scripted camera), with the stops on the screen
   ("Calling at ..."); **V** changes the view (a seat, the aisle, the front window, outside behind the car) and
   **E** twice skips to the destination.
2. To another line, the car runs up its line's spur, through the train elevator and down the other spur, and the
   rider changes into the next train there -- a cut under a fade.
3. The server keeps the rider's body with the car: hidden from the other games, non-solid, held, moved every 2 s to
   where the car will be (the world streams round the body; Open77 keeps a scripted camera within 250 m of it) onto
   **the ride floor**, a thin floor now under every track, spur and bay (823 boxes in NCART's package, 1.0.1;
   r30c: the spurs' pieces pitched with the deck). The world checks ride every station to every other, every 2 s,
   and find that floor under the body each time with room over it.
4. At the destination the body is set down on the platform (faded), seen, solid and free; the view comes back. A game
   that cannot take the view (no scripted camera, or no answer in 6 s) rides in the hidden car as before.
   r30.1: the end in this order -- the server waits for a move in flight, makes the body seen and solid (still held),
   tells the game (`crystal_palace:ncart:release`: black for 2.6 s, the view cut out of the car under it), waits
   `config.ncart.releaseMs` (800), moves the body to the platform with its landing watched however short the move,
   and lets it go once it stands. The body's moves go 1 cm over the floor and stop while the car stands (a station,
   the bay); a new part of the ride (the bay, the lift) always moves it. No screen effects in the train, and the
   hidden car's sway is off by default (`config.ncart.fx = false`; `true` brings it back in the hidden car only).
5. Logged as `[crystal_palace] ncart: ride #n ...` (the mode, the view, every change, the skips, the fallbacks, the
   body's moves that failed; r30.1: the moves the standing car did not need); `/cp_ncart` prints the counts. r30.1: the
   game logs `ride #n: the view over the last 10 s: ... off the set place by at most X m (in height Y m); N jump(s) over
   0.5 m (M right after the body moved, K body move(s)); the largest frame step S m`, and the same over the whole ride
   at its end -- a wobble or a jump in the train shows there in numbers.

### NCART: smooth rides, doors, screens, sounds and seats (r31)

1. **The body moved by the rider's game** (`config.ncart.body = "client"`, the default). When the server starts a ride
   in the train, the rider's game moves its own body onto the car's floor every frame the car moves
   (`Open77.travel.teleport`; never while it stands, so the game can bring new things in) and puts the view on the
   body (`Open77.camera`, attached), at the rider's seat; the mouse does not turn the body meanwhile. The game measures
   which move the game drew each frame (`Open77.camera.view`) and puts the car's props by that move. Three refused
   moves in a row, or the server's word, and the server moves the body every 2 s as in r30.1. The server watches the
   body every second: 40 m from the car three times in a row (`watchM`, `watchMisses`) and it takes over. Fall damage
   is off from the start of a ride to its landing; the guards, the hotel and the left-behind watch leave a riding body
   alone. `body = "server"`: r30.1's way.
2. **The train elevator**: the car keeps its heading in the lift and runs tail first down the other spur (no
   turntable). The lift table -- a deck and its own track -- waits in the bay, carries the car across and up or down,
   and stays in the bay it arrives at; the bays have no track of their own. The station's hull is cut out of every
   spur's tube, every bay and the shaft (world 1.0.31: 36 cut boxes; r32, world 1.0.32: 35, along the Ring and Resort
   spurs' later climb).
3. **The doors, on the server's word**: every 200 ms (`config.ncart.doorsMs`) the server reads each station's doors
   from the timetable on its own clock -- open a second after a train stops, closing 4 s before it leaves, closed as it
   leaves -- and sends every change to every game at once (`crystal_palace:ncart:doors`: the station, the train, the
   state, the moment it leaves). A game that starts asks for them all. The platform's prompt, the stop list and the
   doors follow the server's word; until it has spoken about a station, the timetable on the server's clock.
4. **The platform screen doors**: glass along every platform's edge, 2.2 m high, 0.5 m in from the edge (0.37 m from a
   train), with a doorway where each passenger door of a standing train is (two a car); its collision runs the whole
   length, floor to 4.6 m (a train is boarded with E). Each game slides the two glass leaves in each doorway open over
   1.2 s when the doors open and shut when they close, timed from the moment the server says the train leaves -- every
   game together.
5. **The stairs**: the ring stations' staircases (11 radial, 2 halls) end in a landing and a last flight turned along
   the platform, the turnstiles at its foot; nothing faces the track any more.
6. **The boards and the car's screens**: the timetables are now the device's own body and screen (off) in the world
   package; each game puts a panel over the near station's boards and draws its page on it (`Open77.screens` and the
   NativeUI page `ui/ncart_board.rml`): the line, NEXT TRAIN with the countdown (NOW when it stands), the doors (DOORS
   OPEN and the seconds left, DOORS CLOSING), the one after. In the train, the car's own screens show NEXT STOP (or
   YOUR STOP, CHANGING TO), the time to it and the route (`ui/ncart_car.rml`). A game without `Open77.screens`: the
   boards stay off. (r42: the boards are things with rolling numerals now, in every game: `client/ncart_board.lua`, [r42](#r42-the-rocket-ride-ncart-smooth-end-to-end-the-boards-tell-the-time-doorways-clear-r42), 4.)
7. **Sounds**: the game's own NCART sounds, read from the installed game's 2.x metro files: each train near the player
   runs with `v_metro_default_traffic_01_start` (stopped with `_stop` when it stands), on a small prop moving with it;
   the doors `dev_elevator_01_doors_open` / `_close` on the standing train; inside the car `v_metro_ue_int_enter`,
   `_speed_up` at each departure, `_slow_down` before each stop, `_exit` at the end; the stop list `ui_metro_open`,
   `_browse`, `_select_destination_and_close`, `_close`. `config.ncart.soundEvents` can rename any of them;
   `sounds = false` turns them off.
8. **Seats**: each car has `seats.perSide` (14) seats a side -- 28 a car, 56 a train of two. A ride takes one when it
   starts: on the one line in the last car, then the car ahead; by the train elevator the last car only, and one in
   the train it changes into. A train with no seat free is refused ("this train is full -- wait for the next one (in
   N s)"). The seats go back when the ride ends. The view sits in the rider's seat, turned to the aisle.
9. Logged as `[crystal_palace] ncart: ...` (the server: each ride's seat, the body's mover and the watch, the doors'
   first change and a summary every 10 minutes; `/cp_ncart` prints the seats and the doors) and `[crystal_palace]
   ncart fx: ...` (the game: the doors heard and how late, the platform doors' leaves, the boards, the car's screens,
   every sound; `/cp_ncart_fx`). The ride's measures every 10 s: the body's moves, the drawn view against the car, the
   game's drawn move.

### NCART smooth at a low frame rate, boards never black, glass to the ceiling (r34)

From the server owner (2026-12-01, after riding r32 on a laptop at 5 to 8 frames a second): "the glass barrier needs to
cover the carts fully wrapping around them also the ncart tv is now showing a black page also when riding in cart it
still is shaking around on this laptop on low fps optimize it so it stays smooth on low fps".

1. **What the ride's log said** (the game's Open77 log, 10 s measures of ride #1, Casino West to Penthouses East): in
   the seat and aisle views the drawn view stayed on the car (at most 0.01 m off, the game drawing each frame's own move
   of the body) -- the car itself did not shake against the view there. What did: up the train elevator's spurs the car
   turned in steps of 5.8 degrees (the spur's path is a polyline, and the car took each piece's heading: a jerk every
   4 m, every frame or two at 5 fps); in the front window view on the Penthouse Line the view was up to 1.14 m off the
   car in 9 or 10 frames of every 10 s (the view's place on the body moved every frame on the curves, towards the first
   car's nose, and the game took that move a frame late). The frame rate itself: 5 to 8 frames a second while the car
   moved in the palace, 50 to 60 while it waited in the bay under it -- the palace's own scene, not the ride's work.
2. **The spurs** (`shared/ncart.lua`): the car's heading on a spur is the chord between two points 3 m either side of
   it (as a car's bogies), and from the turnout the line's heading turns into the spur's over its first 6 m: at most
   about a degree a frame at 60 fps, the turnout itself seamless (0.02 to 0.07 degrees). Every ride between the lines
   checked every 0.02 s.
3. **The front window** (`client/ncart.lua`, `viewCar`): the body goes into the train's first car for this view, so
   the view's place on the body (its nose) never changes while the train runs -- a change of view moves the body once.
   Every other view: the rider's own car, as before.
4. **A frame off the car**: one the game draws a metre or more off where the car is is logged at once, up to six a
   ride: `ride #N: a frame 1.50 m off the car (1 of at most 6 said): 56.9 s into the ride, leg 1 (line), view a seat,
   this frame 16 ms, the view's step 1.50 m; the view at ..., the body asked at ... turned ...`. The cut into the car at
   the start and back in after the view was taken are no longer counted as shakes.
5. **The boards** (`client/ncart_fx.lua`): r31 put each game's countdown on a panel over the station's board and never
   looked again; a world screen whose picture never comes is black, and the station's own board under it was "off"
   (black) too. Now each screen is watched from the moment it goes on a panel (`Open77.screens.list`: its state and the
   pictures written into it): live with pictures -- it stays (`the station boards' screen is live: the NativeUI document
   draws on it`); live but no picture from the NativeUI page within 5 s -- the same board as a web page
   (`web/ncart_screen.html`, WebUI) is put on instead, once; never live within 15 s on panels (added up from station to
   station, so a ride passing them counts too) -- every panel goes and this game puts up no more screens until the
   resource restarts (`... never live in 15 s (state waiting_texture, ...) -- the screens are off on this game`). The
   station boards in the world package are the game's own NCART timetable devices again (their own countdown), so a
   game whose screens never draw shows those, never black. The car's screens are watched the same way and are not put
   up once the screens are off. `/cp_ncart_fx` prints each screen's verdict. (r42: only the car's screens are left to this;
   the stations' boards need none.)
6. **The glass** (`generator/build31_ncart_psd.py`): the platform screen runs from the platform's floor to the station's
   ceiling (5.7 m; r31: 2.2 m) between the doorways and over them a glass transom from 2.12 m to the ceiling; its
   collision to the ceiling. The station's end walls close it round at both ends. 96 transoms at 24 stations.
7. **Checked**: `tests/ncart_ride31_client_test.lua` -- up the spur the body turns at most a degree a frame (r32's
   code: 5.91 degrees), in the front window the body rides in the first car (within 0.17 m of its middle) and the
   view's place on it never moves while the train runs, with a game that takes the view's moves a frame late (r32's
   code: 293 new places in 10 s), a glitch frame told; `tests/ncart_fx_client_test.lua` in four games: one whose
   screens draw, one whose NativeUI page draws nothing (the web page takes over, the boards' countdown goes to it), one
   whose screens never go live (the panels go after 15 s on panels in all, never back, no car screens), one without
   screens; the world checks -- the glass floor to ceiling and the transoms at every doorway, the collision to the
   ceiling, one NCART timetable device a board (53); in NCWE Studio the glass from the track side, floor to ceiling.

### NCART paced, the dome's clouds, candy canes and bows (r35)

From the server owner (2026-12-01, after r34 on the laptop): "still isnt looking right at lower fps it is like
stuttering fix also add the cloud nine roof clouds to the skydeck glass dome roof at the top in the circle fix the
candy cains having pixelated stripes around it also fix the bowties not looking like bowties on the candy canes and
presents".

1. **What the ride's log said** (r34's measures, the owner's laptop): the drawn view stayed on the car (at most 0.01 m
   off) -- no shake left between the view and the car. The stutter was the frames themselves: 4 to 12 a second in the
   palace, and uneven -- 80 ms, then 300, then 80 -- so the car, put where the clock says each frame, jumped 1.5 m, then
   5 m, then 1.5 m. On top of that every train coming into view was spawned (several props each) and every one going
   out removed, and the platform doors' leaves and the trains' sound emitters the same at every station the car passed;
   in the same log the platform effects' step failed every frame (`attempt to index a nil value (global 'os')`: the
   board's clock read `os.date`, which the game's Lua does not have) and the trains' sound emitters were refused
   (`invalid_argument`: their scale 0.002, under Open77's 0.01).
2. **The ride's time, paced** (`client/ncart.lua`, `paceT`): the ride moves on each frame by the frames' smoothed length
   (about the last five frames') and is pulled toward the server's clock by a share of the gap (12%, up to 35% as the
   gap nears 0.4 s, so a sudden drop in the frame rate is caught up in a few frames, never with a jump); beyond 0.8 s
   off -- a long hitch, the game minimised -- it jumps to the clock (counted). The body, the view, the car's interior,
   the trains and the platforms all take the paced time. Every 10 s and at the end the log says how even the steps were:
   `ride #N: the car's steps over the last 10 s: 0.40 m a frame on average, 0.09 m from one frame's to the next (the
   clock's would be 0.41 m apart); the paced time at most 222 ms off the clock, 0 jump(s) back to it`.
3. **Nothing spawned while riding** (`client/ncart.lua`, `client/ncart_fx.lua`): a train that goes out of view is parked
   3 km out in space (up to four trains' props kept) and the next one to come into view takes those props (`... comes
   into view (...): 10 props (a parked train's, none made)`); the platform doors' leaves are parked the same way and
   the next station's take them (`the platform doors' leaves of ... are out: 0 made, 8 kept from before`); a train's
   sound emitter is parked out of range instead of removed. Everything parked is removed when the player leaves the
   stations or the resource stops.
4. **The board's clock** from the palace's clock (UTC, `client/clock.lua`), no more `os.date`; the emitters at a
   hundredth of their size (Open77's least).
5. **Cloud Nine's clouds in the dome** (`generator/build35_dome_clouds.py`, `cloud_disc` in `build22_clouds_lib.py`,
   in the Sky Port's project): the dome's crown is a ring of ceiling under the raised Head Admin Dome (r 8.7 to 18.45 m
   round the axis, 27.85 m over the springing). 218 of Cloud Nine's balloon clouds (q105_clouds_roof a to e: 140 big
   ones 2.4 to 3.2 times their size, rings of them 2.4 m apart, each ring with its own count so they are as close at
   every radius, and small ones among them) hang from it all round, every cloud's whole width between the skirt round
   the shafts and the glass's ring beam; 28 lights 2 m under them in Cloud Nine's rose, lilac and sky. 510,000
   triangles, 25 m and more over the tree's star.
6. **The candy canes** (`generator/models/candykit.py`): each stripe is a strip of its own whose edges lie exactly on
   the spiral (r29's giant cane gave each quad of a 36-sided tube one stripe's colour: a staircase round every stripe's
   edge, up to 0.028 of a turn out; the dais's little canes were eight-sided tubes in red and cream rings), on a smooth
   60-sided tube with rounded ends. **The bows** (`generator/models/bowkit.py`): ribbon, not wire -- two puffed satin
   loops (pinched at the knot, rounded at their ends), a knot band and two tails with a dovetail cut, each a thin solid
   strip that draws from both sides: on the canes (facing out, the tails down the cane), on the giant presents (a big
   one on the stack's top) and on every present under the tree and the three hat boxes (standing on the lid, the tails
   lying on it); a present with another stacked on it has none (r29's were inside the box above).
7. **Checked**: `tests/ncart_ride31_client_test.lua` -- frames of 80 and 300 ms by turns: the car's steps even (from
   one frame's to the next 116% of a step put where the clock says, under 30% of that paced; r34's code fails), never
   more than 0.35 s off the clock, no jump back to it even as the frames went from 16 ms to 300 ms, the trains coming
   into view taking parked props (none made in 12 s); `tests/ncart_fx_client_test.lua` -- Open77's checks on a prop's
   scale in the stand-ins (the emitters placed), the clients' Lua run without `os`, the leaves kept from station to
   station, the board's clock; `tests/xmas_models_test.py` -- every red and green vertex of the giant cane's shaft and
   the little canes' inside its band of the spiral (r34's cane fails: 0.028 of a turn out), the stripes meeting edge to
   edge, each bow's wing a filled petal of ribbon seen from its front or side (r34's cane bow: 15% of its box, an
   outline; now 53 to 73%); the world checks -- the clouds in the crown's ring, hanging from its ceiling, filling it
   all round, well over the baubles and the star, the lights under them, and **every package carrying its project's own
   models** (each package's archive lists the hash of every custom model its project places: a project changed and not
   exported again is caught); in NCWE Studio the clouds from the deck, the canes and presents close up.

### r45: the rocket seen from Night City, your hand on the tables, VANTA//OS, the city's billboards, a walking map (r45)

The server owner's list on GitHub (issues 1, 3, 4, 5 and 6), what he said about it on 2027-01-01, and a player's offer (issue 7).

1. **The rocket, seen by everybody** (`client/ship.lua`, `client/launchpad.lua`, `generator/entities/make_parts.py`). "The
   shuttle ride is just a box frame and not the actual rocket we need the actual rocket showing so if somebody is in the server at
   the og night city map they can see the shuttle take off at tycho terminal." The ship was the game's own vehicle file: its parts
   hang on an animated skeleton behind a vehicle's level-of-detail rule, and made by a script it shows nothing but the cabin the
   palace flies in it. The game's own launch, in Phantom Liberty's last quest, uses files of another kind: plain meshes, always
   visible, from any distance. The palace has nine of that kind now (`crystal_palace_parts.archive`, in the Sky Port's package: 28 KB
   of names, the meshes and effects are the game's, by their paths): the ship, its legs, its lamps, its engines with the game's own
   launch effect, the landing flames, the trail, the vapour, the clouds round the mount.
   - **On the mount at NCX's Tycho terminal** the Orbital Air shuttle stands on its legs, its lamps lit, for whoever is within
     3.5 km. When a flight leaves it is this ship that goes: clouds, engines, up through the sky until it is a spark eleven
     kilometres high, for everybody within 9 km, which is the whole city; who stands far off hears it later. When riders come
     home it comes down on its flames. So that there always is a ship to leave and a mount to come down on, a second one flies
     without riders: it lands two minutes after a departure, and leaves before an arrival.
   - The server only says which flights there are (`crystal_palace:rocket:flights`); every game reckons the rest for itself from the
     palace's clock, and all see the same. Nothing of it is solid. `/cp_ship` and `/cp_launchpad` print what your game has made
     and what it has drawn of it.
   - **The ride** (issue 4, "remove any objects/collision props in the shuttles path"): a ship lies in dock 1 already, and the flying
     cabin slid through its cabin, seat by seat, for the last six seconds. Now the cabin stands in the dock as long as the shades
     are shut, and is never nearer to the docked ship than 14 m otherwise. And where a game shows its own loading screen after the
     jump to orbit, the ride waits behind the clouds until it is over (14 s at most), instead of going on behind it; what is heard waits
     with it, and the engines' start and the legs on the mount are heard when they are seen.
   - **In orbit** the game's flames hang straight down, whichever way the ship lies (looked at in the game on 2027-01-02): there the palace's own
     flames alone stand in its engines, with three lamps of their own, and nothing glows before the engines start.
2. **Your hand on the tables** (issue 5, "make the pool and casino game scripts better remove the hud/ui and use actual tables";
   `client/felt.lua`, `client/reels.lua`, `shared/rails.lua`, `generator/rails45.py`). The tables' web page is gone, panels,
   buttons and all. Seated, the mouse is your hand on the felt:
   - your chips lie before you, one little stack of each kind; the next one hangs over the box you point at, a click puts it down,
     a right click takes back, the wheel changes the chip;
   - the moves are **brass plates on the table's rim** (DEAL, HIT, STAND, SPIN, FOLD, ...): only those you can play right now lie there, they
     rise under the pointer and go down under a click;
   - **pool**: the cue follows the pointer; hold the button, draw the cue back, let go;
   - **the slot machines turn real reels**: a drum of curved symbols behind a window, lit, with what each of them pays on the glass below.
   What is still written is small: the numbers by the chips and the cards, the dealer's words, drawn by the game's own interface.
   The keys go on working. The server deals as before; nothing of its rules changed.
3. **VANTA//OS works** (issue 1, "security monitor vanta//os still not working"; `resources/open77_vantaos`, 0.2.0). Its desktop was
   painted onto a screen in the world, which shows nothing on game version 2.51: black. The five security desks have a console of
   their own model now, three lit monitors that are part of the world and cannot stay black, and **E** sits you down at them: the view goes to the
   middle one and the desktop opens over the picture. New in it: the palace's own program, with the 19 cameras, WATCH LIVE,
   who is in which sector, the checkpoints' last scans. The staff panel no longer lies over it.
4. **The city's billboards and neon** (issue 6, "add real night city billboard animated art and neon signs around the palace in perfect
   asthetic places"; `generator/build45_world.py`, `data/r45_adverts.json`, `models/m_adframes.py`). 96 billboards hung there already, 64 of
   them black: the game's mesh of a screen has no picture of its own. Those are gone, and 125 of the city's animated ones hang in
   black lacquer and brass: along the ten walkways, in the casinos, the Galleria, the arrivals hall, the Food Hall, the
   Arms Market, the nightclub, at the pool deck; and 22 of its neon signs where one eats, drinks and plays. The game's own billboards carry a
   lamp made for a facade in the sun, which burns the picture white indoors: ours are the same pictures with a lamp that shines into the
   hall. Each was laid against the palace's own geometry first: it cuts nothing, and nothing stands before it. The Terrarium, the Snow Realm,
   the Penthouses, the opera and the cinema have none.
5. **The areas' names** (issue 3, "change the hud ui splash banners"; `client/zones.lua`, `ui/zone.rml`). No card any more: the name in wide
   letters, under it a thin gold line that grows from its middle with the station's nine levels on it, and a light that glides from
   the level you come from to the one you are on.
6. **The frame rate.** Measured in the owner's game, hall by hall (a laptop with 8 GB of graphics memory, ray tracing on): about 50
   frames a second in every one of them, and neither the televisions nor the people nor the billboards made a difference. What does is
   a full card: once the 8 GB are used up the game goes down to 7 to 16 frames a second and stays there. So the palace stopped
   keeping web pages that nobody looks at, each of which holds pictures as large as the screen (62 MB at 2560 x 1600): the tables'
   page is gone for good; Brendan's is made as you walk up to a machine and goes when you leave; the sounds have a page of their own of
   16 by 16 points; Orbital Air's desk, the Food Hall's menu, the staff's music panel and the televisions' remote go 20 to 30 seconds after they were
   closed. [What a player can do](#what-players-need) is there too.
7. **A walking map for NPCs** (issue 7; `generator/walkmap`, `world/walkmap`). The game's people find their way by a map of where one can walk, and
   it has none this high up: an NPC a server puts into the palace stood where it was made. The idea, the guide and the change in NCWE that
   lets it write such a map where the game has none ([NCWE-CE #13](https://github.com/Open2077/NCWE-CE/pull/13)) are glitchbunny0's. Here the map is worked out from every
   collision of the seven projects: 20 levels, 302,600 m2, 97,744 triangles. What a body can walk on (`tests/walk_palace.py`) has the map under it, 99.6 % of
   it; from a lift's door it leads into every room; and no map lies where nobody gets to. It comes with the world's package as a file of its own
   (`crystal_palace_walk.archive`, 2.1 MB). A server's own NPCs use it at once (`Open77.npcs.tasks.moveTo`, `follow`, `wander` ...); the palace itself makes none,
   but for **`/cp_walker`**, an operator's command: somebody appears and follows you through the palace, and the log says how far
   you and they walked (`server/walker.lua`). After a change to any collision run `generator/walkmap/walkmap.py` again; the tests refuse a map of
   another world.
8. **MIT.** The palace's licence is the plain MIT licence now ([LICENSE](LICENSE)); [NOTICE.md](NOTICE.md) says what in the repository is not
   the palace's own: the game's parts and other people's work.
9. On the way: a pool break hit dead straight could push the pack for ever (one in 1,300); the deploy kit looked for the sounds' script in the
   wrong page; a press on a table's plate in the moment a card was still sliding in was lost.
10. **Checked**: `tests/tables_e2e.py` (the real server and two players' real scripts at every kind of table, everything by the mouse
   alone, on three shapes of screen), `tests/vantaos_e2e.py` (the console, the real page in Chromium), `tests/launchpad45_test.lua` (an hour
   of flights as a player in the city sees them: none jumps, none goes through another, one stands ready whenever a flight leaves), `tests/walkmap_test.py`, four new world checks, and all that was there before.
   What only the running game can show is listed [below](#known-limits-and-what-still-needs-an-in-game-check).

### r44: the station finished outside, designed walls, moving walkways, everybody on the seat (r44)

From a player, in a comment on the single-player palace's page that the server owner passed on (2026-12-31): "Add airport-style
moving walkways"; "Fix sofa seating alignment / clipping"; "Improve architectural models and textures -- The current buildings
look too simple, lack realistic textures, and appear pieced together". And the owner, with the station's concept art: "get that
exact realistic texture and detail of the whole palace frames exterior"; "take as much time as you need you have to nail the
realism textures okay and fix everything".

1. **The station from outside** (`generator/build44_station.py`, `models/m_station.py`, `m_apron.py`, `hullkit.py`,
   `m_hulltex.py`). The hull the palace was built round since r1, `orbital_station_a.mesh`, is the game's stand-in: one
   grey material without a picture. The game has the finished station too, in fourteen parts (`orbital_station_a_a` to
   `_n`) that it shows in its own sky. 24 placings of them stand round the palace now: the cones between the levels, the
   docking rings, the tanks and tubes of the shaft, the dish, the slats, the mast; nine are cut open where a room
   or a lift passes (177 boxes). The five rings are the game's ring parts too, drawn out to the
   size of the halls inside, but cut by `m_station.py` instead of the editor: opened round every room, track, walkway's tunnel
   and the lifts' well, the cuts closed with walls, and plated anew in metres, because the parts' own picture is drawn for a
   station seen from kilometres away: five tones of plate, yellow bands, windows and lamps, ducts and hatches. Round the two big rings runs **a belt of screens** (`models/m_ads.py`), as in
   the game's key art: a dark frame on the ring's outermost edge with 31 adverts of the palace's own, drawn by
   `m_hulltex.py`, and the game's running ones, by the paths of its pictures, and a narrow ribbon under the keel for those who
   look up from the Penthouses. (The game's part for it is a see-through hologram 20 m off the hull, pale before lit plates, and
   half of it reads backwards.) An apron closes the Sky Port from below. The dish lies low enough that the
   rocket's belly clears its rim on the way in and out (the ship's own shape, moved along its way a tenth of a second at a
   time: nothing of the station within 2.8 m of it). All of it is in `crystal_palace_skyport`'s project: the main one is close
   to Studio's 64 MiB.
2. **Designed walls** (`build44_walls.py`, `models/m_walls.py`). Every wall inside was one flat black module of the game, put up
   12,945 times and stretched to size. The step finds the runs those modules make -- one plane, edge to edge, the lintels over
   the doors with them -- and puts up one wall for each: 4,458 walls, 235 models, composed over their whole width and height
   in ten styles (hall, salon, market, room, passage, stone, clinic, works, core, skin). Where nothing has to be hidden
   behind a wall it stands in the modules' place (2,751 are out); between rooms the module stays, because it is what keeps
   the renderer from drawing the rooms behind it, and the new wall is 22 mm of panelling before it. Such a wall was two modules
   back to back, their faces in one plane, and each one's body, 20 cm deep, stood in the other room: its back is never drawn, but
   its edges were, dark blades across the neighbour's wall at every joint. Those 7,106 modules are pressed flat now (8 mm),
   their faces where they were.
3. **Surfaces** (`models/wear.py`, `rewear.py`, `surfkit.py`). What the palace had made for itself -- 153 models, from the
   door frames to the candy canes -- was one flat colour a part. Each part wears a surface of the game's own now (brushed and
   rolled metal, polished stone, oak, walnut, leather, velvet, plaster ...), tinted to the colour it was designed in and named
   by its path, so the packages carry none of them; and nine sheets of our own, drawn by `m_hulltex.py`, for the
   plating, the yellow band, the hazard stripes, the lifts' cladding, two marbles, the walkways' belts and signs, the adverts.
4. **Moving walkways** (`build44_walkways.py`, `models/m_walkway.py`, `shared/walkways.lua`, `client/walkways.lua`). A pair of
   belts down the middle of each of the ten long bridges and spokes, 5,344 m in all, keep right, with balustrades, comb
   plates, signs over the ends and a hum along the way. A belt runs at 1.5 m/s at its ends, then 3, then 5. The belts are
   models whose pictures run; what carries you is your own game: every frame on a belt it reads how fast your body goes along
   it and gives it the push that is missing, the game's own (`PSMImpulse`, through `Open77.rtti`). Stand still and you glide;
   your own steps come on top, against the belt they take off; the look stays free, a jump keeps its speed. Nothing is sent: the
   others see you where you are, as always. Where a game refuses the pushes, a body that stands still is put along instead. Every
   ride ends with a line in the game's log (how long, how far, how well it held the speed, frames a second);
   `/cp_walkway_client` prints the state and the last ride.
5. **Moss all round the Terrarium** (`build44_moss.py`, `models/m_moss.py`, `measure_rocks.py`). The jungle stood on a flat black
   floor before a flat grey wall. The gardens have a carpet of moss now, bay by bay (18 models): hummocks, colonies of cushions,
   its rim swinging over the walk's boards and dipping into the ponds, patches on the tops of the banks' and the waterfall's rocks
   (447, where `measure_rocks.py` found a top flat enough and in the open air). It is thin, and bare peat, where the snakes and
   the iguanas have their ways. The outer wall and the wall towards the Snow Realm are living walls: fields of moss in dark steel
   frames with a warm line of light, troughs with 185 ferns and philodendrons, a plate of its own behind the room's name; the
   grilles and the speakers keep their places; behind the waterfall it grows without a frame. Between the cushions, where people
   come close, sit 617 of the game's own tufts. The pictures on it are the game's (the moss of its corporate terrariums), by
   their paths, in four tints: green, deep green, gold, and the rust red sphagnum turns. Nothing of it is solid: one walks on the
   floor, a hand's breadth in moss.
6. **Everybody on the seat** (`build44_seats.py`, `data/r44_seats.json`, `server/seats.lua`, `server/opera.lua`, the games'
   `shared/config.lua`). The game anchors a sitting body on the floor under the seat's *front edge*: measured over the
   20,795 seats its own people sit on in Night City. Ours had it at the model's middle or a hand before it, so a sitter sat
   inside the back. Every seat's anchor is at its front edge now: benches, stools, the Sky Studio's chairs, the opera, the
   casino's tables. And 2,720 sofas, armchairs and cinema seats, which were only to look at, are seats too (4,206 places, E
   sits down); their solid boxes are split into the back and the seat, as r37.3 did with the benches.
7. **The cinema** (`build44_cinema.py`) was furnished with sofas that stood in one another and in the steps. 426 are out;
   1,164 of the game's own cinema seats stand in 15 rows, each turned to the middle of the screen, none touching another.
8. On the way: a bench stood inside the Sky Deck's snack stand (out); six posters of the Arms Market hung where the new
   panelling is (3 cm further out).
9. **Checked**: `tests/walkways_test.py` rides all ten walkways both ways with a model of the game's legs -- standing,
   walking, running, against the belt, in a vehicle, in a posture, at 30 to 144 frames a second, with a game that refuses the
   pushes -- on the client script itself; the seats' and the opera's suites; the world checks' seven new sections (867 checks: the belts' way is free and
   level, every sofa's place at its front edge with a body's room over it, no cinema seat touching another, a wall wherever a
   module went, nothing hung behind the panelling, no module's edge out of the wall at its back, the moss off the walk, out of the
   ponds and thin on the animals' ways); every model in the seven packages has its materials and pictures; the
   station looked at in NCWE Studio and in renders with the game's textures.
10. **What the running game showed** (`build44_fit.py`, `data/r44_fit.json`, `tests/walk_palace.py`). On 2027-01-01 the owner walked
   through it in the game, in the single-player palace, whose world is this one. Three things were wrong: a gap between the opera
   house's walkway and its lift that a player can fall through; surfaces that flicker through each other since they have real textures, at
   the Galleria's entrance for one; and occluders in the way, at one of the NCART lifts for one. Each was looked for and measured over
   the whole palace, not only where it had been seen, and put right:
   - **No gaps.** Every lift's every stop (91) has its floor up to the cabin now, over the whole width; the two North spoke lifts
     have a panel between their doorways, one could step out of the one into the other's shaft. Then a body walked the
     whole palace, 327,500 m2 from every lift, every 10 cm, and was let fall wherever it could: wedges open between the strips
     of the Sky Residences' floors, a metre of floor missing behind the opera's last row, a way out of the house beside its
     stage, the ends of its galleries' floors, a strip of the spa's floor by the glass. 268 tiles and 241 solid floors and walls
     closed them. The walk is a test now (`tests/walk_palace.py`, half a minute): the only places left to fall from are the ladders'
     openings in the Palace Core's galleries.
   - **No faces in one plane.** Floor tiles along a ring, a shaft's panel and the one behind it, a door's frame and its glass:
     12,300 m2 of the palace lay within 1.5 mm of something else. Black on black nobody saw it; with real surfaces it
     flickers. 31,800 things step back 2 to 20 mm (the signs, lights and letters stay in front), 54 m2 of slivers are left. The wall
     speakers, which the panelling had swallowed, stand before it again; the walkways' signs stand 6 mm before their gantries.
   - **No occluders in the way.** A module's occluder hides what is behind it, seen or not. From 37,000 places -- wherever one can
     stand, in every lift on its way, in every train -- what one sees and the game would leave out was looked for: 4,500 modules
     have no occluder any more.

### r43: moss in the Sky Port, new voices (r43)

From the server owner (2026-12-30): "also add some spahgum moss to the skyport in crystal palace for both singleplayer and
multi".

A bed of moss with its kerb along the foot of the windows in every bay between two columns that has the room: 14 beds, 32.0 to
32.9 m off the axis, 237 pieces of the game's own moss, ferns and wall (`generator/build43_moss.py` -> `shared/moss.lua`). The
docks, the snack stand and the map keep their floor; the bays' free floor was measured on the world project. Nothing of the
world changed: each game draws the moss as its own props near its player (`client/moss.lua`: within 42 m, four pieces every
50 ms, away beyond 54 m; nothing is sent, nothing moves once made). `/cp_moss` prints the state, `/cp_moss off` and `on` take it
away and bring it back in one game. The single-player palace has the same beds from the same table.

**New voices for Brendan and the airlocks' announcer.** The owner, of the single-player palace's new voices: "they sound good make
sure mp palace is updated to". Both are made with Kokoro, an open voice model whose licence (Apache 2.0) allows any use, by
`generator/voice_pack.py`; r26c's voice for Brendan was one of Microsoft Edge's and the announcer was Windows' own, and Microsoft
gives no permission to publish recordings of those. The words, the loudness and the door's timing (it opens 5.68 s after the ask)
are as they were. A joining game downloads the new clips, about 7.5 MB, once.

### r42.1: the rider stays in the seat (r42.1)

From the server owner (2026-12-30): "im falling down to other seats when i take off in rocket make sure it anchors me to
seat"; "also make sure the rocket ride is smooth all through".

r42 took a prop for drawn a frame after it is put, and put the rider's body where the ship was put the frame before. Open77's
own measurements and the owner's flights say otherwise: props and the body are both drawn in the frame they are put, and only
the view's own turn on the body a frame later. So the rider rode a frame's way behind the seat: 1.6 m nine seconds after
lift-off, 4.2 m at max Q, 10 m on the way down at 10 frames a second -- the seats behind. Now every frame shows the pose
reckoned in the one before: the cabin, the ship and the rider at one place, the view's turn given with the reckoning
(`client/ncart_rig.lua`: `RIG.drawnNew`; the rocket, the palace's NCART and `open77_ncart` 1.2.1 all ride on it). At the owner's
own frame rates (10 to 50 a second, a second's hitch) the eye stays within 2 mm of its place in the seat.

After a hitch the flight catches the clock up without a surge (at most 15 % faster, never a jump under 4 s; the server's
watch allows for it), and the engines' shaking is slow and small, and fades away at a low frame rate, where it would only be a
jitter. The ride compares the view the game drew with what it was given and says in the game's log how far the eye was off its
seat and which frame's moves the game shows; a game that draws them otherwise is followed. `/cp_rocket_sync 1 | 2` and
`/cp_ncart_sync 1 | 2` (2: a game that draws props a frame late, as r42 thought) are there to try.

### r42: the rocket ride, NCART smooth end to end, the boards tell the time, doorways clear (r42)

From the server owner (2026-12-27): "fine tune it fix anything that is in the way there are some occlusions along ncart
track scan in game and out everywhere ... many props placed in positions like doorways in galleria to casino a painting
frame ... polish ncart ride smoothness fully end to end and all passener clients sitting down and standing in ncart while
it is moving make sure nothing is odd or off", "the crystal palace shuttle ride has many issues", "ncart station screens
dont work right either they arent displaying the arrival and departure correctly", "make the rocket ride acutual rocket
ride".

1. **The rocket ride** (`shared/rocket.lua`: the way; `server/rocket.lua`, `client/rocket.lua`, `ui/rocket.rml`,
   `audio/rocket_*.mp3`, `config.rocket`; the layout's `rocket`, `build42_rocket.py`). What was wrong with the shuttle, on
   the owner's game (2.51): the launch was watched from a camera 420 m from the player's body, which Open77 refuses beyond
   250 m, so nobody ever saw it; Open77's fades do not exist there, so every change was a bare cut; the ride was text over a
   docked cabin. Now the player rides in the rocket: a window seat (44 seats, windows first) in its cabin on NCX's mount, 20 s
   of countdown (who boards until 8 s before flies along), lift-off, the pitch over the bay to 3.3 km, a white cloud over the
   jump to orbit, a turn round the palace with it in the window, the approach along dock 1's axis, the shades down, docked:
   83 s. Down: undocking, the turn away, the cloud, tail first onto the mount: 70 s. One timetable (`RK.at(dir, t)`: place,
   heading, pitch, roll) for everyone on the server's clock; the ship is this game's own props (the shell
   `cp_shuttle_cabin` with its panoramic windows, 44 seats, the shades, four lamps) round the eye, the body straight under
   the view. The docked cabins are the same model, so at the dock the moving ship and the standing one coincide. The mouse
   looks round, V gives the window, the cabin and a view from outside, E stands up (twice on the way: skipped). Everybody
   near NCX sees the launch and the landing. The server hides, holds and frees the body, moves it to the palace's bucket
   over the jump, watches it, and sets the rider down in the cabin's aisle by their row, or in NCX's terminal. The booked
   flights (Orbital Air's desk) fly the same ride.
2. **NCART's ride** (`shared/ncart.lua`, `client/ncart.lua`, `client/ncart_rig.lua`, `server/ncart.lua`). The tracks are
   20 m chords: the car turned in steps, up to 16 m a frame at a spur's flip, lay 1 m into the track on a slope, and the
   view outside went through walls. Now a car stands on the track's **smoothed way** (its mean over 20 m on the loops, 16 m
   on the spurs) on its two bogies, pitched with it; the view is worked out in the car's own frame, turned and climbed with
   it, and the body moves in step with the car as drawn (`viewSync`; r42.1): over whole rides on every line the eye stays within 2 mm
   of its place in the car as drawn, at uneven frame times too. G stands up and walks, the mouse looks round in every view,
   the view from outside stands on the rails. Every rider has a seat on the car's own benches (24 a car); with an Open77
   that has framed placements (`Open77.frames`) the others see them there, and standing where they stand once the train
   stops; without it riders are hidden for the ride, as before.
3. **The tracks clear** (`build29_ncart_unit.py`, `build31_ncart_clear.py`, `build31_ncart_psd.py`). A car's real section was
   swept along every metre of all eight tracks and four spurs against every triangle of the world: the spurs ran along the
   stations' walls and cut the car on their curves; the loops' tunnel walls, the tunnel mouths' corners and the hull's own
   skin on three stretches stood in the way. The spurs keep off now with wider curves, their walls follow the car's
   swing, the hull is cut on those stretches (r44 has another hull); swept again: nothing in any car's way.
4. **The departure boards** (`client/ncart_board.lua`; the palace's stations and halls). Open77's world screens never go
   live on 2.51, so the boards stood still on the game's own countdown. A board is a thing now: a front plate with windows,
   and behind each window a strip of numerals this game slides to the figure -- the minutes and seconds to the arrival, then
   to the departure, ARRIVES IN, ARRIVING, DEPARTS IN, DOORS CLOSING, one row for each track -- on the same clock as the
   trains.
5. **NCART in Night City** is `open77_ncart` now, with `open77_ncart_city` beside it: the same ride on the city's rails
   (speeds planned to turn at most 20 degrees a second and climb at most 10), 21 departure boards at its 19 stations, ducts,
   a scaffold, a handrail and a garage's cover out of the trains' way, the path moved a hand's width where a rail stood over
   the floor. `crystal_palace`'s own copy (`server/citycart.lua`) watches for it, stands back while it runs and hands
   `/citycart` on to it.
6. **Doorways, lifts and walkways** (`build42_clear.py` and the builders it checks). Every doorway of the palace -- the 730
   doors and every opening without one -- was walked with a player's body from both sides, every lift's front and shaft
   checked: the painting across the Galleria Casino's door D707, monitors in front of D009, wing doors that opened into
   each other (D038, D039), the hall doors' span at D718, NCART lifts with game seats in front of them (three moved), a kiosk's umbrella
   through the pool deck's wall, lockers in pilasters, planters against windows, a snow drift and a mountain in a lift's
   way, the rotunda's glass across the West Lift. The build stops if anything stands in one again.
7. **A ride never keeps its rider.** Each ride's loop on the server is guarded: an error in it is logged and the rider is set
   down at the end of their ride.

**Checked** on a real Open77 server (main of 2026-12-12) with protocol clients that ran every client script of the palace
and of `open77_ncart` in a stand-in of the 2.51 game: two players up in one rocket, down again, the palace's NCART, two
players in the city's train, a resource restarted and a player gone under way -- the deploy kit put in over r41 and taken
out again the same way. That run found the ride's one bad fault (with framed placements the server's loop ended at the jump
and left the riders in the ship) and that Open77 refuses a placement right after a change of bucket. In game: to be looked at
([what](#known-limits-and-what-still-needs-an-in-game-check)).

### r41: the palace gone over, two clothing stores, the table games' felts, VANTA//OS, smoother NCART (r41)

From the server owner (2026-12-14): "go over the crystal palace fully in ncwe and fix misplaced things ... parts of the
frame not aligning right ... vanta os isnt working on the security monitors and i want the ncart train to be smoothed
more", "also add proper clothing rooms and clothing stores in free space in palace check over the casino games and get
them looking right and working right".

1. **The placement sweep** (`generator/fix_placement.py`, run by `build5.py` over every project it writes, idempotent,
   `--check` after). Measured in NCWE Studio with rays: the palace's wall module is ONE thin sheet (0.2 m in from its
   pivot, its rims on one side), and builders that took it for a slab left things 7 to 33 cm off walls or up to 73 cm
   through them. Every rule finds the sheet a thing belongs to and moves only what is wrong: 229 palms out of walls,
   177 paintings and air conditioners onto their wall (turned to it; in front of its rims where a rim row is in the
   way), 18 kiosks, lockers and screens out of the floor, 938 floor and ceiling slabs cut back out of walls; the
   mansions' stair model stops 5 mm short of the party wall's sheet (`models/m_stairs.py`). The bedrooms' wardrobes
   stood on the master suite's side of their party wall, half inside the suite's second wardrobe (the penthouses' with
   their doors to the wall): now each is in its bedroom, its doors to the room (`build13.py`, `build14_staff.py`). Six
   speakers that r36 hung on the lift shafts above the doors were left inside r37's portal lintels: they hang on the
   portals' columns now (`build41_speakers.py`). The frames (r37's trims), all 685 doors in their portals and the
   stacked wall rows were checked and are in line.
2. **Two clothing stores** (`build41_shops.py`, `models/m_boutique.py`): glass pavilions of 14 x 8 m on open floor --
   **Atelier Crystal** in the Galleria (its back to the outer wall, its door on the walkway; the gallery's painting
   behind it taken down) and **Maison Orbitale** in the Grand Hotel's lobby (free-standing, clear of the way from the
   North walkway's door to the North ring lift; the TV pole that would have faced its back taken down). Each: the name
   lit over the door, four rails of the game's hanging clothes (36 garments), two display tables with folded clothes,
   eight mannequins on lit plinths in the windows, a cash desk, three fitting rooms with curtains, two mirrors, six lamps,
   and collision boxes for every wall, the glass, the roof, the floor's 5 cm step and every piece in it (the door and the
   curtains open). The free space was found with a scan of every object's box and is checked by the build and the world
   checks (nothing of any project in a store but the hall's floor).
3. **The clothing spots** (`server/clothing.lua`, `client/clothing.lua`, `config.clothing`; the layout's
   `clothing.spots`): the two stores' fitting rooms, the Resort & Spa's changing room, the staff lockers (staff only) and
   the master wardrobe of every penthouse and staff residence (47). On a server with `open77_wardrobe_ui` a card shows at
   the nearest spot and E opens Open77's wardrobe there (the server checks the player stands at it). opx_infinity opens
   its fitting room only at its own spots, and has no export to add one: `deploy/opx/clothing_spots.lua` (written with
   `station.lua`) lists the palace's in its `config/clothing.lua` SPOTS form with the palace's bucket, and
   `/cp_clothing opx` prints them; or stand at a spot and `/opx.clothing.add <key> <label>`. The provider is looked at
   again when either resource starts or stops; every change, every wardrobe opened and every refusal is logged.
4. **The table games** (`crystal_palace_games` 1.4.0, `build21_games.py`, `models/m_layouts.py`): measured in NCWE
   Studio (rays and straight-down shots, `generator/data/r41_felts.json`), the blackjack tables' printed pads stood 1.6
   to 2.4 cm over their felt (the cards hung in the air), with seven circles for four chairs; the baccarat disc left blue
   felt and red rings round it; the roulette layout sat 2.7 cm off its glass board; poker's dealer tray covered two
   seats' cards; the dice were specks and the dolly a flat puck under the chips. Now: a felt insert for each blackjack
   shape (four bet circles, the insurance band, the house's lines) and for baccarat over the whole table, roulette's
   layout on its board, every card and chip on the playing surface, poker's places clear of the tray, dice 2.2 times
   their size that tumble and come to rest flat and apart, the dolly standing on the winning number's tallest stack, the
   craps puck read from the stools' side.
5. **VANTA//OS** (`client/cctv.lua`, `server/vantaos.lua` 0.41.0): E at a console also fired the CCTV wall's prompt (its
   reach of 6 m took in the consoles 3.7 to 5.8 m away), whose view took the camera. The CCTV's prompt stands back within
   2.7 m of a console; the server no longer places a console twice, and puts back any that goes missing (every 60 s).
6. **NCART smoother** (`shared/ncart.lua`, `shared/citycart.lua`, `client/citycart.lua`; the open77-ncart repository
   1.1.8): S-shaped speed ramps (the same times and metres, so the timetables stand) and frame pacing on the city's
   trains.

### r37.6: the Sky Studio solid, a glass door, chairs, and everything down in its pit (r37.6)

From the server owner (2026-12-03): "give the studio proper collision", "also when im underneath the studio i cant use
the studio menu to play music fix also make the studio its own location to play music and add some chairs for seating",
"also the tv dont work underneath either fix everything should still work as normal when studio is retracted", "also
add a proper glass door to the studio rn there isnt one". What changed (`generator/build373.py`,
`generator/models/m_studio.py`; `crystal_palace` 0.38.0, skyport 1.0.7):

1. **Proper collision** (`client/studio.lua`). Open77 gives a prop real collision when its model has some: a scaled prop
   of a mesh with physics gets a box collider of its scaled size (a mesh without any stays walk-through). Which of the
   game's glass meshes has physics is the game's to say, so each game asks it: near the studio at rest it puts one thin
   test pane of each candidate behind the media wall, out of sight, and casts rays across it (`Open77.world.raycast`);
   the first one that stops them becomes the studio's 15 panes, with collision (`/cp_studio_client` and the log say
   which, and how long the test took). Solid boxes of a model with collision (Open77's curated `crate.cargo`, scaled)
   are hidden in its counter, its PA stacks, its control post, its media wall and the chairs' bases, and tested the same
   way. While it rides, the panes are drawn only and the boxes gone (a moving prop with collision would shove its
   riders); at rest -- up, or down with someone in its pit -- they are solid. The r37.5 fence stays for any glass no mesh
   made solid, and logs each push.
2. **A glass door** (`cp_studio_door`: its frame, rails and pull bar; its glass the studio's glass): a leaf in the
   doorway that slides open in 0.6 s for anyone within 2.4 m (any player: each game sees the others) and shuts when
   nobody is near, shut while it rides. Each game draws it riding the studio. The studio's model loses the old leaf
   that stood parked behind its fixed glass (`cp_studio_body`, imported again).
3. **Everything down in its pit as up on the deck.** Its sector `STU` follows it -- up, its own place; down, its pit
   (over its roof is the Sky Deck's again); while it rides, both -- on the server and in every game
   (`CrystalPalace.sectorZ`). So down there its guard, its music and the DJ booth's panel work: the booth's card and E
   go where the studio stands (none while it rides). **Its screens** show to a player in its pit with it -- the
   server's props went down with it, a world screen's panel is made at its height -- and to nobody else; none while
   it rides (`client/djbooth.lua` 0.38.0).
4. **Its own place to play music** (`client/music.lua` 0.35.0, `web/music.js`): the panel opened in it is on the Sky
   Studio (`sector:STU`), so a song set there plays in it -- up or down -- at full volume (its own PA stacks: the
   palace's speakers are far from it); outside it the Sky Deck's music plays as before.
5. **Six chairs** (the game's bar lounge chair) along its side walls, facing into the room: E sits down on the nearest
   free one where the studio stands (`server/seats.lua` 0.36.0: 743 places to sit); nobody sits down while it rides,
   and anyone sitting is stood up before it rides.

Checked: the world checks (812: the door's frame in the package, the chairs, the hidden boxes, where the glass is tried;
the skyport package exported again), the Lua suites' new runs (the studio's client: the glass tried and made solid,
the boxes proven, the door opening and shutting, the chairs, drawn only while it rides; its server: its sector
following it; the seats: the chairs' heights, stood up before a ride; the music: the booth's card and E in its pit,
the studio's own music there at full volume, the panel; the DJ booth: its world screens and the TV rooms' way in its
pit), the music page in Chromium (the panel opens on the Sky Studio), `uvcheck.py` and the deploy rehearsal.

### r37.5: the Sky Studio rides with its DJ, solid, real glass, live screens, dancing bars (r37.5)

From the server owner (2026-12-02): "add more clouds in dj both at roof and make button on inside to retract under floor
while dj is inside booth", "also it doesnt have collision add colliosn to the whole studio and make the tvs play live
like early and the visulizer dance", "there isnt actual glass walls and when it retracts i cant go underneath either
fyi". What changed (`generator/build373.py` B, `generator/models/m_studio.py`; `crystal_palace` 0.37.0, skyport 1.0.6):

1. **Down with the DJ inside** (`server/studio.lua`, `client/studio.lua`). A control post stands inside by the DJ's
   counter (a white post, its lit icon facing the room). E there (staff: the server checks who, and that they are
   inside it) takes the studio down at once **with whoever is in it**: each rider's game moves its own body with the
   floor every frame, on the server's clock, down into its pit -- a room under the deck now, its floor at the studio
   floor's down height and four walls round it (the world's collision: `sky studio pit floor collision`, `sky studio pit
   wall collision`). E there again takes it up with them (every ride up carries whoever is in its pit). The call point
   outside still walks everyone out first. **Nobody is left under the deck**: anyone who is not staff, down in its pit,
   is walked out to the deck by E at the post (they cannot take it up; their card says so), and anyone found in its
   empty pit after it rose -- a ride their game missed -- is walked out to the deck too (seen twice, 2 s apart).
2. **Solid.** A moving prop carries no collision of its own, so every game keeps its own player out of the studio while
   it is up: out of its glass, its counter, its PA stacks, behind its media wall and its control post -- in and out by
   the doorway only (`client/studio.lua`'s fence: a step through is put back where the player last stood clear, and
   logged). **Real glass**: its 15 panes are the game's own window glass (`window_glass_1x1x1m_a`, each scaled to its
   opening in the frame), drawn by each game with the studio and moved with it (r37.4's panes were the model's own
   material, which the game drew as nothing). The panes are up while it is up or moving, or for whoever rides in its pit.
3. **Its screens live again** (`config.djBooth.media = true`): the TV rooms' way, as r37.1 drew them -- the page on a
   prop the server hides in each screen's back box -- live on the owner's games. The server makes the three props where
   the studio is (in its pit while it is down) and moves them with it (`server/djbooth.lua`: down into its pit, up
   again); each game shows the screens while it is up and takes them down while it moves. The world screens stay for a
   game that cannot draw that way.
4. **The visualizer dances.** The media wall's 40 bars are props now (three bar models: cyan, magenta and violet, in the
   package), each sliding up and down in a slot in the wall's ledge to the music's levels -- the DJ booth's visualizer's
   levels where they are, its own otherwise -- 30 times a second at most, drawn within 40 m (`config.studio.barsNear`).
5. **More clouds.** 44 of Cloud Nine's clouds under its ceiling (r37.4: 16) -- the sixteen placed and 28 more on a
   jittered grid filling it -- with a pink and a blue glow among them (six lights).

Checked: the world checks (808: the pit room and its collision, the 15 panes, the fence, the 40 bars and their package
copies, the 44 clouds and the six lights; the skyport package exported again), the Lua suite's new runs (the control
post: from outside, not staff, down with riders, up with them, the empty pit, walked out of the pit; the client: the
fence, the ride down and up, the bars dancing, the glass, the post's card and E; the DJ booth's anchors riding the
studio), `uvcheck.py` (the post's icon faces the room), and the deploy rehearsal.

### r37.4: the Sky Studio rises, the monitoring wall shows, the CCTV reads right (r37.4)

From the server owner (2026-12-02): "so it cant rise up ? i refuse to belevie that we are on game version 2.5 not 2.31",
"the tv isnt working anymore in dj booth and the booth is to small make it larger also it doesnt have the cloud nine
clouds at the roof like i asked for also only a few tvs in admin dome are showing fix i want em all to show keep the
performance low keep the res low", "the letters on the cctv in admin dome are backwards". What changed
(`generator/build373.py` B, `generator/build374.py`; `crystal_palace` 0.36.0, world 1.0.37, skyport 1.0.5):

1. **The Sky Studio rises out of the Sky Deck's floor** (`server/studio.lua`, `client/studio.lua`). In the world stand
   only what does not move: its pit under the deck (`cp_studio_housing`, 4.65 m deep), the deck's floor cut open over
   its footprint (its collision whole: you walk over its roof down, across its floor up) and the call point beside its
   door (`cp_studio_pillar`). The studio itself -- one model, `cp_studio_body` -- is each game's own prop, with its four
   lights, Cloud Nine's sixteen roof clouds under its ceiling (the game's own `q105` balloon clouds) and the DJ screens'
   panels riding it. The server keeps its state (down, rising, up, lowering) and when the ride began on its wall clock;
   every game works out the height from that clock each frame and moves **every part in the same frame**, so nothing
   slides against the frame whatever the frame rate. Down, its white roof is the deck's floor (6 mm proud, a cyan seam
   round it). **Staff call it**: E at the call point (staff only: the server checks who and how close) or
   `/cp_studio up | down | state`; before it rises anyone standing on its place is walked to the deck in front of its
   door; before it sinks anyone inside is walked out and it waits 2.5 s. While it is down its sector (`STU`) is off --
   no guard and no music place over its roof (`CrystalPalace.sectorOff`); the DJ's music console works only while it is
   up. Settings: `config.studio` (ride times, the call point's reach, who may call it, the drawing distance, the clouds).
2. **Larger**: 12.0 x 7.6 m, 3.7 m inside (r37.3: 8.0 x 5.2 m, 3.3 m), a wider media wall with larger screens and 40
   bars, four lights; 1.4 m further north so its front stays as far from the North Lift.
3. **The DJ booth's screens live** (`client/djbooth.lua`): world screens -- `web/dj_screen.html` drawn into each screen
   panel's own material, as VANTA//OS's consoles are, so the picture is part of the panel -- at 640 x 360 and 960 x 540,
   8, 12 and 2 frames a second; each panel rides the studio (made at its height, moved with it every frame); none while
   it is down. A game that cannot draw one leaves its panel off and shows the model's still picture, which faces the
   room now (r37.3's faced the back glass). The TV rooms' way stays off: it is drawn over the frame and swam.
4. **Every screen of the monitoring wall shows** (`generator/models/m_monitors.py`): each of the 94 sector screens
   shows its sector -- its id and name, its plan (drawn from the sector table, people as dots, the cameras' views),
   its level and readings, a locator -- all on one model, one material and one 2048 x 2048 sheet of 256 x 144 pictures
   (low resolution, one draw). The six CCTV screens keep their camera pictures.
5. **The CCTV pictures read the right way round** (`generator/models/m_cctv.py`): r37.3's ran their pictures right to
   left (every sign and label in them mirrored). `generator/models/uvcheck.py` now proves for every picture the palace
   draws that it reads left to right for whoever stands in front of it and faces the way it is seen.

Checked: the world checks (807: the studio's pit, cut, call point and package copy; the clouds inside its glass; the
monitoring wall's model; the CCTV pictures' imports), the Lua suite's new runs (the studio's server: calls, refusals,
walks, rides, the sector; its client: drawn, every part moved together in every frame of a ride at 30 frames a second,
the call point, far; the DJ booth's screens riding it), `uvcheck.py`, and the deploy rehearsal; NCWE Studio's render of
the monitoring wall and of the studio (its screens facing the room, the clouds) is how they were looked at.

### r37.3: the Sky Studio, the casino's falls, the Food Hall's vendors, seats, VANTA//OS and Orbital Air (r37.3)

From the server owner (2026-12-02): the CCTV screens to show their cameras "stuck frozen on the mesh frame", the DJ booth
out of the Head Admin Dome into "a super high tech futuristic" glass studio on the Sky Deck that rises out of its floor,
staff only, the resort's pools gone but the long infinity pool, "cool water infinity falls around the galleria casino";
then: the lifts' doorways still blocked on the right, better frames and red scanner lines at the arrival checkpoints, the
map board under the Christmas tree, "a real food vendor script and menu ui system", TVs and stools at the food booths,
the opera's sitters "a foot or two in the air", every bench a seat, VANTA//OS on the desks, no occluders in a walkway,
and "an actual book a flight to crystal palace menu" at NCX. What changed (`generator/build373.py`; `crystal_palace`
0.35.0):

1. **The Sky Studio** (`crystal_palace_skyport`, `generator/models/m_studio.py`). The DJ booth left the Head Admin Dome
   (its stage, counter, truss, PA stacks, collision, lights) for a glass studio on the Sky Deck's north side, facing the
   lifts: 8.0 x 5.2 m, 3.3 m inside, glass all round in a brushed-steel frame, a white roof, a lit ceiling, the r37
   booth's DJ counter and PA stacks, a media wall of three screens and 32 visualizer bars. r37.3 stood it on the deck,
   saying the game's 2.31 build could not move a custom model: **wrong** -- the owner's game is 2.50, where Open77 draws
   a raw `.mesh` as a prop and moves it every frame; [r37.4](#r374-the-sky-studio-rises-the-monitoring-wall-shows-the-cctv-reads-right-r374)
   raises it out of the floor. **Staff only**: its doorway leads into sector `STU`, whose guard walks anyone else
   back out to the deck in front of it (`guards.studio`); the DJ's spot inside is the audio console (E: the music panel).
   **The screens are the model's own pictures** -- the palace's crest, the sound's rings, the palace's places -- part of
   the mesh, so they stay on the frame however the camera moves. r37.1's pages (drawn from the camera's thread: they
   swam) and r37's world screens were off by default (r37.4 turns the world screens back on, riding the studio). r37.3's
   pictures faced the back glass, away from the room (r37.4: they face it).
2. **The CCTV walls' pictures** (`crystal_palace_world`, `generator/models/m_cctv.py`). Each of the twelve CCTV screens
   (the dome's monitoring office 1..6, the maintenance security office 7..12) carries its camera's picture -- a still of
   that camera's view taken at its lens in NCWE Studio -- in its own model, 6 mm in front of the screen's face: fixed to
   the wall, never moving with the player's camera. The live feeds (r28b, `open77_remote_camera`) still draw over them
   on a game that can. Screens 1..5 of each wall show four cameras each, screen 6 one camera large; each picture graded
   as a security feed and labelled (the camera, its place, REC). The stills are pictures of the game's world, so they
   are not in this repository; the models made from them are (`m_cctv.py <stills dir> <layout.json> <out dir>`).
3. **The resort's pools and the casino's falls.** The resort deck's main pool and its two jacuzzis are gone (the deck's
   floor where they were, loungers on it); the long infinity pool stays. Round the Galleria Casino, **25 infinity water
   falls** along its glass (`crystal_palace_casino`, `generator/models/m_falls.py`): a black granite monolith with a gold
   lip, the game's waterfall sheet pouring over it into a lit basin with its splash, two uplights, a cyan glow, the
   game's waterfall sound and collision -- one in each stretch of glass with nothing in front of it (8 m or more), two in
   each foyer, none in a lift's shaft or its way out.
4. **Every lift's doorway clear.** The right-hand side of a lift's door stopped you walking in: NCWE's own invisible
   shaft walls (an elevator with "Shaft" on), their door opening cut by the lift type's door centre -- 1.32 m off the
   door NCWE puts for the megabuilding lift -- so the front wall covered the right 1.3 m of every Grand, North, West and
   spoke lift door. Every shaft has its own walls with collision, so NCWE's are off on all 35 elevators, and 82 collision
   boxes that reached into a landing door's opening are cut back 10 cm clear of it. The world checks walk every landing.
5. **No occluders in a walkway.** No occluder on any of the game's glass (10,891 meshes), on a cut mesh (its piece kept
   the whole module's occluder), or on any mesh within 9 m of a lift's landing door or round its shaft (7,629).
6. **The arrival checkpoints** (`crystal_palace_skyport`, `generator/models/m_checkpoint.py`). Each glass side was the
   game's glass wall module stretched to 7.4 x 3.6 m, its frame squashed with it: each is a framed partition now -- five
   clear panes between steel mullions, a graphite base rail, a head rail with a cyan line, end posts -- on its collision's
   line, at all three docks. Every scanner gate's walk-through has **its red light curtain** like Arasaka Tower's lobby:
   seven red lines from post to post, a red edge up each post, a faint red sheet (lit, in the model).
7. **The map board under the Christmas tree** (the Sky Deck's first, in the tree's dais) is gone; the deck keeps its
   other board.
8. **The Food Hall's vendors** (`server/food.lua`, `client/food.lua`, `web/food.html`). The six booths -- Sushi, Ramen
   Bar, Tacos, Steakhouse, Noodles, Cafe -- are vendors: E at a booth's order point opens its menu (a NativeUI page:
   each dish, its price, how many are left, your balance). **Buy** takes the price from your account through the RP
   framework (`money`: opx_infinity's `cash`) and hands the dish over as its item (`AddItem`: burrito, chips, coffee,
   nicola, water); the stock is held while the payment runs and given back if it fails, the money refunded if the item
   cannot be given. **Staff** (the staff tab): stock a dish up (+1, +10, +50), set its price, stock everything, open or
   close the venue. The stock and prices are kept in the resource's store across restarts. Each booth has **televisions**
   (the game's own TV, real channels) hung from the hall's ceiling on drop rods over its counter facing the stools (two
   over each long counter, one over each kiosk) and **stools to sit at** (51). Logged: every menu opened, every sale or
   refusal with why, every staff change; `/cp_food`.
9. **Seats that sit** (`server/seats.lua`, `client/seats.lua`). **The opera's sitters floated**: the posture was played
   standing at the seat row's top (`standAt`), so the body sat a foot or two over the seat. Open77 puts the body on the
   floor under the anchor, so the anchor is the floor under the seat's pan now, without `standAt`, and each seat's
   collision is a back (1.1 m) and a low pan (0.40 m) instead of one block (`build30_theater.py`). **Every bench** along
   the palace's walkways (343) gives two places to sit the same way, its collision split into back and seat, and the
   Food Hall's stools (the `barsit` posture): E at one sits you down, E again stands you up (back where you were).
   `/cp_seats`.
10. **VANTA//OS on the desks** (`resources/open77_vantaos`, `server/vantaos.lua`). The monitoring office's four operator
    desks and the maintenance security desk each have a VANTA//OS console (Open2077's shared desktop: one operator at a
    time, E to use it, the others watch) in place of their three monitors. `crystal_palace` places them through
    `open77_vantaos`'s `place` export in the palace's bucket, again whenever it restarts, and tries every 15 s until it
    runs. It needs Open77's `open77_worldui` (and its `open77_interactions`); the deploy kit installs it with the palace
    and lists them when the server has them unlisted ([deploy](#updating-and-rolling-back)). Its screen draws on game 2.5
    (Open77's world screens); on 2.31 the console's body shows. `/cp_vantaos`.
11. **Orbital Air: book a flight to the palace** (`server/flights.lua`, `client/flights.lua`, `web/flights.html`). At
    NCX Spaceport, where the owner stood (-3564.84, 384.03, 32.87), Orbital Air's desk: E opens the booking menu --
    Economy 250, Business 750, First Class 2000 eddies, your balance. **Pay & scan hand**: paid through the RP framework,
    then your hand on the scanner (3 s, the hand-raise gesture, IDENTITY CONFIRMED), then **the launch** -- a camera on
    the pad watches the shuttle climb into the sky on its plume of fire and smoke, the ground shaking, fading out
    high up -- and **you arrive seated** in a shuttle cabin docked at the Sky Port (the camera looks out of the ship
    first), the airlock in front of you: E stands you up. A flight that cannot board is refunded; one flight per player
    every 30 s. `/cp_flights`.

### r37.2: walkways clear, staircases closed, desk monitors turned, mp3 and mp4, the phone off (r37.2)

From the server owner (2026-12-02, after r37.1): "there are some collisions in the walkway of the elvators fix also fix
all the staircases through the palace the frame of them you can see right through it at certain angles fix add the tv
scripts needed to the crystal palace repo and push all changes to the github repo", then "there are some golden rodes
radnomly placed in the admin dome remove them", "there is a chair overlapping with a tree in admin dome", "fix all the
monitors on the desk through out the palace they all are backwards and need to be flipped", "add mp3 and mp4 to the
palace audio" and "remove the base game phone i keep getting messages from aera fix". What changed
(`generator/build372.py`; `crystal_palace` 0.34.0):

1. **The lifts' walkways clear.** Every stop of every lift was measured: straight out of each landing door, the door's
   width, 5 m out, from 15 cm over the floor to 2 m -- nothing but the building may stand there (`tests/world_checks.py`,
   91 landings). Two things stood in one: the Palace Core's second valve manifold in the NCART Palace Core lift's door
   (now at 157.8 degrees along the wall, `build36_core.py`), and the arrivals hall's refreshment bar -- its end stools
   4.6 to 6 m straight out of the NCART Arrivals Hall lift, the bar's corner at 3.8 m. The bar moved 2 m along the hall
   with everything of it (counters, back-bar, shelves and their stock, stools, lamps, lights, signs, collision), its two
   bins and the lights package's counter lines; nothing else touches it where it stands now.
2. **Every staircase closed.** The 43 floating stairs (the 35 penthouse mansions', the 8 Staff Residences') were open
   frames of game pieces: treads hanging free of any stringer, a stepped glass panel every three treads whose frame
   blocks floated beside them, a slot by the mansions' party walls that only invisible collision filled -- from the side
   or from below you saw through them. Each has one closed frame made for it now (`generator/models/m_stairs.py`, three
   models imported into NCWE): a solid stringer carrying a continuous glass balustrade and a handrail on each open side,
   a riser under every nosing, a soffit under the whole flight, an end plate under the landing's edge, and the mansions'
   steps carried on to the party wall (its line measured on every one: 2.50 m off the stair's middle). The server room's
   spiral stair in the Head Admin Dome -- thin tiles with gaps between, glass panels on both sides -- is one solid model:
   40 solid steps, helical stringers inside and out with glass and a handrail on each, its landing at the room's door,
   and a fascia round the platform's rim. The old pieces are gone (408 glass panels; the spiral's 40 treads and their
   undersides, 80 railings, its landing); every tread's and railing's collision stays as it was, so the stairs walk as
   before. Every face of the new models points out (closed solids: nothing to see through from any angle).
3. **No gold rods in the Head Admin Dome.** The Sky Deck dome's giant baubles hang on gold cords from its crown -- the
   inner ring's cords reached up through the crown into the Head Admin Dome above it, standing 1.8 m out of its floor;
   they hang from the crown's ceiling now. And the DJ booth's four moving heads each drew a solid gold cone down to the
   floor (the game's beam mesh): the cones are gone, the heads' coloured spots stay.
4. **The dome's lounge out of the palm.** A sofa of the dome's view lounge stood 0.73 m into a palm's gold planter; the
   lounge is at -135 degrees now, midway between the palms at -155 and -115 (`build5_new.py`).
5. **The desk monitors face their chairs.** The game's desk monitor model has its screen on the side the placements
   turned away from the desk: every one faced the wall. 66 turned 180 degrees about their own footprint (the same place
   on the desk): 50 in the station -- the offices, the Head Admin Dome, the Staff Residences' studies, the server room,
   the monitoring desk, the maintenance level's security desk -- 10 in NCART's station offices and 6 at the Sky Port's
   checkpoint desks. The hotel reception's two faced the receptionists already and stay. The world checks measure every
   screen's side against the chair at its desk (68).
6. **mp3 and mp4 links for the palace's music** (`server/music.lua`, `client/music.lua`, `web/music.js` 0.34.0). Where
   staff paste a YouTube link (the DJ booth's panel, `/cp_music`) they can paste a direct https link to a sound or film
   file: mp3, m4a, aac, ogg, opus, wav, flac, mp4, m4v, webm or mov (the link's path ends with it; a query after it is
   fine; at most 600 characters, `music.maxFileLinkLength`). Each game's music page plays the file itself, in step with
   the server's clock like a video: silent until it is at the palace's place in it, faded in, looped when it is alone in
   its place, else played once and the server moves the place on when it ends (the games tell it the file's length). A
   file the page's browser cannot decode -- the game's browser has no H.264 or AAC decoder, so most mp4s -- goes
   through the game's own decoder: the page asks Open77's `/op77/media/probe` what it is and how long, then plays
   `/op77/media/stream`, the file as WebM from the palace's place. A file that stalls is loaded again where it stopped
   (3 times in 10 minutes). Files queue, skip and go back like videos; the DJ booth's screens show a file's name and its
   site; the store keeps file links (escaped) across restarts. A link that is not https, has spaces or quotes in it or
   names no sound or film is refused with why; a file a game cannot play is said once in the server's log, and whoever
   set it is told in game. In the game's log: `music: playing file Night Drive.mp3 (sector L1) at 35% ...`, the page's
   `loading the file ...`, `the game's decoder plays it (...)`, `playing through the game's decoder: at 3 s, ...`.
7. **The base game's phone off** (`client/vanilla.lua` 0.32.0, `vanilla.phone`). Open77 refuses the base game's phone
   in a multiplayer session, but a client mod that brings the base game's missions back into a session (its line in
   the owner's game log: `missions restored in this session (outermost wrapper: phone, ...)`) puts the phone back with
   them -- the base game's characters calling and texting. Each game now hides the phone's HUD row
   (`Open77.hud.setVisible("phone", false)`: a text waits unseen, a call shows nothing) and sets that mod's own switch,
   the quest fact `opx_quests_off` = 1, with the game's own `SetFactValue` through `Open77.rtti` (permission
   `rtti.native`) once the world is there: read first, set, read back, then read every 30 s and set again if it is ever
   found back at 0. Every piece the mod restored goes back to Open77's refusal. `vanilla.phone = true` shows the phone
   again and gives the switch back to what it was. Logged: `vanilla: the phone: the missions mod's switch
   opx_quests_off = 1 (set (start), it was 0; read back 1): ...`, or why not yet (`... not set yet -- reading: no game
   instance yet ...`, tried again every 3 s); `/cp_vanilla` prints the phone's line.

### The televisions: open77_media (r37.2)

The TV rooms are `open77_media` (0.1.4): a television is a prop with a web page on its screen -- the prop an ordinary
world prop (`Open77.props`), the screen an `Open77.media` binding of a page onto its screen (the way the DJ booth's
screens are drawn since r37.1). F5 at the nearest set (another key: `/tvkey <key>`) opens its panel -- the link, the
curtain and its reveal, every set in the world -- and `/tv` opens it with no key. The catalogue has televisions,
monitors, screens and frames up to a 150 ft cinema screen, each with its own reach; the server pushes an ad blocklist
to the game's browser and keeps venue sets. `resources/open77_media` is a copy of the open77-tv repository's
`open77_media`, byte for byte (some files CRLF: `.gitattributes` keeps them so), one test's example link changed and, since r45 (0.1.4),
the remote panel's page made when it is asked for and gone 30 s after it closed. Its
suites: `python3 tests/open77_media_suite.py` (Lua 5.4: the catalogue against `open77_admin`'s prop models -- a snapshot
in `tests/fixtures/open77_admin-props-models.lua`, or `--from <open77-base checkout>` for the live list -- placement,
the clock, the ACL, ad blocking, the keys, linked pages, venue sets and the client: 2526 checks), also run by
`tests/run_tests.py`. The deploy kit does not install it: a server that wants the TV rooms copies
`resources/open77_media` into its resources and lists it in `resources.load`.

### r37.1: the DJ booth's screens never black; the deck: skip, back and a queue (r37.1)

From the server owner (2026-12-02, after r37): "native ui tv at dj booth is showing blackscreen fix give audio player
ability to skip songs in playlist and que up songs". What changed:

1. **The booth's screens drawn the TV rooms' way** (`client/djbooth.lua`, `server/djbooth.lua` 0.33.0). r37 drew the
   three screens only as Open77 world screens -- the picture written into the material of a panel each game makes. On
   the owner's game they showed black: the panels went and the booth's own black ones stayed, and nothing of it reached
   the server. Now each screen is drawn first the way the server's TV rooms draw their televisions on every player's
   game, **Open77.media**: a page (`web/dj_screen.html`, the three layouts) drawn by Open77 onto a rectangle given in the
   frame of a prop the server owns. The server makes the three props as it starts (a sign 8 x 10 cm hidden in each
   screen's back box, 5.9 cm behind the picture, in the station's bucket, no collision, streamed 90 m; tried again
   every 5 s while Open77's props are not up yet, six times) and sends their ids and places with the music's settings.
   Each game binds its screen's page to its prop: the picture 4 mm in front of the booth's black panel, its side given
   (seen from the front; a game that says the player is behind it while they stand in front of it has it drawn from
   both sides after 3 s), hidden behind whatever stands in front of it. A screen whose prop never comes in (12 s near
   the stage) is drawn as a world screen as in r37 -- its NativeUI document, else its web page (now also when the
   document is never live) -- and so is every screen of a game without Open77.media or of a server that sent no props.
   **Only a screen that no way can draw stays black**, and then the game says so once on screen (`DJ booth: this game
   cannot draw the booth's middle screen (...). Type /cp_djbooth for its state.`).
2. **Each game's screens in the server's log.** Every screen's way and verdict goes to the server
   (`crystal_palace:djbooth:report`, at most 30 a player a minute) and is logged with the player: `[crystal_palace] dj
   booth: Kai (3): middle screen: live by media -- drawn the TV rooms' way on anchor #402, 9 m away (...) (client
   0.33.0; its game has media yes, world screens yes, NativeUI yes, WebUI yes)`; a screen that left a way says
   `fallback` and why, one that cannot be drawn `failed` and why. `cp_music status` lists the props and each game's last
   report; `/cp_djbooth` shows the screens' state on screen as well as in the game's log.
3. **The screens up anywhere on the dome's floor**: within 45 m of the stage (14 m up or down), down past 55 m (r37:
   32, 38 and 8 m).
4. **The deck: skip, back and a queue** (`server/music.lua`, `client/music.lua`, `web/music.js` 0.33.0). Each place's
   setting is a deck now: what plays (a video, or a playlist at one of its tracks), when it started on the server's
   clock, and a queue of links (videos or playlists, 50 at most) that play after it. At the booth's panel staff press
   **Play now** (Enter), **Add to queue** (Shift+Enter; with nothing of the place's own playing, it plays now),
   **Skip** (the playlist's next track, else the queue's next link), **Back** (the playlist's track before, else this
   song from its start), **Remove** on a queued link, **Empty the queue**; the panel shows what plays (its title once a
   game has told it, the track), what comes next and the queue with who queued each. From the console:
   `cp_music <place> queue <link>`, `skip`, `back`, `unqueue <n>`, `clearqueue`. **The server knows when a song
   ends**: each game tells it how long the song it plays is (and how many tracks a playlist has, and when one ended --
   each once a song; a game's word that a song ended counts only once the song has had its length, or 10 s when
   its length is not known), and at its end (its length and 1.5 s) the server sends every game the next song with the
   moment it starts, so players standing together go on hearing the same bar; a game that comes in later starts it where it
   is. A lone video with nothing queued loops as before (a link queued behind it plays when this time round ends); a
   playlist with nothing queued starts again from its first track; skipping a lone video with nothing queued is
   refused with why. The queue is kept with the settings across restarts (r37's kept settings are still read). Every
   skip, queue and song change is logged with who or why (`music: Kai (3): <place> -> skipped: playlist ...
   track 3 of 9 -> playlist ... track 4 of 9 (next)`, `music: <place>: the song ended (player 3's game): ...`).
5. **What comes next on the booth's middle screen**, under the artist, in the server's order: `UP NEXT: track 4 of 9`
   (with `(then 2 queued)` when links wait after the playlist), at a playlist's last track or after a video `UP NEXT:
   <title> (+N)` (the queue's next link), else `UP NEXT: track 1 of 9` or `ON REPEAT`.

### r37: the DJ booth, each place's sound, every opening framed (r37)

From the server owner (2026-12-02): "give the admin dome music booth a realistic looking proffesional dj booth design
with 3 working native ui tv also give dj booth audio visualizer that works and audio equalizer to give each place an
audio effect when playing in that location also fix all the edges around the whole crystal palace map ... do a palace
wide sweep for this issue and resolve everywhere". What changed:

1. **The DJ booth** (`generator/build37_dj.py`, `generator/models/m_dj.py`; world 1.0.34). r36's audio console by the
   dome's south glass gives its place to a club stage facing the room: a riser 7.5 x 3.3 m and 0.3 m high with steps at
   both ends; on it the DJ's counter (two players, the mixer, a laptop, two monitor speakers, headphones and a mic) and behind
   the DJ a truss with the three screens' bezels and four moving heads, each throwing its coloured spot and beam
   (magenta, cyan, violet, amber) on the floor in front of the stage; two PA stacks either side, toed in; warm spots on
   the DJ and a cyan glow under the stage's lip. Collision on the riser and its steps (walkable), the counter, the PA
   stacks and the truss's towers. The DJ's spot is the old console's: E there opens the music's panel for staff.
2. **The three screens** (`client/djbooth.lua` 0.32.0; `ui/dj_now.rml`, `ui/dj_viz.rml`, `ui/dj_zones.rml`). Each is an
   Open77 world screen (`Open77.screens`) in its bezel, drawn by a NativeUI document: the middle one (1280 x 720) what
   plays -- LIVE / PAUSED / LOADING / STARTING / CANNOT PLAY / OFF AIR, the title and the artist as YouTube gives them,
   the time and its bar, the place, the volume, who set it, the clock; the left one (1024 x 576) the visualizer -- 40
   bars with their reflection and two rings on the beat; the right one (1024 x 576) the palace's places -- the palace,
   each floor and sector with a setting of its own, with what plays there, its sound and its volume, the player's own
   place marked. They come up for a player within 32 m of the stage (and 8 m up or down) and go down past 38 m
   (`djBooth`); the bars move 15 times a second. A screen whose document draws nothing on a game within 5 s is drawn as
   a web page with the same layout instead (`web/dj_screen.html`); one never live after 15 s is taken down (the
   booth's own black panel stays). Each step is in the game's log (`dj booth: the middle screen is live: ...`), with a
   line a minute while they are up; `/cp_djbooth` writes it at once.
3. **The visualizer** follows the music itself where the game's WebUI gives a page's sound levels (Open77's
   `page:audioLevels`: four bands, read with the bars); without them -- today's Open77 -- it follows the music's state:
   a beat while it plays, a low shimmer while it loads or is paused, still when nothing plays. Logged once: `dj booth:
   levels: ...`.
4. **Each place's sound** (`server/music.lua`, `client/music.lua` 0.32.0; `music.effects` in `shared/config.lua`). A
   sound is an equalizer (bass, mid and treble, -12..12 dB) and a room (its echo's mix, size and damping); nine
   presets: Flat, Club (deep bass), Grand hall, Walkway (light echo), Lounge (soft), Casino (bright), Opera house, Spa
   (warm, muffled), Old radio. Staff set one for the palace, a floor or a sector at the booth (the panel's "Set sound")
   or with `/cp_music <all|floor:<id>|sector:<id>> fx <sound|none>`; kept across restarts, logged with who set it. A
   place without one takes its sector's default -- Club in the dome, the nightclub and Cloud Nine; Opera house in the
   opera; Casino in the casinos, the Galleria and the VIP rooms; Spa on the pool deck and in the spa; Lounge in the Sky
   Lounge and the hotel; Grand hall in the arrivals hall, the Sky Port and Sky Deck, the gangway and the penthouse
   promenade -- else Walkway. Each game plays the music through the sound of the place where its player stands, **once
   its WebUI gives pages sound effects** (Open77's `page:setAudioEffects`, proposed to Open77 with this release); until
   then the music plays as it is and the game says so once in its log (`music: the place's sound ... is not applied`).
5. **Every opening framed** (`generator/build37_frames.py`, `generator/models/m_trim.py`; world 1.0.34, lights 1.0.7,
   NCART 1.0.6, theater 1.0.2, casino 1.0.5). The owner: "the frame around it isnt properly structured often looking
   slopy or outright unpolished". The frames were stacks of the game's pieces squashed to fit -- r20's jambs, heads,
   architraves and light lines, build7's glowing door posts, r22's pillar columns and wall-module lintels, r16's pillar
   squashed into a slab with a glowing trim stuck on it, the shafts' wall module whose ledge and brackets became strips
   round the landing doors. Each is now one model made for its opening (38 models, imported into NCWE), at the
   opening's own place:
   - **every lift landing** (91: the station 30, NCART 48, the opera 10, the Palace Core 3): one frame hugging its door
     -- the door's own opening 8 cm larger round it, a reveal, a chamfered architrave with a light groove, a threshold;
     the common lift's call panel in its widened jamb;
   - **the Grand, North and West Lifts' portals** (20): chamfered columns on r22's places with a light line, a lintel
     with a recessed sign band (the letters in front), a cove light; their collision kept;
   - **the landings' glass posts** (124): mullions with their light line in their face;
   - **every sliding door** (685: 174 set into a wall, 511 in a narrow one): a portal -- the wall made thick round it
     (0.60 or 0.30 m), its pockets (1.5 m where nothing stands; cut short by a wall across them, furniture or the next
     door's portal; two doors on one wall meet halfway), its head, light grooves on both faces, collision on the
     pockets; the room numbers and small signs at the doors moved onto its faces, the loose pylons beside the
     penthouses' and NCART halls' doors gone (96);
   - **every storefront** (36): a deep surround with its lining behind the leaves' track, a transom rail at the door's
     head over the glass's frames, mullions beside the door, kick rails;
   - **the lifts' shafts** (6,133 wall pieces: the station 4,484, NCART 1,398, the opera 198, the Palace Core 53): a
     plain panel with shadow bands at its edges, each where the module was.

   Looked at in NCWE Studio round the Grand Lift's landings, the opera's towers, an NCART hall's lift and the core;
   the world checks measure every one.

### r36.5: no stutter by the city's stations, the music played through (r36.5)

From the server owner (2026-12-02, after r36.4): "the audio on the palace p[layer isnt playing tracks from yt link fully
fix and they appear to freeze and play", "also when im in the city on the desktop near a ncart station i can notice very
noticable stutters and frame drops", then "i just got overlapped on the same rail by the base game train". What
changed:

1. **The base game's trains, watched for instead of searched for** (`client/vanilla.lua` 0.31.4). r36.4 found them by
   running Open77's vehicle scan -- the engine's whole targeting search, 24-44 ms in a crowd -- every 2.5 s by the
   rails: at every station, in its crowd, a hitch every 2.5 s (every second for 10 s after a find); and a train could
   still come through between two looks (one coming at a rider's train closes 150 m in under 4 s). Now the rails are
   **watched by rays**, all the time, across them (`Open77.world.raycast`: dynamic things only, naming what they hit --
   a physics query, microseconds): spots every 15 m along every line's path (the rails lines share, once: 1145
   spots), those within 250 m of the player, 12 rays every 250 ms (3 a frame), 1.8 m over the rails, 6 m each side --
   the rails round the player in about a second. The scan runs
   only when a ray finds a vehicle of the game's own on the rails -- once, as tight as the ray's distance allows -- and
   the train in it is handed back as before. A car on the rails (a level crossing) is left alone and its rays ignored
   for a minute; a vehicle the scan does not offer, 20 s; a train just removed, 5 s (the engine is taking it away).
   A **check** -- the scan nobody asked for, 60 m then 150 m in turn -- still runs by the rails: every 6 s until a ray
   has found a vehicle (stretched up to 12 s while the checks are slow), every 12 s until a ray has found a train
   first, then every 2 minutes. A train a check finds within 100 m that no ray had found is a **miss**: 3 misses before
   any ray has found a train and the rays are taken to be blind on that PC -- the **timed looks** come back (r36.4's:
   a look every 2.5 s, every second for 10 s after a find, up to 5 s while slow; `config.vanilla.trainScanMs`). So
   do 20 failed rays in a row, a game without the ray, and `config.vanilla.trainWatch = false`. Logged: the watch's
   start, the first vehicles the rays find and what each look found, the proof, every miss, and a line a minute with
   the rays' count and cost; `/cp_vanilla` shows the watch.
2. **The city's NCART trains** (`client/citycart.lua` 0.31.4): a train's six props are made when it comes within 700 m
   and removed only beyond 800 m -- a train running along the edge of the view is no longer made and removed again and
   again.
3. **The music played through** (`web/music.js`, `client/music.lua` 0.31.4). The player page is painted 30 times a
   second (r36.3's 5 starved YouTube's player: it stalled). A video seen for the first time (its length not known yet:
   loaded from its start to learn it, then at the palace's place) is **silent until it plays at the palace's place** --
   its first seconds and the jump (a freeze, then the music again elsewhere) are no longer heard; 10 s at most, then it
   is heard from where it is. A step over a floor's or a sector's edge changes the music only once the new place has
   held for 3 s (a stair, a lift, a ramp no longer cuts it off and starts it again); the same video or playlist set in
   two places plays on across them (only the volume follows). A buffering that still moves on is never called stuck,
   and a load gets 30 s (r36.4: 10). Each stall is logged with how long it lasted and where, and every 30 s while it
   plays: where it is, how much is buffered ahead, the quality, the volume and the last minute's stalls.

### r36.4: smoother everywhere, and the music comes back (r36.4)

From the server owner (2026-12-02, after r36.3): "fps is better on desktop" -- and, on his laptop, "even when i turn the
graphics down still low fps with super hard stutters ... optimize everything". What his games' logs showed, and what
changed:

1. **The base game's trains** (`client/vanilla.lua` 0.31.3). Open77's vehicle scan (`Open77.vehicles.adoptable`) runs
   the engine's targeting search over everything the world has streamed (any kind, hit zones included), whatever the
   radius -- Open77's own notes measured that search at 24-44 ms in a crowd at 30 m. r36.3 still made two of them every
   half second within 300 m of a line: most of the city. Now they are looked for only by the rails themselves (within
   60 m of a line's path, 25 m cells), **one look a tick** (60 m, then 150 m, in turn), a tick every **2.5 s**
   (`config.vanilla.trainScanMs`), every 1 s for 10 s after a train is found, and up to 5 s while the looks are slow
   (over 8 ms). The census (a world query) only on `/cp_vanilla census`. The minute line says the tick it ran at.
2. **The Christmas glows** (`client/xmas.lua` 0.31.3). Open77 makes a light prop's entity again for every change of its
   light -- his desktop's log of the Sky Deck: 3650 light entities made in 35 minutes, 160 a minute, each a load and a
   spawn for the game (Open77's "entity traffic hitch"). The four glows and the lamp are lit once and never switched now
   (a parked one is 3 km out in space), and the props move a little less often (the cars and the lamp every 33 ms close
   by, 66 ms further; the strands every 100 ms). The summary counts the light changes spared.
3. **The music** (`web/music.js`, `client/music.lua` 0.31.3). His game played the staff's 4 h 20 min mix from its start,
   went to the palace's place in it (2 h 43 min, a seek) -- and YouTube gave up there 20 s later, error 5, every time:
   silence. The palace's place is now reached by **loading the video there** (`loadVideoById` with `startSeconds`; a
   video's length is kept, so a second visit loads there at once), and a video that will not play is **brought back**:
   an error YouTube can get over (5; not "gone" or "not allowed here") or a load still not playing 10 s after it was
   asked for loads it again -- from its start when the palace's place failed (then not in step with the others, said in
   the log), else a few seconds on from where it stopped -- up to 3 times in 10 minutes, before the error reaches the
   game. An error also stops the watchdog's asks to play (r36.3 asked 8 more times).

On the laptop the palace's scripts were already down to about 0.1 ms a frame in r36.3 (Open77's own cost lines); its
remaining frame time at the Night City spawn is the game's own drawing of that room (the TV room's 150 ft cinema screen
takes it from ~13 fps to ~2 when in view).

### r36.3: the frame rate back (r36.3)

From the server owner (2026-12-02, after r36.2 went live): "fps is super low now". Two things r36.2 made work cost every
frame:

1. **The music's page** (`client/music.lua` 0.31.2). It was one full-screen page -- the game window's size (2560 x 1600 on
   his laptop) -- composited over every frame, and once YouTube could play in it (r36.2) the browser repainted all of it
   30 times a second. The player is now a **world-screen page**: exactly 356 x 200, never drawn over the game's picture,
   painted 5 times a second -- only its sound is wanted. The staff's panel is its own full-screen page, made the first
   time someone opens it and empty (so free) while it is closed.
2. **The base game's trains** (`client/vanilla.lua` 0.31.2). r36's scans had never run; r36.2's did, everywhere -- on the
   palace too, where a 200 m look round the player takes in thousands of the station's objects, twice a second. They
   are looked for only near the city's NCART rails now (within 300 m of a line's path, from `CrystalPalace.city`) and
   never on the station: a 50 m look every half second, a 110 or 200 m one every 2 s, the census once a minute at 100 m.
   Every scan is timed (`Open77.time.monotonic`): a line a minute with the count, the average and the longest, and a
   scan over 8 ms said at once (`vanilla: the base game's trains: a slow scan: ...`).

### r36.2: the music plays, the base game's trains go, the Sky Port in the spawn menu (r36.2)

From the server owner (2026-12-01): "i dont hear the audio from the crystal palace audio fix also the base games train
cart still rides right past me on the same rail i said disable it that means disable fix also only the sky port needs
to show as option for crystal palace in spawn menu". His game's log from that evening said why for the first two:

1. **The music** (`client/music.lua` 0.31.1, `web/music.*`): `YouTube cannot play nil here: error api (YouTube's player
   could not be loaded)`. The music page was made with Open77's default `strict` page policy, under which the browser
   refuses every Internet script and frame -- YouTube's player API never loaded, whatever staff set. The page is made
   with the `media` policy now (YouTube's player script and its frame, as Open77's TV page), anything a policy refuses
   is logged (`music: page: the page's policy refused ...`), the player is YouTube's minimum size (200 px, hidden), it is
   told the page's origin, a player that sits unstarted is asked again to play, and a line a minute says where it is and
   how loud. The settings are asked for until the server answers (the first ask can be refused while the resource is
   being prepared). A link YouTube refuses in players' games (its owner does not allow it on other sites) is told to
   whoever set it, in game (`server/music.lua` 0.31.1). New settings start at 50% (was 35%), and far from a speaker the
   music is half as loud (was 0.35). `tests/music_page_test.py` serves the page under both of Open77's policies (the
   strict one must refuse YouTube, as it did in game) and `tests/music_youtube_live.py` plays a real video from the real
   YouTube under the media policy: playing, moving on in step with the server's clock, at the game's volume, stopping.
2. **The base game's trains** (`client/vanilla.lua` 0.31.1, permission `world.query`): every scan in his 35 minutes
   failed, `world_query_layout_unknown` (720 times): Open77's vehicle scan reads the engine's targeting parts and refuses
   to run until that reading is proven -- and only a world query proves it (`Open77.world.nearby`, a look round the
   player), which nothing in his game ever made. Each game now makes a 5 m look at the start and whenever the scan says
   the layout is unknown. The scan is also tightened against Open77's own bounds (it examines 64 vehicles and returns
   the nearest 32): a 40 m look every half second and a 90, 150 or 200 m one in turn, so a train beside the player is
   found in a street of parked cars; every train the client can name goes (the ambient public trains, the metro ride's,
   the quests' trains, monorail and maglev); a train still there after its removal is logged; and every 30 s a census of
   what is round the player (`world.nearby`'s engine classes) names any train-like vehicle the scan does not offer.
3. **The spawn menu** (`config.spawn.menu.spots`): the palace's only place is the Sky Port (a dock's shuttle cabin, the
   docks taking turns); NCX Spaceport and the 19 NCART stations stay, and staying where you are. 21 places.

### The owner's r36 list (r36)

From the server owner (2026-12-01): "opera house room - collision on chairs and isle down the middle / door way floors
need fixing I can see through them / elevators to upper floors instead of stairs / statues in the opera lobby , little
more decorations / ncart station needs elevators down instead of stairs to save room and space and make it not look so
hidious also try to hide the doors dont have them sticking out in the middle of hallways pool table script isnt working
right when i shoot the ball nothing happens fix make new slot machine games fully working end to end also add mall style
hallway audio all throughout the palace with speakers placed in the corners and close to roof wire it up to the admin
dome so staff can play audio through a youtube web link make sure staff can properly manage it and adjust audio and
change it for each sector and floor remove the trees in the penthouse walkways next to cinema and staff penthouses those
trees dont fit in the hallway / TRAIN SYSTEM - ELEVATORS NO STAIRS / sTATION OFFICE - DESK IS BACKWARDS - DECORATE THE
STATION OFFICES / COLLISION ON PLANTS IN TRAIN STATION / MAINTENANCE LEVER - SCREENS BACKWARDS IN SECURITY - MAKE SCREENS
WORK FOR CAMERAS DOWN HERE TOO / MEDBAY NEEDS MORE ROOMS FOR STORAGE AND ACTUAL HOSPITAL ROOMS FROM A HOSPITAL / THE
PALACE CORE - ENGINEERING SECTION NEEDS TOO LOOK LIKE A WORKING CORE OF A SHIP WITH PIPES MOVING PARTS STEAM ASWEL AS
LADDERS AND UPPER PARTS AND VENTS TO CRAWL THROUGH ASWEL AS DATA PANELS AND , A LINEAR WALKWAY THROUGH IT ASWEL AS LINEAR
VENT SYSTEM AND PIPING, / CLOUD 9 POOL TABLE - BAR TO LEAN ON FOR THE CUES TO REST AGAINST , MAKE THE LAMPS HANG FROM THE
CEILING INSTEAD / XMAS TRAIN - INCREASE SIZE OF TUNNEL - DEBUG WHETHER THE TRAIN SPAWNING AND DESPAWNING THE ENTITIES IS
GIVING LACK TO OTHER AREAS OF SPAWNING OR NOT OR OVERLOADING / THE MAP - IMPROVE THE DETAIL TO BE 3D LOOKING"; and,
while it was being built, the NCART ride's freeze near its end, the occluders left round the stations, the city NCART's
exits and chosen stop, the base game's quest, radioport, NCART gates and trains, and a spawn menu.

1. **The opera** (`generator/build30_theater.py`, `crystal_palace_theater` 1.0.1): every run of seats -- a row between
   two aisles in the stalls and the tiers, each box's rows -- has its collision, from just in front of the seats to
   behind their backs; `client/opera.lua` puts a card on the nearest seat ("Take a seat - E") and `server/opera.lua`
   sits the player in the nearest free one and stands them back in their aisle. The stalls have an aisle down the middle
   (8,970 seats in all), the doorways from the foyer floored through, and each tower holds a lift (NCWE's common
   elevator, five stops: the foyer and the four tiers; `server/lifts.lua` runs both) with a lobby at every tier instead
   of the spiral stairs. In the foyer: two lions, two water and two lady statues on plinths with their lights, palms,
   paintings, stanchions and the name over the doors.
2. **NCART's lifts** (`generator/build36_ncart_lifts.py`, `crystal_palace_ncart` 1.0.5): every one of the 24 stations'
   entrances is a lift in a shaft of the palace's own (Arasaka panels, glowing posts, NCART over the door), its back
   against the room's wall, its door into the room -- no stairs, no booth, no door standing in a corridor; at the
   platform a lit passage with the turnstiles leads to it. The server adopts all 24 (35 lifts in all with the station's
   8, the opera's 2 and the Palace Core's: `/cp_lifts`). In the Penthouse Line's halls the station office's desk faces
   its chair (it stood the other way round), with two screens, a rug, a visitor's chair, a glass cabinet, lockers, a
   palm and a desk lamp's glow; every planter in a station has a collision box. A floor's name is at most 40
   characters (Studio would not open a project with a longer one: the world checks see to it).
3. **The NCART ride onto another line** (`shared/ncart.lua`, `client/ncart.lua`): r30..r35 waited at the other line's
   signal for that line's train to pass, up to a whole cycle of the line, and cut into its last car under a fade ("waiting
   for Penthouse Line next", a black screen). Now the car backs down the spur past the turnout onto the other loop,
   changes ends and runs on by itself: express to the destination's platform when the line is clear for it, or behind
   that line's train to couple on as its third car where it stands at a station; it waits at the signal only while that
   train is about to pass. No cut, no fade. The car's screen says "Passing ..." for a station it runs through.
4. **No occluder round the NCART stations** (`generator/build36_ncart_occl.py`, after every other build step): every mesh
   of every project within 30 m of a platform (three places along each) or 20..25 m of an entrance and its shaft, within
   15 m up or down, occludes nothing (7,344 of the station's, 1,649 of the casino's, 1,076 of the lights' with their
   speakers; NCART's own since r31); the places go to the layout and the world checks look at every project.
5. **The Medbay** (`generator/build36_medbay.py`, `crystal_palace_casino` 1.0.4): r20's open ward taken out; along the
   ring's outer side eight patient rooms (each a hospital bed, a monitor on its cart, an IV pump and a stand, a
   curtain, a visitor's chair, a wardrobe, a TV, a medkit, its own lights and a ROOM n plate over its door), a supplies
   room and a pharmacy store (shelves of medical stock, fridges, lockers, wheelchairs); on the inner side an equipment
   store and the operating theatre (the surgical chair under its booms, the anaesthesia machine, trolleys of trays and
   tools, a cabinet, a scrub sink, a screen); twelve doors (D719..D730: the door list is 730), ceilings, solid walls
   and furniture.
6. **The Palace Core** (`generator/build36_core.py`, `generator/models/m_core.py`, `crystal_palace_casino` 1.0.4): a
   catwalk 6 m up along the outer wall and another 12 m up, deck plates on rods from the ceiling, railings with gaps at
   the ladders, landings at the lift; a ring catwalk round the reactor at 6 m joined to the first; five ladders (floor
   to 6 m, 6 to 12 m); a lift (Palace Core, Palace Core - level 1, - level 2); a crawl duct along the 12 m level from
   both its mouths ("DUCT") to a vent chamber with an exhaust fan in its opening, low enough to crouch through; pipe runs
   along the wall, risers by the generators, four manifolds venting steam with more steam at the pipes' joints; two
   overhead ducts the hall's length, ceiling and wall fans turning; twelve data panels with their glow. The signs moved
   up over the catwalks. Nine models made for it, imported into NCWE.
7. **The palace's music** (`server/music.lua`, `client/music.lua`, `web/music.*`; the speakers: `generator/build36_audio.py`
   and `speakers36.py`, `crystal_palace_lights` 1.0.6): 997 speakers placed corners first, close under every area's
   ceiling, and an audio console in the Head Admin Dome. What plays is a YouTube video or playlist set for the whole
   palace, a floor (by height) or a sector, each with a volume; the most precise wins where a player stands, "stop" is a
   silence that wins the same way, "clear" hands a place back to the wider setting. Each game plays it on its own hidden
   YouTube player, the video in step with the server's clock, faded on a change, louder near the speakers. Staff: E at
   the console or `/cp_music` (the panel), or `cp_music <all|floor:<id>|sector:<id>> <link|stop|clear|volume <0-100>>`
   from the console; the settings are kept across restarts, every change logged with who made it. `/palacemusic
   [on|off|0-100]` for the player's own volume.
8. **Slot machines** (`crystal_palace_games` 1.3.0: `server/slots.lua`, `shared/slots.lua`): each of the Galleria's
   1,536 slot machines is a one-seat table playing its look's game -- NEON SEVENS, CRYSTAL FORTUNE, COMBAT ZONE, NIGHT
   CITY JACKPOT: sit on its stool, pick a stake within the machine's limits, spin; the server stops the reels, pays the
   lines, the scatter (free spins at the stake that won them, every win multiplied) and the jackpot; NIGHT CITY
   JACKPOT's progressive pool is one for all its machines, fed by every stake and kept across restarts. **Pool**: the
   table's loop read `os.clock` on the server, where there is none -- it died at the first shot; now the shot plays.
   Cloud Nine's table has a rail to lean the cues on and its lamps hang from the 7 m ceiling.
9. **The spawn menu** (`server/spawn.lua`, `client/spawn.lua`, `ui/spawn.rml`): no fixed spawn on join; once the player
   can be moved and any character framework's own placement has landed, the server offers the places (ids, names and a
   line each, never coordinates); the menu comes up when nothing else is on the screen (a new character's own menus
   first), Up/Down or the mouse choose, Enter goes, Esc stays; the countdown is the server's.
10. **The base game's pieces off** (`client/vanilla.lua`, `config.vanilla`): the tracked-objective panel and its route
    (the "Welcome to Paradise" quest), the pocket radio's wheel (the radioport), the prompts of the base game's NCART
    gates at the city's stations, and the base game's own trains on the city's NCART rails (each game hands them back
    to the population system as they come near: never the server's own vehicles nor one a player sits in);
    `/cp_vanilla`.
11. **The city NCART** (`server/citycart.lua`, `client/citycart.lua`): a rider is set down 3.5 m on from the station's
    arrival marker, outside the gates, with a way out; the strip and the message name the stop chosen (a journey with a
    change says where it changes: r33..r35 named the change as if it were the destination).
12. **The maintenance level's CCTV** (`generator/build18.py`, `build28b.py`, `server/cctv.lua`): the security office's
    screens face the room, six of them a camera wall of its own (CCTV 7..12) that its staff are granted as in the dome,
    each wall cycling through all the cameras; the level's three cameras hang tilted down.
13. **The penthouse walkways** (`generator/build13.py`, `build14_staff.py`): no palms in the promenade round the cinema
    or in the staff promenade.
14. **The Christmas train** (`generator/models/m_xmas.py`, `client/xmas.lua` 0.31.0, `crystal_palace_xmas` 1.0.2): the
    tunnel's arch 2.0 m wide and 1.8 m high (the train is 1.375 m high; every car slid through it clears it); the
    train's 14 props made once and kept -- going away parks them 3 km out in space, coming back puts them on the track
    (r29 made and removed all 14 every time a player came within 90 m or left 110 m, and a prop the game would not make
    while the world loaded stayed missing); they move every 30 ms close by, every 60 ms from across the deck; what they
    cost (the making, each step, the moves a second) is in the log and `/cp_xmas`, and `/cp_xmas off` parks them to
    compare.
15. **The 3D map** (`generator/gen_maps.py`, `generator/mapview.py`, `client/maps.lua` 0.36.0): each level seen from the
    south, looking north and down (an orthographic view tilted 42 degrees, the heights stretched on the rings' big
    pictures): every area a floor plate with its edge's thickness and cut-away walls (the ring's hull high behind, low
    in front; the glass see-through), the walkways and bridges at their heights, the lifts as lit shafts, NCART's
    entrances as pins in their line's colour, the map boards as posts, the domes' glass, the opera's stage, stalls and
    tiers; names on the floors, or beside the ring where a floor is too small for them; a glow under the level, stars
    behind, a legend of little blocks, a north arrow on the floor and the levels' stack with this one lit. The marker:
    `toPicture` adds the player's height over the level's floor (times the level's `tilt`) to where the floor puts
    them, so it stands on a walkway 13 m up too (`tests/maps3d_test.py` finds every map board's post where the game's
    formula puts the board).

### NCART's two tracks (r32)

From the server owner: "the server is spawning multiple cars on the same track we cant have that add another track
alongside the current to deffreinatiate between the two". Each of the four lines ran three or four trains round one
track; now every loop has two tracks and one train on each.

1. **The tracks** (`generator/build29_ncart.py`): track A is the loop as before, the platforms' track. Track B is its
   mitred offset 6 m across (`NC_B_OFF`): outside the Palace and Penthouse Lines' loops (their platforms are inside),
   inside the Ring and Resort Lines' (theirs are outside) -- always the side away from the platform. B has its own
   troughs (666 of them), its own ride floor (458 more boxes), the tunnel's wall and lamps on its far side, the
   stations' far wall, signs and line board beyond it, two tunnel mouths at each station end; nothing stands between
   the two tracks. Every station's sector widened to take B in.
2. **The timetable** (`shared/ncart.lua`): each line has two tracks (`NC.lines[id].tracks`), train 1 on A and train 2
   on B. B's train stands at the same stations in the same order, across from A's (`sB`, the station's place on B),
   and stands a little longer or shorter at each (its dwell = 20 s + the difference of the two laps over the number of
   stops), so its lap is exactly A's; it runs half a lap after train 1. The two trains of a line never stand at one
   station together. `NC.trackOf`, `NC.dwellOf` and `NC.trackName` answer for any train; `NC.pointAt`, `NC.unitAt`
   take the train (its track) too.
3. **Boarding**: E on the platform boards whichever train stands there -- the near track's (A) or the far track's (B),
   the ride in the train as before (r31), on that train's own track. The platform screen doors open for the near
   track's train only; the far track's opens its own doors across the near track, and its doors' sound plays on it.
   The prompt reads `Far track - Doors open N s - E: this line's stops`, the board `DOORS OPEN N s · FAR TRACK`
   (`ON ITS WAY · FAR TRACK` before it comes).
4. **To another line**: the train elevator's spurs meet track A, so a ride to another line takes the near track's
   train (`NC.rideSchedule` answers `far track` for train 2), and it changes into the other line's train 1. Asked from
   the far track's train, the server refuses with the wait: `this train stays on the Palace Line -- for the Resort Line
   take the near track's train (in N s)`; the stop list marks another line's stations `near track's train only`.
5. **The Ring and Resort spurs** (`generator/build29_ncart_lift.py`): they leave track A inwards and cross track B on
   the level inside the loop's tunnel, then run beside it a while; they stay level until their tube is clear of B's
   trains (12 m off A: B's 6 m, its cars' 2.58 m and 0.25 m more, the tube's 3.2 m) and only then climb at 10 % (the
   climb 94.6..279.1 m along the Ring spur, 94.6..164.1 m along the Resort spur). The station's hull is cut along the
   spurs' new profile (world 1.0.32: 35 cut boxes for NCART, 377 in all; the hull's main part 65,518 vertices of the
   game's 65,535, measured in NCWE Studio before the export). (r42: the spurs run wider; r44: that hull is gone, the ring
   hulls leave the spurs' way open.)
6. **Checked**: the world checks follow both tracks of every loop every 2 m, at the car's sides and middle and three
   heights, through every project's collisions (nothing solid in either track's way), the ride floor under every chord
   of B, B's troughs on B's line, and every ride on the far track's train every 2 s (a floor under the rider, room
   over it); in NCWE Studio 700 rays along track B's station straights, the chords by the spurs and a sample of the
   tunnels hit nothing. `tests/ncart32_server_test.lua`: a whole lap of every line every 0.5 s (train 1 on A, train 2
   on B, never nearer than half a lap), the far track's train boarded and ridden on track B, a ride to another line
   from the far track refused with the near track's train's time, the doors' track.
7. Logged: the start line `[crystal_palace] ncart: tracks: PL: A 1756.8 m, B 1794.5 m (6.0 m outside), a lap ... s, B
   stands ... s a stop; ...`; every ride `boards train 2 (track B) of the ...`; the doors' messages carry the track;
   `/cp_ncart` lists each train's track. In the game: `train 2 (track B) of the ... comes into view`, `NC8: train 2
   stands on the far track (B): the platform doors stay shut`, the list's `(train 2, track B)`.

### NCART in Night City (r33)

From the server owner: "implement this networked ncart system to the games map in night city so the base game ncart
sync between players as a full system and it uses the same track as it the one that goes all the way around the city".

1. **The network, from the game.** `generator/city33_ncart.py` reads the installed game's NCART -- its 61 track splines
   (`ue_metro_spl_*`), the spot where its train stands at each of the 19 stations' platforms, each station's hall and
   the marker where the game sets a rider down (kept small in `generator/data/ncart_vanilla_r33.json` and
   `ncart_markers_r33.json`) -- and writes `shared/citycart_data.lua`: each line's route as points along the game's own
   rails (against the game's bent track meshes: half the points within 0.35 m, nine in ten within 0.7 m), its stops
   and its timetable. 133 of the game's spline points keep their handles the wrong way round: the generator turns them
   back and checks that no route turns back on itself.
2. **Six lines, one train each.** The **City Loop**, round: Downtown North, City Center, Arasaka Tower, Vista del Rey,
   Glen South, Wellsprings, Glen North, Glen Ebunike, Japantown South, Japantown North, Little China Megabuilding. The
   **Watson Line** (Downtown North -- Little China North -- Little China Hospital -- Arasaka Waterfront), the **Santo
   Domingo Line** (Japantown North -- Charter Hill -- Rancho Coronado -- Arroyo), the **Pacifica Line** (Arroyo --
   Pacifica Stadium), the **Arasaka Line** (Arasaka Tower -- Vista del Rey, on the lower tracks) and the **Kabuki Line**
   (City Center -- Little China South) run out and back. 20 m/s, 1 m/s2 up and down, 20 s at every stop, the doors
   closing 4 s before it leaves. A train turns round at the ends of its line (and at Rancho Coronado, where the game's
   rails do): it stands with its whole length on the side it came from and leaves the way it came. The Watson and
   Santo Domingo trains share some of the City Loop's rails: they run on its 930-second period, offset so that no two
   trains are ever within 120 m of each other (the generator and the tests check it). A train is two of the game's
   NCART units back to back, a cab at each end.
3. **The trains in every game.** Each line's train is drawn by every game as its own props while it is within 700 m
   (moved every frame within 350 m, every sixth beyond), turned and pitched with the rails -- the steepest is the
   game's own climb from Arasaka Tower to Vista del Rey, 22 degrees. One clock (the server's, `client/clock.lua`), one
   timetable: every player sees it in the same place.
4. **The card and the stop list.** In a station's hall (32 m round its marks) or on a platform (within a train's length
   of its spot) a card: the station, its lines and when their trains come ("City Loop here (12 s) - Watson Line in
   4:12"), E to choose. On a platform the card stands over the train's spot (the halls are often far under the
   platforms: Downtown North's is 67 m down). E opens the stop list (NativeUI, `ui/citycart.rml`): the stations a train
   goes to from here first, line by line, then the others with "change at ..."; the time to each; up and down, Enter
   or a click; the game's own NCART screen sounds. While a journey waits for its train, the card and a strip say when
   it comes.
5. **The journey** (`server/citycart.lua`). The server plans it from where the player stands: the earliest arrival
   over every way with at most four trains, at least 15 s between one train standing and the next leaving. It keeps
   a seat in each train of it (two cars of 28, the back car first; a full train: "the Watson Line's train is full --
   wait for the next one"), says when the train comes and to stay at the station (go 70 m away and the journey is
   cancelled). When the train stands at the station the rider is put in it: out of the others' sight, non-solid, held
   still, fall damage off. At the stop, under a fade, the rider is set down at the station's arrival marker in its
   hall (the game's own), seen, solid and free; at a change the same, then told which train comes when.
6. **The ride** -- as the palace's NCART (r31): the rider's game moves the body with the car every frame and the view
   rides on it at the rider's seat; the server watches it every second and takes over if the game cannot (a game
   without scripted cameras: the server moves the body, unseen). V: the aisle, the front window, outside; E twice:
   straight to the stop. The car's interior round the view; the game's own sounds as it starts, leaves, slows down
   and ends. Fall damage stays off from the first train to the last landing, changes included.
7. **Commands**: `/citycart` (where you are and the stations by number), `/citycart <station>` (a journey from the
   station you are at: by number, name or the start of a name), `/cp_city` on the console (every train, the counts,
   the journeys now and the last 20), `/cp_city_client` in the game. `config.city`: `enabled`, `command`, `body`,
   `watchM`, `watchMisses`, `hopMs`, `leadS`, `ackMs`, `releaseMs`, `leaveM`, `waitMaxS`, `cooldownMs`, `sounds`.
8. **Logged** as `[crystal_palace] city: ...` on both sides: every journey with its legs, seats and times, each train it
   rides, the stations on the way, the arrival against the timetable, the body's mover and its watch, the leg's
   measures; in the game the trains coming into view, the card, the list, every ride's measures every 10 s.
9. **Not changed**: the game's own NCART still works in each game on its own (its station terminals, its own rides).

### The Sky Port's docking berths (r30)

From the server owner: "add some braces for support to the 3 rocket ship shuttles", "make sure the brace strucure is
attached to something on both ends", "also add hydralicus so we can sell the moving brace idea for the shuttles if
they ever take off", then "make the docking station for the shuttles look more over all like a docking station". One
model for the three docks (`generator/models/m_cradles.py`, placed by `generator/build30_cradles.py` in the palace's
project): under each ship, five hydraulic launch clamps from the station's dish up to its boosters; beside it, an aft
and a forward service tower, each with a hydraulic swing arm on the hull's flank and a hammerhead boom over it
holding a hydraulic top clamp on the ship's back; DOCK n signs, lamps, 12 floodlights and 6 red beacons. Every
contact was measured with NCWE's rays: each pad bears 0.05 to 0.34 m into the hull, each footing reaches into the
dish. Nobody walks there: no collision. The cylinders are modelled with their barrels, rods and strokes, ready to be
moved one day.

## Logs and troubleshooting

Everything the resource does is logged with a `[crystal_palace]` prefix. Look for `travel`, `guard:`, `left behind:`, `hotel:`,
`lifts:`, `doors:`, `monitor:`, `brendan:`, `airlock:`, `sector` and `status:` lines. The table games log with `[crystal_palace_games]`: a
table's lines start with its id and game (`G001 blackjack: round 3: ...`), a wallet's with `chips:`. The deploy kit logs to `/var/log/crystal-palace/` (`deploy-*.log`,
`rollback-*.log`).

| Symptom | Look at | Usually |
|---|---|---|
| Joining fails with "resources could not load" | The server log at join time; `deploy.sh` step 1 | A client resource declared a dependency, or the game is older than the package. `crystal_palace` must have no `dependency` line. Restart the game from the launcher. |
| The station is bright and sunny | The `station sky` log line; the player's game log (`sky:` lines) | The game didn't get `crystal_palace` (not in the resource set), or another resource forces the time or weather in bucket 77. |
| Hotel rooms are not private | The hotel load line (`server APIs: ...`); `/cp_rooms` | The server lacks `routingBuckets.setPlayer` (the hotel then moves players with an on-the-spot teleport), or another resource moves buckets. |
| In Night City after an admin's `/send` from the station (or a respawn after dying there), nothing answers: a ripperdoc's chair says "Get closer to the chair.", the players there are not there | `left behind:` lines in the server log (`[crystal_palace] server: left behind:` in the player's own Open77 client log); `/cp_status` (`status: player N at ... bucket 77`) | Before r28c.1 such a player kept the station's bucket (77) in the city. r28c.1 puts them back in bucket 0 two to four seconds after the move (`left behind: player N was off the station ... back into Night City's bucket 0`); `no longer counted: life dead` waits for a respawn to finish; `FAILED: <reason>` means the server refused the bucket change, and it is tried again on every look. A player sent the other way (into the station by an admin) keeps bucket 0 there: `/shuttle` down and back up puts it right. |
| Players don't start on the Sky Deck, or bounce on joining | `join:` lines in the server log, or `[crystal_palace] server: join:` in the player's own Open77 client log; `/cp_status` | Each line says what the join is waiting for (`still waiting before the spawn: life recovering ...`) or why a move failed. `gave up after 3 put-backs` means another resource keeps moving joiners: switch its join placement off, or set `spawn.onJoin = false`. |
| `/shuttle` does nothing | `shuttle:` and `travel` lines | Another resource owns `/shuttle`: use `/cp_shuttle`. A refusal is logged with its reason (`cannot board: ...`). |
| `/shuttle` goes the old way (sitting in the docked cabin) instead of flying (r42) | `rocket:` lines in the server log: `player N's game does not fly the ride (...)`; `rocket:` lines in the player's game log | The reason is in the line: `no answer in 15000 ms` (the game did not get `crystal_palace`, or runs very slowly), a refused camera, or props refused (`unknown_model`: started before the update -- restart it from the Open77 launcher). `rocket: ... off` at the start: `rocket.enabled` |
| A flight, or a ride on NCART, ends early (r42) | `rocket: ride #N: ...`, `ncart: ride #N: ...`, `[open77_ncart] journey #N: ...` lines | `the body is ... m from the ship` / `from the car`: the player's game did not move its body (it paused or hung). `ERROR in player N's ...`: a fault of the script's own; the rider was set down at the end of the ride -- the line names the file and the line |
| Riders on NCART or in the rocket are not seen by the others (r42) | `riders are not seen by the others ...` in the server log (once) | The server's or the games' Open77 has no framed placements (`Open77.frames`): riders are hidden for the ride. Nothing to set |
| The rocket does not show in Night City, or only as a cabin (r45) | `ship:` and `launchpad:` lines in the player's game log; `/cp_ship`, `/cp_launchpad` | `its own file was not taken (...): its hull is made of 3 of the game's meshes, seen within 200 m`: the game was started before the update, without `crystal_palace_parts.archive` -- restart it from the launcher. No `launchpad:` line at all: no `crystal_palace` 0.45.0 in this game, or `rocket.seen = false` in the config. |
| At a game table the pointer does not meet the felt, or no plate lies there (r45) | `[crystal_palace_games]` lines in the player's game log | `the hand is on G001: 4 plates, 21 chips ...; document up` is how it should be. `no Open77.camera.unproject in this game` or `NO NativeUI in this game`: the keys still play. `NO rails for ...`: the resource is half updated. Plates or chips missing: the game was started before the update -- restart it from the launcher. |
| The security console's desktop does not open (r45) | `[open77_vantaos]` lines in the player's game log; `/vos_client` | `desk ...: VANTA//OS is up after N ms` is how it should be. `the page could not be made: ...` or `the page never said it is ready`: this game has no WebUI, or its browser hangs; E again tries once more. `the view is held by ...`: another resource holds the camera. |
| NPCs stand still in the palace (r45) | `/cp_walker` (an operator): somebody follows you, and the log ends with `the walking map works` or `THEY DID NOT FOLLOW` | They need `crystal_palace_walk.archive` and its `.archive.xl` (in the world's package since r45) and a script that sends them somewhere: the map only says where one can walk. |
| The game runs at 7 to 16 frames a second and stays there | The graphics card's memory (Task Manager, Performance, GPU: "Dedicated GPU memory") | It is full. [What players need](#what-players-need) says what helps. |
| A moving walkway's belt runs but does not carry (r44) | `walkways:` lines in the player's game log; `/cp_walkway_client` | `the push is refused: ...` or `the pushes do not move the body`: the game's own push is not to be had in this Open77 (`Open77.rtti`, permission `rtti.native`); a body that stands still is put along instead. No `walkways:` line at all: the game did not get `crystal_palace` 0.44.0 -- restart it from the launcher. |
| Players stand in the shuttle instead of sitting | The `shuttle: seats` start line; `shuttle #N: player ... sits down` / `could not sit down` lines; `seat:` lines in the player's game log | `seats OFF (no Open77.animations.playAt ...)`: the server build has no placed postures. `could not sit down (permission_denied...)`: the manifest lost `players.animations.control`. `no longer seated (...)`: the reason the game gave. `/cp_seat` tries the posture by hand. |
| Players end up under the map after a landing | `landing:` lines on the server; `[crystal_palace] landing: +... s` in the player's game log | `put back on it (n/3)` lines mean the floor came late and the guard caught it. `BELOW the mark` in the game log with no put-back means the mark itself is wrong: check the point's height against the ground there. |
| No area name shows on screen | `[crystal_palace] zones:` lines in the player's game log | `not shown -- no banner (...)`: the reason NativeUI gave, and the side notification failed too. `as a side toast`: the player's Open77 client is older than op77.212. `area names off`: the player typed `/cp_zones off`. An area seen in the last 45 s is not shown again. |
| Someone can't get into the dome or the Staff Residences | `guard:` lines | The ACL doesn't grant `crystal_palace.staff`, `crystal_palace.admin` or `command.cp_go`. |
| `/cp_monitor` shows nothing | `monitor:` lines; `[crystal_palace] monitor:` in the player's game log | `without permission ... refused`: the ACL. `cannot draw the panel (no NativeUI ...)`: the player's Open77 client is older than op77.212; the list then comes as a notification every 10 s. `panel: ... failed`: the reason NativeUI gave. |
| Two players see a lift in different places | `lifts:` lines, `/cp_lifts`; `[crystal_palace] lifts:` lines in each player's game log | `not adopted -- waiting for a game on the station to see it`: no game has reported it from within 300 m of the foot of its shaft yet (the Grand Lift: go down to the Resort Ring or lower). `is synced in player N's game` for both players means both games show the server's lift. `has not received the lift's state` names a game the server's state did not reach; `has no lift with that hash loaded` means the hash is wrong for that game (`/cp_lifts forget <lift>`). At the Grand Lift, `players near ... and near ...` means players are at both ends: the other end runs its own copy until one end is free. |
| A door does not open for everyone, or not at all | `doors:` lines in the server log and in the player's game log (`[crystal_palace] doors:`) | No `opened it here ... told the server` line in the game log: the game did not see its door move (`this client has no Open77.doors`: the player's Open77 client has no door API; `match no station door`: the world package is older than the resource, so the player restarts the game from the launcher). `REFUSED ... away (reach 4.0)`: the player stood too far from it. `REFUSED ... staff only`: a guest at a staff door. `held open ... stands in the doorway`: somebody is in the doorway. |
| NCART in the palace: "this train stays on the ... -- for the ... take the near track's train (in N s)", or the platform doors stay shut while a train stands | `ncart:` lines in the server log (`boards train N (track A/B)`, `does not go to the train elevator`); `[crystal_palace] ncart fx:` in the player's game log | r32: every loop has two tracks. The train standing on the far track (B, across from the platform) is train 2: it rides on its own line only, and the platform screen doors stay shut for it (`train 2 stands on the far track (B): the platform doors stay shut`). A ride to another line takes the near track's train (train 1): the refusal says in how many seconds it comes. `/cp_ncart` lists each train's track. |
| NCART in Night City: no card at a station, or a train that does not come | `city:` lines in the server log and in the player's game log (`[crystal_palace] city:`); `/cp_city`, `/cp_city_client` | No card: the game log's `in <station>'s hall` / `on <station>'s platform` line says where the game thinks the player is (32 m round the hall's marks, 45 m from a train's spot). A refused journey is logged with its reason (`refused: ...`). `the trains run on this game's own clock` means the server never answered the clock: the trains are then in other places in that game. `cannot ride in the train (...)`: the game could not take the view; the server moved the body unseen. |
| NCART in Night City: two trains in one place, or none (r42) | `city:` lines of `crystal_palace` (`open77_ncart runs the city's NCART on this server: this copy stands back`), `[open77_ncart] NCART ...` | Exactly one of the two runs the city's trains: `open77_ncart` when it is started, else `crystal_palace`'s own copy. Two sets of trains: an older `crystal_palace` beside `open77_ncart` -- update it |
| A lift does not move when called | `lifts: ... trip #` lines | No trip line: the press did not reach the server (the lift is that game's own copy). A trip ending `the server's 60 s limit ended it` means the game of the player who sent it did not say it arrived (it left the lift's reach on the way). |
| A deploy refuses | The first `FAILED:` line | Players connected; ArchiveXL too old or not listed; wrong folder or unit. Nothing changed. `players connected: unknown (HTTP 503, the server says starting ...)` after the 4-minute wait: the server never came up after its last restart (look at its log); `no answer`: its status query is off or on another port. |
| A deploy put the server back | The `[ERR]` lines it prints | Fix what they name. The server is as it was before the deploy. |
| Only some resources run after a manual install | `[ERR] Automatic resource start failed` | That resource failed, and every one after it never started. |
| No accent lights in game | The deploy log's `package   :` and `required  :` lines | The game was started before the update: restart it from the Open77 launcher, which downloads `crystal_palace_lights-assets`. `WARNING: the server did not report serving crystal_palace_lights's package`: the server did not preload it (look for `preloads` in its log). |
| No prompt at a game table, or E does nothing | `[crystal_palace_games]` lines in the player's Open77 log; `sit: player N ... refused: <reason>` in the server log | The player's game did not get `crystal_palace_games` (restart the game from the launcher), or the reason says why: `too_far` (the server sees the player more than 4 m from the seat), `seat_taken`, `no_chips` (a poker buy-in over the wallet), `no_identity` (the server could not read the player's account). |
| A player says chips went missing | `chips: player N (name) ...` lines: every change with its reason and the balance after it | Every bet, payout, buy-in, cash-out, refund, top-up and admin change is there. `/cp_tables` lists what is on each table; the 5-minute `summary:` line has the house's totals. |
| Brendan does not answer | `brendan:` lines in the server log; `[crystal_palace] brendan:` in the player's game log | The start line says `on -- 16 machines` and `chat listening`; `off`: `brendan.enabled` or `/cp_brendan off`. A menu ask far from him is logged `too far, ignored` with where the server saw the player. In the chat he answers within 5 m only, when named, when the player is alone with him or already talking with him. `menu NOT made: ...` in the game log: that game has no WebUI (E then says hello in the chat). |
| Brendan or the airlock cannot be heard (r26d) | `[crystal_palace] audio:` lines in the player's game log | The start line names the page (`play on Brendan's page (web/brendan.html: ...`); `the palace's page ... is ready in N ms: Web Audio running`: his lines play there (`brendan: B16 says ... -- handle w3, the palace's page`, then `0.4 s in: playing, ..., output=page, ..., via=open77`). `not running yet (...)`: the page's Web Audio waits for a click -- the first click on his menu starts it (`the page's Web Audio is running now`); until then Open77's package audio plays them (`-- handle 7, Open77's package audio`), which a PC with a different communications device does not hear. `the page could not play ...`: the clip's error, and the line started again natively; `no longer used`: three such in a row. Nothing at all in the log: the game did not get crystal_palace 0.18.3 (rejoin). |
| Brendan is silent (his bubble shows) | `[crystal_palace] brendan: B.. says ...` lines in the player's game log; the server's start line (`voice: 181 of 181 lines spoken`) | r26c: each line the game plays is logged with its decoder state 0.4 s in (`playing, cached=...` or `error=...`); `beyond 16 m -- not played`: the player was too far; `no Play3DSound`: the game has no package audio; `voice OFF in the config`: `brendan.voice`. |
| The deploy kit stops at `lacks files its manifest declares for players' games` | The deploy output's step 1 | r26d: a file `crystal_palace`'s manifest declares for the games (`files`, `web_files`: e.g. `web/audio.js`) is not in the kit, or `web/brendan.html` does not load `audio.js`. Nothing was changed. Build the kit again (`bash deploy/build-kit.sh`). |
| The deploy kit stops at `Brendan does not speak the kit's N clips` | The deploy output: Brendan's start line (`voice: ... lines spoken`) | r26c: his voice file names more (or fewer) clips than the kit carries in `audio/brendan/` (a clip left out of the kit): the server was put back by itself. Build the kit again with `generator/brendan_voice.py table`. |
| The deploy kit stops at `Brendan did not log his start line` | The deploy output above it: `crystal_palace's last lines since the start` and any `script error` lines | Brendan logs his start line as he loads (since r25's fix); no line means `server/brendan.lua` or `server/brendan_lines.lua` did not load: the error line names the file and the line. The server was put back by itself. |
| The airlock door does not cycle, or opens without steam or the announcer | `airlock:` lines in the server log; `[crystal_palace] doors:` in the player's game log | The start line: `on -- 1 door(s): D028 ...`; `off`: `airlock.enabled` or `/cp_airlock off`. `sounds NO Play3DSound`: the server has no package audio (the door cycles silently); `steam NO Open77.effects`: no effects registry (no steam). An ask from too far is logged `REFUSED ... away (reach 4.0)`. No `asked the server to cycle it` line in the game log: the game has no snapshot yet (it arrived on the station a moment ago) or an older `crystal_palace`; restart the game from the launcher. A sound that would not start is logged `sound ... failed:` with the platform's reason. r26b: each sound is a cue in the server log (`airlock: D028: cue #12 pressure (...) to 3 game(s) in bucket 77: player 1 (1.9 m), ...` -- a game not named was not within 40 m or in another bucket) and a line in that player's game log (`airlock: cue #12: D028 pressure (...) as the PA (2D) at volume 1.00, ...`, then `0.4 s in: playing` or the decoder's error; `could not play it:` with the game's reason). |
| The doors shut again or the airlock cycles by itself right after it moved | `doors:` lines in the server log | r26b: `report on D028 ... dropped: the server shut it 0.8 s ago and that settles for 8.9 s` is the server's guard at work (a game read the door's old state). In a game's log a door it moved shows `in transit up to ...`; `still moving ... after this game opened it -- following the server again` means it took longer than its opening time. |
| The deploy kit stops at `airlock did not log its start line` | The deploy output above it: `crystal_palace's last lines since the start` and any `script error` lines | `server/airlock.lua` did not load: the error line names the file and the line. The server was put back by itself. |
| No drink in the hand | `brendan: ... could NOT hand player N a ...: <reason>` | The reason the platform gave for the animation (`permission_denied:...`: the manifest lost `players.animations.control` or `world.props`; `animations_unavailable`: the server build has no RP animations). One drink per player every 90 s (`no ... yet, N s to wait`). |
| Dropped with `network_event_rate_limit` in the Head Admin Dome | The game's Open77 log: `Remote Camera secondary-view renderer disabled`; the server log: `Disconnecting N: network_event_rate_limit ... loudest in the burst: open77:remoteCamera:present-lost` | r28b: the game cannot draw the CCTV's feeds and answered the camera service in a loop. Fixed in r28b.1: the CCTV takes that game's grants back at once (`cctv: LOOP BROKEN for player N`) and it stays on. Until r28b.1 is in: `/cp_cctv off` (an operator, anywhere outside the dome) until the next restart. The feeds need an Open77 client whose remote camera renderer works on that game version. |
| The CCTV screens on the wall show nothing in my game | The game's Open77 log: `Remote Camera secondary-view renderer disabled` (and the reason) | The game's Open77 client cannot draw the wall's feeds (its renderer is off: for one, renderer hooks that know Cyberpunk 2.31 only, on 2.50). r28b.2: press E at the CCTV screens -- the CCTV view shows any camera full screen without that renderer. The wall's feeds need an Open77 client whose renderer works on the game's version. |
| The CCTV view does not open, or closes at once | `cctv view:` lines in the server log (the refusal or the end, with the reason); the game's Open77 log: `cctv:` lines | `refused -- not staff` / `not in the dome`: staff in the Head Admin Dome only (operators anywhere). `their game could not show ... (activate: camera_held_by:<resource>)`: another resource holds the player's camera. `(... no scripted cameras ...)`: the game's Open77 client has no `Open77.camera.create`. |
| The dome's CCTV screens are dark | `cctv:` lines in the server log; `/cp_cctv status` in the dome | r28b: `setting up FAILED: open77_remote_camera is missing` (or `stopped`): Open77's remote camera service is not running on this server -- it is a system resource that comes with the server (`resources/system/open77_remote_camera`): the deploy kit lists it in `resources.load` unless a rule `!open77_remote_camera` excludes it (take the rule out and restart). The service running: only staff in the dome see the screens (`player N (...) in the dome ...: 16 camera grant(s)`); a guest sees the wall's own screens. Each watcher's game reports its screens once a minute in the log (drawn, pending, or why not, e.g. no capture slot left). |
| A food or flight purchase is refused | `money: player N: <price> for <what> REFUSED by opx_infinity: ...` in the server log | r37.3: opx_infinity takes money only for the resources in its `EXPORTS.WRITERS` (its `config/server.lua`): add `crystal_palace`, restart opx_infinity. `money.provider = "none"` makes everything free. |
| The VANTA//OS consoles are missing | `vantaos:` lines in the server log; `/cp_vantaos` | r37.3: `open77_vantaos` must run (it needs `open77_worldui`): the deploy log says whether it went in; `/cp_vantaos place` places them again. |
| A table is stuck | `/cp_tables` (its phase and who sits there) | `/cp_tables reset <id>` stops its round and gives every chip on it back to its owner. |

## Editing the world

The world is an **NCWE Studio** project: [`world/crystal_palace.ncwe`](world/crystal_palace.ncwe) (project "Crystal
Palace"). There are two ways to change it.

**By hand in NCWE Studio.** Open the project, edit, then export it as an Open77 resource. That replaces
`resources/crystal_palace_world/` (new version, new `dist/crystal-palace-world.zip`, new `ncwe-export.json`). If you
moved or added whole areas, update the sectors in `shared/station.lua` to match.

**With the generator.** [`generator/`](generator/) builds the whole station from the base import
(`base-station.ncwe`) in Python: the rings, interiors, lifts, lift shafts and their call-panel niches (`build7.py`),
the airlock gates on the hull (`build8.py`), the pool steps, the resort bars and every bar's bottles and glasses
(`build9.py`), the hull cut-out, the pools' real water and the furnishing (`build10.py`), lights, collisions, the
Grand Hotel's 500 rooms, the space backdrop (made full-size by `build11.py`), the lift area, the holo fish, the red
runners and the art (`build12.py`: it takes out the old core, the walkway gates but the cinema bridge's and the lift
towers, cuts the core away and builds the two slim shafts and their entrances), the Penthouses (`build13.py`: the
forty mansions, the promenade, the lobby, the lift deck and its three bridges, and the hull cut out of them), r15
(`build14.py`: the Penthouse Rotunda; `build14_snow.py`: the Snow Realm; `build14_staff.py`: the Staff Residences;
`build14_dome.py`: the server room, its staircase and the monitoring office), r16 (`build16.py` with
`build16_fix.py`: the fixes and the lift landings' glass; `build16_decor.py`, `build16_decor2.py`: the refreshment
bars, trash cans, air conditioners, vents, the nightclub, the staff area and the Galleria; `build16_collide.py`: the
furniture's collision; `walkable.py`: the landing-floor check), r17 (`build17.py`: a door in every doorway the earlier
scripts record, its fitting, the panels and transoms round it, the light curtains out, and the Snow Realm's glass roof),
r18 (`build18.py`: the maintenance level, its rooms, props, doors and sector, and the Grand Lift's eighth stop with
its shaft taken 10 m down), r20 (`build20.py` and `build20_*.py`: the Galleria Casino, written to its own project,
the hotel rooms, the lifts' surrounds, ring L's crew deck and the ventilation), r21 (`build21_games.py`: the game
tables, their felts and the cashier's showcase; `build21_clouds.py`: Cloud Nine), r22 (`build22.py` with
`build22_clouds_lib.py`: the VIP rooms' cloud roofs, the call panels cleared, the dome's floor, the mansions' stairs),
r23 (`build23.py`: the Terrarium's ponds, rocks and waterfall, `waterfall_cliff.py`, and the animals' routes from
`plan_terrarium_routes.py`), r24 (`build24.py` with `lights24.py`: the accent strips, planned from everything built
before them and written to their own project, `world/crystal_palace_lights.ncwe`), and the shift out into space. It
also writes the layout that `station.lua` and [`docs/SECTORS.md`](docs/SECTORS.md) come from:

```bash
cd generator
python3 build5.py base-station.ncwe ../world/crystal_palace.ncwe          # ~2 min; writes ../world/crystal_palace.layout.json; turns the seats, then puts up the walls
python3 gen_station_lua.py ../world/crystal_palace.layout.json ../resources/crystal_palace ../docs/SECTORS.md r37.3   # the round's tag
python3 gen_games_lua.py ../world/crystal_palace.layout.json ../resources/crystal_palace_games r36    # the game tables
```

The generator is deterministic. Rebuilding gives the same 71,641 meshes, 5,106 elements, 21,963 collisions and 8
elevators in the station's project (r44), the same layout (only the doors' `element` IDs differ: like every
object ID, they are new each build), a byte-identical `station.lua` and `SECTORS.md`, and new object IDs.
**It rebuilds the project from scratch, so edits made by hand in Studio are lost.** Pick one way per
change.

**The seats** (r38; in the generator since r39.1). `build5.py` ends by running
[`generator/fix_seats.py`](generator/fix_seats.py) over every project it wrote -- the station's and the casino's,
lights', Sky Port's, Christmas, NCART's and opera's projects, read together because a seat's table can be in another
project: every chair, stool, office chair and sofa turns to face its table, counter, desk, kiosk, slot machine or game
table, a lounger with its back to the water turns round, and a seat's collision boxes turn with it (4,399 seats on
this build). It needs no game files (the seats' fronts and the tables' footprints are in
`generator/seat_geometry.json`), and a second run turns nothing. The world checks run `fix_seats.py --check` over every
project and fail if any seat would still turn. On its own: `python3 fix_seats.py <out-dir> ../world/crystal_palace*.ncwe`
writes the projects it turned to `<out-dir>` (add `--report seats.json` for every seat it turned and why).

**Two limits.** NCWE Studio opens projects of at most 64 MiB, so the generator writes the project as compact JSON
once the indented text passes 60 MiB (r18: 63.64 MiB, 0.36 MiB under the limit: the next big addition needs the
project made smaller first). Saved from Studio, the project is written indented again (about
80 MB) and Studio then refuses to open it: save it under another name, or regenerate. And the game takes at most
65,535 vertices in one part of a mesh. Every cut box splits the hull's triangles along its faces, and the hull's main
part ("lambert1") had 64,287 vertices after r42's 387 boxes. r44 took that hull out: the finished station's parts are cut
only where a room or a lift passes (the dish, the most of them, has 11,908), and the ring hulls, cut and plated by
`m_station.py`, have at most 9,465 in a part. So cut with few, large boxes, and count before exporting: in
Studio, `api.meshedit.select {"id": <the part's id>, "select": {"mode": "vertex", "by": "part", "part": 0}}`.

**Models and effects made for the station** (r15). The Snow Realm's igloos, snowmen, pines, snow and peaks, the ice
bar, the hot tubs, the fire pits, the snowflakes and ice crystals, the rotunda's glass vault and the server racks are
built in Python too ([`generator/models/`](generator/models/): `meshkit.py` writes glTF; `m_snow.py`, `m_snowman.py`,
`m_rotunda.py`, `m_dome.py` hold the models; r21's cards, chips, dice, ball, pucks, dealer button and felts are
`m_cards.py`, `m_chips.py` and `m_layouts.py`, and `m_ui_cards.py` draws the screen's card faces), and the snowfall, the tubs' steam and the fire pits' flames are NCWE
effects ([`generator/vfx/make_vfx.py`](generator/vfx/make_vfx.py), the payloads for Studio's `api.vfx.put`). Studio
keeps imported models and effects in the user's own library under an ID with a random suffix, and the world refers to
them by that ID: [`generator/models/ids.json`](generator/models/ids.json) maps each model and effect to its ID in the
library the world was built with. To rebuild on another machine, import the `.glb` files (`python3 m_snow.py <dir>`
and the others write them) with up axis Y, original pivot and scale 1, put the effects in with `api.vfx.put` and
`api.vfx.save`, and write the new IDs into `ids.json` before running the generator. The export packs them into the
world package. Two traps: Studio's exporter refuses the Acceleration and Position-offset particle modules (`Invalid
default val for: "CParticleModificatorAcceleration.scale"`), so the effects use only boxes, initial speeds,
turbulence, size, rotation, colour and opacity; and a model's material whose name contains `glass` becomes glass.

Coordinates: the generator works in a *design frame* (the station as first imported, near x -15000 y -5000 z 3000)
and moves everything by `SHIFT = (0, 15500, 11000)` at the end (`build5_shift.py`). Every coordinate stays inside
±16384 m, REDengine's world-position range.

## Tests

The Lua resource runs in a stand-in for the Open77 runtime ([`tests/harness.lua`](tests/harness.lua)) on Lua 5.4,
the server's language, with fake players, teleports, buckets, notifications and ACL, and a fake clock that reports
fractions of a millisecond like the real one:

```bash
python3 -m pip install lupa
python3 tests/run_tests.py resources/crystal_palace world/crystal_palace.layout.json
# ... 5048 checks, "ALL PASS" (the web pages are checked in Chromium when Playwright is installed)
```

They cover:

- Start-up and logging.
- `/cp_go` and `/cp_back` with promise and non-promise teleports.
- The shuttle in both directions, its cooldown, boarding anywhere on the station, the cancel after looks outside
  the cabin, a retried landing, the `/cp_shuttle` alias, settle budgets and late arrivals.
- The seats: the chair posture's anchor and facing for a seat, two passengers in two seats, standing up at
  touchdown and when docked, a refusal that passes (tried again), a refused posture (flies standing), a posture the
  game could not start (sat down again) or the player ended (left standing), a server without postures, a disconnect freeing the seat, `/cp_seat`,
  and the configured seats against the world's own seats and the cabin's sector.
- The landing guard: a body that sinks is put back, a floor that never comes (three put-backs, then left to the
  game), walking off, a hop on the station (not watched), the fall-damage shield given back, and another
  resource's fall-damage setting left alone. On the client: third person while seated, a policy that refuses it,
  and the landing trace in the game's log.
- The join spawn against the platform's life rules (a teleport moves only the living): a character resource's kill
  and respawn at the gate with a 17-second recovery (nothing is tried until they are alive), a later placement
  undone, a real death and an admin move left alone, a teleport during the guard put back, retries, no life record
  yet, a player who stays down, the fallback for a missed `onPlayerReady`, `/cp_spawn`, and the lines mirrored to
  the player's game log.
- Every sector, including ring wrap-around past 180°.
- The staff guards, with eject and warn; the Snow Realm open to everyone; a guest on the Staff Residences' bridge,
  in a residence (caught by the 2 s sweep without a report), in the server room and (r18) on the maintenance level
  (in its lift lobby, caught by the sweep) taken back to the Sky Deck, staff welcome there, a guest riding the Grand
  Lift's cabin at the maintenance stop left alone (the cabin is `C0`; stepping out is `MT`); every new area its own
  sector where a player stands (first match wins).
- The live staff monitor (r15): `/cp_monitor` refused to guests, on for staff anywhere, the list at once and every
  3 s (rows in the station's order, names, counts adding up to everyone aboard, the stamp), an intruder shown as an
  ALERT until the guard has moved them, on and off at the operator desks, off at a desk staying off until the player
  leaves, a guest at a desk, the notification fallback for a game without NativeUI, the console list, the summary
  line, `/cp_status` and a disconnect. In the game: the panel created once on the HUD layer with its model, updated,
  shown and hidden, and without NativeUI the server told at most every 10 seconds.
- Area names (0.9.0): the banner for the shuttle cabin, the Sky Port and the gangway, hidden after 4.5 s, shown once when a player
  walks back and forth over a boundary, a Grand Hotel room by its number, STAFF ONLY in a guarded area,
  `/cp_zones off` and `on`, and the side notification (at most every 8 s) for a game without NativeUI.
- The doors (r17, [`tests/doors_server_test.lua`](tests/doors_server_test.lua) and
  [`tests/doors_client_test.lua`](tests/doors_client_test.lua)): a report opens a door in every game of the bucket
  and in no other; shut again 5 s later with the doorway clear, kept open while someone stands in it; refused from
  too far, from another level (r18: logged as the height), from outside the palace's buckets, for an unknown door, for
  a guest at a staff door (the server room, the staff area, a Staff Residence), and for too many reports a second; staff open a staff door for everyone; a door
  opened in a hotel room's own copy taken along into the corridor's bucket; `/cp_doors` open, close, find and status;
  `autoOpen`; staff rights that change while playing; the summary line. In the game: doors found by their place, the
  server's state shown, the player's own open reported once and left open while the server answers, a refusal shut
  again, no answer in 2 s followed, a far door that moved put back, staff doors locked for a guest and unlocked for
  staff, a door that will not move asked again every 2 s, and a game without the door API.
- Night City's doors (r19, [`tests/ncdoors_server_test.lua`](tests/ncdoors_server_test.lua) and
  [`tests/ncdoors_client_test.lua`](tests/ncdoors_client_test.lua)): the shipped settings and the start line; a
  game's hello answered with the settings; a forced door opened in the requester's game and a nearby one (41 m),
  not 200 m away, not in another bucket, not on the station, logged with the door, its place, the bucket, the
  distance and that it was locked; refused (to that game alone, and logged): 5 m away, 6 m above, a lift door, a
  sealed door, a malformed id or place, an excluded door, a door in an excluded place, on the station, in a hotel
  room's bucket, without the permission the config asks for (then with it: forced), twice within half a second,
  more than 20 a minute, while it is off; a player who comes near later gets the door once per forcing, never 200 m
  away; forced again by another player; forgotten after 10 minutes; `/cp_ncdoors` status, list, off (every game
  told), on and clear. In the game: the key mapping (F, with its name for the KEY BINDINGS tab); nothing until the
  server says it is on; half a second for the game, then the request with the door's id, place, name, class and
  lock; one request per door in flight; the server's door forced open with the quest-authority action (a locked one
  unlocked first); an ordinary door the game opens itself, a lift door, a sealed door, a door 4.5 m away, an open
  door and no door: nothing asked; a door not streamed in yet forced once it streams in, or dropped after a minute;
  a refusal logged; nothing on the station; off again; another default key from the server; a server that forces
  only unlocked doors.
- The table games (r21, [`tests/games_server_test.lua`](tests/games_server_test.lua),
  [`tests/games_client_test.lua`](tests/games_client_test.lua); r45: [`tests/tables_e2e.py`](tests/tables_e2e.py)):
  the start line; every game's rules against rigged decks and dice (blackjack's naturals, insurance, doubles, splits to
  four hands and split aces, the dealer's soft 17; baccarat's whole tableau; all 157 roulette bets, each against
  every number; every craps bet through the come-out and the point; hold'em's evaluator against known hands, side
  pots against brute force, the minimum raise and a short all-in); sitting down (too far, taken, already seated, the
  buy-in), turns and their clocks, refusals with their reasons, players leaving mid-round, a table reset and a server
  stop giving every chip back, the cashier, `/chips`, `/cp_tables`, `/cp_chips`, the wallets kept in the store; and
  three simulated hours of bots at every kind of table with the books balanced to the chip all along. In the game: the
  prompt, the seat, the cameras and their blends, the cards, chips, wheel, ball and dice on the felt (the ball rests in
  the drawn pocket, the dice in the landing area), the props within the budget at the busiest tables. r45: two people
  at every kind of table end to end, the server's and both games' real scripts on one clock with the network's 40 ms between them,
  everything done by pointing and clicking on the felt through the game's own camera, on three shapes of picture: no ask refused, the chips
  shown are the chips the server keeps, no chip made or lost, no word over a plate or over another word, nothing left behind.
- The Terrarium's animals (r23, [`tests/terrarium_server_test.lua`](tests/terrarium_server_test.lua),
  [`tests/terrarium_client_test.lua`](tests/terrarium_client_test.lua)): the server's start line; a game's question
  answered with the server's clock, the game's time and its number, at most one answer a second per player, other
  players on their own, malformed questions dropped, an answer the platform refuses logged, a player who left and came
  back answered at once. In the game: nothing made far from the Terrarium, the clock asked at its gate, the animals out
  on the game's own clock after 4 s when no answer comes and moved to the server's when it does, every snake where the
  server's clock puts it, 36 snake frames and 4 iguanas made without collision, the boa that crosses the walk lying on
  its boards, the snakes' rests, the iguanas' rounds as drawn, every prop taken away on leaving and when the resource
  stops, a refused prop logged once a minute, a snake missing frames still showing one, the clock asked again every
  5 minutes, the summary every two minutes; and a server without props (one log line, nothing made).
- Brendan (r25, [`tests/brendan_server_test.lua`](tests/brendan_server_test.lua),
  [`tests/brendan_client_test.lua`](tests/brendan_client_test.lua)): the start line (16 machines, the lines, the
  drinks, the chat listening), logged as the module loads; every line under the chat's limit and every placeholder filled; a topic never giving
  the same line twice in a row; the words that pick each topic; the menu's asks (open, hello, joke, the drinks menu, a
  drink by name, chat, say, close) answered in the asker's menu, in the chat of the players near (not the far ones, not
  another bucket's) and as a bubble in the games near; asks from too far, for an unknown machine or act, and more than
  four a second refused; the chat (named, alone with him, while talking, not when someone else is talking with him,
  not commands, at most one answer every 1.2 s); a drink as the animation sequence (can or bottle), one every 90 s, a
  refused animation logged with its reason and the player told; `/brendan` and `/cp_brendan`. In the game: the prompt
  within 3.2 m only, E opening the menu (only once the page is ready), its buttons only asking the server, his reply
  in the menu and his bubble over the machine (updated whole, gone after its time), Bye, Esc, walking away and a
  minute without a choice closing it and giving the keyboard back; and a game without WebUI (E says hello).
- Brendan's voice (r26c, the same tests and `run_tests.py`): every line spoken as it is (no name or number to fill in,
  each drink its own lines naming it); every line's clip in the voice file (its id, file, 0.6..12 s, the SHA-1 of its
  text matching the line as it is now), each a mono 24 kHz mp3 as long as the file says, all of them in
  `audio/brendan/` and declared by the manifest's glob, nothing left over; r43: the voice an open model's, nothing
  of the old ones left, and the voices' maker with every line word for word; the start
  line naming the clips, the voice and where they play; each bubble carrying its line's clip (the very line's id, the
  machine's screen, 16 m, 2.5 m) to every game near, staying up while he speaks, a drink's own line and clip, the
  exchange logged with its clip; with the voice off in the config and without the voice file (bubbles and chat as
  before, the missing clip logged). In the game: the line played at the machine with the server's distances and logged
  with its handle, its state 0.4 s in, released when it has ended, cut by the next line at the same machine (the cut
  one's check leaves the new one alone), too far off (not played, the bubble still shown), a clip outside
  `audio/brendan/` refused, the game refusing it (its reason logged), a decoder error (released at once), one still
  playing past its length, the minute's summary; and a game without the audio API (the bubble, one log line).
- The palace's sounds on the game's speakers (r26d, [`tests/audio_client_test.lua`](tests/audio_client_test.lua) eight
  ways, Brendan's and the airlock's client tests with the page, [`tests/audio_e2e.py`](tests/audio_e2e.py)): Brendan's
  page handed over once (the module listens to its own events only: his menu's stay his; no page of its own), Open77's
  package audio until the page says it is ready, the ready line; a 3D line sent to the page with its file, full gain
  within 2.5 m and panned to the camera's right, loading until the page answers, its position, length and the way the
  clip came; the gain following the player walking off (0.5 at 9.25 m), silent past 16 m, the pan following the camera
  (the middle facing it, the left facing away), nothing sent while nothing changes; ended (nothing to stop), a 2D
  sound not moved, stopped when released while it plays, decoded ahead (paused, never played, nothing to stop); the
  page restored (its sounds stopped); a clip the page cannot fetch started again natively at once with its options
  (the handle following it), three failures in a row and the page left alone, a good one between resetting the count;
  the minute's summary; and seven other games: no Brendan page (its own `web/audio.html` after 5 s), a page that never
  says it is ready (a warning after 20 s), Web Audio not running until a click (the package audio meanwhile, the page
  from the click on, and again while it stops), a page refusing what it is sent, the game refusing a page, no WebUI,
  no WebUI or package audio. Brendan's lines and the airlock's (decoded ahead on the page, the PA at its volume, the
  machine at the door) through the page, a cut line stopped there, a decode error played natively. In Chromium, the
  module and the real pages (`web/brendan.html` with `brendan.js`, `web/audio.html`) and clips: ready (only
  `brendan.js` says `ui:ready` on his page), his longest line heard on the right and loud, its gain and pan following
  the player and the camera, ended; the PA's line at its volume, stopped while it plays; decoded ahead then played from
  the cache; a missing clip (404 by `open77://` and by its relative path) played natively; the relative path when
  `open77://` fails; a line released while loading never playing; every clip of Brendan's and the airlock's decoding
  as long as its table says; the palace's own page; Web Audio waiting for a click, then playing. Ten mutations of the
  code (the pan's side, the distance, the fallback, the stop, the click, the relative path, the page handed over,
  `audio.js` on his page, its ready, the three failures) each fail them.
- Cynosure's airlock doors (r27, [`tests/airlock_server_test.lua`](tests/airlock_server_test.lua) and
  [`tests/world_checks.py`](tests/world_checks.py)): D028 turned to the gangway, the hatch facing it; the config's
  crevices are the measured ones; 28 jets, four up each groove and three along each band on both faces, every one
  between the leaf's edge and the jamb or within its band, out of its own face (towards the leaf up the sides, down
  over it, up under it), its orientation turning the effect's +Z onto that; the arrivals' side the door's front,
  towards the hatch; six groups of 5, 5, 5, 5, 4 and 4, each on both faces; the seal's 12 from the bands; the vapour
  two a face, mirrored; at the ask the vapour at once and the 28 jets in their six groups 125 ms apart, all ending 0.9 s
  after the open; the release from all 28; the seal on the 3.0 s door and then on what the games measured; the
  settling at 3.0 s and 2.5 s; a player in the bulkhead on the gangway side arriving. Nine mutations of the airlock or
  its config (the jets on the other face, blowing away from the leaf, the vapour not mirrored, the sounds at r26's
  bore height, arrivals from the deck, the grooves on the jambs, the seal over the leaf only, the band's jets past its
  ends, the door at 6.4 s) and six of the world (the door 5 cm off its pivot, a wall missing, the hatch's lintel
  collision missing, a hood into the roof, the config's grooves 3 cm out, the band 10 cm low) each fail them.
- The airlock (r26, [`tests/airlock_server_test.lua`](tests/airlock_server_test.lua), the airlock's part of
  [`tests/doors_client_test.lua`](tests/doors_client_test.lua), the clips in `run_tests.py`): the nine clips in the
  resource and its manifest, each a mono mp3 as long as the config says (within 50 ms), the words inside it, the vent
  outlasting the pressure phase, the door held open until the line is said, the seal's clunk inside its clip; the
  start line (one door, 18 jets, the timings, the voice); the 18 holes (nine round the lock ring, nine round the bore,
  none in the floor, each jet's orientation a unit quaternion turning the effect's +Z out of its hole, six groups of
  three on both faces); an ask starting the cycle (the vent and the pressure line at once at the bore, 4 m full and
  40 m silent, the asker told), the jets in six groups 125 ms apart all ending 0.9 s after the open, asks while it
  cycles starting nothing (the busy note once per player), the door shut through the whole line and open for everyone
  at its end, the release 150 ms after the open with a burst from every hole, the welcome 0.8 s after it, still open at
  8.4 s and shut at 8.5 s, the seal's clunk on the lock at 1.2 s and then on what the games measured, the puff, the
  departure line from the deck, refusals (6 m away, another level, a bucket not the palace's, a fourth ask in a
  second, an ordinary door), a door report routed to the cycle and that game told to keep it shut, an ordinary door
  still opening at once, `/cp_airlock status`, `cycle`, `off` (an ordinary door again, every game told) and `on`,
  every sound handle let go, both voices, and a server without the sound and effect APIs (the door still cycles and
  opens, each missing API logged once). In the game: the airlock's own opening turned off once, F and the interact of
  one press one ask, interact at another door nothing, the server's open shown at once, the door's opening and closing
  timed and told, and with the airlocks off the ordinary door's F back. r26b: the cues to the games in the bucket
  within 40 m and to nobody 45 m off or in another bucket (the PA's lines marked, the door's bore and facing, each
  logged with the games and their distances), a "shut it" report just after the server opened the airlock and an
  "opened it" 6.5 s after it shut dropped (no second cycle), a report long after it settled still the ask, the side by
  the wall, not the door's pivot, the 14 s hold, the seal on the config's 6.4 s and then on the games' 6.3 s, an
  ordinary door reopened at once on a report, r26's server sounds (`airlock.audio = "server"`) and a server without
  them (the cues instead). In the game ([`tests/airlock_client_test.lua`](tests/airlock_client_test.lua)): the six
  clips decoded ahead within 60 m (paused, silent, one at a time, let go), the PA's line in 2D at full volume 2 m from
  the door and quieter 30 m off, the machine's at the bore in 3D, each state logged 0.4 s in (playing from the cache),
  nothing played 45 m off, a clip the decoder cannot read and one the game refuses logged, every handle let go, a game
  without the audio API; the doors in transit ([`tests/doors_client_test.lua`](tests/doors_client_test.lua): a door
  that reads its old state for 0.4 s and then moves for 6 s is neither reported nor commanded again, and the
  player's own move after it is).
- The palace's CCTV (r28b, [`tests/cctv_server_test.lua`](tests/cctv_server_test.lua), against a stand-in for Open77's remote camera service's exports): the station list's cameras (in distinct sectors) and six wall screens; one render camera per palace camera at its lens (key, bucket, yaw, pitch, field of view); six frameless panels 2 cm in front of the wall's CCTV screens, facing the room, on cameras 1..6; nobody in the dome: no grants, the wall still; staff in the dome granted every camera, a guest nothing; a screen moving on every cycle to a camera not on the wall, each move logged; the wall in the log every minute; a pin from the dome (a pinned screen left alone for two minutes), unpin, a pin from outside the dome refused; leaving, or dropping in the dome, takes the grants back; the service restarting (made again, the watchers granted again); `/cp_cctv off` and `on`; the live staff monitor's wall; and a server where the service starts only later (nothing made until it starts, the reason logged, then made). r28b.1: the loop breaker -- its start line; a working game's answers (six as it walks in, one per move) break nothing; a game answering in a loop has every grant taken back within the burst, logged with the counts and the reasons, its player told; the rest of the burst changes nothing; back in the dome later it is not granted (said once); `/cp_cctv status` counts it; `/cp_cctv clear` lets it try again; a second loop is broken too; leaving lifts the block; a storm from a game the CCTV gave nothing takes nothing back.
- The CCTV view (r28b.2, [`tests/cctv_view_server_test.lua`](tests/cctv_view_server_test.lua) with stand-ins for Open77's player levers, proximity voice and teleport; [`tests/cctv_client_test.lua`](tests/cctv_client_test.lua) with stand-ins for the scripted camera, the anchors, NativeUI and the keys): every camera has its body spot; a guest and staff outside the dome refused; staff in the dome start on CAM01, watched from where they stand (no move, held still); a far camera hides the body, ghosts it (no automatic clear), takes it out of proximity voice, moves it unfrozen to the camera's spot and holds it there; spot to spot, a camera asked for while moving goes after; back to a near camera brings the body home and gives everything back as it was (the voice distance too); leaving from far away; the next start on the last camera; a game that cannot show a camera, loses the view or never answers; a move that does not settle; an operator anywhere; a flood of requests; a drop; the palace stopping. The game's side: the prompt at the CCTV screens only, the keys only while watching, the scripted camera at the lens aimed along the camera's view with its field of view (a cut), one camera moved from lens to lens, let go before the body moves, a refusal at 250 m reported, `camera_unavailable` retried, a view taken by another resource reported, the avatar and the overlay given back; a game without scripted cameras says so. The world checks: each body spot on a floor, room for a standing body, by its camera, in its area, out of its picture, clear of doors, Brendan, lifts and checkpoints.
- Rejoins on the station.
- The station's buckets left behind (r28c.1, [`tests/server_test.lua`](tests/server_test.lua)): its start line; a
  player on the station in its bucket left alone; an admin's `/send` that kept the station's bucket put back in bucket 0
  on the second look (not the first), where they stand, both lines in the player's game log, once only; a hotel room's
  bucket and the player's own private copy's put back; buckets that are not the palace's left alone (another player's
  private-copy number, a gamemode's, a character selection bucket, Night City's); the palace's own move (bucket 77 at
  once, the body still in the city for 7 s) left alone; nothing while respawning, recovering or without a life record,
  put back once alive; seen once then dead: no longer counted, put back once alive again; seen once then back on the
  station: nothing done; a joiner the join spawn is putting back left to it (6 s off the station in its bucket, never in
  bucket 0); a refused bucket move logged once and tried again on every look; a server without `setPlayer` (a teleport
  on the spot); a disconnect between the looks; a look without a fresh position; `/cp_status`.
- The hotel: check-in, private copies, invites, visits, the corridor, suites, check-out, disconnects, all 500
  room doors, and servers without a bucket API or without `setPlayer`.
- The lifts ([`tests/lifts_e2e.py`](tests/lifts_e2e.py)): the server against a stand-in for Open77's elevator
  authority ([`tests/elevators_fake.lua`](tests/elevators_fake.lua): adoption, requests with the 18 m check, trips
  that end on the rider's word or the 60 s limit, state sent within 225 m and kept to 275 m), and players' games
  (`client/lifts.lua`, each in its own Lua state) that report what they see. Two games share the Grand Lift and the
  North Lift; nothing is adopted from the Sky Deck (the feet of the big lifts are beyond 300 m); a trip sent by one
  game reaches both; riders keep the lift down to the Palace Cinema; (r18) a player at the cinema's landing pulls the
  point down, the ride to the maintenance level ends on the rider's word, a game across the level (the server room's
  far corner, 225 m) and one arriving in the lift lobby keep the lift, the ride back up to the Sky Garden stays synced,
  and a ride from the top end loses the lift for its last metres, then the riders below pull the point down and have
  it again; the Grand Lift's point moves to the cinema end and back, stays put with players at both ends, and rests at the Sky Deck end; restarts adopt from the kept hashes
  at the kept floors; a stale hash is replaced; another resource's adoption is left alone; reports from another
  bucket, from too far, of a lift no one configured or with the wrong floor count, and malformed ones are refused;
  a game that never gets a state and a game without the lift loaded are logged; `/cp_lifts`, `call` and `forget`.
  r28c: eight lifts; the West Lift's two points with their landings in reach (the Sky Deck end at the Resort Ring, the
  cinema end 62 m lower), the lift adopted from a player's game, its point moving with the players, a trip down to the
  cinema and back up to the Sky Deck called with `/cp_lifts call west`, and adopted again after a restart from the
  kept hash.
  And the configured lifts against the world's elevators (place, floors, start floor, speed), and every landing in
  reach of one of its lift's points.
- The world project ([`tests/world_checks.py`](tests/world_checks.py), run by `run_tests.py` when
  `world/crystal_palace.ncwe` sits next to the layout): about 22,800 points through every room, walkway, bridge,
  wheel room, lift shaft, the gangway and the shuttle cabin lie inside the hull's cut boxes, while the hull's outer
  skin, floors and roofs stay whole; no old water sheet is left and every pool and pond cell is a copy of the game's
  pool-water node; the vending machines, Brendan, stands and Corpo Plaza pieces, none within 2.5 m of a spawn,
  travel, seat or hotel-room point or inside a lift shaft; the shuttle seats' backrest-only collision; the Earth,
  the Moon and the starfield as full-size meshes (every vertex scaled, nodes unscaled), streamed from 10 km, the
  Earth and the Moon inside the world range. The lift area: the core cut away round both shafts while the walls
  around it stay whole, the old core, landing dressing, gates and towers gone (the cinema bridge's gates kept), at
  every landing the doorway open and the shaft wall beside it, an entrance with its columns, mat and sign, the lit
  corner lines, the closed walkway ends, the floors and the cap. The holo fish: ten, and the box each one's loop
  fills clear of the rings' hull, the hub's rims and the walkways, at window height, no wide gap between them. The
  red runners: on walkways, bridges, the gangway and the Sky Deck only, never in a lift shaft. The art: every
  painting in a gold frame, every sculpture on a plinth with collision, each piece inside the room it is named for,
  one to four per room. The Penthouses: forty mansions edge to edge round the rim at the cinema's level, every one
  fully furnished (41 kinds of piece, from the floors and the 24 stair treads to three beds, dining for ten and the
  rain shower), its pool holding water or its sky lounge, its supercar, its lights and its collision; every
  staircase's 24 rises of 0.252 m; a floor under every walking spot (door, foyer, great room, stair foot, kitchen,
  upper hall, galleries, master suite, bedroom) and nothing in the way at knee and chest height; the great room open
  two floors high; the promenade's floor and clear path all round; the cinema's two new doorways; the bridges and the
  deck; the hull cut out of all of it (about 20,000 more points); nothing in either lift shaft. And a guest walking
  from the lift deck over the north bridge, along the promenade, into a mansion on both floors and to the lobby,
  each sector logged by name, no guard acting. And (r15) every bridge mouth sealed: along the penthouse
  promenade's and the staff promenade's glass every 0.05° either a bridge's floor runs on inwards or the glass
  stands there, never a hole and never glass across a bridge (a test copy with r14's offset north opening fails
  both); the rotunda's glass closed on all four sides and open at the four tubes, its lid and its vault; the Snow
  Realm's models, effects and real water in the tubs, its doorways open with walls beside and over them, a clear walk
  from the Terrarium's door to the Arms Market's over 0.1° by 0.5 m cells, every igloo reachable, no two features in
  each other, every custom model and effect one of `ids.json`'s; the Staff Residences' North Lift stop, the bridge,
  eleven standing spots in every residence, every staircase's 24 rises, the pools' water, the furnishing and the
  sectors with their guard; the server room's 68 racks with their collision, 40 steps of 0.2 m, railings, the open
  door and glass round the rest; one lit screen per sector ID on the video wall, four desks, and the operations desk
  as a layout point. And (r16): the lift landings' glass zones solid and the shafts lined, a walk-off check in front
of all 18 lift doors over 10 cm cells (floor, and no edge into a drop within 9 m), the refreshment bars stocked
and on the floor all round, every sign with its dark board, every trash can on a floor in a sector, every air
conditioner on a wall, the vents 3 m up, the nightclub's effects in the nightclub, the staff area's clutter, the
Galleria's paintings none behind a vending machine, a stand, a sign or a screen, over a vent or against another
(the earlier r16 drafts, which hung paintings behind vending machines, a kiosk and under the ad screens, fail it), every bed solid and the furniture's collision.
And (r17): 700 doors in the layout and 700 Door elements in the world, each the game's door device (interactive, shut,
sliding, no automatic close of its own) with the fitting its doorway needs, at its doorway and turned along it; the
way through every door clear of collision at 0.5, 1.4 and 2 m across its width and floor on both sides; every
storefront's side panels and every transom solid; no two doors in one doorway; hotel rooms 1 to 500 each with its own
numbered door in front of it; the 36 staff doors exactly the doors into guarded sectors, with the stricter guard; the
light curtains gone; the Snow Realm's roof over every 1.5° segment and row of the realm, under its collision lid and
above the snowfall; and the project under Studio's 64 MiB.
And (r18): the level 10 m under the cinema's stop with a 4.5 m ceiling under the lift column's floor; the Grand Lift's
eight floors in the world and the config (still starting at the Casino Ring), its new pit 5.1 m under the new stop,
the shaft's walls and inside skin reaching down to it and its door open at the stop with the landing glass beside
it; no collision in the cabin's new path (2,860 points) and no tile of the column's floor or plinth over it, while
the column's floor stays whole wherever it can be seen; one cut box, inside which the lobby and the corridor lie, the
stem's wall left beyond the lobby's walls; the seven rooms with floor collision, floor tiles and a ceiling, walls
solid but for the doorways; the threshold into the cabin; the five doors (D701 to D705), framed sliding doors locked
for guests (guard `maintenance`), the level's sector either side; the sector `MT` before the Grand Lift's own, every
room's middle in it and the cabin still `C0`; everything asked for there (security panels and screens, servers,
mops, brooms, buckets, sinks, toilets, urinals, showers) and each in its room; 11 panels and fuse boxes on the walls,
collision on 57 pieces of furniture, the signs, 19 lights; the new landing's floor walkable from the door with no edge
into a drop; and the dome's video wall showing `MT`. 705 doors (41 staff doors) and 102 sectors in all.
And (r21): every game table of the layout on its table model, its seats free to sit or stand in (no collision at
0.3, 0.9 and 1.5 m), the roulette layouts and baccarat felts on their tables, every model the games use in the casino's
project (so its package carries it); Cloud Nine's roof of clouds over its floor, its lights, furniture and sign,
nothing of it in the hull or the nightclub, its door D708 and its sector. 708 doors and 107 sectors in all.
And (r22): every lift's call panel clear, nothing within 0.9 m in front of it at all 23 landings (r21: a portal column
or a door post at 19), the portals' columns outside the panel's window and its frame, each on a floor and clear of
glass and walls, no trash can in front of a panel; no turned-over floor tile (an underside or a ceiling: 2,047)
standing up through a floor (r21: 186), each 1.5 cm thin with its face where it was; the Head Admin Dome's floor
whole, a tile and a floor box under every point every 0.1 m but the lifts' shafts; all 48 mansions' stairs (40
Penthouses, 8 Staff Residences): from the top step the landing runs onto the upper floor, nowhere round the stairwell
can you walk off an edge, glass down the open sides (448 panels), no invisible floor over the Residences' stairwells;
Cloud Nine's door 2 m clear of the glass and the stage, its clouds close (1,056 big ones, nearest neighbours 1.44 m
apart); the VIP rooms' sectors with a point outside each door, their doors D709 to D711 for VIP only, their glass
6.4 m high with collision to the top, a roof of clouds inside each one's glass, no chandelier under it; both projects
under NCWE Studio's 64 MiB. 711 doors and 110 sectors in all. The server side (r22): the VIP rooms'
guard walks a guest back out to the room's own point and leaves a VIP member alone, their doors refuse a guest and
open for a VIP member, their tables refuse a guest (`vip_only`) and seat a VIP member, and the guards line.
And (r23): the Terrarium's animals in the layout (a python, two boas, four iguanas) and the map of everything standing
in the Terrarium their routes are checked against (244 obstacles: trunks, palms, bins, poles, the banks' rocks, the
stones, the waterfall's cliff, the lounge, the lamps); every route clear (the snakes' heads and bodies off the ponds,
the palms, the trunks and the lamps, off the walk but S3's), the snakes 1.6 m apart, the iguanas off their loops and
the walk; the 24 snake frames in the package, placed once each out of sight; their pace and the iguanas' darts. The
ponds' 31 dark beds and 64 banks, no light under the water, the banks' rocks and the stones half in the water, each
with its collision, none through the glass, the plants over the water and none in it, the five fish rings; the old
waterfall gone; the Arasaka Tower waterfall's fall, foam and surface once each, set as in the tower, pouring away from
the wall into the rock pool clear of the walk; the cliff's rocks over the pool against the wall, none above the
ceiling, its collision inside the pool's cells; the five sound emitters as copies of the game's nodes; the project
under NCWE Studio's 64 MiB. The server side (r23): the Terrarium's clock (one answer a second per
player, malformed questions dropped, refusals logged) and its start line.
And (r24): the accent strips' project as the layout records it (6,016 strips, 108 glows, no collision, 3.6 MiB); every
strip the font's thin line in one of the ten subdued looks, upright, stretched along its length only (0.45 to 12 m);
every strip and glow in its area's folder and colour; every floor line on a floor with its back against a wall's or
glass wall's face along its whole length; every counter line under a counter's top (4.5 cm down) against its face;
every step line at a tread's nosing; every rail line on a railing's top; nothing standing through a strip (no
furniture, column, machine or partition); no floor line inside a private room (the hotel's rooms and suites, the
crew's cabins, the mansions); no two strips on one another; every glow small (90, 2.2 m, no shadows), 0.3 m in front
of a counter line, in its colour; the resource `crystal_palace_lights` as Studio exported this project, its package as
its manifest says (world checks: 476).
And (r25): the NCX ship as the game's Orbital Air rocket (chassis, boosters, livery at its tail, lying down, full
size; the shuttle's hull and lights gone); the chassis' three cut boxes (the cabin whole in the first, the passage in
the second, the down fin only in the third) and the cabin inside the rocket's clean core section; the measured
clearances; the cabin's 44 seats; the ship's lights; the two round doors (the Cynosure door, hinged as its record, the
bore's centre 0.95 m over the floor, each in a bulkhead of six wall panels with collision and four slanted corners),
nothing left of the gate's storefront, the way through each bore clear of static collision, the hatch 3 m short of
the ship, the lintel over the passage's mouth; Orbital Air's sign at the sky entrance (its top 7 cm under the
header's), the header's back face, the arrivals' signs either side of the round door (clear of its lock rings and the
gangway's sides, under the roof beam), 32 of the 96 billboards (a panel over each one's face, the sign on it), every
third of each walkway, bridge and ring, the cabin's screen and wall, no digital billboard anywhere; NCX's boards
(board b's upright departures, board a's arrivals on its base) and holograms; the 16 Brendans in the station list;
the accent strips at the round doors' feet; the resource `crystal_palace_world` as Studio exported this project, its
package as its manifest says (world checks: 503).
And (r26): three corporations round the Sky Deck's lift core, one face each; Arasaka's sign (its emblem over its name,
lit red, 4.34 x 2.27 m) on the Grand Lift's south face 2 mm off the panel, centred over the portal between its lintel
and the roof collar; Militech's (3.78 x 3.90 m) on the north face 3 mm off it, its foot 1.9 m over the deck, under the
collar; "ESA" (1.71 m letters) over "EUROPEAN SPACE AGENCY" in the Konpeki letters, neon blue, reading left to right
for the deck's east half, each letter 5 mm off the east face; a light in front of each; nothing standing in front of a
sign; the deck's eight glass roof beams hiding no sign's top (each 0.3 m under a beam that runs in front of its face:
r26's first build had Militech's top behind one, seen in Studio, and this check fails on it); the project under NCWE
Studio's 64 MiB (61.40 MiB) (world checks: 510). r26b: both round doors' collars in the project as the layout lists
them, each plate facing straight out of its face 2.0 or 2.8 cm proud with its body clear of the wall, no two
overlapping plates in one plane, every point 1.09 to 1.30 m from the bore covered on both faces, no plate nearer the
bore's centre than 1.08 m, the deck's four corners where the gangway's are, the bulkhead's face closed round the door
on both sides (wall, corner or collar every 2.5 cm), no collision added; the export 1.0.24 (world checks: 528).
r27: the layout's airlock door and its measured crevices; each door Cynosure's airlock door at the layout's pivot,
turned with its chamber face to the gangway (D028's outer face in the deck's wall line, D712 3 m short of the ship);
its two door walls 3.6 m high on both faces, four walls out to the glass, two end caps and a cap over the top; its
plate behind the walls' opening; both faces closed every 2.5 cm from the floor to the roof but the doorway; Cynosure's
dressing (frames, hoods, air conditioners, panels, screens, lamp, 27 screw panels) round the door and under the roof;
its decals, vapour, cold smoke and lights; the collision round the doorway and the way through it clear; the steam's
config in the measured crevices; no accent strip running into a bulkhead, the roof beam at the gate gone, r25's round
doors and r26b's collars gone; the exports world 1.0.25 and lights 1.0.2 (world checks: 534).

r28's world checks take in the Sky Port's own project (`world/crystal_palace_skyport.ncwe`: its collision joins the palace's for every floor, clearance and door check): the project and its export (`crystal_palace_skyport` 1.0.0, the package as its manifest says); the round wall's chords on the circle of 33 m (or at a gate's corner); floor all round the deck (every 4 degrees at four radii); each dock's gate and hatch, the gate's door on the circle's line on the dock's axis; its three scanner gates where the layout has them, turned with the dock; its sign band reading ARRIVALS over DOCK n from the deck and SECURITY from the gangway's side (the letters ordered as a reader facing each face sees them); its staff desk and the desk's collision; the 716 doors (D713..D716 in the Sky Port's project) fitted, floored both sides and closed above like every other; the red runners (3 m wide again: a global from an older build had made the lobby's 66 m), the r16 collision boxes less the square deck's 12 benches; the exports world 1.0.26 and lights 1.0.3 (r28's world checks: 551).

r28c's world checks take in the West Lift: the eighth elevator, where the layout says, its doors to the east, the
Grand Lift's type, speed and six public stops (named as the Grand Lift names them), waiting at the Sky Deck; its shaft
against the North Lift's back and overlapping neither big lift's, from the plinth to the dome floor's slab, every wall
panel with its inside twin, glowing corner lines, roof, ceiling, pit and underside closed; nothing solid in the
cabin's path but r15's rotunda vault; a doorway through the shaft's front, the glass either side of the doors, the
surround, the portal (WEST LIFT over the doors, a lintel, its light, the amber lights, the landing mat) and a sill
flush with the landing at all six stops; floor in front of every door and no open edge within reach; the walkways'
west glass and end walls cut back, the trash cans out of its way; its cabin sector right after the Grand Lift's; no
accent line inside its shaft; the exports world 1.0.28 and lights 1.0.4 (world checks: 582).

r28b's world checks take in the CCTV: 16 cameras, CAM01..CAM16, in 13 areas; every lens with its camera's housing 0.65 m behind and 0.25 m over it (13 new camera meshes; the three docks' are r28's on their sign bands); each lens in the area its camera is named for (the resource's first-match sector rule) and inside no collision box; every view looking down into its room (pitch -5 to -30 degrees, field of view 60 to 80); the six CCTV screens wall screens of the monitoring wall (1.12 x 0.63 m), each labelled CCTV n over LIVE (their penthouses' labels gone), facing the operator desks; the export world 1.0.27 (world checks: 557).

Before each release, the deploy kit is also run against a copy of the real server (Open77 2.50.0+op77.223): a
good deploy, a tampered kit (refused), a deliberately broken one (put back in under a minute), the
Staging-then-Live chain, and the rollback. A bot client over the real network protocol then joins, is placed at
Here, and flies `/shuttle` down and `/cp_shuttle` back up. For the lifts (0.6.0) a bot reports lifts the way a
game does: the real server adopts them, sends the bot the Grand Lift's state on the Sky Deck (224.9 m from its
point) and at the cinema's landing once the point has moved, accepts the bot's button presses and its arrivals,
runs `/cp_lifts call`, keeps the hashes over a restart and a redeploy (`data/` carried over). For the Penthouses
(0.7.0) the bot walks the lift deck, the north bridge, the promenade, a mansion's two floors and the lobby (the
server logs each sector by name: `PP -> PH07 Penthouse 7 (Konpeki White)`) and flies `/shuttle` down from the lobby. For r15 (0.8.0) a guest bot visits the Snow Realm (logged by name, no
guard), is taken back to the Sky Deck from the Staff Residences' lobby, from a residence it never reports (the sweep)
and from the server room, is refused `/cp_monitor`, and gets no monitor at an operator desk; a staff bot (a test
principal with the admin role on the copy only) stays in all of them, turns the monitor on and receives the list
every 3 seconds with its own sector and name in it, has it come on at an operator desk and go off when it walks
away, and runs `/cp_status`; no errors on the server. For r16 (0.9.0) the server preloads the new 6.5 MB package, the
players' resource set carries `client/zones.lua` and `ui/zone.rml`, and a guest bot walks the Sky Deck, the
Galleria, the nightclub, the staff area (warned) and the arrivals hall, each logged by name, then flies `/shuttle`
down to NCX's terminal (31 s, landed and stood). For r17 (0.10.0) the deploy runs Staging then Live against the copy, and two
rollbacks take it back to r16; three bots stand on the Sky Deck: a guest's report on the Sky Deck gate's door opens it in all three games and the server shuts it 5.1 s later;
reports from 441 m and 24 m away are refused to that game alone; a staff bot's `/cp_doors open`, `status`, `close`
and `find` work and reach every game; a guest's `/cp_doors` is refused by the server; guests are told "staff doors:
none", the staff bot all four. For r18 (0.11.0) the copy is first brought to where the servers are (the r17b kit:
builder off, r17), then the r18 update runs Staging then Live (r17 to r18, then r18 again) and four rollbacks take
it back to r16 by way of r17. Bots: a guest put on the maintenance level is taken back to the Sky Deck at once ("The
maintenance level is restricted"), and its report on the server room's door is refused as "not maintenance staff";
the staff bot (a test principal with `crystal_palace.staff` on the copy only) is welcome there, opens the server
room's and the janitor closet's doors, each opened in all three games and shut 5 s later, and lists the level's five
doors with `/cp_doors find maintenance`; a rider by the Sky Deck landing sends the Grand Lift (8 floors) down to
Maintenance and back (8.0 s each way), and the lift's point moves to the cinema end while staff are below. For r19
(0.12.0) the copy is again brought to where the servers are (r17, builder off), then r19 goes on straight from r17,
is undone, r18 goes on and r19 over it (Staging then Live), and four undos take it back to r16. Three bots stand in
for the games (sending what `client/ncdoors.lua` sends): the forcer, put in Night City in the city's own bucket,
forces a locked door 1.4 m away and it opens in its game and the observer's 19 m away ("Door forced open."); a door
11 m away and a lift door are refused to it alone; a bot still on the station is refused ("the palace (bucket 77)"),
then comes down near the door; a guest's `/cp_ncdoors` is refused by the server, the console's runs; and a fourth
bot that joins a minute later gets the remembered door as it comes near ("came within 1 m ... opened in their
game").
For r20 (0.13.0, world 1.0.18, casino 1.0.0) the copy is brought to where the servers are (r17b, then r19b:
builder off), r20 goes on over r19b with the update's exact command (Staging): the three resources start, the casino's
package is preloaded as the required mod `crystal_palace_casino-assets` ("Required mods: 2 declared"), the doors'
line counts 707; three undos take it back to r16 (the casino's folder moved out, its `resources.load` entry gone) with
the builder on, and the copy's `server.jsonc` and ACL are as they were.
For r21 (0.14.0, world 1.0.19, casino 1.0.1, games 1.0.0) the copy is brought to where the servers are (r17b, then
r19b: builder off). A deliberately broken r21 (its poker script raises as it loads) is put back by itself in 21 s
(`[ERR] Automatic resource start failed: ... poker.lua`), the server as it was. r21 goes on over r19b with the update's
exact command (Staging): the four resources start, the doors' line counts 708, the games' line counts 253 tables and
names all five games, both client resources go to the players' games. Bots stand in for the players' games (sending
what `client/main.lua` sends): blackjack (two players at one table: a double, hits, a bust; a standing table in ring
L), roulette (straight up, splits, a corner, a street, dozens, columns, even money, zero; two players), Texas hold'em
(two and three players: blinds, calls, checks, raises, folds, showdowns, a player leaving mid-hand and cashed out
after it), craps (the point, odds, leaving with the point on), baccarat (two coups), the cashier's daily top-up after
an admin took chips from the console, `/chips`, `/cp_tables`, and the platform refusing guests the staff and admin
commands. The books balanced to the chip. r21 again over r21 (a restart) keeps every wallet (`data/` carried over);
the first deal and the first spin after each start differ. r20 (the servers' kit) and the final r21 over it, Staging
then Live; an undo while a player sits at a roulette table: the server lets go of the games and writes their store
back into `resources/crystal_palace_games/data` as it does, and `rollback.sh` moves it after the folder it belongs
to, so `resources/` is as it was. Every undo back to r16 with the builder on, the copy's `server.jsonc`, ACL and
`resources/` as they were.
For r22 (0.15.0, world 1.0.20, casino 1.0.2, games 1.1.0) the copy is brought to where the servers are (r17b, r19b,
r20, then r21 Staging then Live). A deliberately broken r22 (its config without the VIP rooms' guard, so the rooms would
be open to everyone) is put back by itself in 18 s: the guards line names `VP`, `VH` and `VS` as `NO SETTINGS`, and
r21 runs again. r22 goes on over r21 with the update's exact command (Staging): the four resources start, the doors'
line counts 711, the games' line 253 tables, 17 of them for VIP members, and the guards line gives the VIP rooms'
guard its three rooms. With a stand-in VIP principal in the copy's ACL (`crystal_palace.vip` only), three bots stand
in for the players' games: a guest's report on the Platinum Room's door is refused ("The VIP rooms: VIP members
only.", logged as `not a VIP member`), the VIP's opens it in all three games and it shuts 5 s later; the guest, put in
the room by a test teleport, is walked back out to the casino floor in front of the door 0.4 s later ("Platinum
Room (VIP): VIP members only. Back to the casino floor."), and from just outside the glass, within reach of
a seat, is refused the room's table (`vip_only`); the VIP stays in the room (`/cp_where`: `VP`), sits at its roulette
and plays; a guest plays roulette on the casino floor as before. The ACL as it was, r22 again over r22 keeps the
wallets (`data/` carried over); the undo to r21 starts r21 again (708 doors, tables r21); every undo back to r16 with
the builder on, the copy's `server.jsonc`, ACL and `resources/` as they were.
For r23 (0.16.0, world 1.0.21, casino 1.0.2, games 1.1.0) the copy is brought to where the servers are (r17b, r19b,
r20, r21, then r22 on both). A deliberately broken r23 (crystal_palace's manifest without `server/terrarium.lua`, so
the animals' clock never starts) is put back by itself in 18 s: the Terrarium's line is not seen, and r22 runs again.
r23 goes on over r22 with the update's exact command (Staging): the kit counts 3 snakes and 4 iguanas in the station
list, the four resources start, the doors' line counts 711, the games' line 253 tables, and the Terrarium's line reads
`terrarium: 0.16.0: the animals' clock answers the games (crystal_palace:terrarium:clock); the Terrarium's animals:
3 snakes, 4 iguanas`. Two bots stand in for the players' games, one on the jungle walk by the gate and one by the
waterfall's pool (a test teleport; `/cp_where`: `L6 Terrarium`), and ask for the clock as the games do: each is
answered with the server's clock, its own time and its number, on its own; a second question 0.4 s after the first and
a malformed one get no answer; the server logs each player's first question. r23 again over r23 keeps the stores
(`data/` carried over); the undo to r22 starts r22 again (`started 0.15.0: build r22`, no Terrarium clock); every
undo back to r16 with the builder on, the copy's `server.jsonc`, ACL and `resources/` as they were.
For r24 (`crystal_palace_lights` 1.0.0 with 0.16.0, world 1.0.21, casino 1.0.2, games 1.1.0) the copy is brought to
where the servers are (r17b, r19b, r20, r21, then r22 and r23 on both). A deliberately broken r24
(`crystal_palace_lights`' manifest naming a server script that is not there) keeps the whole server from starting --
`Server startup failed: Resource pattern 'server/gone.lua' matched no files.` -- and the update shows that line and
puts r23 back by itself 18 s after the restart. r24 goes on over r23 with the update's exact command (Staging): the
five resources start, the doors' line counts 711, the games' line 253 tables, the Terrarium's line its 3 snakes and 4
iguanas, and the server serves the three packages as required mods (`Required mods: 3 declared`), each the kit's zip.
What a player's launcher gets is checked the way it gets it: the server's `/mods/v1/manifest` lists
`crystal_palace_world-assets` 1.0.21, `crystal_palace_casino-assets` 1.0.2 and `crystal_palace_lights-assets` 1.0.0
with the kit's SHA-256 and size, and each download from `/mods/v1/blobs/` is the kit's zip byte for byte. Two bots in
the Terrarium are answered by the animals' clock as in r23; r24 again over r24 keeps the stores; the undo to r23 starts
r23 again, the lights' folder gone, out of `resources.load` and out of the launcher's manifest; r24 also goes straight
over r22 and is undone; every undo back to r16 with the builder on, the copy's `server.jsonc`, ACL and `resources/` as
they were.
For r25 (crystal_palace 0.17.0, world 1.0.22, lights 1.0.1, with casino 1.0.2 and games 1.1.0) the copy is brought to
r23 the same way (r17b, r19b, r20, r21, then r22 and r23 on both). A deliberately broken r25 (`crystal_palace`'s
manifest naming `server/brendan_gone.lua`) keeps the server from starting -- `Server startup failed: Resource pattern
'server/brendan_gone.lua' matched no files.` -- and the update shows that line and puts r23 back by itself. r25 goes
on over r23 (Staging): the five resources start, the doors' line counts 712, the games' line 253 tables, the
Terrarium's line its animals, Brendan's line `on -- 16 machines, 313 lines in 27 topics, 4 drinks (one per 90 s), the
menu within 3.2 m, chat listening`; the launcher's manifest lists world 1.0.22, casino 1.0.2 and lights 1.0.1 with the
kit's SHA-256 and size, each blob byte for byte the kit's zip. Three bots then stand in for players' games: one 1.2 m
from the Sky Deck's Brendan sends what the menu sends (open, hello, a joke, the drinks menu, a Nicola -- the server's
animation sequence accepted with a playback id --, chat, a line typed in the box, close), talks in the chat as the
chat box does (`chat:submit`: "hey brendan, tell me a joke" answered as named, "thanks a lot" as already talking),
asks a Broseph Ale within the 90 s ("76 more seconds"), six jokes in half a second (four answered, two refused), an
unknown machine and act (nothing), `/brendan joke` (answered) and `/cp_brendan status` (refused:
`permission_denied:command.cp_brendan`), then goes to the ship's hatch and opens D712 as a game reports it (open for
every game in the bucket, shut again 5.1 s later with the doorway clear) and asks Brendan from there (49 m: too far,
ignored). It got all 14 answers in its menu, its chat and as bubbles; the bot 9.2 m away got the 14 chat lines and
bubbles and no menu replies, and its own "hello there brendan" was not his to answer; the far bot got nothing of his.
r25 again over r25; the undo to r23 starts r23 again (the lights gone, out of the launcher's manifest); r24 over r23
(where the servers are now) and r25 over r24, undone to r24 (r24 runs, lights 1.0.0 served again); every undo back to
r16 with the builder on, the copy's `server.jsonc`, ACL and `resources/` as they were.
r25's first deploy on a staging server was put back: `crystal_palace's Brendan did not log his start line`.
Brendan logged it from a thread a second after the start, the only line the kit checks that came that way, and the
kit looked 5 s after the other start lines; on a busy server's start it was not there yet. Brendan now logs it as he
loads, and deploy.sh waits for it like the others (and shows the station's script errors before the modules' lines).
On the copy, over r24, with Brendan's line 10 s late (a test kit, never shipped): the first kit's deploy.sh puts the
server back for it, as on the staging server; the fixed one waits for the line and passes (then undone).
For r26 (crystal_palace 0.18.0, world 1.0.23, with lights 1.0.1, casino 1.0.2 and games 1.1.0) the copy is brought to
where the servers are now (r17b to r23, r24, then r25's fixed kit). A deliberately broken r26 (`crystal_palace`'s manifest
naming `server/airlock_gone.lua`) keeps the server from starting and is put back by itself (exit 1, r25 running
again). r26 goes on over r25 (Staging): the five resources start, the doors' line counts 712, Brendan's his 16
machines, and the airlock's line reads `airlock: on -- 1 door(s): D028 sky deck gate (arrivals from its back, 18
jets); opens 5.68 s after the ask, the line 0.8 s after it opens, holds open 8.5 s; voice zira; sounds Play3DSound
(...); steam Open77.effects (...)`; the launcher's manifest lists world 1.0.23, casino 1.0.2 and lights 1.0.1, each
blob byte for byte the kit's zip. Three bots then stand in for players' games at the round door: one on the gangway
2 m from it asks as F does (the cycle starts: the vent and the pressure line with their sound handles, 18 jets
fighting at the seal), asks twice more while it cycles (`cycling already`, no second cycle), and the door opens for all
three games 5.73 s after the ask, the release 0.2 s and the welcome 0.8 s after the open, shut for all three 8.6 s
after it opened, the seal's clunk on the lock at 1.2 s, the puff; then it reports the door opened in its game as a
game whose own opening was not turned off would (routed to a second cycle, that game told to keep it shut), tells the
server its game took 1450 ms to shut the door (the next seal lines up with 1.45 s), and asks at D712 (not an airlock).
The bot on the deck asks while the door is open (`open already -- nothing to cycle`), then asks for a departure (the
safe-flight line). The far bot's ask is refused (413 m away) and its `/cp_airlock status` too (not an operator). 15
sounds, 126 jets, none failed. r26 again over r26; the undo to r25 starts r25 again (no airlock line); every undo back
to r16 with the builder on, the copy's `server.jsonc`, ACL and `resources/` as they were. The final kit (the world
exported again with Militech moved under the roof beam) went through r25 -> r26, the bots and the undo once more.
For r26b (crystal_palace 0.18.1, world 1.0.24, with lights 1.0.1, casino 1.0.2 and games 1.1.0) the copy is brought
to where the servers are now (r17b to r25, then r26's kit). A deliberately broken r26b (`server/airlock_gone.lua` in
the manifest) keeps the server from starting and is put back by itself (exit 1, r26 running again). r26b goes on over
r26 (Staging): before the restart the update prints what the airlock and the round doors did on the server since it
last started; then the join spawn's line reads `every joiner starts at Here (-14996.3 10439.8 15416.0 heading 91.8)
in bucket 77, SH Shuttle cabin`, the airlock's `holds open 14.0 s; voice zira; sounds each game's own (cues to the
games within 40 m: ...)` and the update says so; the launcher's manifest lists world 1.0.24, each blob byte for byte
the kit's zip. Three bots join and are placed at Here in the ship's cabin (2.6 s after their gate opened). One says
hello to the doors and gets the airlock's audio info with the snapshot (the six clips, the door's bore); on the
gangway 2 m from the door it asks as F does: the cycle starts and the vent's and the pressure line's cues go to the
two games within 40 m, not to the third 413 m off; then it sends what r26's games sent by mistake, "shut it" 0.6 s
after the door opened and "opened it" 0.8 s after it shut -- both dropped (`dropped: the server opened it 0.6 s ago
and that settles for 8.9 s`), that game told the door's state again, the door neither shut early nor cycled again;
it tells the server its game took 6.3 s to shut the door (the next seal lines up with 6.30 s), and 10 s after the door
shut its "opened it" is the ask again (a second cycle, as in r26). The door held open 14.1 and 14.2 s. The bot on the
deck asks while the door is open (nothing to do), then leaves (the safe-flight line); the far bot is refused (413 m
away) and so is its `/cp_airlock status` (no permission). Each near game got all 14 cues, the far one none; 0 cues
failed, no script errors. r26b again over r26b (the update printed the cues of the bots' cycles); the undo to r26
starts r26 again (its server sounds) and every undo back to r16 with the builder on leaves the copy's
`server.jsonc`, ACL and `resources/` as they were. The final kit went through r26 -> r26b, the bots and the undo once
more.

For r26c (crystal_palace 0.18.2; world 1.0.24, lights 1.0.1, casino 1.0.2 and games 1.1.0 unchanged) the copy is
brought to where the servers are now (r17b to r26, then r26b's kit). A deliberately broken r26c (one of Brendan's
clips, `joke_07.mp3`, left out of the kit) is put back by itself: his start line names 181 clips and the kit carries
180 (exit 1, r26b running again). r26c goes on over r26b (Staging): Brendan's start line reads `voice: 181 of 181
lines spoken (Andrew Multilingual, a Microsoft Edge natural voice, at speed 0.90, 15.2 min), played at the machine by
each game within 16 m of the machine (full within 2.5 m)` and the update says `Brendan speaks: all 181 of his lines`;
the launcher's packages are r26b's (no new world package), and a joining game's download (the server's resource set
and crystal_palace's signed package) holds all 181 clips, 8.4 MB. Three bots join. One at the Sky Deck's Brendan (B16)
opens his menu and says hello, then asks for a joke, a Nicola, "where is the casino?", a chat (`/brendan chat`), a
Broseph too soon and says goodbye: seven lines, each bubble with its clip (its id, file and length, the machine's
place, heard within 16 m, full within 2.5 m) and up for the clip's length plus 1.5 s, the server's log naming each
clip (`[voice greet_08, 7.8 s]`). The bot 6 m off gets the same seven bubbles with their clips and its own ask is
refused (beyond the menu's 3.2 m); the bot 438 m off gets none, its ask is ignored and its `/cp_brendan status`
denied (no permission). The minute's summary: `7 lines said (7 spoken, 0 without a clip)`. r26c again over r26c; the
undo to r26b starts r26b again (its 313 lines, no voice) and every undo back to r16 with the builder on leaves the
copy's `server.jsonc`, ACL and `resources/` as they were. The same run went first with a stand-in voice (Windows'
David), then with the owner's recording.

For r26d (crystal_palace 0.18.3; world 1.0.24, lights 1.0.1, casino 1.0.2 and games 1.1.0 unchanged) the copy is
brought to where the servers are now (r17b to r26b, then r26c's kit). A deliberately broken r26d (`web/audio.js` left
out of the kit, its sums redone) is refused at step 1 with nothing changed (`the kit's crystal_palace lacks files its
manifest declares for players' games: web/audio.js -- nothing changed`, exit 1; the server is not even restarted).
r26d goes on over r26c (Staging): `crystal_palace's 17 declared file patterns for players' games are all in the kit`,
and Brendan speaks all 181 of his lines as before; the launcher's packages are r26c's (no new world package), and a
joining game's download (the server's resource set and crystal_palace's signed package) now holds `client/audio.lua`,
`web/audio.js` and `web/audio.html` with his 181 clips (r26c's held none of the three). Three bots at the Sky Deck's
Brendan find the server side as r26c left it: seven lines with their clips to the asker and to the bot 6 m off, none
to the bot far away, its `/cp_brendan` denied. r26d again over r26d; the undo to r26c starts r26c again and every
undo back to r16 with the builder on leaves the copy's `server.jsonc`, ACL and `resources/` as they were. What the
copy cannot show -- the page playing in a game -- runs in Chromium in `tests/audio_e2e.py`.

For r27 (crystal_palace 0.19.0, world 1.0.25, lights 1.0.2; casino 1.0.2 and games 1.1.0 unchanged) the copy is
brought to where the servers are now (r17b to r26c, then r26d's kit) and updated to r27 on Staging: the airlock's line
names the door's 28 jets (16 up the sides, 6 over and 6 under the leaf, both faces) and 4 vapour and says the steam
comes out of the door's crevices, which the update reports; the launcher is handed the new world and lights packages,
each byte for byte the kit's; a joining game's download holds crystal_palace 0.19.0 with every clip. Three bots then
work the airlock on the real server: an arrival 1.4 m from the gate on the gangway (its front) asks and is told it is
cycling, Cynosure's vapour goes up on both faces (4 of 4) and 28 jets fight at the crevices, the door opens for
everyone 5.68 s later with the release out of all 28, a "shut it" 0.6 s after the open and an "opened it" 0.8 s after
the close are dropped (settling 5.5 s), the seal lines up with the 3.0 s door and then with the game's 3.3 s, the
puff comes out of the 12 jets over and under the leaf, a report 10 s after the close cycles it again, the hatch D712
is not an airlock, a player on the deck (its back) leaves with "Have a safe flight", one 413 m away is refused; each
game near got its 14 cues with the doorway's middle and the door's forward. Then r27 again ("Live"), undone to r26d
(running, its packages served again) and on back to r16 with the builder on, the copy as it was.

For r28 (crystal_palace 0.20.0, world 1.0.26, lights 1.0.3, the new crystal_palace_skyport 1.0.0; casino 1.0.2 and
games 1.1.0 unchanged) the copy is brought to where the servers are now (r17b to r27, then r27b's kit) and updated to r28
on Staging: the Sky Port's package is installed and started; the update reports the three checkpoints (scan and log, a
look every 150 ms, the light Open77.effects, the scanner heard within 28 m), the three shuttles (one at each dock: SH,
SHB, SHC) and the join spawn over the three docks' cabins, and all three gates as airlocks; the launcher is handed four
world packages (world, casino, lights, Sky Port), each byte for byte the kit's; a joining game's download holds
crystal_palace 0.20.0 with the scanner's script and clip and the monitor's panel, and nothing of server/. Three bots then
join the real server: the join spawn puts them in the three docks' cabins in turn; one walks in through dock 1's gate 2
from the gangway's side and is scanned (the light up, the scanner cued to the games near, its own game told it was its
scan), walks out and in again 12 s later and is not scanned twice (logged); one is scanned at dock 2's gate 3 and one at
dock 3's gate 1 (the checkpoints turned 120 and 240 degrees), and that one's step across dock 1's checkpoint between two
gates (1.47 m across) is logged, not scanned: three scans in all, no script errors. Then r28 again ("Live"), undone to
r27b (running 0.19.1 with its one airlock, the Sky Port's package gone, its three packages served again) and on back to
r16 with the builder on, the copy as it was.

For r28b (crystal_palace 0.21.0, world 1.0.27; lights 1.0.3, skyport 1.0.0, casino 1.0.2 and games 1.1.0 unchanged)
the copy is brought to where the servers are now -- r17b to r27b, its server then swapped for one published as one
executable (as Open77 2.50.0+op77.258 is: r28's first kit stops there at its config check and puts the copy back, as it
did on a staging server; r28.1's check runs the server's own executable and passes), then r28 with r28.1's kit -- and
updated to r28b on Staging, in two runs. With Open77's remote camera service running on the copy: the update reports
the CCTV's start line (16 cameras, six screens, the service running) and its set-up (16 of 16 cameras made, six of six
screens on the video wall); the launcher is handed the four world packages, each byte for byte the kit's; a joining
game's download holds crystal_palace 0.21.0 and nothing of server/. With the service on the server but out of
`resources.load` (as a server that never loaded it): the update says so, lists it, the server accepts the new
configuration, the service starts and the CCTV sets its cameras up as it does; the service's client script is the one
new resource sent to players' games. In both runs two bots then join the real server: a staff stand-in walks into the
monitoring office and is granted all 16 cameras, its game is given the six screens to draw (the service's
presentations); `/cp_cctv list` names the cameras, `/cp_cctv pin CAM12 1` moves screen 1 to the Snow Realm and keeps it
(the cycle moves the other screens on every 10 s and leaves screen 1 alone), `/cp_cctv status` answers, `/cp_cctv unpin 1`
lets it cycle again; walking out to the Sky Deck takes the 16 grants back and the game is told to stop drawing; a guest
in the dome is granted nothing, is given nothing to draw and is refused `/cp_cctv`; no script errors from the palace or
the service. Then r28b again ("Live": the service found running, left as it is), undone to r28 (running 0.20.0, no CCTV
lines, the service out of `resources.load` again and not started) and on back to r16 with the builder on (the builder
kit with the same config check), the copy as it was. A third run breaks the service on purpose (bad Lua in its first
server script, the service out of `resources.load`): the update lists it, the server reports that it failed to start,
and the update puts everything back (r28 running again, the service not listed); with the service mended the same kit
then goes in.

For r28b.1 (crystal_palace 0.21.1; the world packages unchanged) the owner's drop in the Head Admin Dome is reproduced
and then fixed on the copy of the server, its binary published as one executable: r28 with r28.1's kit, then r28b with
the kit the servers have; a staff stand-in whose game answers every camera presentation with "lost" 30 ms later -- as a
game whose remote camera renderer is off does -- walks into the monitoring office: the camera service presents each
screen again at once, the stand-in sends 1,251 "lost" answers, and the server drops it 3 s later ("network_event_rate_limit
... over 192/s sustained (burst 768); loudest in the burst: open77:remoteCamera:present-lost x622"), as it dropped the
owner. With r28b.1's kit the same stand-in is cut off the feeds 34 ms after the loop starts ("LOOP BROKEN ... 25 times in
34 ms ... 16 grant(s) taken back after 0.1 s in the dome"): it sends 51 "lost" answers in all, is told why, is not granted
again while it stays in the dome and stays on to the end of its run; a working stand-in after it is granted the 16
cameras and nothing is broken; no script errors. Then r28b.1 again ("Live"), every undo back to r16, the copy as it was.

For r28b.2 (crystal_palace 0.22.0, the CCTV view; the world packages unchanged) the copy goes r28 (r28.1's kit), r28b
and r28b.1 -- the kits the servers have -- then r28b.2 on Staging: the deploy reports the view's start line (16 cameras,
16 with a body spot). Two bots join the real server and are put in the monitoring office; their games (scripted) press
E at the CCTV screens and answer each "show" as a game whose scripted camera took the view. The staff stand-in starts on
CAM01 (38 m away: watched from where it stands, nothing moved), goes to CAM07 (the Sky Garden: its body taken to the
camera's spot, settled, with every one of Open77's levers accepted -- hidden, ghosted without an automatic clear, frozen,
out of proximity voice; its voice record read as proximity {distance=20 enabled=true}), then CAM08 (the West Casino,
spot to spot) and leaves: its body back where it stood in the dome, everything given back, 3 cameras in 28 s, its game
told open, show, moving, show, moving, show and one close; the guest (walked out of the dome by its guard) is refused;
`/cp_cctv status` carries the view's counts; no script errors. Then r28b.2 again ("Live"), every undo back to r16 with the
builder on, the copy as it was.

For r28c (crystal_palace 0.23.0, world 1.0.28, lights 1.0.4: the West Lift) the copy goes r28 (r28.1's kit), r28b,
r28b.1 and r28b.2 -- the kits the servers have -- then r28c on Staging: the deploy reports 8 station lifts, 2 of them
adopted at start (the copy's kept hashes). Two bots join the real server: a staff stand-in at the West Lift's Resort
Ring landing, whose game (scripted) reports the lift as a game sees it, with a stand-in engine hash (a bot has no game
to read the real one from), and a guest at its Sky Deck landing. The server adopts it as Open77's elevator 3 with its
point at the Sky Deck end and keeps the hash; the console sends it down to the Palace Cinema and back up to the Sky
Deck (42.3 s each way on the server's clock), and both bots' games get every state of both trips (moving down, at the
cinema, moving up, at the Sky Deck); `/cp_lifts` names it; no script errors. Then r28c again ("Live": 3 of 8 adopted at
start, the West Lift from its kept hash), every undo back to r16 with the builder on, the copy as it was (its lifts'
store and mods store too).

For r19b (0.12.1) the copy is brought to where the servers are now (r17b, then r19: builder off, the palace r19),
r19b goes on over r19 (Staging), is undone (back to r19), goes on Staging then Live, and four undos take it back to
r16 with the builder on. The bots send what `client/ncdoors.lua` 0.12.1 sends, its reports included: the forcer's
locked door is opened in its game and the observer's, and the player hears "Door forced open." only when its own
game reports it open (the observer's report is logged, nobody told); a door it never reports on is logged 12 s later
("has not said what came of ..."); a door it reports moved into the floor: "That door would not open: it was moved
out of the way."; pressed again as stuck, the door goes to every game near with the step that worked before; a
scenery door goes to the forcer alone (the observer and the late bot never get it) and its report brings the same
notice; the late bot gets the remembered doors with the step that worked, never the scenery door.

r36 adds to them: the world checks of the Medbay's rooms (each patient room's fittings, the store rooms' stock, the
operating theatre, closed walls, clear doorways, ceilings, no strip light in a room) and the Palace Core's engineering
(the levels and their walks, railings with their gaps, the ladders, the lift's stops and landings, the crawl duct
crouched through from end to end, the pipes, steam, ducts, fans and panels, r20's walk through the hall still clear),
no occluder near an NCART station in any project, every lift's floors named as Studio takes them (1..40 characters),
the opera's solid seats and middle aisle; the lifts end to end with all 35 lifts; the slot machines' server, client and
screen; the music's server and client; the spawn menu; the base game's pieces off; the Christmas train's tunnel slid
through car by car and its props kept; the opera's foyer as the game draws it with the towers' lifts' shafts in the
scene (`tests/model_faces.py`: its eyes on the lifts' lobbies, none where the stairs' landings were); and
`tests/maps3d_test.py`: station.lua's 3D boxes and tilts as `generator/mapview.py` has them, and every map board's post
found on its picture where the game's formula puts the board. r36.1: the deploy rehearsal's table games' start line is
the one the kit's own server scripts log (loaded in lupa in the order of its manifest), so the kit's table count is
checked against what its code runs -- with the slot machines -- and a server running another count is put back.
r36.2: the music page served under Open77's own page policies (the strict one must refuse YouTube, as it did in game; the
media one plays) and, with the network, against the real YouTube (`tests/music_youtube_live.py`: a real video playing in
step with the server's clock, at the game's volume); the base game's trains found only once Open77's world query is
ready (as Open77's own code refuses the scan until then), in a street of 70 parked cars, and logged when one survives
its removal; the spawn menu's palace place the Sky Port only. r36.3: the music's player a world-screen page of YouTube's
size (no full-screen page made for it), the panel its own page made when opened; the base game's trains looked for by a
city NCART line only -- none on the station or far from the rails -- and every scan timed, a slow one said.

r37: the DJ booth's game side (`tests/djbooth_client_test.lua`, four ways: NativeUI screens that go live; documents
that draw nothing, so web pages; screens never live; a game without world screens) -- the screens made within 32 m and
taken down past 38 m or on another floor, the models (what plays, the bars from the page's levels or from the music's
state, the places with their sounds, the player's own marked), the web page after 5 s, a screen never live given up
after 15 s, the minute line; the screens' web page in Chromium under Open77's strict page policy
(`tests/dj_screen_page_test.py`: every layout, the texts as text, the bars and their reflection, no errors); each
place's sound on the server (set, kept across a restart, an unknown sound refused, the sectors' defaults) and in the
game (the sound where the player stands, applied when the page can, said once when it cannot); and the world checks of
r37: the booth's stage, screens, lights and collision, every landing of every lift framed in every project with none
of the stacked pieces left, the portals, the glass posts' mullions, every sliding door's portal with its pockets cut by
what stands beside it, the storefronts, the lifts' shafts, the 38 models each imported and used.

r37.1: the booth's screens the TV rooms' way -- on the server (`tests/djbooth_server_test.lua`, three ways: the props
made 1.5 s after the start, hidden in each screen's back box, in the station's bucket with no collision, sent with the
music's settings to every game and to one asking later; Open77's props up late, the missing ones made on the next try;
a server without Open77.props, said once and no props sent; the games' reports logged with the player on one line,
more than 30 a minute dropped; `cp_music status`) and in the game (`tests/djbooth_client_test.lua`, nine ways: three
pages bound to the server's props, the rectangle 4 mm in front of each picture facing its way, drawn, live, reported,
what comes next on the middle screen -- the queue's next link, a playlist's next track before the queue, the first
track again; a prop that never comes in, the world screens after 12 s; behind its panel from the picture's side, drawn
from both sides after 3 s; a server that sent no props; a game without Open77.media; a NativeUI document that draws
nothing; one never live, its web page; the world screens never live, given up, said once on screen; a game with
neither); the deck on the server (`tests/music_server_test.lua` part 6: a lone video loops; its length from a game; a
link queued behind it plays when this time round ends, in step; a skip with nothing queued refused with why; a
playlist's tracks skipped, counted, wrapped, gone back; a game's late or wrong report ignored; the queue after a
playlist; Remove and Empty refused when there is nothing; a guest refused; a link queued where nothing plays plays now;
the store's new form and r37's still read; the console's `queue`, `skip` and `back`; the panel's deck), in the game
(`tests/music_client_test.lua` part 10: the track, the loop and the place sent to the page; the next song in the same
place at once, a song elsewhere held 3 s; the page's reports forwarded once each) and in the pages in Chromium
(`tests/music_page_test.py`: a playlist loaded at the server's track and place, its length and tracks told, a song
played once told when it ends and not looped; the panel's deck -- what plays and what follows, the queue with who
queued each, Add to queue, Skip, Back, Remove, Empty, Shift+Enter, the buttons off when there is nothing to do;
`tests/dj_screen_page_test.py`: what comes next on the middle screen as text, on its line).

r37.2: the world checks of the owner's list -- every lift's walkway clear (91 landings: straight out of each door, its
width, 5 m, nothing but the building), the bar moved 2 m with its bins and the lights package's counter lines, the
manifolds along the wall, every staircase's frame where its stair is (44, NCWE's imports), the open pieces gone and every
tread's and railing's collision kept, no gold rod in the dome, the lounge's sofas clear of the planters, every desk
monitor's screen facing the chair at its desk (68); the new stair models from all round, from below too, as the game
draws them (`tests/model_faces.py`: no hole, no face wound against its normal); the music's files on the server
(`tests/music_server_test.lua` part 7: links read -- sound or film by the path's ending, any case, a query after it --
and refused with why; played, queued after a song, sent to the games with their names; kept in the store escaped, back
exactly after a restart, r37.1's store still read; a game's length and end of a file, the film next; a file no game can
play said once, its setter told; the panel; the console), in the game (`tests/music_client_test.lua` part 11: the page
told the file, its name, sound or film; its length and errors to the server once; a film next at once) and in the page
in Chromium with real files (`tests/music_page_test.py`: a 6 s mp3 at the palace's place, faded in, its length told,
the game's volume, looped; an mp4 of codecs no Chromium decodes -- the game's browser decodes no mp4 at all -- played
through a stand-in of the game's decoder from the palace's place, its end told; a link with no file behind it; a game
without the decoder, its answer read as Open77 writes it; silence; a YouTube video after a file; the panel); the DJ
booth's screens naming a file; the phone (`tests/vanilla_client_test.lua`: the HUD row hidden; the switch set once the
world is there, through a stand-in of `Open77.rtti` with no game instance at first, read back, every game instance
released, read every 30 s, set again when put back to 0, given back when the server turns the phone on and set again
when it turns it off, `/cp_vanilla`; `tests/server_test.lua`: the phone in the server's answer); and the televisions'
own nine suites (`tests/open77_media_suite.py`, 2,515 checks).

r37.3: the world checks of the owner's lists -- the Sky Studio (its seven models placed, its glass solid but the
doorway, the doorway and the inside clear, on the deck's floor, its staff-only sector and guard, the DJ's spot), the 25
falls (each complete, 7 m or more apart, nothing in their basins, none in a lift's shaft or way out), the CCTV walls'
twelve pictures on their screens, NCWE's shafts off on every lift and every landing's doorway clear (91 landings), the
checkpoints' framed sides and curtains, the Food Hall's venues, stools and televisions (rods short, no television in a
collision box), the benches' places, VANTA//OS's five stations, the occluders off; an opera sitter's place free in every
seat (the pan 0.20 m, the back 0.90 m); the new models from all round (`tests/model_faces.py`). On the server, against
stand-ins: the seats (`tests/seats_server_test.lua`: the benches' and stools' places, E sits down on the floor under the
seat and stands up where you were, a taken seat, too far, the shuttle's held seat), the Food Hall
(`tests/food_server_test.lua`, two ways: the menus, a sale paid through the framework's exports and the item given,
refusals -- closed, sold out, too poor, too far -- the stock held and given back, the refund when the item cannot be
given, the staff's stock and prices and a guest refused, the store across a restart; the framework not running: nothing
sold), the flights (`tests/flights_server_test.lua`: the menu, a booking paid, the hand scan, the launch, aboard and
seated in a docked shuttle, E stands up, refusals, the cooldown, refunds) and VANTA//OS (`tests/vantaos_server_test.lua`,
two ways: the consoles placed through its export, again when it restarts, a refusal logged; it starting late); in the
game (`tests/r373_client_test.lua`, two ways: the seats' and the Food Hall's prompts, the menus, Orbital Air's desk, the
scan, the launch's view and the arrival's; a game without scripted cameras: the launch skipped); the pages in Chromium
(`tests/r373_pages_test.py`: the Food Hall's menu and its staff side, the booking page, the scan, the cooldown); the DJ
booth with the shipped settings, nothing drawn over the studio's screens (`tests/djbooth_*_test.lua`); the deploy kit
with VANTA//OS installed, and left out on a server without `open77_worldui` (`tests/deploy_rehearsal.py`).
r41's world checks: the stores (each complete, in the casino's project, solid in boxes that only meet, nothing else in
them, the painting and the TV pole behind them gone), the 47 clothing spots (a home's 1.2 m in front of its master
wardrobes), no home's wardrobe in another, the felts on their tables and every card, chip and die place on them
(`tests/world_checks.py`); on the server, four ways (`tests/clothing_server_test.lua`): Open77's wardrobe opened at a
spot for that player (too far, no such spot, the staff lockers, a penthouse, the wardrobe stopped), opx_infinity running
(nothing of Open77's, `/cp_clothing opx` and `deploy/opx/clothing_spots.lua` alike), no wardrobe, and the wardrobe
started late; in the game (`tests/clothing_client_test.lua`): no card before the server's word or with opx_infinity, the
card and E, walking away, a penthouse, a nearer card winning.

r42's world checks (`tests/world_checks.py`): a player's body through every doorway from both sides, every lift's front
and shaft clear, a car's real section along every track and spur with nothing in its way, the cars' turn, climb and speed
a frame (no jump), the boards' windows and strips, the docked cabins and the rocket's numbers, the hull's vertices, every
package carrying its own models. The rides are drawn by an engine that draws a frame in the game's own order (r42.1: the
props and the body where they are put, the view's own turn a frame later, new props late while the body moves): whole
rides, the eye measured in the car and in the cabin as drawn, every view, walking, the mouse, the veils
(`tests/ncart42_ride_client_test.lua`, `tests/rocket42_client_test.lua`, in games with and without framed placements,
scripted cameras and props); the rocket's way (`tests/rocket42_path_test.lua`: no jerk, nothing unveiled at the jump, the
docked cabin at the dock); the servers' side (`tests/rocket42_server_test.lua`, `tests/ncart42_riders_server_test.lua`:
flights together, the bucket over the jump, the seats seen by the others, a refusal while Open77 has no word of a player,
an error in a ride's loop); the boards against the timetable, second by second (`tests/ncart42_board_client_test.lua`).
`deploy/tools/vendor_ncart.py`'s copy of `open77_ncart` is checked file by file.

r44's: the moving walkways ([`tests/walkways_test.py`](tests/walkways_test.py)): the client script on all ten, both ways, over a
model of the game's legs (they pull a body to its own steps' speed): the speed held within 0.35 m/s at 30 to 144 frames a
second, the rider set down past the far comb, walking, running, against the belt, never a push sideways, nothing in a vehicle, in a
posture or three metres up, no reference to the game left open, and the fallback where the pushes are refused or move nothing. The
seats at their front edges (`tests/seats_server_test.lua`, `tests/opera_server_test.lua`, `tests/r373_client_test.lua`). In
`tests/world_checks.py`: the finished station (every part where it belongs, the cuts measured against today's rooms), the
walkways' way, the cinema, the sofas, the designed walls -- the modules they stand for put back, and the pressed ones as thick as
they were, before anything is measured against a wall --, the Terrarium's moss (its models made again and measured: off the walk,
out of the ponds, thin on the animals' ways, clear of the grilles, the speakers and the room's name).

**On a real server** (r42, [`tests/real_server/`](tests/real_server/README.md); needs a built checkout of Open77): the
deploy kit goes in on Open77's own server over r41 and out again, and headless players -- Open77's own bot client, a real
connection each -- ride the rocket and both NCARTs, each with every client script of `crystal_palace` and `open77_ncart`
running in the stand-in game, the real server between them.

- r45: the rocket as all of Night City sees it ([`tests/launchpad45_test.lua`](tests/launchpad45_test.lua): a ship on the mount whenever a
  flight leaves, an hour of flights without one jumping, going through another or appearing out of nowhere, near and far, late joiners);
  VANTA//OS's console ([`tests/vantaos_e2e.py`](tests/vantaos_e2e.py): the server, two players' scripts and the page itself in two
  browser windows: clicked, typed into, dragged, handed over); the walking map ([`tests/walkmap_test.py`](tests/walkmap_test.py): it
  is this world's, it lies under what a body can walk on and nowhere else, its links lead both ways, from the lifts into every room); the consoles, the
  billboards and the neon signs in the world checks.

## Repository layout

```text
crystal-palace/
├─ resources/
│  ├─ crystal_palace/            Lua resource 0.45.0 (server: main, spawn (r36: the spawn menu), shuttle, hotel, lifts,
│  │                             monitor, doors, ncdoors, medbay, terrarium, brendan + brendan_lines + brendan_voice,
│  │                             airlock, scanners, cctv + cctv_view, clock, ncart, citycart, opera (r36), music (r36), walker (r45),
│  │                             djbooth (r37.1: the booth's screens' props, the games' reports), rocket (r42);
│  │                             client: main, zones, audio, lifts, monitor, doors, ncdoors, terrarium, brendan,
│  │                             airlock, scanners, cctv, clock, maps, xmas, ncart + ncart_fx, citycart, opera, music,
│  │                             spawn, vanilla (r36: the base game's pieces off), djbooth (r37: the booth's screens),
│  │                             rocket, ncart_rig (where a rider's views stand), ncart_board (r42), walkways (r44),
│  │                             ship, launchpad (r45: the rocket, and its mount as Night City sees it);
│  │                             shared: station (generated), config,
│  │                             ncart, rocket (r42), walkways (r44), citycart + citycart_data, opera; ui/: the RML screens (the staff monitor, area
│  │                             names, CCTV, NCART's boards and car, the city cart, the map and ui/maps/*.png, the spawn
│  │                             menu); web/: Brendan's menu, the palace's sounds, NCART's screens, the music's player
│  │                             and staff panel; audio/: the airlock's sounds, Brendan's voice)
│  ├─ crystal_palace_games/      Lua resource 1.5.0 (r21, the table games; r29: pool; r36: slots -- server: main,
│  │                             wallet, blackjack, baccarat, roulette, craps, poker, pool, slots; client: main, camera,
│  │                             props, felt (r45: the hand on the table), reels (r45); shared: tables (generated), rules,
│  │                             config, pool, slots + slots_data, rails (r45, generated); ui/table.rml: the few words)
│  ├─ crystal_palace_world/      NCWE world 1.0.42: open77.lua, ncwe-export.json, dist/crystal-palace-world.zip
│  │                             (r45: with the walking map)
│  ├─ crystal_palace_casino/     NCWE world 1.0.12 (r20, the Galleria Casino; r36: the Medbay's rooms, the Palace Core)
│  ├─ crystal_palace_lights/     NCWE world 1.0.13 (r24, the accent strip lights; r36: the speakers; r45: the billboards)
│  ├─ crystal_palace_skyport/    NCWE world 1.0.11 (r28, the round Sky Deck and its docks; r44: the station outside,
│  │                             the designed walls, the moving walkways, the Terrarium's moss; r45: the rocket's files)
│  ├─ crystal_palace_ncart/      NCWE world 1.0.12 (r29, NCART; r36: its lifts)
│  ├─ crystal_palace_xmas/       NCWE world 1.0.4 (r29, Christmas on the Sky Deck)
│  ├─ crystal_palace_theater/    NCWE world 1.0.5 (r30, the Holo Opera House; r44: the cinema's seats)
│  │                             (each: open77.lua, ncwe-export.json, dist/<package>.zip)
│  ├─ open77_vantaos/            r37.3: VANTA//OS (Open2077's, MIT; r45: 0.2.0, the palace's changes): the desks' consoles
│  ├─ open77_ncart/              r42: NCART in Night City 1.2.0, copied from the open77-ncart repository by
│  │                             deploy/tools/vendor_ncart.py (change it there), in the deploy kit
│  ├─ open77_ncart_city/         r42: its stations' departure boards, NCWE world 1.0.1, likewise
│  └─ open77_media/              r37.2: the televisions (the TV rooms), 0.1.4, from the open77-tv repository: not in
│                                the deploy kit ([how](#the-televisions-open77_media-r372))
├─ world/
│  ├─ crystal_palace.ncwe        the NCWE Studio project (open this in Studio)
│  ├─ crystal_palace_*.ncwe      the packages' own projects (casino, lights, skyport, ncart, xmas, theater), built with
│  │                             the station, the same shift
│  ├─ crystal_palace.layout.json sectors, points, lifts, doors, hotel rooms... (input for station.lua and tables.lua)
│  ├─ crystal_palace.walls.json  r44: which wall modules were taken out or pressed flat, which designed walls stand for them
│                                (for the tests)
│  └─ walkmap/                   r45: the walking map: its package's two files, its triangles (for the tests)
├─ generator/                    Python that builds the world from base-station.ncwe (build5.py execs the rounds'
│                                build*.py in order: build24 the accent strips, build28* the Sky Port, CCTV and West
│                                Lift, build29* the dome, Christmas, pool, NCART, the map boards, build30* the opera,
│                                build31* NCART's clearances and platform doors, build35 the dome's clouds; r36:
│                                build36_medbay, build36_core, build36_audio (+ speakers36.py), build36_ncart_lifts,
│                                build36_ncart_occl, build36_slots; r37: build37*; r37.2: build372 and
│                                models/m_stairs.py; r37.3: build373 and models/m_studio.py, m_falls.py,
│                                m_cctv.py, m_checkpoint.py, m_food.py; r42: build42_clear (the doorways and lifts),
│                                build42_rocket, models/m_rocket.py, m_board.py, sounds/make_rocket_sounds.py;
│                                r44: build44_station, build44_walkways, build44_cinema, and, after the seats are turned,
│                                build44_seats.py, build44_walls.py and build44_moss.py (measure_rocks.py measured its
│                                rocks); models/pack44.py and what it uses; data/r44_*.json;
│                                r45: build45_world (consoles, billboards, neon), rails45 (the seats at the tables), entities/
│                                (the palace's own entity files), walkmap/ (the walking map), models/pack45.py;
│                                ncwe_library.py), station.lua and tables.lua from the layout
│                                (gen_station_lua.py, gen_games_lua.py), the map's pictures (gen_maps.py; r36:
│                                mapview.py, the 3D view), preview_merge.py; models/ (the models made for the station
│                                and the games, ids.json, asset_bounds.json) and vfx/ (the effects)
├─ deploy/
│  ├─ deploy.sh, rollback.sh     the server side of the kit (backup, guard, install, verify, put back)
│  ├─ tools/                     jsonc load-rule editor, config check, query/log helpers; vendor_ncart.py (r42)
│  ├─ build-kit.sh               builds dist/cp-kit.tgz (+ .sha256) from this repository
│  └─ windows/                   one-click runners: Deploy-CrystalPalace*.bat/.ps1, Rollback-CrystalPalace*.bat/.ps1
├─ tests/                        run_tests.py + harness.lua: the Lua suites (server_test, client_test and one pair per
│                                module), world_checks.py, lifts_e2e.py + elevators_fake.lua, doors_e2e, tables_e2e.py and
│                                vantaos_e2e.py (r45), walk_palace.py, walkmap_test.py (r45), audio_e2e.py, model_faces.py, xmas_models_test.py, maps3d_test.py
│                                (r36), deploy_rehearsal.py (the kit end to end against a stand-in server);
│                                r37.2: open77_media_suite.py (the televisions' suites), fixtures/media (the
│                                music page's files); r42: real_server/ (the kit and the rides on a real Open77 server)
└─ docs/
   ├─ SECTORS.md, MAP.md         every sector with its bounds; the map's levels and their sectors (maps/: the pictures)
   └─ images/                    hero.jpg, social-preview.jpg (for GitHub's Settings > Social preview),
                                 make_hero.py (rebuilds both from the gallery) and gallery/
```

## Known limits and what still needs an in-game check

- **r45 in the running game.** Seen on 2027-01-02 in the single-player palace, whose world and whose files these are: **the rocket** on its mount, its
  launch, its landing and both rides, from the seat and from outside (in orbit the game's own flames hung straight down beside it: the
  palace's stand there now); **the billboards** and the neon with their own lamps; the consoles; **the walking map** -- somebody was sent 12 m
  through the East casino and walked them. A camera's angle is the height of its picture in the game, as the tables reckon it (the script finds out
  for itself at the first table and logs it: `camera: an angle of 50 is the picture's height in this game`). On a server nothing of it yet; to look
  at first: the hand at the tables, that the pointer meets the felt where the picture shows it, and `/cp_walker`. What your game has drawn of the
  ship is in its log (`[crystal_palace] ship:`); without the palace's files its hull is put together from three of the game's meshes, which show
  within 200 m.
- **r44 in the running game.** Seen on 2027-01-01 in the single-player palace, whose world is this one: the station outside, the
  walls, the moss, the seats, a walkway (it carried its rider 56 m at 3.6 m/s), the rocket both ways, NCART. What it showed is put
  right ([how](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44), point 10) and has not been
  looked at in the game again yet. On a server: nothing of it yet; to look at first, the glide on a moving walkway with others on it
  (`/cp_walkway_client` prints how well the last ride held its speed). In the largest halls -- the casinos, the Nightclub, the
  Terrarium, the Food Hall -- the owner's laptop drew 15 to 17 pictures a second. The onlay panelling stands 22 mm before the old wall: a
  picture hung flat on a wall by hand in Studio may be behind it (the generator's are not: the world checks look).
- **New in r42, to check in game.** The rides were ridden end to end on a real Open77 server, but in a stand-in of the
  game: its props, its cameras, its sounds only counted. To look at in the game
  itself: the rocket's cabin and the city falling away through its windows (the city's far detail, the cloud over the
  jump, how loud the engines are: `audio/rocket_*.mp3`), the ship coming down on the mount from the ground, the
  numerals of the stations' boards, the view in the train's seat at your own frame rate -- if the car trembles against the
  view, try `/cp_ncart_sync 2` in your own game (`/cp_rocket_sync 2` in the rocket, `/ncart_sync 2` in Night City; the setting for everyone: `ncart.viewSync`). Riders see each other in the
  train and in the rocket only once the server and the games have an Open77 with framed placements (`Open77.frames`, not
  in a release yet). The rocket docks at dock 1 only; docks 2 and 3 keep their ships.
- **New in r41, to check in game.** The stores' glass is a custom model's glass (as the arrival checkpoints' and the Sky
  Studio's): NCWE Studio's viewport shows it frosted, the game draws the game's glass. On a server with opx_infinity the
  clothing spots open nothing until its config has them (`deploy/opx/clothing_spots.lua`) or they are captured with
  `/opx.clothing.add`. The dice tumble by pitch and roll (a game that refuses them: flat dice, logged once). Left for a
  look in NCWE Studio: NCART's spur tunnels where they pass the lift shafts' walls (r42: done), a few skewed slab wedges at ring
  ends, cinema seats next to the risers, and the Penthouse level's and Staff Residences' paintings that hang 21 cm out
  from their wall (in front of its rims, not in it).
- **New in r37.6, to check in game.** Which of the game's glass meshes Open77 makes solid is found in each game when
  it gets near the studio, and logged (`/cp_studio_client`): the suites test the choice against stand-ins (Open77's
  raycast stood in by a box test over the props of a model with collision), not a game. If none is solid, the panes
  stay drawn only and the r37.5 fence keeps players out of the glass, as before; the hidden boxes rely on Open77's
  curated `crate.cargo` collider. The door opens for anyone near it (the studio's guard still walks anyone who is not
  staff out).
- **New in r37.5, to check in game.** Riding the Sky Studio (each rider's game moves its own body with the floor every
  frame, as the NCART rides do), its fence (each game keeps its own player out of its glass and furniture while it is
  up: a step through is put back, so a fast run into the glass may jitter for a frame) and its dancing bars were tested
  against stand-ins (the Lua suites), not yet in a game. Its glass is the game's window glass scaled to each opening:
  whether Open77's scaled prop collider makes the panes solid too is for the game to show (the fence holds either way).
  The screens are live only while it is up (they come down while it moves and while it is down).
- **New in r37.4, to check in game.** The Sky Studio's ride (each game moves the model, its lights, its clouds and its
  screens' panels together every frame on the server's clock) and its live screens (world screens: a game whose
  Open77 client cannot draw them shows the studio's still pictures) were tested against stand-ins (the Lua suites) and
  looked at in NCWE Studio, not yet in a game. The studio has no collision of its own (a moving prop cannot carry any):
  its guard walks anyone who is not staff out, and staff could walk through its glass.
- **New in r37.3, to check in game.** The seats, the Food Hall, the flights and VANTA//OS were tested against stand-ins (the
  Lua suites and the pages in Chromium) and in NCWE Studio, not yet in a game: the opera's and the benches' sitting
  height comes from Open77 putting the body on the floor under the anchor. **Payments**: opx_infinity takes money
  only for the resources in its `EXPORTS.WRITERS` -- add `crystal_palace` to it (its `config/server.lua`), else
  every sale and flight is refused (the server log says so). The flight's launch is a camera and effects (fire,
  smoke, a light, the camera shaking) watching from the pad -- the game's own NCX launch cannot be played on demand.
  VANTA//OS's screen needs game 2.5; on 2.31 its console's body shows, its screen stays dark.
- **New in r37.2, to check in game: the phone, mp3 and mp4, the stairs.** The phone's switch is a quest fact the
  missions mod reads (`opx_quests_off`), set through `Open77.rtti`: tested against a stand-in, not yet in a game. The
  game's log says it was set (`vanilla: the phone: the missions mod's switch opx_quests_off = 1 (...)`) or why not
  (`... not set yet -- ...`); a text the mod delivered before the switch was set may still be in the phone's list.
  An mp4 through the game's decoder needs Open77's `/op77/media` routes in the player's game (the page says `the
  game's decoder plays it ...` or `this game cannot decode it ...`); an mp3 plays in the page itself. The staircases,
  walkways, monitors and the dome were checked by the world checks and in NCWE Studio, not yet walked in a game.
- **New in r37.1, to check in game: the booth's screens the TV rooms' way, the deck.** The screens' new way is the one
  the server's TV rooms use on every player's game, tested against a stand-in for Open77.media, not yet in a game at the
  booth. What each game did is in the server's log now (`[crystal_palace] dj booth: <player> (<id>): middle screen: live
  by media -- ...`, or `fallback`/`failed` and why) and in the game's (`dj booth: the middle screen is live: drawn the TV
  rooms' way on anchor #402 ...`); `cp_music status` lists the props the server made (`dj booth: 0.33.0: 3 anchor(s)
  (left #401, middle #402, right #403) ...`). A game that cannot draw a screen any way says so on screen once. The deck
  learns each song's length from the games that play it: where no player is, the place stays at its song until a
  player comes (their game finds it over and the server moves on to the next); a skip works at any time.
- **New in r37, to check in game: the DJ booth's screens, each place's sound, the frames.** The booth and the frames
  were looked at in NCWE Studio, not yet in a game. Each screen's verdict is in the game's log (`dj booth: the middle
  screen is live: its NativeUI document draws on it ...`; a document that draws nothing: `... draws nothing here in 5 s
  ...: the same as a web page instead`; never live: `... was never live in 15 s`), and `/cp_djbooth` writes them at
  once. **Each place's sound and the visualizer's own levels need Open77**: today's Open77 gives a page neither sound
  effects nor sound levels, so the music plays as it is (`music: the place's sound ... is not applied: this game's WebUI
  has no page sound effects`) and the bars follow the music's state (`dj booth: levels: from the music's state`). A change
  to Open77 that adds both (`page:setAudioEffects`, `page:audioLevels`) is proposed with this release; once a server's
  Open77 has it, the games use it with no change here.
- **New in r36.5, to check in game: the ray watch by the city's stations, the music in step.** Whether the rays see the
  base game's trains on a PC is in its log: `vanilla: ... the ray watch is proven` (a ray found a train first: a check
  every 2 minutes from then), or the misses and `the ray watch given up ... back to the timed looks`; the minute line
  says how many rays ran and what they cost (`vanilla: the base game's trains (the ray watch, ...)`). The music's page
  says each stall and, every 30 s, where it plays and how much is buffered (`music: ...`).
- **New in r36, to check in game: the opera's seats and lifts, NCART's lifts, the Medbay, the Palace Core, the music,
  the slot machines, the spawn menu, the base game's pieces off, the 3D map.** The Medbay, the Palace Core and the
  opera's hall were looked at in NCWE Studio, not yet in a game. The Palace Core's ladders are the game's own
  (`ladder_6m.ent`): if a game does not climb them, the lift and the crawl duct still reach both levels. The music needs
  a game whose WebUI plays YouTube (its log says what the hidden player did: `music: ...`); the speakers are where it
  is loudest. The 35 lifts are adopted as games come near them (`/cp_lifts`); NCART's car onto another line logs its
  way (`ride #N: ... backs onto ...`). The spawn menu waits for a character framework's own menus and placement; what
  it waited for is in the server's log (`spawn menu: ...`). The base game's trains are handed back as they come near
  (`vanilla: ...`, `/cp_vanilla`).
- **New in r35, to check in game: the paced ride, the dome's clouds, the canes and bows.** How even the ride is on a
  game is in its log every 10 s (`ride #N: the car's steps ...`, and how far the paced time was off the clock); the
  trains, leaves and emitters kept say so as they come into view. The frame rate itself is the palace's scene: pacing
  makes each frame's step even, it cannot add frames. The clouds, canes and bows seen in NCWE Studio, not yet in a game
  (the balloon clouds take their own looks from the game, as in Cloud Nine).
- **New in r34, to check in game: the boards, the glass, the ride at a low frame rate.** Which way the boards go on a
  game is in its log: `the station boards' screen is live: the NativeUI document draws on it` (the countdown), `... the
  same as a web page instead` then `... live: the web page draws on it`, or `... never live in 15 s (state ...)` (the
  station's own NCART boards, and the state says why the game never took the picture). Not yet seen in a game: the
  glass to the ceiling, the timetable devices back, the spurs' smooth turn and the front window on the curves. The
  frame rate in the palace itself (5 to 8 frames a second on the owner's laptop while riding, 50 to 60 under it) is
  the scene's, not the ride's.
- **New in r32, to check in game: NCART's second track.** Checked with the world checks (both tracks of every loop
  clear of every project's collisions every 2 m, B's troughs and ride floor, every ride on the far track's train
  every 2 s) and in NCWE Studio (700 rays along track B's station straights, by the spurs and through the tunnels:
  nothing in the way; the hull's main part 65,518 vertices after the new cut); the timetable, the boarding, the
  refusals, the doors' track, the drawing on track B, the boards and the prompt tested against stand-ins. Not yet seen
  in a game: the far track's train standing across from the platform, a ride on it, the Ring and Resort spurs' new
  level stretch beside track B. Riders still do not see one another inside a train: each rider's body is hidden for
  the ride and moved under the car, and the game has no way yet to move a seated stand-in with a train (a local
  mannequin, `Open77.puppets.createLocal`, stands where it is made).
- **New in r30, to check in game: the opera house, the ride in the train, the berths.** Seen in NCWE Studio (the
  bridge, the foyer, the hall, the tiers and boxes, the stage, the hull, the berths round the three ships) and
  checked by the world checks (the walk from the North Lift's door to the foyer on one sealed floor, the stage's
  floor and the 30 m hologram's room over it, the tiers' floors, nothing of the palace in the hall, the berths'
  contacts and footings, the ride floor under every ride every 2 s); the ride tested against stand-ins for Open77's
  scripted cameras, props, teleports, visibility, ghosting and freezing. Not yet seen in a game: a ride in the train
  (the view in the car, the views, the change of trains under the fade, the body following the car), the opera's
  tiers and stair towers underfoot, its frame rate (9,227 seats in four seat models), the hologram on the stage (its spot
  is the layout point `opera_stage`), the berths' floodlights and beacons.
- **New in r29, to check in game: NCART, the map, Christmas, pool.** Checked in NCWE Studio (the stations, the
  entrances and their halls, the train elevator, the boards, the tree and its train) and with the world checks (646:
  every staircase's steps and headroom, the doors' ways and floors, the halls' floors round their stairs, nothing of
  the Penthouse Line in the hub's open middle); the running parts tested against stand-ins for Open77's props,
  anchors, NativeUI and the server (the timetable, boarding, the picker, seated rides, the train elevator, the map's
  levels and marker, the Christmas train and strands, 8-ball with bots playing whole games). Not yet seen in a game:
  a ride (the posture in the hidden car, the sway), the trains as props at a platform, the train elevator's ride, the
  map's NativeUI page, the Christmas train going round, a game of pool. The custom models re-imported in r29b (boxes,
  bars and tubes that drew inside out: the spa's and the Snow Realm's pieces too) and r29c (25 models: holes the new
  culled-view check found) need one look in game; NCWE Studio shows them whole (the star, the train, the pool lamps,
  the igloo's tunnel).
- **New in r28c.1, to check on a server: players left behind.** Tested against the server stand-in (29 checks) and
  against what the server's other resources do (opx_infinity's `Server.Place` keeps the bucket a player is in; Open77's
  `routingBuckets.setPlayer`); not yet seen on a server: a player sent from the station to the city put back in bucket 0
  two to four seconds later (`left behind:` lines), and the ripperdoc's chair taking them after it. A player sent the
  other way, from the city into the station by an admin, still keeps bucket 0 there: the hotel leaves a bucket that is
  not the palace's alone, as before (`hotel: player N stands in ... but is in bucket 0 (not the station's): leaving them
  there`); `/shuttle` down and back up puts it right.
- **New in r28c, to check in game: the West Lift.** Checked in NCWE Studio (its portal at the cinema, the Resort Ring
  and the Sky Deck) and with the world checks (the cabin's path clear, floor at every door); its sharing
  tested with the stand-in for Open77's elevators (adopted, both points, a trip down and up, a restart) and on the
  cloud copy of the server. Not yet seen in a game: a ride. Like every lift, the server adopts it once a game on the
  station has seen it (stand within 300 m of its foot, at any of its landings, after the update); until then each
  game runs its own copy. The cinema rotunda's glass vault crosses its shaft 6 to 13 m over the cinema landing: the
  cabin passes through that glass. The CCTV wall's screens are now numbered left to right as the operator sees them
  (CCTV 1 the southernmost; r28b.2 had them the other way): the labels and the server agree.
- **New in r28b, to check in game: the CCTV.** Each camera's view was looked at in NCWE Studio from its lens and the
  feeds were tested on the cloud copy of the server with Open77's remote camera service and bots (a staff stand-in
  in the dome granted every camera and given the six screens, the cycle, the pins, out again; a guest given nothing);
  not yet seen in a game: the six feeds drawn on the wall (the service is experimental in Open77; a game draws at most
  eight remote cameras), how sharp 640 x 360 reads on the wall, and the frame rate with six feeds. Without
  `open77_remote_camera` running on the server the screens stay dark (the deploy says so). A game whose remote camera
  renderer is off (`Remote Camera secondary-view renderer disabled` in its Open77 log, with the reason -- a game version
  the client's renderer does not support, for one) cannot draw them; r28b.1 keeps such a game on the server, without
  the feeds.
- **New in r28b.2, to check in game: the CCTV view.** Tested with stand-ins for the game and on the cloud copy of the
  server with bots (a staff stand-in watching near and far cameras, its body taken by each far camera and back, every
  lever of Open77 accepted; a guest refused); not yet seen in a game: the picture through each lens (the scripted
  camera's aim and field of view), the overlay, and how the far cameras' areas stream in around the waiting body.
- **New in r28, to check in game: the round Sky Deck, docks 2 and 3, the checkpoints.** Checked in NCWE Studio
  (screenshots from both sides of every sign band, the desks, the lobby, the docks from above) and the world checks;
  not yet seen in a game: the gates' scan light (the prologue's security-gate scan, never seen with these gates in the
  game: `/cp_scanners test 1 2` shows it, `/cp_scanners effect <path>` tries another, e.g. NCX duty free's
  `ep1\fx\quest\q306\scenes\q306_07_somi_duty_free\q306_07_duty_free_scan.effect`), the scanner's sound level, and
  docks 2 and 3's ships and cabins in the game. Players restart the game through the launcher once after the update
  (new world, lights and Sky Port packages).

- **New in r27b, to check in game with two players: the airlock doors in every game.** Each game near a Sky Port door
  now shows its every change and says so to the server; the server log's `doors: D028 ... shown in N of N game(s)`
  lines say, per opening and shutting, in which games it came to rest and in which not (and why, as that game said:
  `still moving 9.6 s after the change`, `has not found its copy of the door`, ...). Tested with stand-ins for the
  game's door that behave as the owner's did; how the game's own door takes being told again is seen only in game.

- **New in r27, to check in game: Cynosure's airlock doors.** Built from Cynosure's own assembly and checked in NCWE
  Studio and the world checks; not yet seen in a game: the door sliding (its time: 3.0 s is a guess until the first
  game has timed it -- the server log's `airlock: player N's game: D028 shut in ... ms` -- after which the seal's
  clunk follows it), the steam in the crevices and the vapour (the effects' look and size in the game; the jets'
  places and directions are set in config `airlock.steam` if one needs a nudge), and the door plate's lower edge,
  which reaches 0.73 m under the gangway's floor (seen only from under the gangway, outside). Players restart the game
  through the launcher once after the update (new world and lights packages).

- **New in r26d, to check in game: the palace's sounds on the game's speakers.** Tested against stand-ins for the
  WebUI bridge and in Chromium with the real page and clips; not yet heard in a game: on the owner's laptop (where
  Open77's package audio was not heard), how loud Brendan and the PA are next to the game's own sound (Web Audio does
  not follow the game's volume sliders; config `brendan.voiceVolume`), whether the WebHost lets the page's Web Audio
  start without a click (else the first click on Brendan's menu starts it, Open77's package audio until then: the
  game log says which), and whether this client serves `open77://` (else the clip comes by its relative path: `via=`
  in the log).

- **New in r20, to check in game.** The Galleria Casino is a second world package (`crystal_palace_casino`): players
  restart the game through the launcher once after the update (both packages are new). Seen only in NCWE Studio:
  the casino's light (Studio draws no glow: the light pylons, light bars and slot machines' screens look dark there),
  how the station's hull looks through the casino's glass, the prize cars on their daises. The glass doors are now
  the plain glass double door (r17's came from the Cynosure bunker and asked for Body to open); whether every door
  the game draws matches the station's list is logged by each game (`doors: scan`), not yet read back from a session.
  The lifts' landings: the surround is fitted to each lift's real door (measured in Studio), not yet seen in game.
- **New in r21, to check in game: the table games.** The server side ran on the copy of the real server with bots
  standing in for the players' games (every game played, the chips balanced, the wallets kept over a redeploy). The
  game side is tested against stand-ins for Open77's camera, props, WebUI and input APIs, and the screen in a real
  browser; what only a game can show: the seat postures at the tables (the platform's generic chair, bar-stool and
  standing profiles: `/cp_tables pose chair 0.1 0.05` tries other offsets until the restart), the camera views, the
  cards, chips, wheel and dice on the felts (placed from measurements of the table models in NCWE Studio), the
  screen over the game. Every press and what came of it is in the player's Open77 log (`[crystal_palace_games]`).
  Players restart the game through the launcher once (the casino's package is new). The pieces on the table are the
  player's own props: 230 at a time, the player's own table first (at the busiest poker tables the farthest tables'
  cards are left out).
- **New in r21, seen only in NCWE Studio: Cloud Nine.** The clouds' own glow and colours (Studio draws no glow), the
  light under them, and the frame rate there (2,359 clouds since r22).
- **New in r22, seen only in NCWE Studio and on the copy of the server: the VIP rooms.** Their cloud roofs (1,636
  clouds: the glow, the light under them, the frame rate in the rooms), the 6.4 m glass and the doors are seen in
  Studio; the guard, the doors and the tables ran on the copy of the server with bots. In game a guest who gets in
  sees the screen fade and stands in front of the door. Give VIP members `crystal_palace.vip` in Warden (or
  `acl.jsonc`): without it nobody but staff gets in. The fixed call panels, the dome's floor and the mansions' stairs
  are checked by the world checks and seen in Studio, not yet walked in game.
- **New in r23, to check in game: the Terrarium.** The waterfall's water, foam and spray are the game's Arasaka Tower
  effects set as in the tower, and its sounds the game's own; NCWE Studio draws neither, so how they look and sound
  on the new cliff is seen only in game (the cliff and its notch were checked against the water's path in Studio).
  The pond water is the game's (as since r12) over the new dark beds; the fish rings are the game's aquarium fish.
  The animals are each game's own props: the snakes' flipbook frames, the iguana model (the game's photo-mode iguana)
  and their moves are tested against stand-ins for Open77's props; `/cp_terrarium` writes where every animal is into
  the game's log. Players restart the game through the launcher once (the world package is new).
- **New in r24, to check in game: the accent lights.** The strips were checked area by area in NCWE Studio's night
  preview, which draws their neon but no glow and no eye adaptation: how the subtle looks read in game, beside each
  room's own lights, is seen only in game (a look is set per area; a brighter or dimmer one is a rebuild). Five short
  lines at the Grand Lift's landings lie in a sealed pocket behind the shafts' end walls, out of sight. Players restart
  the game through the launcher once (a third world package, 0.2 MB).
- **New in r25, to check in game: the NCX ship, the round doors, Orbital Air, NCX.** Seen in NCWE Studio: the rocket
  docked at the Sky Port, the cabin inside it (the cuts), the round doors in their bulkheads, the signs, the boards
  and the holograms. Only the game shows: the Cynosure door's leaf moving (it is the game's quest door; Studio draws
  its frame and leaves the bore open; the doors' sync is the palace's own, as for every door since r17), the Orbital
  Air signs' glow (Studio draws them flat), the arrivals board's holographic timetable (Studio leaves it plain) and the
  Moon and Mars holograms (Studio draws them as solid globes), how the rocket looks from the deck in the game's light.
  Lying down, the rocket's stickers read sideways or upside down, as on any rocket laid on its side. Players restart
  the game through the launcher once (new world packages).
- **New in r25, to check in game: Brendan.** The server side ran on the copy of the real server with bots (the menu's
  asks, the chat, the limits; the drink's animation as the platform answers a bot); the game side is tested against
  stand-ins for Open77's anchors, WebUI and key mappings. Only the game shows: the prompt and the speech bubbles (native
  cards), the menu page over the game, E (a key mapping that observes the key, as the tables' E does), the can
  or bottle in the hand and the sips (the platform's `drink_walk` / `bottle_walk` with the game's items). Every step is
  in the player's Open77 log (`[crystal_palace] brendan:`) and the server's.
- **New in r26, to check in game: the airlock.** The server side ran on the copy of the real server with bots (the
  asks, the cycle's timeline, the sound handles and the jets the platform accepted, the door for every game, the
  timings); the game side is tested against stand-ins for Open77's door API. Only the game shows: how the Cynosure
  steam jets look out of the door's holes (their place and direction are worked out from the door's model; NCWE
  Studio does not play effects), how the sounds carry and how loud they are beside the room's own (the volumes are
  set in the config), whether the seal's clunk lands on the lock as the game moves the door (the games measure it
  and the server follows), and whether the game's own F prompt still shows on the door (its own opening is off: F
  asks the server). Each game logs its asks and timings (`[crystal_palace] doors:`), the server everything else
  (`airlock:`). Players restart the game through the launcher once (a new world package; the sounds come with the
  resource).
- **New in r26c, to check in game.** Brendan's voice: in the copy of the server every bubble carries its clip and a
  joining game's download holds all 181 of them; the game side is tested with stand-ins. Not heard in the game yet:
  how loud he is next to the hall's own sound (`brendan.voiceVolume`, `voiceFull`, `voiceRadius`) and his voice
  through the game's 3D sound (r43: a new voice; the owner heard a sample of it: "they sound good"). The game's log has a
  `brendan: B.. says` line for every line it plays, with its state.
- **New in r26b, to check in game.** The announcer in the gangway: each game now plays the airlock's sounds on the
  server's cue, the announcer as the station's PA (the server side and the cues ran on the copy of the real server
  with bots; the game side against stand-ins for Open77's package audio). Why r26's server sounds were not heard in
  the gangway is not known: the game's log now says, for every sound, whether it played (`airlock: cue #...: ... 0.4 s
  in: playing`) or why not, and the update prints the server's airlock lines from before it. The collar round the
  round doors is seen in NCWE Studio (rays from both sides end on it, the screenshots show the ring closed) -- how
  its scaled-down wall panel looks in the game's light, up close. The join spawn in the ship's cabin (the floor there
  is at 15416.0 in Studio; the heading is the owner's). The doors in transit and the 14 s hold, in game.
- **New in r26, seen in NCWE Studio: the corporations.** Their glow and colours in the game's light (Studio draws
  them flat; Militech's logo is the game's VR tutorial's, whose material Studio draws plain blue).
- **The lift lobbies' glass domes** asked for in r20 are not in r26 either: a later release.

- **Screenshots come from NCWE Studio's editor.** Its night preview has no eye adaptation (the gallery lifts the
  shadows of those shots a little), draws no glow and leaves the paintings' canvases plain, so the game itself is
  brighter and richer. The steps into the pools no longer show in the editor: the real water's surface covers
  them.
- **Not yet verified in game**: how bright the Earth and the new sunlight look through the windows at the
  station's 01:00 sky; room privacy with two players (same room number, then `/room invite`); the frame rate around
  the hotel and casinos (~47k meshes); ad videos on the TV stands; the glow of the airlock fields; using the lifts'
  call panels and walking down the pool steps; how the join spawn gets along with other resources that place joiners;
  how the chair posture sits in the Space Force One seats (the posture is the game's generic lean-back chair, and
  the seats are reclined: `/cp_seat 4B 0.5 0.08` tries other offsets in game).
- **New in 0.6.0, not yet seen in game: two players sharing a lift.** The server side and the network are tested
  against the real server with a bot (adoption, its state sent where it should be, button presses, arrivals); how
  the game shows the NCWE lifts from the server's state can only be seen in game. To check: two players at the Grand
  Lift's landing on the Sky Deck, `/cp_lifts call grand 3` (both must see it leave), then one calls it back with
  the button; `/cp_lifts` should list both players as synced.
- **The lifts after a fresh install**: a lift is adopted once a game reports it, and a game lists a lift only within
  300 m of the foot of its shaft, so the first trip down the Grand Lift (from the Resort Ring or below) and the
  North Lift (from the Sky Garden or below) runs in that game alone; from then on the hash is kept, also over
  restarts and updates. At the Grand Lift, players at the cinema's landing and at its top at the same time cannot
  both have it: the end that had it keeps it and the other end's games run their own copy until one end is free
  (logged). The Head Admin Dome's landings are in reach only for riders (who keep the lift from the landing they
  boarded at).
- **New in r17, not yet seen in game: the doors.** The server side and the network are tested against the real
  server with bots, and the game side with a stand-in for Open77's door API; how the game shows the doors can only be
  seen in game: the "Open" prompt and the slide of the NCWE doors (NCWE's own notes mark its exported doors' in-game
  check as pending), the lock a guest sees on a staff door, and a door following the server in a second player's
  game. Doors open in a game only while its player is near them (the game lists the doors within 45 m), so a door far
  away shows its state when you come near. A player whose Open77 client has no door API has the doors in their game
  alone. A door only stays open 5 s after the doorway is clear; `doors.autoOpen` makes chosen kinds open by
  themselves. The glass roof's look under the game's lighting (Studio draws glass dark).
- **New in r19b, to check in game: forcing Night City's doors, step by step.** Seen in game on r19 (2026-11-15): F at a
  skill door, the server said "Door forced open." and the door stayed shut; one door (`LocKey#2136`) read open in the
  game's records right after F while it stood shut. r19b's steps and reports are tested with a stand-in for the door
  API (including doors that only the reset, the quest force-open or the sink move) and on the copy of the real server
  with bots; which step a real skill door needs is in the player's Open77 log (`step toggle: ... -> OPEN`) and in the
  server log (`player 3's game: ... OPEN (the game's own unlock and open ...)`). The sink moves the door in the games
  that have it; a scenery door only in the pressing player's game.
- **New in r19, not yet seen in game: forcing Night City's doors.** The server side and the network are tested on the
  copy of the real server with bots, and the game side with a stand-in for Open77's door API. In game, to check: F
  at a door that asks for Body 6 or more (the door opens after about half a second, with the door's own opening
  animation; the game's pry-open animation of a passed Body check is not played), a second player nearby seeing it
  open, an ordinary door still opening the usual way. What it does not do: raise anyone's level or attributes.
  Open77's client gives every player a fresh level-1 character each session and offers servers no way to change
  attributes or the level (only health and stamina); that needs a change in Open77's client itself. The force key is
  a keyboard key (F): Open77's pause menu cannot bind a gamepad button to it. Every press at a shut door is logged in
  that game's Open77 log with the door's id, distance and lock, and what came of it, so a door that does not open can
  be read from there.
- **New in r18, not yet seen in game: the maintenance level.** Seen in NCWE Studio: the lift lobby and its portal,
  the corridor, the security office, the server room, the janitor closet, the restroom, the showers and the shaft
  inside. The guard, its doors and the Grand Lift's eighth stop are tested on the copy of the real server with bots;
  to check in game: the lift ride down from the cinema's level and the door of the cabin at the new stop, the
  threshold from the cabin into the lobby, a guest taken back to the Sky Deck, the five doors locked for a guest
  and opening for staff, and the light there. Riding from the top end straight down, the lift is shared again only
  once the riders arrive (Open77's 275 m, see [Lifts](#lifts)). The project is 63.64 MiB of NCWE Studio's 64 MiB: the next addition needs it made
  smaller first.
- **New in r16, not yet seen in game.** The nightclub's hologram dance floor, spotlight beams, lasers and light
  cones (Studio draws neither particles nor light beams); the area-name banner (tested with a stand-in for
  NativeUI); the paintings' pictures in the Galleria (Studio draws the canvases plain); the new collision on the
  furniture underfoot (a box per piece, its footprint, at most 2.4 m tall, palms by their trunk). Beds against
  glass (59, in the master suites) have no air conditioner: there is no wall behind them. The project is now 62.2
  MiB of NCWE Studio's 64 MiB.
- **New in r15, not yet seen in game.** The Snow Realm: the falling snow (17 emitters of up to 2,600 flakes, each
  drawn within 75 m), the steam and the fire pits (effects made for the station; Studio shows them still), how the
  made-for-the-station models take the game's lighting (no textures: plain colours with roughness), and the frame
  rate there. The Staff Residences and the server room: the glass of the server racks' doors and of the rotunda's
  vault (Studio draws glass dark or milky), the racks' red light (no glow in Studio). The staff monitor's panel: the
  server side and the network are tested on the real server with bots, and the panel with a stand-in for NativeUI;
  how it looks needs a staff player in game (`/cp_monitor`). The North Lift's new stop: the lift's hash is learned
  again if the five-floor lift reports a new one (logged; it then works as before).
- **The Penthouses (r14).** Two faults reported on r14 are fixed in r15: the glass on the cinema's level did not
  close round the lift deck and its bridges (now the glass rotunda), and the lobby had a gap to fall through by the
  GRAND LIFT sign (now the bridge meets the glass exactly). Not yet confirmed in game: the frame rate on the cinema's
  level (the world grew from 32k to 47k meshes, about 290 pieces in each mansion; if it stutters there, the
  furniture can be thinned); the
  showroom supercars (the game's own parked-car entities, placed as world entities like the vending machines);
  the pools' water under the master suites; the gold
  pylons' glow (Studio draws no glow); the floating stairs underfoot (each tread has its own collision box). Seen in
  Studio: every room, the five looks, the promenade's view across the hub, the lobby, the bridges.
- **New in r13, not yet seen in game**: the holo fish swimming (Studio shows them still; each loop is the game's own
  Corpo Plaza animation, at the plaza's size, inside the box the tests keep clear of the station); how the shafts'
  lit corner lines and the light panels of the cap under the spire glow (Studio draws no glow); the paintings'
  pictures (Studio draws the canvases plain); and the red runners under the game's lighting.
- **New in r12b, not yet seen in game**: the full-size Earth, Moon and starfield through the windows (r12 in game
  showed the hull through them but none of the backdrop). NCWE Studio draws the edited Earth as a grey ball in its
  hazy preview (only the game's own backdrop meshes get its no-haze treatment); the game draws the meshes with their
  own materials, as it does the edited hull. The starfield (a 6.2 km sphere round the station) reaches past the
  game's +-16384 m world range to the west and above; the Earth (moved 450 m east for this) and the Moon lie
  inside it.
- **New in r12, not yet seen in game**: the pools' water (copies of the game's pool-water node from a rooftop hot tub
  in the city; neighbouring cells of the curved pools overlap by up to 0.2 m at the inner edge, which may show as
  faint seams); the vending machines (the game's VendingMachine device: whether Open77 opens their shop menu, and
  Brendan's voice lines). Seen in game (r12): the station working, and the hull itself through the ring windows.
- The station's hull is one game mesh, drawn from outside only. Since r12 NCWE cuts it out of every walkable
  volume (see Clear paths), and since r13 out of the whole core round the lifts. On the cinema bridge an airlock
  gate still stands before the Grand Lift (Arasaka walls, an open doorway filled with a glowing field, the lift's
  name). Left uncut on purpose: the spire above the Head Admin Dome, the station's centrepiece.
- On a server whose character resource puts characters back where they left (opx_infinity), a joining player sees
  that place first: the platform moves only the living, so the fade to the Sky Deck comes once that resource's
  kill and respawn has finished (a few seconds; about 20 on a slow first load). A character whose saved place is
  already Here lands there directly (at most a short fade on the spot to set the station's bucket).
- Bucket numbers 77, 7701 to 8200 and 9001 and up must be free on your server.

## Version history

| Kit | World | Resource | Highlights |
|---|---|---|---|
| r45 | 1.0.42 + casino 1.0.12 + lights 1.0.13 + skyport 1.0.11 + ncart 1.0.12 + xmas 1.0.4 + theater 1.0.5 + open77_ncart_city 1.0.1 | 0.45.0 + games 1.5.0 + open77_vantaos 0.2.0 + open77_ncart 1.2.1 | The server owner's list on GitHub (issues 1, 3, 4, 5, 6) and a player's offer (7). **The rocket, seen by everybody in Night City**: it stands on the mount at NCX's Tycho terminal, leaves and comes home ("we need the actual rocket showing so if somebody is in the server at the og night city map they can see the shuttle take off at tycho terminal"); nothing in the ride's way any more. **The casino's tables, pool and the slot machines played by your own hand on the felt**, without a panel or a button on the screen ("remove the hud/ui and use actual tables"). **VANTA//OS works** on game 2.51, with a program of the palace's own. **125 of the city's animated billboards and 22 neon signs**; 64 black screens gone. New area names. Web pages only while somebody looks at them. **A walking map for NPCs**, after glitchbunny0's guide. MIT ([how](#r45-the-rocket-seen-from-night-city-your-hand-on-the-tables-vantaos-the-citys-billboards-a-walking-map-r45)) |
| r44 | 1.0.41 + casino 1.0.11 + lights 1.0.12 + skyport 1.0.10 + ncart 1.0.12 + xmas 1.0.4 + theater 1.0.5 + open77_ncart_city 1.0.1 | 0.44.0 + games 1.4.0 + open77_vantaos 0.1.0 + open77_ncart 1.2.1 | A player's wishes, passed on by the server owner: "Add airport-style moving walkways", "Fix sofa seating alignment / clipping", "Improve architectural models and textures"; "take as much time as you need you have to nail the realism textures okay and fix everything". **The station finished outside**: 24 parts of the game's own finished orbital station, five plated ring hulls and two belts of bright screens in the place of its untextured stand-in. **4,458 designed walls** in the place of one flat panel put up 12,945 times; every model of the palace's own in real surfaces. **Moss all round the Terrarium**: its gardens' floor, and 200 m of living wall ("add moss all around the terrarium to"). **Ten moving walkways**, 5,344 m of belt. **Everybody sits where the seat is**, and 2,720 sofas, armchairs and cinema seats are seats; the cinema has 1,164 cinema seats ([how](#r44-the-station-finished-outside-designed-walls-moving-walkways-everybody-on-the-seat-r44)) |
| r43 | (as r42) | 0.43.0 + games 1.4.0 + open77_vantaos 0.1.0 + open77_ncart 1.2.1 | From the server owner: "also add some spahgum moss to the skyport in crystal palace for both singleplayer and multi"; "they sound good make sure mp palace is updated to" (the new voices). **Sphagnum moss in the Sky Port**: 14 beds with their kerb along the foot of the windows, 237 pieces of the game's own moss and ferns, each game's own props. **New voices** for Brendan (181 lines) and the airlocks' announcer, made with an open voice model whose licence allows it. The world is unchanged; a joining game downloads the new clips (about 7.5 MB) once ([how](#r43-moss-in-the-sky-port-new-voices-r43)) |
| r42.1 | (as r42) | 0.42.1 + games 1.4.0 + open77_vantaos 0.1.0 + open77_ncart 1.2.1 | From the server owner: "im falling down to other seats when i take off in rocket make sure it anchors me to seat", "make sure the rocket ride is smooth all through". **The rider stays in the seat**: in the rocket, the palace's NCART and Night City's, at any speed and frame rate (r42 put them a frame's way behind it, up to 10 m in the rocket); a hitch is caught up without a surge; the shaking slow and small ([how](#r421-the-rider-stays-in-the-seat-r421)) |
| r42 | 1.0.40 + casino 1.0.10 + lights 1.0.11 + skyport 1.0.9 + ncart 1.0.11 + xmas 1.0.3 + theater 1.0.4 + open77_ncart_city 1.0.1 | 0.42.0 + games 1.4.0 + open77_vantaos 0.1.0 + open77_ncart 1.2.0 | From the server owner: "fix anything that is in the way there are some occlusions along ncart track", "props placed in positions like doorways", "polish ncart ride smoothness fully end to end", "the crystal palace shuttle ride has many issues", "ncart station screens dont work right", "make the rocket ride acutual rocket ride". **The rocket ride**: `/shuttle` and the booked flights fly in Orbital Air's rocket itself, from the countdown on NCX's mount round the palace to the dock, and down again. **NCART**: the cars on a smoothed way, the view still in the seat, standing and walking (G), riders seen by each other where Open77 can; the tracks swept clear; **departure boards** that show the trains' real times. **Night City's NCART** as `open77_ncart` with its own boards. **Doorways, lift fronts and shafts** of the whole palace walked and cleared. The kit and the rides run end to end on a real Open77 server ([how](#r42-the-rocket-ride-ncart-smooth-end-to-end-the-boards-tell-the-time-doorways-clear-r42)). |
| r41 | 1.0.39 + casino 1.0.9 + lights 1.0.10 + skyport 1.0.8 + ncart 1.0.10 + xmas 1.0.3 + theater 1.0.4 | 0.41.0 + games 1.4.0 + open77_vantaos 0.1.0 | From the server owner: "go over the crystal palace fully in ncwe and fix misplaced things", "vanta os isnt working on the security monitors", "i want the ncart train to be smoothed more", "add proper clothing rooms and clothing stores in free space in palace check over the casino games and get them looking right and working right". **The palace gone over**: 1,362 things put back out of walls and floors, the bedrooms' wardrobes in their bedrooms, six speakers out of the lift portals. **Two clothing stores** and **47 clothing spots** (Open77's wardrobe, or opx_infinity's fitting room). **The table games' felts fit their tables**, cards on the felt, poker clear of the tray, dice that tumble, the dolly on the winning stack. **VANTA//OS** takes E again. **NCART smoother** ([how](#r41-the-palace-gone-over-two-clothing-stores-the-table-games-felts-vantaos-smoother-ncart-r41)). |
| r40 | 1.0.38 + casino 1.0.8 + lights 1.0.9 + skyport 1.0.7 + ncart 1.0.9 + xmas 1.0.3 + theater 1.0.4 | 0.40.0 + games 1.3.0 + open77_vantaos 0.1.0 | From the server owner: "i dont see the rocket ship in the cutscene anim taking off it just stays frozen idle". **The launch has its rocket**: Orbital Air's own (Phantom Liberty's launcher, about 176 m) stands on NCX's launch mount, its three legs in the mount's hexagon -- made in the player's game for the launch only: black a moment while it comes in, then it fires on the mount (4 s, the mount's clouds), lifts off and climbs out of sight (1.25 km in 14 s), the camera south of the mount between its two lattice masts following it up and zooming in (`config.flights.rocket`, `.launchView`). r37.3's launch had no ship: fire and smoke climbed from an empty pad, watched from behind a wall. **The music stops** when YouTube moves a playlist on by itself after an error, after the stop had stopped it. |
| r39.1 | (as r39) | (as r39) | The generator keeps every seat facing its table: `build5.py` ends by running r38's `generator/fix_seats.py` over every project it wrote (a rebuild had brought the old chair directions back); the world checks run `fix_seats.py --check` over every project. |
| r39 | 1.0.38 + casino 1.0.8 + lights 1.0.9 + skyport 1.0.7 + ncart 1.0.9 + xmas 1.0.3 + theater 1.0.4 | 0.39.0 + games 1.3.0 + open77_vantaos 0.1.0 | From the server owner: "rn i cant buy food or a ticket to the crystal palace", "make sure there are options to pay in eddies or bank". **Pay with Eddies or Bank** at the Food Hall and Orbital Air's desk (each balance shown, the account remembered); opx_infinity's exports read right (its states, its EDDIES and BANK, its one-table answers); a payment check at every start says whether opx_infinity's `EXPORTS.WRITERS` admits the palace; a price missing: `defaultPrice`. |
| r38 | 1.0.38 + casino 1.0.8 + lights 1.0.9 + skyport 1.0.7 + ncart 1.0.9 + xmas 1.0.3 + theater 1.0.4 | 0.38.0 + games 1.3.0 + open77_vantaos 0.1.0 | From the server owner: "fix the chairs not facing the right way all throughout the palace and inside the studio casino etc everywhere". **Every seat faces what it is for**: 4,399 seats turned to their table, counter, slot machine, desk or pool, each keeping its place, its collision turning with it (`generator/fix_seats.py`). |
| r37.6 | 1.0.37 + casino 1.0.7 + lights 1.0.9 + skyport 1.0.7 + ncart 1.0.8 + xmas 1.0.3 + theater 1.0.3 | 0.38.0 + games 1.3.0 + open77_vantaos 0.1.0 | From the server owner: **proper collision** (each game tries the game's glass for real collision and uses the one that is solid; solid boxes hidden in the Sky Studio's furniture; the fence where none is), **everything works with it down in its pit** (its sector follows it: the DJ booth's panel, its music, its screens, its guard), **its own place to play music** (the panel opens on it, full volume in it), **a glass door** that slides open for anyone near it, **six chairs** to sit on ([r37.6](#r376-the-sky-studio-solid-a-glass-door-chairs-and-everything-down-in-its-pit-r376)) |
| r37.5 | 1.0.37 + casino 1.0.7 + lights 1.0.9 + skyport 1.0.6 + ncart 1.0.8 + xmas 1.0.3 + theater 1.0.3 | 0.37.0 + games 1.3.0 + open77_vantaos 0.1.0 | From the server owner: **down with the DJ inside** (E at the Sky Studio's control post inside takes it down with whoever is in it, into its pit -- a room under the deck -- and up again; nobody left under the deck), **solid** (each game keeps its player out of its glass and furniture: in and out by the doorway), **real glass** (the game's window glass in its frame), **its screens live again** the TV rooms' way (the server's props riding it), **the visualizer's 40 bars dance**, **44 of Cloud Nine's clouds** under its ceiling ([r37.5](#r375-the-sky-studio-rides-with-its-dj-solid-real-glass-live-screens-dancing-bars-r375)) |
| r37.4 | 1.0.37 + casino 1.0.7 + lights 1.0.9 + skyport 1.0.5 + ncart 1.0.8 + xmas 1.0.3 + theater 1.0.3 | 0.36.0 + games 1.3.0 + open77_vantaos 0.1.0 | From the server owner: **the Sky Studio rises out of the Sky Deck's floor** (staff call it at its call point or `/cp_studio`; each game moves every part of it in the same frame on the server's clock) and sinks back into its pit; **larger** (12.0 x 7.6 m), **Cloud Nine's clouds** under its ceiling, **its three screens live** (world screens riding it, low resolution; still pictures facing the room otherwise); **every monitoring-wall screen shows its sector** (one low-resolution sheet); **the CCTV pictures no longer mirrored** ([r37.4](#r374-the-sky-studio-rises-the-monitoring-wall-shows-the-cctv-reads-right-r374)) |
| r37.3 | 1.0.36 + casino 1.0.7 + lights 1.0.9 + skyport 1.0.4 + ncart 1.0.8 + xmas 1.0.3 + theater 1.0.3 | 0.35.0 + games 1.3.0 + open77_vantaos 0.1.0 | From the server owner's two lists: **the Sky Studio** (the DJ booth in a staff-only glass studio on the Sky Deck), the CCTV walls' pictures fixed to the wall, the resort's pools gone but the infinity pool, **25 infinity falls** round the Galleria Casino, every lift's doorway clear, no occluders in the walkways, the checkpoints framed with red scanner lines, the map board under the tree gone, **the Food Hall's vendors** (menus, payments, staff stock), TVs and stools, **seats that sit** (the opera fixed, every bench and stool), **VANTA//OS** on the desks, **Orbital Air's flights** from NCX ([how](#r373-the-sky-studio-the-casinos-falls-the-food-halls-vendors-seats-vantaos-and-orbital-air-r373)). |
| r37.2 | 1.0.35 + casino 1.0.6 + lights 1.0.8 + skyport 1.0.3 + ncart 1.0.7 + xmas 1.0.3 + theater 1.0.2 (r37) | 0.34.0 + games 1.3.0 (r37) | From the server owner: collisions in the lifts' walkways, staircases whose frame you can see through, the TV scripts in the repository, gold rods and a chair in a tree in the admin dome, backwards desk monitors, mp3 and mp4 for the palace's music, the base game's phone ([how](#r372-walkways-clear-staircases-closed-desk-monitors-turned-mp3-and-mp4-the-phone-off-r372)). **The walkways** clear (the arrivals hall's bar moved 2 m, the Palace Core's manifold along the wall), **every staircase closed** (43 frames and the server room's spiral stair, made for them), **66 desk monitors** turned to their chairs, the dome's gold rods gone and its lounge out of the palm, **mp3 and mp4 links** (the game's own decoder for an mp4 the browser cannot play), **the base game's phone off** (its HUD row hidden, a missions mod's switch set), **the televisions** (`resources/open77_media`) with their suites. 4,175 checks pass, and the televisions' 2,515. |
| r37.1 | 1.0.34 + casino 1.0.5 + lights 1.0.7 + skyport 1.0.2 + ncart 1.0.6 + xmas 1.0.2 + theater 1.0.2 (r37) | 0.33.0 + games 1.3.0 (r37) | From the server owner: the DJ booth's screens black; skip and queue songs ([how](#r371-the-dj-booths-screens-never-black-the-deck-skip-back-and-a-queue-r371)). **The booth's screens** drawn the way the TV rooms draw their televisions (Open77.media: each screen's page on a prop the server hides in the screen), the world screens for a game without it, a screen no way can draw said on screen, every game's screens in the server's log, up anywhere on the dome's floor. **The deck**: per place, Skip (a playlist's next track, else the queue's next link), Back, Add to queue, Remove, Empty the queue, at the booth's panel and with `/cp_music`; the server moves every game on to the next song together when a song ends (the games tell it each song's length); UP NEXT on the booth's middle screen. The deploy reports the booth's props. 4114 checks pass. |
| r37 | 1.0.34 + casino 1.0.5 + lights 1.0.7 + skyport 1.0.2 + ncart 1.0.6 + xmas 1.0.2 + theater 1.0.2 | 0.32.0 + games 1.3.0 | From the server owner: a professional DJ booth in the dome with three working screens, a visualizer and each place's own sound, and every opening's frame made clean palace-wide ([how](#r37-the-dj-booth-each-places-sound-every-opening-framed-r37)). **The DJ booth**: a stage where the audio console stood -- the riser, the DJ's counter, a truss with four moving heads, two PA stacks -- and **three NativeUI screens** on its truss: what plays, the visualizer, the palace's places. **Each place's sound**: nine presets (an equalizer and a room) for the palace, a floor or a sector, the sectors' defaults; heard once Open77 gives pages sound effects (proposed). **Every opening framed**: 91 lift landings, 20 portals, 124 glass posts, 685 sliding doors, 36 storefronts, 6,133 shaft pieces -- one model each, the stacked pieces gone. |
| r36.5 | 1.0.33 + casino 1.0.4 + lights 1.0.6 + skyport 1.0.2 + ncart 1.0.5 + xmas 1.0.2 + theater 1.0.1 (r36) | 0.31.4 + games 1.3.0 (r36) | From the server owner: stutters by the city's NCART stations, the music freezing ([how](#r365-no-stutter-by-the-citys-stations-the-music-played-through-r365)). **The base game's trains** watched for by rays across the rails: the vehicle scan only when a ray finds a vehicle there (and a check now and then). **The city's trains** removed only beyond 800 m. **The music** silent until it plays at the palace's place, its page painted 30 times a second, a change held 3 s. |
| r36.4 | 1.0.33 + casino 1.0.4 + lights 1.0.6 + skyport 1.0.2 + ncart 1.0.5 + xmas 1.0.2 + theater 1.0.1 (r36) | 0.31.3 + games 1.3.0 (r36) | From the server owner: low fps and hard stutters ([how](#r364-smoother-everywhere-and-the-music-comes-back-r364)). **The base game's trains** looked for only by the rails (60 m), one look every 2.5 s (each look is the engine's whole targeting search). **The Christmas glows** never switched (each switch made a light entity again: 160 a minute). **The music** loads the video at the palace's place and comes back when YouTube stops. |
| r36.3 | 1.0.33 + casino 1.0.4 + lights 1.0.6 + skyport 1.0.2 + ncart 1.0.5 + xmas 1.0.2 + theater 1.0.1 (r36) | 0.31.2 + games 1.3.0 (r36) | From the server owner: "fps is super low now" ([how](#r363-the-frame-rate-back-r363)). **The music's player** is a 356 x 200 world-screen page never drawn over the game (r36.2's was the window's size, repainted 30 times a second while YouTube played); the staff's panel its own page. **The base game's trains** are looked for only near the city's NCART rails, never on the station, every scan timed in the game's log. |
| r36.2 | 1.0.33 + casino 1.0.4 + lights 1.0.6 + skyport 1.0.2 + ncart 1.0.5 + xmas 1.0.2 + theater 1.0.1 (r36) | 0.31.1 (its music and vanilla scripts 0.31.1) + games 1.3.0 (r36) | From the server owner: "i dont hear the audio", "the base games train cart still rides right past me", "only the sky port ... in spawn menu" ([how](#r362-the-music-plays-the-base-games-trains-go-the-sky-port-in-the-spawn-menu-r362)). **The music plays**: its page was made under Open77's strict policy, which refused YouTube's player; it asks for the media policy now, logs what a policy refuses, asks a stuck player to play, and tells staff when YouTube refuses their link (tested against the real YouTube). **The base game's trains go**: r36's scan never ran -- Open77's world query was never made ready; each game makes it ready, looks 40 m round the player every half second (and wider in turn), and logs a census of what is round the player. **The spawn menu**: the Sky Port is the palace's only place. |
| r36.1 | 1.0.33 + casino 1.0.4 + lights 1.0.6 + skyport 1.0.2 + ncart 1.0.5 + xmas 1.0.2 + theater 1.0.1 (r36) | 0.31.0 + games 1.3.0 (r36) | The deploy kit: r36's first Staging deploy put itself back -- `deploy.sh` counted the casino's table list (260 tables) where the server runs 1796 (r36's 1536 slot machines join the tables as the resource loads). It counts the machines now and names `slots` among the games, reports the spawn menu's, the music's and the opera's start lines, and says when the join spawn is off (the spawn menu instead). `tests/deploy_rehearsal.py` takes the table games' start line from the kit's own server scripts (it had carried r29's forward by hand, so it passed) and puts back a server running another count; with r36's kit it puts itself back as the real server did. 3792 checks pass. |
| r36 | 1.0.33 + casino 1.0.4 + lights 1.0.6 + skyport 1.0.2 + ncart 1.0.5 + xmas 1.0.2 + theater 1.0.1 | 0.31.0 + games 1.3.0 | The server owner's r36 list ([how](#the-owners-r36-list-r36)): **the opera** -- solid seats (E sits you down), an aisle down the middle, the doorways' floors, a lift in each tower, statues in the foyer; **NCART** -- a lift to every platform instead of the stairs, no doors in the halls' way, the offices' desks turned round and dressed, solid planters, no occluders round the stations, the car onto another line by itself (no "waiting for Penthouse Line next", no black screen); **the Medbay's rooms**; **the Palace Core's engineering**; **the palace's music** (997 speakers, YouTube links per sector, floor or palace from the dome's console); **four slot games**; pool's shots fixed, Cloud Nine's cue rail and hanging lamps; **a spawn menu**; the base game's quest tracker, radioport, NCART gates and trains off; the city NCART's exits outside the gates and the chosen stop shown; the maintenance level's CCTV wall; the penthouse walkways' trees gone; the Christmas train's tunnel and kept props; **the 3D map**. 3788 checks pass, 758 of them world checks, 88 model checks, 9 of the canes and bows and 4 of the 3D map. |
| r35 | 1.0.32 + casino 1.0.3 + lights 1.0.5 + skyport 1.0.2 + ncart 1.0.4 + xmas 1.0.1 + theater 1.0.0 | 0.30.0 + games 1.2.0 | From the server owner: "still isnt looking right at lower fps it is like stuttering", "add the cloud nine roof clouds to the skydeck glass dome roof at the top in the circle", "fix the candy cains having pixelated stripes around it", "fix the bowties not looking like bowties on the candy canes and presents". **The ride paced**: each frame's step about the same however unevenly the frames come, never far off the server's clock; the trains, the platform doors' leaves and the sound emitters kept instead of spawned while riding; the board's clock no longer fails (no `os` in the game's Lua), the emitters placed. **Cloud Nine's clouds** in the Sky Deck dome's crown (218, lit from under). **Candy canes** with true spiral stripes, **ribbon bows** on the canes and presents ([how](#ncart-paced-the-domes-clouds-candy-canes-and-bows-r35)). 3466 checks pass, 705 of them world checks, 86 model checks and 7 of the canes and bows. |
| r34 | 1.0.32 + casino 1.0.3 + lights 1.0.5 + skyport 1.0.1 + ncart 1.0.4 + xmas 1.0.0 + theater 1.0.0 | 0.29.0 + games 1.2.0 | From the server owner: "the glass barrier needs to cover the carts fully wrapping around them", "the ncart tv is now showing a black page", "when riding in cart it still is shaking around on this laptop on low fps optimize it so it stays smooth on low fps". **The glass** from the platform's floor to the ceiling, a transom over every doorway; **the boards** watched until their picture is there (else the web page, else the station's own NCART timetable devices, back in the world package -- never black), the car's screens the same; **the ride smooth at a low frame rate**: the spurs' turn smooth (no 5.8-degree steps), the front window's body in the first car (no shake on the curves), a frame drawn off the car logged ([how](#ncart-smooth-at-a-low-frame-rate-boards-never-black-glass-to-the-ceiling-r34)). 3434 checks pass, 698 of them world checks and 86 model checks. |
| r32 | 1.0.32 + casino 1.0.3 + lights 1.0.5 + skyport 1.0.1 + ncart 1.0.3 + xmas 1.0.0 + theater 1.0.0 | 0.28.0 + games 1.2.0 | From the server owner: "the server is spawning multiple cars on the same track we cant have that add another track alongside the current to deffreinatiate between the two". **NCART's two tracks**: a second track (B) beside every loop, 6 m across from the platforms' track, with its own troughs, walls, lights and ride floor; one train on each track, half a lap apart -- no two trains on one track; the far track's train boarded with E like any other, the platform doors opening for the near track's only; FAR TRACK on the boards and the prompt; a ride to another line from the near track's train (the spurs meet it); the Ring and Resort spurs level until clear of track B, the hull cut along them again ([how](#ncarts-two-tracks-r32)). The deploy logs NCART's tracks line. 3357 checks pass, 698 of them world checks and 86 model checks. |
| r33 | 1.0.31 + casino 1.0.3 + lights 1.0.5 + skyport 1.0.1 + ncart 1.0.2 + xmas 1.0.0 + theater 1.0.0 | 0.27.0 + games 1.2.0 | From the server owner: "implement this networked ncart system to the games map in night city so the base game ncart sync between players as a full system and it uses the same track as it the one that goes all the way around the city". **NCART in Night City**: the game's own 19 stations and rails, read from the installed game; six lines -- the City Loop round the city, the Watson, Santo Domingo, Pacifica, Arasaka and Kabuki Lines out and back -- one train each on the server's clock, so every player sees the same train in the same place; a card in every station's hall and on its platforms, the stop list (E), journeys with changes planned by the server (the earliest arrival, at most four trains), a seat in every train of it (56 a train), the ride in the train as in the palace (the body moved by the rider's own game every frame, four views, E twice to the stop), set down in the station's hall at the stop ([how](#ncart-in-night-city-r33)). The deploy checks NCART in Night City's start line and its station count. 3319 checks pass, 694 of them world checks and 86 model checks. |
| r31 | 1.0.31 + casino 1.0.3 + lights 1.0.5 + skyport 1.0.1 + ncart 1.0.2 + xmas 1.0.0 + theater 1.0.0 | 0.26.0 + games 1.2.0 | From the server owner: "there are things in the way of the railcart system path", "make the train ride sikly smooth and stop the train floor from vibrating", "the ncart train spirals up and down when going up or down the ncart elevator", the stairs that led onto the track, "there are many occluders in the way of the train remove all", "proper seating for each player", "get the ncart tv to sync with the countdown time with the train", "get the actual base game ncart sfx audio" and "properly sync the trains doors between players". **NCART smooth**: the body moved by the rider's own game every frame, the view on it; no spinning in the train elevator (the car runs tail first, the track rides on the lift table); the hull cut out of the spurs, bays and shaft; platform screen doors opening with the train's doors on the server's word; the ring stations' stairs turned along the platform; no occluders; the station boards' countdown and the car's screens; the game's own NCART sounds; a seat for every rider ([how](#ncart-smooth-rides-doors-screens-sounds-and-seats-r31)). |
| r30 | 1.0.30 + casino 1.0.3 + lights 1.0.5 + skyport 1.0.1 + ncart 1.0.1 + xmas 1.0.0 + theater 1.0.0 | 0.25.0 + games 1.2.0 | From the server owner: a theater for a 30 m hologram, braces for the three shuttles (attached at both ends, with hydraulics), a docking station look, and NCART finished ("Ride in the real train", "Full tracks and tunnels"). **The Holo Opera House** (a package of its own): the North Lift's new first stop, a sealed glass bridge, a foyer, a round hall, 9,227 seats in the stalls, four tiers and eight boxes, a stage 54 m wide and 40 m high, a hull of the station's kind outside. **NCART in the real train**: the view in the car, four views, the change of trains at the train elevator, the body carried on a new ride floor under every track. **The docking berths**: launch clamps, service towers with swing arms, booms and top clamps, all hydraulic, signs and lights. r30c: the North Lift's two points (the opera's crowd no longer holds the Grand Lift and the West Lift down), the bridge's end glass behind the portal's columns, the spurs' ride floor pitched with the deck, the opera's screen on the video wall; the world checks ride every station to every other on the floor. 3048 checks, 680 world checks, 86 model checks. |
| r30.1 | 1.0.30 + casino 1.0.3 + lights 1.0.5 + skyport 1.0.1 + ncart 1.0.1 + xmas 1.0.0 + theater 1.0.0 | 0.25.1 + games 1.2.0 | From the server owner: "while im riding the view is bobbing" and "if i skip ahead it teleports me and i start falling in space underneath the palace". **NCART's ride in the train**: no screen effects in the train (the drunk wobble at the doors and in the train elevator gone), the body set 1 cm over the ride floor (it dropped 5 cm every 2 s) and left still while the car stands; **the end made safe**: a move in flight waited for, the body seen and solid again while still held, the game's view cut out of the car under a black screen (`crystal_palace:ncart:release`), then the move to the platform with its landing watched and the body let go only once it stands (r30 let it go first, still non-solid, and it fell through the floor); a stopped resource sets riders down at the destination; **the view measured** in the game's log every 10 s and over the whole ride; the hidden car's sway off by default. 3057 checks, 680 world checks, 86 model checks. |
| r29 | 1.0.29 + casino 1.0.3 + lights 1.0.5 + skyport 1.0.1 + ncart 1.0.0 + xmas 1.0.0 | 0.24.0 + games 1.2.0 | From the server owner's lists. **NCART**: four hidden lines and 24 stations under the palace's floors, trains on the server's clock, seated rides, a train elevator joining the lines under the south walkways, a real staircase and a real door at every entrance (r29b: the Penthouse Line's in station halls in five penthouse units, nothing left in the hub's open middle). **The palace map**: a picture of every level, 27 map boards, `/palacemap`. **Christmas on the Sky Deck**: an 18 m tree, presents, a red train going round it (rebuilt in detail in r29b), giant candy canes and nutcrackers, baubles, snow. **Pool**: 8-ball at seven tables. **The Sky Deck's glass dome**; the Head Admin Dome 25 m higher. r29b also fixes the custom models' boxes, bars and tubes that drew inside out (their near faces missing); r29c checks every custom model as the game draws it (`tests/model_faces.py`) and fixes what that found: the tree's star, the pool lamps' shades, the igloo's tunnel, the fire pit, the sauna bucket and the snowflakes inside out or see-through, the train's open stack and rail joints, the nutcrackers' seams. 2917 checks, 646 world checks, 74 model checks. |
| r28c.1 | 1.0.28 + casino 1.0.2 + lights 1.0.4 + skyport 1.0.0 (r28c) | 0.23.1 + games 1.1.0 | From the server owner: "when i try to fit a sandy at ripperdoc clinic it says get closer to chair when im right on the chair". A player an admin `/send`s from the station to the city -- or who respawns at a hospital after dying on the station -- kept the station's bucket (77), where nothing of the city answered them, and the ripperdoc's chair checks the bucket. The server now puts a player off the station in one of the palace's buckets back in Night City's bucket on its second look (2 to 4 s after the move), each one logged and counted (`left behind:`); the palace's own flights and the join spawn's put-backs are left to them. 2448 checks. |
| r28c | 1.0.28 + casino 1.0.2 + lights 1.0.4 + skyport 1.0.0 | 0.23.0 + games 1.1.0 | From the server owner: "lets add 3rd elevator to the main elevator core". **The West Lift**: a third lift in the main core, its shaft against the North Lift's back beside the Grand Lift, at the Grand Lift's six public stops (the Palace Cinema up to the Sky Port / Sky Deck), waiting at the Sky Deck; an entrance, glass, a surround and a sill at each landing, the floors, roofs and walkway ends round it cut back, sector `WL`; shared by everyone like the other seven (two points on its shaft, as the Grand Lift has). The CCTV wall's screens numbered left to right. World 1.0.28, lights 1.0.4. |
| r28b.2 | 1.0.27 + casino 1.0.2 + lights 1.0.3 + skyport 1.0.0 | 0.22.0 + games 1.1.0 | From the server owner: "turning the cctv off is not a proper fix i want the cctv showing". The CCTV view: E at the dome's CCTV screens puts any of the 16 cameras full screen in any game -- the player's own view at the lens (Open77's scripted camera), so a game whose remote camera renderer is off sees them too; LEFT / RIGHT switch, E or BACKSPACE leave; for a far camera the body waits by it hidden, non-solid, held still and out of proximity voice, and comes back. Each camera's body spot found in the finished world (`generator/cctv_bodies.py`). 2393 checks. |
| r28b.1 | 1.0.27 + casino 1.0.2 + lights 1.0.3 + skyport 1.0.0 | 0.21.1 + games 1.1.0 | From the server owner: "when i get to the admin floor level i get kicked with network event rate limit". A game that cannot draw the CCTV's feeds answered Open77's camera service in a loop until the server dropped it; the CCTV now counts each game's answers and takes the grants back the moment one loops (the game stays on, its player is told why, `/cp_cctv clear` lets it try again). The drop reproduced on the copy of the server with a stand-in that loops, then fixed. 2323 checks. |
| r28b | 1.0.27 + casino 1.0.2 + lights 1.0.3 + skyport 1.0.0 | 0.21.0 + games 1.1.0 | From the server owner: "add cameras around the whole crystal palace that link to the admin dome screens build that properly". The palace's CCTV: 16 security cameras (13 new, the checkpoints' three) live on six screens of the Head Admin Dome's video wall through Open77's remote camera service, for staff in the dome only; the screens cycle round the cameras, staff pin one (`/cp_cctv`); the deploy lists the service in `resources.load` when the server has it and does not load it. r28.1 before it: the deploy's config check runs the server the way its service does (Open77 op77.258 is one executable). 2312 checks, 557 world checks. |
| r28 | 1.0.26 + casino 1.0.2 + lights 1.0.3 + skyport 1.0.0 | 0.20.0 + games 1.1.0 | From the server owner: "the sky deck needs arrival entrance and desk for staff and checkpoints like ncx spaceport has with scanners ... 1 or 2 more shuttles and entrances ... make it wrap around in a perfect circle around the skydeck lobby". The Sky Deck a circle of 33 m with three docks 120 degrees apart (dock 1's gate out 11 m; docks 2 and 3 dock 1 turned: ships, cabins, gangways, airlocks), an NCX-style arrival checkpoint at each (three scanner gates, lockers, lanes, the sign band, cameras) with a staff desk; the scanners scan and log the arrivals (light, sound, SCAN COMPLETE; the latest scans at the desks and in `/cp_monitor`; `/cp_scanners`); three shuttles; joiners over the three docks. The Sky Port a world package of its own (`crystal_palace_skyport`). 2280 checks, 551 world checks. |
| r27b | 1.0.25 + casino 1.0.2 + lights 1.0.2 (r27) | 0.19.1 + games 1.1.0 | From the server owner: "the airlock doors need to sync with clients rn when 1 client open one it doesnt visually show for the other". The Sky Port's two doors are slow doors: each change has a revision and is told again to the games that have not shown it, each game shows every change, tells a door that did not move again and tells the server how it went; the server logs in which games each change was shown; the hatch stays open 12 s; a hello before the bucket is known gets the doors when it is. `tests/doors_e2e.py`: the server and three games with the owner's faults, each fix taken away caught. |
| r27 | 1.0.25 + casino 1.0.2 + lights 1.0.2 | 0.19.0 + games 1.1.0 | From the server owner: "you didnt pick the right airlock doors from cynosure ... the one where v sees a memory of songbird ... in that little airlock chamber", "the airlock steam isnt properly aligning with door way and crevice", and "do two of those doors ... normal rectangles doors with airlocks and big industrail looking". Both Sky Port doors are Cynosure's airlock door (`q305_airlock_doors`) in its whole industrial assembly, a bulkhead 1.1 m thick sealed to the gangway's glass and roof; the airlock's steam comes out of the door's measured crevices (28 jets: the side grooves and the bands over and under the leaf, both faces) with Cynosure's vapour over the doorway; the seal on the 3 s sliding door. 2148 tests (world checks 534); sim deploy from r26d with the airlock bots, undone to r26d and r16. |
| r26d | 1.0.24 (r26b) + casino 1.0.2 + lights 1.0.1 | 0.18.3 + games 1.1.0 | From the server owner: "i cant hear brenden talking", and "that isnt a proper fix the voice should play by defualt without users having to set custom windows settings". Brendan's voice and the airlock's sounds play with Web Audio on Brendan's page, on the speakers the game uses, on every PC: Open77's package audio (r26c's way, now the fallback) plays to Windows' default communications device. Distance and side worked out ten times a second; no second page; every step in the game log. The deploy checks that every file the games need is in the kit. 2127 tests (world checks 528; the module eight ways and with the real page and clips in Chromium); sim deploy from r26c (a kit without `web/audio.js` refused with nothing changed), the joining game's download holding the page's files, undone to r26c and r16. |
| r26c | 1.0.24 (r26b) + casino 1.0.2 + lights 1.0.1 | 0.18.2 + games 1.1.0 | From the server owner: "breden is supposed to speak ... he needs to be as similar to base game bredan as possible" and "the voice needs to be smooth". Brendan speaks every line, heard at his machine by everyone near (Andrew Multilingual, a Microsoft Edge natural voice, at speed 0.90, recorded on the owner's PC: 181 clips, 15.2 min); his lines rewritten in the manner of the game's own Brendan; the deploy checks his voice against the kit's clips. 1954 tests (world checks 528); sim deploy from r26b (a broken r26c put back), Brendan's bots hearing his clips, undone to r26b and r16. |
| r26b | 1.0.24 (r26b) + casino 1.0.2 + lights 1.0.1 | 0.18.1 + games 1.1.0 | From the server owner, after walking r26 in game: "fix the air lock doors edges where the wall connects to it they arent connecting and you can see through to the other side", the join spawn at a point of his own in the NCX ship's cabin, "when i walk through the second airlock door from the shuttle i cant hear the voice from inside the airlock walkway chamber i can only hear it when i step through airlock door to the skydeck", "fix all do all properly". **The round doors' bulkheads sealed**: a collar of 24 plates on each face of both bulkheads closes the ring between the door's bore and the wall's octagon (3 to 12 cm, where the other side showed), and the deck's faces have the slanted corners the gangways' had. **The join spawn** in the NCX ship's cabin. **The airlock's sounds played by each game** on the server's cue, the announcer as the station's PA on both sides of the door, every sound logged in the game. **The doors' transit**: a game no longer takes a door's old state, read just after its own command, for its player's move (r26 shut doors the server had just opened and cycled the airlock again); the server drops such a report against an airlock's change while it settles. The airlock holds open 14 s and its seal follows the door's real 6.3..6.6 s. The update prints the airlock's server lines from before it. |
| r26 | 1.0.23 (r26) + casino 1.0.2 + lights 1.0.1 | 0.18.0 + games 1.1.0 | From the server owner: "add esa logos for european space agency and arasaka and militech logos around the skydeck to show the corp part of making the palace also make sure the circle airlock door at the sky deck works with a real circle door and when its activated pressure releases and steam flows from the circle holes fighting to stabilize the pressure also make a voice like the cynosure bunker that says pressure stabilizing wait a second etc ... operation completed operation completed welcome to the crystal palace", then "make the voice sound less robotic and like a women" and "make sure the audio is synced for arrival and the doors opening closing properly". **The Sky Deck's airlock**: F at the round door (D028) cycles it for everyone there -- Cynosure's steam jets fight out of its 18 holes, the vent hisses, the announcer (a woman's voice, Windows text-to-speech made into a public address) says "Pressure differential detected. Pressure stabilizing. Please wait."; the door opens for everyone with the release and a burst, "Operation completed. Operation completed. Welcome to the Crystal Palace." (arrivals) or "... Have a safe flight." (departures), and seals 8.5 s later with a clunk and a puff, the sounds on the server's timeline and lined up with the door as the players' games time it; `/cp_airlock`, `config.airlock`. **The corporations**: Arasaka over the GRAND LIFT, "ESA / EUROPEAN SPACE AGENCY" and Militech on the Sky Deck's lift core, each lit. 1700 tests (world checks 510); sim deploy from r25 with bots at the airlock. |
| r25 | 1.0.22 (r25) + casino 1.0.2 + lights 1.0.1 | 0.17.0 + games 1.1.0 | From the server owner: "add more orbital air signs and add one to the sky entrance add some ncx spaceport assets there ... the cynosure bunkers sealed circle doorlock doors to the sky port entrance where arrivals will go through ... the one from the ncx spaceport ... model the interior of one with the nusa chairs ... make the ai vending machine brenden talk and respond for jokes and drinks etc and casual chat". **The NCX ship**: the game's own Orbital Air rocket from the NCX Spaceport, full size, docked along the Sky Port in place of the space shuttle, the cabin with its 44 Space Force One seats inside its clean core section (three NCWE cuts: the cabin, the passage, the fin that pointed at the residences' roof), its lights. **Cynosure's round vault doors** at the ship's hatch (D712, new: 712 doors) and the Sky Deck's gate (D028, the storefront before), each in a bulkhead round an octagonal opening, synced like every door. **Orbital Air**: its lit sign over SKY PORT, either side of the round door for the arrivals, on the cabin's screen and wall and on 32 of the 96 portrait billboards (the airline's digital billboards show a placeholder as plain meshes: not used); the gate's header got its back face (its letters showed through mirrored). **NCX** on the Sky Deck: the departures board (the upright timetable), the arrivals board, the Moon and Mars holograms. **Brendan talks** at all 16 machines: a prompt, E for his menu (a joke, a free drink in the hand -- the platform's drink animation with the game's can or bottle, one per 90 s --, a chat, or type anything), the chat within 5 m, his answers in the chat and in a speech bubble; 313 lines; `/brendan`, `/cp_brendan`. The deploy kit also checks Brendan's line, logged as he loads (the first deploy on a staging server was put back when it came a second after the start, behind a busy server's checks; the kit now waits for it and shows a failed module's error first). 1576 tests (world checks 503); sim deploy r23 -> a broken r25 (put back) -> r25, Brendan and door bots, r25 again, undone to r23; r24 -> r25 -> undone to r24; undone to r16. |
| r24 | 1.0.21 + casino 1.0.2 + lights 1.0.0 (r24) | 0.16.0 + games 1.1.0 | From the server owner: "add some accent and strip lights throughout the palace" (per-area colours; the floor edges, the bars, counters and stairs; a subtle glow). **Accent strip lights** in a third world package, `crystal_palace_lights`: 6,016 strips, 34 km of the game's thin neon line, planned from the world as built -- along the foot of the walls and glass of the halls, walkways, bridges, promenades and corridors (stopping at doorways and at whatever stands against the wall), under the lips of the bars and counters with a small glow at each, on every stair's nosing and along every railing -- each area in its own colour (cyan walkways, gold casinos with magenta bars, a magenta club, a violet Sky Lounge and Cloud Nine, a green Terrarium and Sky Garden, an ice-blue Snow Realm, red in the Arms Market, the Core and the cinema, warm hotel and Food Hall, a teal resort and Medbay, blue staff areas, the mansions in their theme's colour), no floor lines in private rooms. The deploy kit installs and checks the fifth resource and reports each world package the server serves. 1473 tests (world checks 476); sim deploy r23 -> a broken r24 (put back) -> r24 (the launcher's downloads checked), bots, r24 again, undone to r23; r24 straight over r22; undone to r16. |
| r23 | 1.0.21 (r23) + casino 1.0.2 | 0.16.0 + games 1.1.0 | From the server owner: "add snakes and iguanas to the terrarium that move around add real pond water and waterfall". **The animals**: a Burmese python and two emerald tree boas (flipbook models made for them, 12 frames each) slither round the Terrarium's gardens, one across the jungle walk, and four of the game's iguanas dart and bask; every game makes them as its own props and moves them by the server's clock (`crystal_palace:terrarium:clock`), so every player sees each animal in the same place; routes planned on a map of the Terrarium and checked on every build; `/cp_terrarium`. **The ponds** made like Arasaka Tower's jungle pond: water to the brim, dark beds and banks, the game's jungle rocks along every bank, plants over the water, stones and fish in it, no pool lights. **The waterfall**: a cliff of the game's jungle rocks to the ceiling with the game's own Arasaka Tower waterfall pouring off its lip into the rock pool, its sound and the tower jungle's birds. The deploy kit also checks the Terrarium's clock line. 1460 tests (world checks 463); sim deploy r22 -> a broken r23 (put back) -> r23, clock bots, r23 again, undone to r16. |
| r22 | 1.0.20 (r22) + casino 1.0.2 | 0.15.0 + games 1.1.0 | From the server owner's list. **The VIP rooms**: the Galleria Casino's Platinum Room, High Limit and Private Salon under roofs of balloon clouds (1,636), their glass 6.4 m high, a glass double door each (D709 to D711) for VIP members (ACL `crystal_palace.vip`; staff too), their own sectors (`VP`, `VH`, `VS`, guard `vip`: a guest who gets in is walked back out to the casino floor) and their 17 tables for VIP members only. **Cloud Nine**: the clouds close together (2,359: a 2 m grid of big clouds with small ones between), the door off the window (2 m from the glass and the DJ stage). **Fixes**: the lifts' call buttons, covered at 19 of 23 landings by the entrances' columns and the common lifts' door posts (and at 7 by a trash can), are all clear; the Head Admin Dome's floor whole; 186 dark ridges gone from the floors (turned-over floor tiles standing up through them: the dome, the walkways, the bridges, the lift plinth, the mansions' top steps); every mansion's stairs (40 Penthouses, 8 Staff Residences) land on the upper floor with glass along the open sides, where r21 left a gap to fall through. The deploy kit also checks the guards line (a guarded sector without settings is put back) and the VIP tables. 1365 tests (world checks 433); sim deploy r21 -> a broken r22 (put back) -> r22, VIP bots, r22 again, undone to r16. |
| r21 | 1.0.19 (r21) + casino 1.0.1 | 0.14.0 + games 1.0.0 | From the server owner's list. **The table games** (`crystal_palace_games`): blackjack, Texas hold'em, roulette, craps and baccarat at all 253 tables of the Galleria Casino and ring L's halls, by their real rules, dealt and settled by the server, played with casino chips (10,000 to start, a daily top-up at the cashier's window, `/chips`; the server's money untouched); E at a free seat sits you down, a table camera frames the felt (five views, V), the cards, chips, wheel, ball and dice are drawn on the table, a screen with a button and a key for every bet and decision. 98 models made for the games (cards, chips, dice, ball, pucks, dealer button), a roulette layout and a baccarat felt on their tables, the cashier's showcase. `/cp_tables`, `/cp_chips`. **Cloud Nine**: the nightclub's VIP lounge in ring L's last unbuilt stretch under a roof of Clouds' balloon clouds (1,876), door D708, sector `CN`. 1328 tests (world checks 416); sim deploy r19b -> r21 (and a broken r21, put back), bots at every game, r21 again (wallets kept), r20 -> r21, undone to r16. |
| r20 | 1.0.18 (r20) + casino 1.0.0 | 0.13.0 | From the server owner's lists. **The Galleria Casino**: 1.5 km of casino all round the Galleria's ring (its own world package, `crystal_palace_casino`): twenty zones from foyer to foyer -- four slots halls with prize supercars, table pits, a poker room, a baccarat room, three stocked bars, a lounge with a piano, the Platinum Room, High Limit, a Private Salon, a sportsbook, the cashier's cage -- 1,536 slot machines, 209 tables, 184 chandeliers, its own sector `W2C`, glass doors D706 and D707 from the Galleria (no door's id changed). **Doors**: the plain glass double door in every glass doorway (r17's needed Body to open). **Lifts**: each landing's surround fitted to its lift's real door. **Ventilation** all through the palace: supply mains between the pilasters of every hall, supply and return grilles, 2,216 ceiling diffusers (one in every hotel room). Also: signs onto their walls, the Resort & Spa (saunas, changing rooms, massage bays, infinity edges), the hotel rooms furnished, the station's hologram in eight lobbies, the Medbay, the crew quarters and the Palace Core on ring L. 1104 tests (world checks 397); sim deploy r17b, r19b, r20 on Staging, undone to r16. |
| r19b | 1.0.17 (r18) | 0.12.1 | From the server owner's test of r19 ("gave me splash message but nothing happened"; `/forcedoor` works). **F forces the door the way `/forcedoor` does, and checks it**: each game goes step by step (the game's own unlock and open, a reset, the quest force-open, a close-and-open, last the door into the floor), reads the door back after each step and reports; the player is told the outcome only then, and the step that worked goes first in the other games. F again within 20 s at a door the game "opened" that is still shut: forced anyway. A scenery door (no controller) is moved into the floor for the player (`ncDoors.staticDoors`). 979 tests; sim deploy from r19, undo, Staging then Live, undo to r16; bots with reports. |
| r19 | 1.0.17 (r18) | 0.12.0 | From the server owner's list. **Night City's doors that ask for a skill**: Open77 starts every player as a fresh level-1 character (Body 3) and gives servers no way to raise attributes, so the city's Body/Tech skill-check doors stayed shut; now F at one forces it open for everyone near (the server checks reach, the palace, lift and sealed doors, excluded places, the rate) and remembers it for 10 minutes. `/cp_ncdoors`, `config.ncDoors`. 948 tests; sim deploy from r17 and over r18, bot runs. |
| r18 | 1.0.17 (r18) | 0.11.0 | From the server owner's list. **The maintenance level**, staff only, built into the station's grey core 10 m under the cinema level: the **Grand Lift's eighth stop** (`Maintenance (staff only)`, its shaft 10 m deeper, the landing glass and panel niche), a lift lobby, a corridor, a **security office** (a 12-screen camera wall, a desk, consoles, security panels, weapon lockers), a **server room** (12 server racks, a console, a fuse wall), a **janitor closet** (mop, brooms, buckets, a sink, supply shelves), a **restroom** (stalls, urinals, washbasins) and **showers** (showers, cabins, lockers, a bench). Five staff doors (705 doors, 41 staff doors), a guest taken back to the Sky Deck, its own sector `MT` (102) and a screen on the dome's video wall. A door refused from another level is logged as the height. 885 tests (world checks 316); sim deploy from where the servers are (r17, builder off), Staging then Live, four rollbacks, and guest, staff and lift-rider bots. |
| r17 | 1.0.16 (r17) | 0.10.0 | From the server owner's list. **A real door in every doorway**: 700 of the game's Door devices (the Grand Hotel's 500 rooms, the suites, offices, staff rooms, the server room, the Penthouses' and Staff Residences' front doors and bedrooms, the saunas, the cinema's side doors), **glass storefronts** in the big openings (a sliding glass door, side panels and a transom), doorways made the doors' height, the light curtains gone. **One door for everyone**: a door a player opens opens in every game in the same place and shuts 5 s after the doorway is clear; staff doors locked for guests; `/cp_doors`. **A glass roof over the Snow Realm**. 831 tests (world checks 285); sim deploy (Staging then Live) and a three-bot door test. |
| r16 | 1.0.15 (r16) | 0.9.0 | From the server owner's fix list. **Refreshment bars** on every level that had none (the Sky Port Cafe and six more), stocked shelves and counters. **Glass and metal at every lift landing** (16 landings), the big shafts lined inside, the landing floors' holes closed and every door checked for an open edge. **Collision** on 6,115 pieces of furniture players walked through. 244 **trash cans**, 596 **air conditioners** over the beds, 126 **vents**. **The nightclub**: the Pyramid club's hologram dance floor and spotlight beams, the Horus club's lasers, light cones and coloured spots. **The Galleria** hung as a gallery (13 paintings where the wall is bare, 9 sculptures). The staff area's clutter. Fixes: two TV poles, the STAFF ONLY sign, the shuttle cabin's view to the back, red runners on four bridges. **Area names on screen** when you walk in (`/cp_zones`). 749 tests (world checks 267); sim deploy and a bot's walk and flight. |
| r15 | 1.0.14 (r15) | 0.8.0 | **The Snow Realm**: ring L between the Terrarium and the Arms Market as a luxury alpine resort with falling snow, drifts, snowy peaks, six igloos, twelve snowmen, forty pines, the Ice Bar, three steaming hot tubs of real water and two fire lounges (17 models and 3 effects made for the station). **The Staff Residences**, staff only: eight two-floor residences round the spire under the Sky Deck, a lobby, a promenade and a bridge from the North Lift's new stop. **The Head Admin Dome**: an Arasaka server room (68 red racks, a command desk) on a platform over the lifts with a sweeping staircase, and the Palace Operations monitoring office with a video wall of every sector and four operator desks. **The live staff monitor** (`/cp_monitor`, and at the desks): who is in which sector, every 3 s, in a NativeUI panel, with alerts. **Sealed glass**: the cinema-level lift deck is the Penthouse Rotunda under a glass vault, joined to its four bridges, and every bridge meets the glass through an opening its own size (r14's PL gap fixed). 14 new sectors (101); 18 more hull cut boxes (341; 64,193 vertices in the hull's main part). 678 tests (world checks 217); sim deploy and guest and staff bot runs. |
| r14 | 1.0.13 (r14) | 0.7.0 | **The Penthouses**: forty two-floor penthouse mansions round the cinema's level (330 degrees of the rim, about 2,800 m2 each, five looks, 24 with an indoor pool of real water, a showroom supercar in every hall, 120 beds, 960 floating stair treads), a 6 m promenade with glass onto the hub, a lobby across from the cinema, doorways from the cinema's cross-aisle, and a deck round both lift shafts with three new bridges (north, east, west). The Grand Lift's first stop is now `Palace Cinema - Penthouses`. The hull cut in 10 degree boxes (70 more, 323 in all) to stay under the game's 65,535 vertices per mesh part. 51 new sectors (87). The project is saved as compact JSON (Studio's 64 MiB limit). 540 tests (world checks 143; a penthouse walk in the server tests); sim deploy and a bot's walk through the level and `/shuttle` from the lobby. |
| r13c | 1.0.12 (r13) | 0.6.0 | One lift for everyone: the server adopts the station's seven lifts (Open77's network elevators), so all players near a lift see the same cabin, trip and doors and a button press is a request to the server. The players' games report the lifts they see; the server learns each lift's engine hash from them, keeps it (`data/`, carried over by the deploy kit) and adopts the lift at once at the next start. Each lift is adopted at a point from which its landings are in reach; the Grand Lift's 508 m shaft has two (the Resort Ring, and 50 m lower while players come back to the cinema). In-depth `lifts:` logging, `/cp_lifts` (status, `call`, `forget`), 70 new tests (447). |
| r13 | 1.0.12 (r13) | 0.5.3 | The lift area rebuilt: the station's grey core column cut away round the lifts (16 more cut boxes, 250 in all), the Grand Lift and the North Lift each in a slim shaft with lit corner lines, and an entrance at all 11 of their landings (columns, a lintel with the lift's name, a light line, a landing mat); the old shared core, the walkway gates (but the cinema bridge's) and the lift towers on the Sky Deck and in the dome are gone. Ten of Corpo Plaza's giant holographic fish swim round the rings in view of the windows, clear of the hull. Red carpet runners along the walkways, the bridges and the gangway (9 runs, about 2.4 km). Art: 25 framed paintings, 6 posters and 9 sculptures, sparse, in 17 rooms. |
| r12b | 1.0.11 (r12b) | 0.5.3 | The Earth, the Moon and the starfield rebuilt as full-size meshes: in game (r12) none of them showed through the windows while the station's hull did, because the game hides a mesh at the distance its own size gives it and these were 1 to 2 m quest meshes scaled up thousands of times on their nodes. Their vertices are now scaled (NCWE mesh edits) and their nodes are not; the Earth moved 450 m east to lie inside the world range; the backdrop and the hull stream from 10 km. |
| r12 | 1.0.10 (r12) | 0.5.3 | Furnished: 69 vending machines with Brendan, the AI vending machine, in 16 places; snack, souvenir and coffee stands; Corpo Plaza's benches, ad stands, ficus trees and its two holographic fish. Real water in every pool and the terrarium ponds (the game's own pool-water surface instead of a flat water sheet). The station's grey hull mesh cut out of every room, walkway, bridge, lift shaft and the shuttle cabin (234 NCWE cut boxes), so it no longer blocks paths. World checks in the test run. |
| r11d | 1.0.9 (r11c) | 0.5.3 | The flight down lands inside the NCX Spaceport terminal (the server owner's point, by the Orbital Air desk facing the Main Hall); `/shuttle` flies up from the terminal, the old gate or the launch pad, and players at any of them are told how to board. |
| r11c | 1.0.9 (r11c) | 0.5.2 | Landing at NCX fixed: the arrival point was 1.6 m inside the bridge deck under the road (z 29.6) and players fell under the map; it is now on the road in front of the gate (z 31.3), and every landing across the map is watched for 12 s (a body that sinks is put back on its mark, no fall damage meanwhile). Players sit in the shuttle's seats for the whole flight (the platform's chair posture, third person while seated) and stand up at touchdown or when docked; `/cp_seat` to try the posture. The seats' collision now covers only their backrests, so a body can sit in them. |
| r11b | 1.0.8 (r11) | 0.5.1 | The join spawn works with a character resource that puts characters back where they left (opx_infinity): r11 tried to move joiners while the platform was still recovering them from that resource's kill and respawn (a teleport moves only the living), ran out of tries and left them there. Now it waits until they are alive and still, retries the same way, undoes a later placement by another resource for 10 minutes (told apart from real deaths and admin moves by the platform's own death records), mirrors every join line into the player's game log, and the deploy kit prints the last joins before it restarts a server. |
| r11 | 1.0.8 (r11) | 0.5.0 | Every player who joins starts on the Sky Deck (join spawn with a guard against other resources' placements, `/cp_spawn`); `/shuttle` back to NCX fixed (a Lua 5.4 number-format error on the real server's fractional clock stopped the flight after boarding) and now works anywhere on the station, with `/cp_shuttle`, a cabin radius, a retried landing and 30 s settle budgets; the lifts' call panels in niches, visible at all 21 landings; steps into every pool; two pool bars and a Sky Bar back-bar; bottles and glasses on every bar. |
| r10 | 1.0.7 (r10) | 0.4.1 | Sky Port / Sky Deck enclosed in glass; modelled shafts for every lift (central core, spoke-lift blocks, glass ring-elevator tubes); airlock gates where the walkways meet the hull before the lifts, and a clad lift tower on the Sky Deck and in the dome; the Palace Cinema 2.2 times larger with 15 rows of stadium seating. |
| r9 | 1.0.6 (r6c) | 0.4.0 | North Lift and north walkways; Food Hall; Arms Market with range; Grand Hotel with 500 private rooms and `/room`; 6 more bars per casino floor and a staff back office; Head Admin Dome guard; Earth closer, with sunlight. Deploy kit: names a failed resource start and puts the server back at once; Staging-then-Live runner. |
| r8 | 1.0.5 (r6b) | 0.3.0 | Real Space Force One shuttle seats; terrarium ponds and bridges; glass Head Admin Dome; Night City 3-screen ad stands. |
| r5 to r7 | 1.0.1 to 1.0.4 | 0.2.x | Roofs everywhere; debug sectors; TV poles; terrarium; staff area; head admin room; Sky Port with a docked shuttle; the Earth in the windows; the whole station moved out into space; the permanent night sky. |
| r1 to r4 | | | Luxury interiors inside both rings: casinos, nightclub, spa, pools, hotel suites; the Grand Lift; cinema, galleria, Sky Garden; neon and billboards. |

## Credits and legal

- **Cyberpunk 2077**, **Phantom Liberty** and every game asset this world uses are © CD PROJEKT S.A. The world refers
  to the game's own meshes by path, and NCWE builds a package that loads them from each player's installed game. The only
  copies in the packages are the parts of the station's hull that had to be opened round the rooms, the walkways and the lifts:
  edited copies, the five rings plated anew. This is an unofficial fan work and is not approved or endorsed by CD PROJEKT RED.
- Built for and with **Open77**, NCWE Studio and fivem2open77 Studio.
- The walking map (r45): **glitchbunny0**'s idea, guide and change to NCWE-CE ([issue 7](https://github.com/Open2077/crystal-palace/issues/7)).
- **© 2026-2027 nobody71004. [MIT License](LICENSE)** (since r45). Use it, change it, run it, pass it on; keep the copyright line and the
  licence with it. What of it is the game's or other people's (VANTA//OS: MIT; the voices: Kokoro, Apache 2.0) is in [NOTICE.md](NOTICE.md).
- The code's home is [github.com/Open2077/crystal-palace](https://github.com/Open2077/crystal-palace) (since r28c). Don't commit server secrets here (`acl.jsonc`, keys, database strings or license keys).
