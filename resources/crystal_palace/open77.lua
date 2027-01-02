resource "crystal_palace"
version "0.45.0"
auto_start true

-- The station's geometry (shared/station.lua, generated with the world build) runs on both sides: the server logs and
-- guards by sector, the players' games hold the space sky and report their sector. It must keep NO dependency: the
-- client refuses a dependency that has no client scripts, and that refusal stops every join.
shared_script "shared/station.lua"
-- r29: NCART's timetable (the trains every game draws and the server boards from one clock)
shared_script "shared/ncart.lua"
-- r42: the rocket between NCX Spaceport and the Sky Port: its way (where it is at every moment), for both sides alike
shared_script "shared/rocket.lua"
-- r43: the sphagnum moss in the Sky Port: its beds along the windows, piece by piece
shared_script "shared/moss.lua"
-- r33: NCART in Night City -- the game's own network (its rails, stations and halls, read from the game) and its timetable:
-- six lines, one train each, on the same clock
shared_script "shared/citycart_data.lua"
shared_script "shared/citycart.lua"
-- r36: the Holo Opera House's seats as places to sit (its runs of seats from the layout)
shared_script "shared/opera.lua"
-- r44: the moving walkways on the long bridges and spokes: where their belts are, how fast they run
shared_script "shared/walkways.lua"
server_script "shared/config.lua"
server_script "server/main.lua"
-- r37.3: paying for things through the server's RP framework (the Food Hall, the flights)
server_script "server/money.lua"
server_script "server/spawn.lua"
-- r42: the rocket ride: /shuttle and the booked flights flown, their riders inside
server_script "server/rocket.lua"
server_script "server/shuttle.lua"
-- r37.3: flights to the palace booked at Orbital Air's desk in NCX Spaceport (pay, the hand scan; r42: then the rocket ride)
server_script "server/flights.lua"
server_script "server/hotel.lua"
server_script "server/lifts.lua"
server_script "server/monitor.lua"
server_script "server/doors.lua"
server_script "server/airlock.lua"
server_script "server/ncdoors.lua"
server_script "server/medbay.lua"
server_script "server/scanners.lua"
server_script "server/cctv.lua"
server_script "server/cctv_view.lua"
server_script "server/terrarium.lua"
-- r29: the palace's clock for the games' trains (the Christmas train, NCART)
server_script "server/clock.lua"
-- r29: NCART rides (r29b: to the other lines by the train elevator)
server_script "server/ncart.lua"
-- r33: NCART in Night City: journeys (the legs, the changes), the seats, the rider in the train
server_script "server/citycart.lua"
-- r36: the palace's music (YouTube links per palace, floor and sector; the staff's panel)
server_script "server/music.lua"
-- r37.1: the DJ booth's screens' anchors (the TV rooms' way: Open77.media) and what each game says of its screens
server_script "server/djbooth.lua"
-- r37.4: the Sky Studio rises out of the Sky Deck's floor (its state on the server's clock; the staff's call)
server_script "server/studio.lua"
-- r36: the opera's seats are solid: E takes the nearest free one (the chair posture), E again stands up
server_script "server/opera.lua"
-- r37.3: the benches and the Food Hall's stools to sit on; the Food Hall's vendors; VANTA//OS on the desks
server_script "server/seats.lua"
server_script "server/food.lua"
server_script "server/vantaos.lua"
-- r41: the clothing stores and the clothing spots (Open77's wardrobe or opx_infinity's fitting room, whichever runs)
server_script "server/clothing.lua"
server_script "server/brendan_lines.lua"
server_script "server/brendan_voice.lua"
server_script "server/brendan.lua"
server_script "server/walker.lua"              -- r45: /cp_walker: somebody follows an operator over the walking map
client_script "client/main.lua"
-- r26d: the palace's sounds (Brendan, the airlock) with Web Audio on its page: before brendan.lua and airlock.lua use it
client_script "client/audio.lua"
client_script "client/lifts.lua"
client_script "client/monitor.lua"
client_script "client/zones.lua"
client_script "client/doors.lua"
client_script "client/ncdoors.lua"
client_script "client/terrarium.lua"
-- r29: the server's clock in the game, then the Sky Deck's Christmas tree alive (its train, strands and glows)
client_script "client/clock.lua"
client_script "client/xmas.lua"
-- r43: the Sky Port's moss (shared/moss.lua) in each game, near its player only
client_script "client/moss.lua"
-- r42: the rider's rig (where a rider's view stands in a car that turns and climbs, walking in it, the ride's paced time)
client_script "client/ncart_rig.lua"
-- r29: NCART in the game: the trains, the platforms' prompt, the destinations' list, the ride strip
client_script "client/ncart.lua"
-- r31: the platforms and the car come alive: the platform screen doors' leaves and the doors on the server's word, the
-- station boards' and the car's screens (Open77.screens: world.props), the game's own NCART sounds (world.effects)
client_script "client/ncart_fx.lua"
client_script "client/ncart_board.lua"         -- r42: the stations' departure boards (strips of numerals behind their windows)
-- r33: NCART in Night City in the game: the trains on the city's rails, the stations' prompt and stop list, the ride
client_script "client/citycart.lua"
-- r29: the palace's map at its map boards (and /palacemap): one picture a level, a "you are here" marker
client_script "client/maps.lua"
client_script "client/brendan.lua"
client_script "client/vanilla.lua"            -- r36: the quest tracker, the radioport, the metro gates' prompts off
client_script "client/spawn.lua"              -- r36: the spawn menu (the server offers it on every join)
client_script "client/clothing.lua"           -- r41: a card at each clothing spot when the server has Open77's wardrobe
client_script "client/music.lua"              -- r36: the palace's music (a hidden YouTube player; the staff's panel)
client_script "client/studio.lua"             -- r37.4: the Sky Studio drawn here, raised and lowered on the server's clock
client_script "client/djbooth.lua"            -- r37: the DJ booth's three screens (r37.4: world screens riding the studio)
client_script "client/walkways.lua"           -- r44: the moving walkways carry whoever stands on their belts
client_script "client/opera.lua"              -- r36: the opera's seats (a card on the nearest, E sits down / stands up)
client_script "client/seats.lua"              -- r37.3: the benches and the Food Hall's stools (a card, E sits / stands)
client_script "client/food.lua"               -- r37.3: the Food Hall's vendors (a card at each, E: the menu)
client_script "client/ship.lua"               -- r45: the Orbital Air rocket itself, whole (the files in the Sky Port's package)
client_script "client/rocket.lua"             -- r42: the rocket ride seen from inside, and the ship from outside (V)
client_script "client/launchpad.lua"          -- r45: the ship on NCX's mount, its launches and landings: seen by all of Night City
client_script "client/flights.lua"            -- r37.3: Orbital Air's desk at NCX (the booking menu)
client_script "client/airlock.lua"
client_script "client/scanners.lua"
-- r28b.2: the CCTV view (the dome's prompt, the scripted camera at a camera's lens, the overlay)
client_script "client/cctv.lua"

-- the live staff monitor's panel (client/monitor.lua) and the area-name banner (client/zones.lua), drawn with NativeUI;
-- r26: the airlock's sounds (the announcer; the vent, the release and the seal,
-- synthesized); r26b: each game plays them on the server's cue (client/airlock.lua); r26c: Brendan's voice -- every line he
-- says has its clip (server/brendan_voice.lua), played at the machine by each game near (client/brendan.lua)
-- r43: both voices made with an open voice model whose licence allows it (generator/voice_pack.py)
-- r42: ui/rocket.rml the rocket ride's strip and veils; audio/rocket_*: its sounds, synthesized
-- (generator/sounds/make_rocket_sounds.py)
files { "ui/monitor.rml", "ui/zone.rml", "ui/cctv.rml", "ui/ncart.rml", "ui/ncart_car.rml", "ui/rocket.rml", "ui/citycart.rml", "ui/map.rml", "ui/spawn.rml", "ui/maps/*.png",
        "ui/dj_now.rml", "ui/dj_viz.rml", "ui/dj_zones.rml", "audio/brendan/*.mp3",
        "audio/airlock_vent.mp3", "audio/airlock_release.mp3", "audio/airlock_seal.mp3",
        "audio/airlock_pressure_heart.mp3", "audio/airlock_welcome_heart.mp3", "audio/airlock_departure_heart.mp3",
        "audio/airlock_pressure_michael.mp3", "audio/airlock_welcome_michael.mp3", "audio/airlock_departure_michael.mp3",
        "audio/checkpoint_scan.mp3",
        "audio/rocket_count.mp3", "audio/rocket_launch.mp3", "audio/rocket_burn.mp3", "audio/rocket_landing.mp3",
        "audio/rocket_cabin.mp3", "audio/rocket_thrusters.mp3", "audio/rocket_shades.mp3", "audio/rocket_dock.mp3" }

-- r25: Brendan's menu (client/brendan.lua makes the page itself: a transparent layer that hides its own content);
-- r26d: web/audio.js plays the palace's sounds (client/audio.lua) on web/audio.html, 16 x 16 pixels and never drawn; the
-- clips come from `files` above as open77://crystal_palace/audio/...
-- r45: every full-screen page here is made when it is wanted and destroyed soon after (each keeps pictures as big as the
-- screen in the graphics card's memory); what is always there is the sounds' page and, while music plays, its player.
-- r34: NCART's boards and car screens as a web page, when the NativeUI documents draw nothing on a world screen
-- r37: the DJ booth's screens likewise (web/dj_screen.html: one page, the three layouts)
web_files { "web/brendan.html", "web/brendan.css", "web/brendan.js", "web/audio.html", "web/audio.js", "web/ncart_screen.html",
            "web/ncart_screen.js", "web/music.html", "web/music.js", "web/dj_screen.html", "web/dj_screen.js",
            "web/food.html", "web/food.js", "web/food.css", "web/flights.html", "web/flights.js", "web/flights.css" }
web_ui_auto_create false

-- players.animations.control: the shuttle's seats (the chair posture); players.life.falldamage: no fall damage while a
-- landing is watched; perspective.policy: the seated player's game holds third person until they stand up.
-- world.elevators: the server adopts the station's lifts (one lift for everyone); elevators.read: each game lists the
-- lifts around it for the server (client/lifts.lua). ui.vanilla.hud: a game without NativeUI shows the area's name as
-- Cyberpunk's own side toast (client/zones.lua). world.doors: each game finds the palace's doors around its player, shows
-- them open or shut as the server says and locks the staff doors for a guest (client/doors.lua); r19: and forces a shut
-- Night City door that asks for a skill (client/ncdoors.lua). input.actions: the force key (F, rebindable).
-- r20: players.stats.apply and players.damage.apply: the Medbay fills a player's health (server/medbay.lua).
-- r23: world.props: each game makes the Terrarium's snakes and iguanas as its own local props (client/terrarium.lua).
-- r25: Brendan (server/brendan.lua) hands a player his free drink with players.animations.control (the hold and sip
-- sequence) and world.props (its Items.* can or bottle); input.actions: the talk key (E, rebindable). His chat lines
-- (Open77.chat), his prompt and speech bubbles (native anchors) and his menu (WebUI, no keepInput) need none of their own.
-- r26: the Sky Deck's airlock (server/airlock.lua): audio.network (the server plays the announcer and the machine's
-- sounds to the games around, one timeline), world.effects (the server's steam jets, seen by everyone there); its games
-- turn the airlock door's own opening off with world.doors (client/doors.lua). r26b: audio.play -- each game plays the
-- airlock's sounds itself on the server's cue (client/airlock.lua: the machine at the door, the announcer as the PA);
-- audio.network stays for config airlock.audio = "server" (r26's way). r28: the Sky Port checkpoints' scanners
-- (server/scanners.lua): world.effects for the gates' scan light, audio.play for each game's scanner sound
-- (client/scanners.lua). r26c: audio.play also plays Brendan's lines at his
-- machines (client/brendan.lua). r26d: both play with Web Audio on the palace's page (client/audio.lua, WebUI: no permission
-- of its own); audio.play stays for its fallback, Open77's package audio.
-- r28b.2: the CCTV view -- camera.script (each game puts its own view at a camera's lens, client/cctv.lua),
-- players.local.visibility (the watcher's own avatar off their screen meanwhile); the server (server/cctv_view.lua) takes the
-- watcher's body to a far camera's spot: players.life.visibility (hidden from the other games), players.life.ghost
-- (non-solid), players.life.freeze (held still) and voice.manage (out of proximity voice there; back afterwards).
-- r30: NCART's ride in the real train uses the same levers (server/ncart.lua: the rider's body hidden, non-solid, held
-- still and moved along with the car by players.teleport; client/ncart.lua: camera.script for the view in the car,
-- players.local.visibility for the avatar, world.props for its own car's interior) and screen.effects (the fade over
-- the change of trains). r31: player.travel -- the rider's own game moves the body with the car every frame
-- (client/ncart.lua: Open77.travel.teleport, the view riding on the body); players.controls -- the mouse kept from turning the
-- body meanwhile (Open77.players.freezeRotation).
-- r36: world.devices -- the base game's NCART gates' prompts off (client/vanilla.lua: the DataTerm class), so a player
-- rides this server's NCART, not the game's own metro and fast travel. session.menus -- the spawn menu waits until no other
-- menu is on the player's screen (client/spawn.lua: Open77.session.isMenuOpen, a framework's name form or creator first).
-- r36.2: world.query -- a 5 m look round the player (client/vanilla.lua: Open77.world.nearby) proves Open77's reading of the
-- engine's parts, which the vehicle scan (vehicles.read: the base game's trains) refuses to run without, and a census of
-- what is round the player every 30 s.
-- r37.3: no new permission: the seats and the shuttle's held seat use players.animations.control and players.teleport;
-- the Food Hall's and Orbital Air's menus are WebUI pages; payments are the RP framework's server exports.
-- r42: nor for the rocket ride: as NCART's ride (camera.script, player.travel, players.controls, players.local.visibility,
-- world.props for its cabin and the ship, world.effects for its smoke and the game's own shuttle sounds; on the server
-- players.life.visibility, ghost, freeze, falldamage, players.teleport and the routing buckets).
-- r37.2: rtti.native -- the base game's phone off for good (client/vanilla.lua): a client mod that brings the missions
-- back into a session brings the phone with them; its own switch is a quest fact, set with the game's own SetFactValue
-- (Open77.rtti.call, read back with GetFact).
-- r45: screen.read -- is the game's own loading screen up (client/rocket.lua: the ride waits behind its veil for it)
-- r45: world.npcs -- /cp_walker, an operator's command: one NPC that follows them and shows whether the walking map carries somebody
-- (server/walker.lua). Nothing else makes one.
-- r44: rtti.native too for the moving walkways (client/walkways.lua): a rider's own body gets the game's own push, a
-- PSMImpulse event (Open77.rtti.new, QueueEvent), along the belt it stands on. Nothing else is called. players.read -- is the
-- player sprinting (Open77.players.isSprinting): what their own steps add to the belt's speed.
permissions { "players.teleport", "players.life.read", "players.life.falldamage", "players.animations.control",
              "players.screenfx", "world.environment", "network.events", "acl.read", "perspective.policy",
              "world.elevators", "elevators.read", "ui.vanilla.hud", "world.doors", "input.actions",
              "players.stats.apply", "players.damage.apply", "world.props", "audio.network", "world.effects",
              "audio.play", "camera.script", "players.local.visibility", "players.life.visibility", "players.life.ghost",
              "players.life.freeze", "voice.manage", "screen.effects", "player.travel", "players.controls", "world.devices", "session.menus",
              "vehicles.read", "vehicles.adopt", "world.query", "rtti.native", "players.read", "screen.read", "world.npcs" }
