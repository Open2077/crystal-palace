-- Crystal Palace: configuration (server side; loaded after shared/station.lua, before server/*.lua).
-- Where things are on the station comes from shared/station.lua (generated with the world build); this file holds
-- the choices: the station's routing bucket and sky, Night City's end of the shuttle line, flight timing, who may
-- enter the staff areas, the staff monitor, the hotel's buckets, the lifts, the doors, and logging.
CrystalPalace = CrystalPalace or {}
local layout = CrystalPalace.layout

CrystalPalace.config = {
    -- The station is its own world: its own routing bucket.
    bucket = 77,

    -- The space look. Every game on the station holds this itself (client/main.lua): the clock stopped at 01:00 and a
    -- clear sky -- with no sun and no cloud the game draws a black sky, the starfield and the Earth show. On a server
    -- running open77_weather the server also sets it for the bucket (both are harmless together).
    environment = { hour = 1, minute = 0, second = 0, weather = "sunny", preset = "24h_weather_sunny", priority = 5 },

    station = {
        name = "Crystal Palace",
        center = layout.center,
        radius = layout.radius,
        arrival = layout.points.skyport,     -- cp_go and the end of every flight: the Sky Deck, facing the gangway
        cabin = layout.points.cabin,         -- the shuttle's aisle (flights start and end aboard)
        oldArrival = layout.points.oldArrival,
    },

    -- Where everyone starts (server/spawn.lua). onJoin: every player who joins the server is placed here once their
    -- game is up (the platform's readiness gate open), in the station's bucket when the point is on the station.
    -- The platform moves only a player who is ALIVE. Another resource that also places joiners (opx_infinity puts a
    -- character back where it left with a kill and a respawn the moment the gate opens; a gamemode's join spawn; a
    -- saved-position restore) is waited out: the move waits until the player is alive and has stood still settleMs,
    -- and not before afterGateMs after the gate. A failed move is tried again once they are alive and still (retries).
    -- For guardMs after the spawn a player moved off the station (or more than jumpM) by something that is not
    -- crystal_palace is put back, and until placementWatchMs after the gate a placement by another resource (a
    -- scripted kill whose weapon contains one of placementKills) is undone once it has landed -- maxReplace times.
    -- A real death, an admin move and the player's own /shuttle are left alone.
    -- onJoin = false: no join spawn; a player who quit on the station is only put back into its bucket.
    -- r36 (0.31.0): off -- the owner (2026-12-01): "turn off the spawn location on join i want players to be able to
    -- pick a spawn location with a spawn menu". The spawn menu below takes its place.
    spawn = {
        onJoin = false,
        -- r26b: in the NCX ship's cabin at the Sky Port (sector SH), at the front by the Orbital Air wall -- the owner's
        -- point (2026-11-18); out through the ship's hatch (D712) and the Sky Deck's airlock (D028) to the station
        point = { name = "here", label = "Here", x = -14996.34, y = 10439.77, z = 15416.00, heading = 91.8 },
        -- r28 (0.20.0): the Sky Port has three docks, 120 degrees apart round the station's axis, each with its ship and
        -- cabin (layout.skyport). docks = true: joiners take turns between them -- the point above is dock 1's; dock 2's
        -- and dock 3's are the same spot in their cabins (the point turned about the axis with the dock). false: dock 1.
        docks = true,
        settleMs = 1500,               -- alive and standing still this long before the move
        afterGateMs = 2500,            -- ...and never sooner than this after the gate opened
        waitMaxMs = 180000,            -- give up when they are not alive and still within this
        retryMs = 2000, retries = 8,   -- a failed move is tried again (each try waits for alive and still)
        guardMs = 10000, jumpM = 60.0, maxReplace = 3,   -- a teleport away within guardMs of the spawn is undone
        placementWatchMs = 600000,     -- another resource's placement is undone this long after the gate (10 min)
        placementKills = { "placement", "join_spawn", "playerstate:restore" },   -- opx_infinity:placement, ...
        fallbackMs = 15000,            -- a joiner whose onPlayerReady never arrived: taken after ready and alive this long
        mirrorToPlayer = true,         -- every join line also goes to that player's game log ([crystal_palace] server:)
        welcome = "Welcome aboard the Crystal Palace. /shuttle takes you down to NCX Spaceport.",

        -- r36 (0.31.0): the spawn menu (server/spawn.lua, client/spawn.lua, ui/spawn.rml). The owner: "build a proper spawn
        -- menu that players get after join or after they create there charachter". On every join, once the player is
        -- alive and has stood still settleMs, a character framework's own placement has landed (opx_infinity puts a
        -- returning character back where it left the moment the gate opens, and a new one after its name, its outfit
        -- and its own spawn choice) and nothing else is on their screen for quietMs, the player picks where to start:
        -- where they stand, a place in the palace, NCX Spaceport or an NCART station in Night City (outside its gates).
        -- Nothing picked within timeoutS of the menu showing (or Esc): they stay where they are. A framework's placement
        -- while the menu is offered (a new character placed after its creator) takes the menu down; it is offered again
        -- once that has landed (reofferMax times). Every step is logged ("spawn menu: ...") and mirrored to the player's
        -- own game log. /cp_spawnmenu <id> (operators) offers it to a player now.
        menu = {
            enabled = true,
            timeoutS = 60,            -- the choice's clock, from the moment the menu is on the player's screen
            holdMaxS = 420,           -- an offer the player's game never puts up (its own questions, a dead page): ended
            placementWaitMs = 12000,  -- after the gate: a framework's own placement that starts within this is waited out
            quietMs = 2500,           -- nothing else on the player's screen this long before the menu opens
            reofferMax = 2,
            command = false,          -- true: /spawnmenu for every player (a free move anywhere: off by default)
            -- The places (ids are permanent: the menu sends the id, the server looks the place up here). at = "spawn" (the
            -- join point above, the docks taking turns), "station:<name>" (CrystalPalace.layout.points), "ncx" (NCX
            -- Spaceport's arrival) or "city:*" (every NCART station in Night City, 3.5 m out of its gates); or x, y, z,
            -- heading and bucket. "stay" (where the player stands) is always first.
            -- r36.2: the owner (2026-12-01): "only the sky port needs to show as option for crystal palace in spawn menu" --
            -- the palace's other places (the Sky Deck, the hotel, the Food Hall, the Arms Market, Cloud Nine, the Snow
            -- Realm, the casino, the opera, the old arrivals hall) are gone from the menu; the Sky Port is the way in.
            spots = {
                { id = "skyport", group = "THE CRYSTAL PALACE", label = "Sky Port", detail = "the NCX shuttle's cabin",
                  at = "spawn" },
                { id = "ncx", group = "NIGHT CITY", label = "NCX Spaceport", detail = "the terminal, Morro Rock", at = "ncx" },
                { id = "city", group = "NCART STATIONS", at = "city:*" },
            },
        },
    },

    -- NCX Spaceport at Morro Rock: Night City's end of the shuttle line.
    ncx = {
        name = "NCX Spaceport",
        -- where the flight down lands: inside the spaceport's terminal, by the Orbital Air desk, facing the Main Hall
        -- (the floor there is z 31.93). The point the server owner chose in game.
        arrival = { name = "NCX terminal", x = -3576.30, y = 383.35, z = 32.12, heading = 89.8 },
        -- /shuttle flies up from within boardRadius of the arrival or of any of these
        boardPoints = {
            -- outside the gate at the end of the bridge (r11c's landing point; the road surface there is z 31.2)
            { name = "NCX gate", x = -2380.0, y = 365.0, z = 31.3 },
            -- the launch pad (ep1 spaceport_landing_pad)
            { name = "NCX pad", x = -3847.16, y = 383.57, z = 27.29 },
        },
        boardRadius = 120.0,
    },

    -- After every move across the map (the shuttle landing at NCX, the flight up, cp_go/cp_back, the join spawn) the
    -- destination may still be streaming in. For guardMs the player is watched: one who sinks more than dropM below
    -- the mark, within nearM of it (a body falling through a floor that is not there yet), is put back on the mark,
    -- up to maxPins times. fallShield: landings do not hurt during the watch (fall damage off, given back after --
    -- only when it was on, so another resource's setting is never changed).
    landing = { guardMs = 12000, everyMs = 250, dropM = 3.0, nearM = 8.0, maxPins = 3, fallShield = true },

    -- r29: NCART -- four hidden lines (shared/ncart.lua: the timetable every game draws its trains from, on the
    -- server's clock). A player on a platform with a train standing there boards with E (client/ncart.lua: the
    -- destinations' list) or /ncart <station>: they are taken into the line's hidden car, sat down (the chair posture),
    -- ride while the overlay shows the stops (and, to another line, r29b's train elevator), stand up and step out on
    -- the destination's platform. The ride lasts the train's real time scaled by rideScale, between rideMinS and rideMaxS.
    -- r30: ride = "train" -- they ride IN the real train instead (its last car, every stop, the train's real time; to
    -- another line up the turnout's spur, through the train elevator and into the next train of that line): the game's
    -- view in the car, the body hidden, non-solid, held still and moved along with the car every hopMs; a game that
    -- cannot take the view (or does not answer in ackMs) rides in the hidden car. E twice in the ride skips to the end.
    ncart = {
        command = "ncart",             -- /ncart <station id or name>: board from the platform you stand on (everyone)
        ride = "train",                -- r30: "train" (in the real train) or "car" (r29's hidden car, the scaled time)
        -- r31: who moves the rider's body in the train: "client" (the rider's own game, every frame, its view riding on
        -- the body -- smooth) or "server" (this server every hopMs, as r30.1; a game that cannot move its body gets this)
        body = "client",
        watchM = 45.0,                 -- r31: the game moves the body: one found further than this from the car (r42: the
                                       -- outside view stands 23 m behind it) ...
        watchMisses = 3,               -- ... this many seconds in a row, and the server moves it from then on
        hopMs = 2000,                  -- r30: in the train, the body is moved along with the car this often (by the server) ...
        leadS = 1.0,                   -- ... to where the car will be this many seconds later
        ackMs = 6000,                  -- r30: a game that has not taken the view in the car by then rides in the hidden car
        releaseMs = 800,               -- r30.1: at the end, the body seen and solid again this long before it is moved and let go
        boardRadius = 14.0,            -- this close to a station's boarding point (and within boardDz up or down) boards
        boardDz = 3.5,
        graceS = 3.0,                  -- a train that left this long ago still takes a player who pressed E in time
        rideScale = 0.5,               -- a ride takes the train's real time times this ...
        rideMinS = 20.0,               -- ... at least this ...
        rideMaxS = 110.0,              -- ... at most this
        cooldownMs = 4000,             -- per player, between the end of a ride and the next
        carRadius = 16.0,              -- during a ride, further than this from the hidden car (and out of sector NCR) is
        carMisses = 2,                 -- ... leaving it: after this many looks in a row the ride ends at its destination
        sitTries = 4,                  -- the chair posture asked again this many times (a fresh move is refused a moment)
        forward = 0.40, up = 0.05,     -- the posture's chair: in front of the seat's pivot, over the car's floor
        standMs = 1200,                -- between standing up and stepping out
        fx = false,                    -- r30.1: off (riders saw it as the view bobbing); true: a little sway at departure and
                                       -- in the train elevator in the hidden car (Open77.effects.screen); never in the train
        -- r31: a seat for every rider; a train with no seat free (in the car the ride needs) refuses the ride. r42: the
        -- car's own benches (shared/ncart.lua NC.BENCHES: four a side), perBench riders on each: 24 a car, 48 a train
        seats = {
            perBench = 3,              -- 2..4
            animate = true,            -- r42: every rider seen by the others, sitting in their seat, standing where they stand
                                       -- (an Open77 with framed placements -- Open77.frames -- on the server and in the games;
                                       -- without: riders are hidden from the others for the ride); false: always hidden
            profile = "chair",         -- the pose a rider sits in (the game's own metro ride seats V in it) ...
            clip = "",                 -- ... another clip of it ("": the pose's own)
            standProfile = "wait",     -- the pose of one who stood up (G)
            x = 1.47, z = 0.02, yaw = 90.0,   -- a seated rider: this far from the aisle's middle and over the floor (m), turned
                                       -- this far to the aisle (degrees)
            showSelf = true,           -- a seated rider sees their own body from the views off their seat (V)
        },
        -- r42: G in the train stands the rider up: W A S D walks the car (SHIFT faster), the mouse looks round, G sits down
        -- again in their own seat
        walk = {
            enabled = true,
            speed = 1.4, runSpeed = 2.6,   -- m/s
            mouse = 5.0,               -- the mouse's turn, as the game's own sensitivity (5: its default)
            pad = 18.0,                -- a gamepad's right stick's, likewise (18: its default)
            invertY = false,
        },
        -- r42.1: the view against the car as the game draws it: 1 = the car's props and the body (with the view on it) drawn in
        -- the frame they are put: both at one place, the rider still in the seat at any speed; 2 = a game that draws the car's
        -- props a frame later (r42 took every game for one)
        viewSync = 1,
        doorsMs = 200,                 -- r31: the server reads every station's doors this often and sends each change
        sounds = true,                 -- r31: the game's own NCART sounds (each game: client/ncart_fx.lua)
        screens = true,                -- r31: the station boards' and the car's screens drawn by each game (Open77.screens)
    },

    -- r33: NCART in Night City (server/citycart.lua, client/citycart.lua): the game's own NCART network, one system every
    -- player shares -- six lines on the city's rails, one train each, on the server's clock. In a station's hall (or on
    -- its platform) E opens the stop list; the server plans the journey (changes included) and keeps a seat in each train.
    -- r42: open77_ncart (a resource of its own, which the deploy kit brings, its settings in its own shared/config.lua) runs
    -- them now: while it runs on the server, this copy stands back -- no trains, no list -- and only hands /citycart on to it.
    -- These settings are for a server without it.
    city = {
        enabled = true,                -- false: no trains, no prompt, no rides (the game's own NCART is left alone either way)
        command = "citycart",          -- /citycart <station>: ride from the station you are at (everyone)
        body = "client",               -- who moves the rider's body in the train: "client" (its own game, every frame) or "server"
        watchM = 40.0,                 -- the game moves the body: one found further than this from the car ...
        watchMisses = 3,               -- ... this many seconds in a row, and the server moves it from then on
        hopMs = 1000,                  -- the server's moves (when it moves the body) this often (no ride floor under the
                                       -- city's trains: the viaduct catches the body 0.8 m down between two moves) ...
        leadS = 0.5,                   -- ... to where the car will be this many seconds later
        ackMs = 6000,                  -- a game that has not taken the view in the car by then: the server moves its body unseen
        releaseMs = 800,               -- at a stop, the view let go this long before the body is set down in the hall
        leaveM = 70.0,                 -- a rider waiting for a train this far from the station (hall or platform): journey over
        waitMaxS = 1500.0,             -- no journey whose first train is further off than this
        cooldownMs = 4000,             -- per player, between the end of a journey and the next
        sounds = true,                 -- the game's own NCART sounds in the car and the stop list
    },

    -- r45: the walking map tried out in the running game (server/walker.lua): /cp_walker, an operator's command -- somebody appears and
    -- follows you through the palace, by the game's own navigation. They go at the second /cp_walker.
    walker = {
        command = "cp_walker",
        template = "civilian_female_relaxed_01",   -- Open77's own name for somebody harmless; record = "Character...." takes its place
        distance = 2.5,                -- they keep this far behind you (m)
        minutes = 10,                  -- and go by themselves after this long
        logEveryMs = 10000,            -- where you both are, in the log
    },

    -- r42: the rocket ride (server/rocket.lua, client/rocket.lua, shared/rocket.lua: its way): /shuttle and the flights booked at
    -- Orbital Air's desk are flown -- the player sits by a window of the rocket and rides it from NCX's launch mount to the Sky
    -- Port, or down again. A game that cannot (no scripted camera or props, the palace's world package missing) flies the way
    -- it was before: `shuttle` below.
    rocket = {
        enabled = true,
        shuttle = true,                -- /shuttle flies it
        booked = true,                 -- ... and so do the booked flights
        seen = true,                   -- everyone in Night City sees the ship on NCX's mount, its lift-offs and landings (r45)
        command = "cp_rocket",         -- operators: /cp_rocket (the flights, the riders, the counts)
        countdownS = 20.0,             -- from boarding to the lift-off (a rider's game needs a few seconds to be ready)
        undockS = 16.0,                -- from boarding to the undocking on the way down
        joinS = 8.0,                   -- who boards the same way until this long before it leaves flies along (44 seats)
        ackMs = 15000,                 -- a game that has not said it flies by then: the old way
        standS = 90.0,                 -- docked: E stands the rider up; without E, after this long
        stepOutS = 30.0,               -- down on the mount: E steps out into the terminal; without E, after this long
        animate = true,                -- riders seen by each other in their seats (an Open77 with framed placements); else unseen
        watchM = 450.0, watchMisses = 5,   -- a body this far from the ship this many seconds in a row: the ride ends
        releaseMs = 700,               -- at the end the rider's view is let go this long before the body is set down
    },

    shuttle = {
        command = "shuttle",           -- open to every player
        aliases = { "cp_shuttle" },    -- the same command under another name (in case another resource owns /shuttle)
        -- the Sky Port: where the shuttle hint is shown (r28: the three docks' gangways T3, T3B, T3C and cabins SH, SHB, SHC)
        boardSectors = { T1 = true, T3 = true, SH = true, T3B = true, SHB = true, T3C = true, SHC = true },
        boardAnywhere = true,          -- /shuttle anywhere on the station flies down (false: only in boardSectors)
        cabinRadius = 12.0,            -- during a flight down, this close to the flight's cabin still counts as aboard
        -- r28: three shuttles, one at each dock (the seats below are dock 1's cabin; docks 2 and 3 have the same seats,
        -- turned about the axis with their dock). A flight down boards the cabin of the dock nearest the player; a flight
        -- up the dock with the most free seats (dock 1 first on a tie). docks = false: dock 1's cabin only.
        docks = true,
        cabinMisses = 2,               -- ...and the flight is cancelled only after this many looks in a row outside
        landRetries = 1,               -- a failed landing is tried again this many times
        cooldownMs = 20000,            -- per player, between two flights
        -- Every flight takes a seat of the cabin's 44 (11 rows of 4, facing the nose): boarding puts the player in the
        -- aisle beside it, the platform's chair posture sits them down (Open77.animations.playAt, profile "chair"), and
        -- they stand up when the flight is over -- before the landing at NCX, or docked at the Sky Port. While seated
        -- the game shows them in third person (their own view comes back when they stand up). anchor: where the
        -- posture's chair goes from a seat's pivot -- forward metres towards where the seat faces, up metres above the
        -- floor; /cp_seat tries other values in game. No free seat, or a server that refuses the posture: they fly
        -- standing in the aisle, as before.
        seats = {
            enabled = true,
            profile = "chair",
            rows = { -14991.7, -14989.7, -14987.7, -14985.7, -14983.7, -14981.7, -14979.7, -14977.7, -14975.7,
                     -14973.7, -14971.7 },                        -- row 1 (at the nose) .. row 11, the seats' pivots
            cols = { A = 10442.3, B = 10441.25, C = 10438.15, D = 10437.1 },   -- A/D windows, B/C on the aisle
            floor = 15416.0, yaw = 90.0,       -- the seats face the nose (-x)
            aisleY = 10439.7,                  -- boarding puts the player in the aisle beside their row
            forward = 0.40, up = 0.05,         -- the posture's chair: 0.40 m in front of the pivot, 0.05 m above the floor
            thirdPerson = true,                -- show the seated player in third person
            standMs = 1200,                    -- after standing up, before the landing at NCX
            sitTries = 4,                      -- tries to sit down per flight (refused for a moment, or not started)
        },
        -- the flight, step by step: seconds after boarding, the message, a screen effect (optional)
        up = {
            { at = 0, msg = "Boarding complete. Crystal Palace shuttle CP-7, cleared for launch." },
            { at = 4, msg = "T-minus 10. Main engines arming." },
            { at = 9, msg = "Liftoff. Leaving Night City.", fx = { name = "drunk", strength = 0.3, duration = 4 } },
            { at = 15, msg = "Max Q. Throttling up." },
            { at = 21, msg = "Main engine cutoff. Welcome to orbit." },
            { at = 27, msg = "Final approach: docking with the Crystal Palace." },
            { at = 33, msg = "Docked at the Sky Port. Exit through the airlock to the gangway.", done = true },
        },
        down = {
            { at = 0, msg = "Boarding complete. Shuttle CP-7 to NCX Spaceport, undocking." },
            { at = 5, msg = "Clear of the Crystal Palace. Deorbit burn in 3... 2... 1." },
            { at = 11, msg = "Entry interface. Expect some shaking.", fx = { name = "drunk", strength = 0.4, duration = 5 } },
            { at = 19, msg = "Through the blackout. Night City in sight." },
            { at = 26, msg = "Final approach, NCX Spaceport runway 27." },
            { at = 31, msg = "Touchdown. Welcome home.", done = true },
        },
    },

    -- Who may stay where. A player is allowed when Open77.acl.isAllowed() answers true for ANY of the permissions.
    -- action "eject": moved back to the Sky Deck; "out": walked back out of the room it guards (the sector's own "out"
    -- point, outside its door: r22); "warn": a notice and a log line, nothing else. doorText: what a locked door of
    -- that guard says (default "staff only"); who: who it lets in, for the log (default "<guard> staff").
    guards = {
        dome = { label = "The Head Admin Dome", action = "eject",
                 permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
        admin = { label = "Head Admin office", action = "eject", permissions = { "crystal_palace.admin", "command.cp_go" } },
        staff = { label = "Staff area", action = "warn",
                  permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
        -- the Staff Residences round the spire under the Sky Deck (the North Lift's "Staff Residences" stop, its
        -- bridge, the lobby, the promenade and the eight homes): staff only, like the dome
        residences = { label = "The Staff Residences level", action = "eject",
                       permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
        -- r18: the maintenance level under the cinema level (the Grand Lift's "Maintenance" stop): its lobby, corridor,
        -- security office, server room, janitor closet, restroom and showers. Standing in the lift's cabin is the lift.
        maintenance = { label = "The maintenance level", action = "eject",
                        permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
        -- r20: the crew quarters on ring L past the Palace Core (sector CQ): the staff's cabins
        crew = { label = "The crew quarters", action = "eject",
                 permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
        -- r22: the Galleria Casino's VIP rooms (sectors VP the Platinum Room, VH High Limit, VS the Private Salon): their
        -- glass doors open for VIP members only, and a player without the permission who gets in anyway is walked back
        -- out to the aisle. Give it with the ACL: crystal_palace.vip (staff and admins get in too).
        vip = { label = "The VIP rooms", action = "out", doorText = "VIP members only", who = "a VIP member",
                message = "VIP members only. Back to the casino floor.",
                permissions = { "crystal_palace.vip", "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
        -- r37.3: the Sky Studio on the Sky Deck (sector STU: the DJ booth's glass studio): staff only -- anyone else who
        -- walks in is walked back out to the deck in front of its door
        studio = { label = "The Sky Studio", action = "out", message = "The Sky Studio is staff only.",
                   permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
    },

    -- r20: the Medbay (sector MB, ring L past the Food Hall) is a working one: a player who stands in it for afterMs has
    -- their health filled to their maximum (never revives the dead), at most once every everyMs, and is told so.
    -- Checked every checkMs from the server's own positions. /cp_medbay [status | on | off] (operators).
    medbay = { enabled = true, sector = "MB", afterMs = 3000, everyMs = 60000, checkMs = 1000, logEveryMs = 60000,
               command = "cp_medbay", message = "Medbay: you are patched up." },

    -- The live staff monitor (server/monitor.lua, client/monitor.lua): who is in which sector of the palace, for staff,
    -- rebuilt every everyMs and shown in a panel on the right of the screen. /cp_monitor turns it on and off anywhere;
    -- at the operator desks of the Head Admin Dome's monitoring office (layout.monitorDesks, under the screen wall)
    -- it comes on by itself and goes off again when the player walks away -- unless they turned it on themselves.
    -- A game without NativeUI (Open77 clients before op77.212) gets the list as a notification every fallbackMs.
    monitor = {
        command = "cp_monitor",
        permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" },
        everyMs = 3000,                -- how often the list is rebuilt and sent to everyone watching
        deskRadius = 2.5,              -- this close to an operator desk (across; within 2 m in height) turns it on
        deskCheckMs = 1000,            -- how often the desks are looked at
        maxNames = 8,                  -- names listed per sector (then "+n more")
        maxRows = 24,                  -- sectors listed (the busiest first beyond this; the rest summed up)
        fallbackMs = 10000,            -- the notification fallback: at most this often, and only when the list changed
        logEveryMs = 60000,            -- a summary line in the server log at most this often while anyone watches
        -- r28: the Sky Port's checkpoint desks (layout.skyport.docks[n].desk: where the staff stand behind each dock's
        -- desk) turn it on too, and the panel lists the checkpoints' latest scans (config.scanners) over the sectors
        checkpointDesks = true,
        scansShown = 6,
    },

    -- r28 (0.20.0): the Sky Port's arrival checkpoints, NCX Spaceport's way (server/scanners.lua, client/scanners.lua).
    -- Each dock's checkpoint has three scanner gates (layout.skyport.docks[n].checkpoint). A player who walks through a
    -- gate from the gangway's side is scanned: the gate's scan light (effect) sweeps, the games near hear the scanner
    -- (audio/checkpoint_scan.mp3, played by each game: client/scanners.lua), the player gets the readout, and the scan
    -- is logged and listed for staff -- at the checkpoint's desk and in the live staff monitor. Scan and log: it never
    -- stops anyone. Watched every tickMs from the server's own positions: a step through a gate's plane between two
    -- looks is a crossing (a move longer than maxStepM is a teleport, not a walk). One scan per player and checkpoint
    -- per cooldownMs. /cp_scanners [status | list | on | off | test <dock> [gate] | effect <path>] (operators).
    scanners = {
        enabled = true,
        command = "cp_scanners",
        tickMs = 150,
        maxStepM = 8.0,
        cooldownMs = 20000,
        keep = 40,                     -- scans kept for the desks and the monitor (and /cp_scanners list)
        heightM = 2.6,                 -- a crossing counts this far over the checkpoint's floor (and 0.6 m under it)
        slackM = 0.15,                 -- ... and this far past a gate's opening on either side
        effect = "base\\fx\\quest\\q000\\q000_sec_gate_scan.effect",   -- the security gate's scan (the prologue's
                                       -- Arasaka gates, the same arasaka_security_gate the checkpoints use)
        effectMs = 2500,
        streamingRadius = 60.0,
        sound = "audio/checkpoint_scan.mp3", soundSeconds = 1.85, volume = 0.85,
        hearRadius = 28.0, fullRadius = 3.0,   -- the games this close to the gate play the scanner, full volume within fullRadius
        readout = "SCAN COMPLETE  ·  Cleared  ·  Welcome to the Crystal Palace",
        readoutMs = 4500,
        logEveryMs = 60000,
    },

    -- r36 (0.31.0): the palace's music (server/music.lua, client/music.lua, web/music.*). The owner (2026-12-01): "add mall
    -- style hallway audio all throughout the palace with speakers placed in the corners and close to roof wire it up to
    -- the admin dome so staff can play audio through a youtube web link make sure staff can properly manage it and
    -- adjust audio and change it for each sector and floor". A YouTube link (a video, a playlist) plays for the whole
    -- palace, a floor or a sector (the most precise setting wins: a sector's over its floor's over the palace's), at its
    -- volume; every game on the station plays what is set where its player stands (its own hidden YouTube player), in
    -- step with the server's clock (a video loops from when it was set), louder near the speakers (speakers: the
    -- layout's audio speakers, when the build has them). Staff set it at the dome's audio console (E) or anywhere with
    -- /cp_music; every player can turn it down or off for themselves (/palacemusic). Settings are kept across restarts
    -- (the resource's store). Logged as "music: ...".
    music = {
        enabled = true,
        command = "cp_music",                 -- staff: the panel (or cp_music <scope> <link|stop|clear|volume N>)
        playerCommand = "palacemusic",        -- everyone: palacemusic [on|off|<0-100>]
        permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" },
        -- the floors (world z bands; the lift shafts count where the player stands); a sector's own setting wins
        floors = {
            { id = "penthouses", name = "Penthouse level", z0 = 14880.0, z1 = 14940.0 },
            { id = "opera", name = "Holo Opera House", z0 = 14940.0, z1 = 15020.0 },
            { id = "ringL", name = "Ring L (casino ring)", z0 = 15020.0, z1 = 15090.0 },
            { id = "galleria", name = "The Galleria", z0 = 15090.0, z1 = 15160.0 },
            { id = "ringU", name = "Ring U (resort ring)", z0 = 15160.0, z1 = 15240.0 },
            { id = "skygarden", name = "Sky Garden", z0 = 15240.0, z1 = 15300.0 },
            { id = "residences", name = "Staff Residences", z0 = 15385.0, z1 = 15412.0 },
            { id = "skydeck", name = "Sky Deck and Sky Port", z0 = 15412.0, z1 = 15448.0 },
            { id = "dome", name = "Head Admin Dome", z0 = 15448.0, z1 = 15480.0 },
        },
        defaultVolume = 50,                   -- a new setting's volume (0..100) (r36.2: 50, was 35: too quiet far from a speaker)
        fadeMs = 1200,                        -- a change of track fades out and in this long
        speakerFull = 9.0,                    -- full volume within this of a speaker (when the build has speakers)
        speakerFar = 28.0,                    -- ... down to speakerFloor of it this far from the nearest
        speakerFloor = 0.5,                   -- (r36.2: half, was 0.35)
        consoleRadius = 1.8,                  -- the dome's DJ booth answers this close to its DJ's spot (E) (r37; r36: the console)
        maxLinkLength = 300,
        maxQueue = 50,                        -- r37.1: links waiting in a place's queue (the booth's "Add to queue")
        endGraceMs = 1500,                    -- r37.1: the next song this long after a song's length (the games' reports)
        -- r37: each place's sound -- an equalizer (low, mid, high: dB, -12..12) and a room (mix 0..1, size 0..1, damping
        -- 0..1). Staff choose a preset for the palace, a floor or a sector at the booth (the panel's "Sound here"); a place
        -- without one takes its sector's default below, then `default`. Every game whose WebUI applies page sound effects
        -- (Open77: page:setAudioEffects) plays the music through it where its player stands; a game without them plays the
        -- music as it is (and says so once in its log).
        effects = {
            default = "walkway",
            presets = {
                { id = "flat", name = "Flat (as recorded)", eq = { low = 0, mid = 0, high = 0 } },
                { id = "club", name = "Club (deep bass)", eq = { low = 6, mid = -1, high = 2 }, room = { mix = 0.10, size = 0.35, damping = 0.45 } },
                { id = "hall", name = "Grand hall", eq = { low = 1, mid = 0, high = 1 }, room = { mix = 0.24, size = 0.80, damping = 0.30 } },
                { id = "walkway", name = "Walkway (light echo)", eq = { low = 0, mid = 0, high = 1 }, room = { mix = 0.14, size = 0.55, damping = 0.40 } },
                { id = "lounge", name = "Lounge (soft)", eq = { low = 2, mid = -2, high = -4 }, room = { mix = 0.08, size = 0.30, damping = 0.65 } },
                { id = "casino", name = "Casino (bright)", eq = { low = 3, mid = 0, high = 3 }, room = { mix = 0.12, size = 0.50, damping = 0.40 } },
                { id = "opera", name = "Opera house", eq = { low = 0, mid = 1, high = 2 }, room = { mix = 0.32, size = 0.95, damping = 0.25 } },
                { id = "spa", name = "Spa (warm, muffled)", eq = { low = -1, mid = -2, high = -6 }, room = { mix = 0.16, size = 0.50, damping = 0.75 } },
                { id = "radio", name = "Old radio", eq = { low = -10, mid = 4, high = -8 } },
            },
            sectors = { T2 = "club", L4 = "club", CN = "club", OH = "opera", L2 = "casino", L3 = "casino", W2 = "casino",
                        W2C = "casino", VP = "casino", VH = "casino", VS = "casino", U2 = "spa", U3 = "spa", L5 = "lounge",
                        HE = "lounge", HW = "lounge", U4 = "lounge", L1 = "hall", T1 = "hall", T3 = "hall", PP = "hall" },
        },
    },

    -- r37: the Head Admin Dome's DJ booth (client/djbooth.lua): its three screens come up for a player this close to its
    -- stage (and down again past `far`), within `dz` of its floor. r37.1: anywhere on the dome's floor (r37: 32, 38, 8 m)
    -- and drawn first the way the TV rooms draw their televisions (Open77.media: each screen's page on a small prop the
    -- server makes -- server/djbooth.lua -- hidden in the screen's back box), else as world screens (r37's way).
    djBooth = {
        enabled = true,
        near = 45.0,
        far = 55.0,
        dz = 14.0,
        brightness = 1.25,                    -- the world screens' glow (1: the game's own screens)
        barsHz = 15,                          -- the visualizer's bars this many times a second
        -- r37.4: the booth is the Sky Studio's, which rises out of the Sky Deck's floor. Its three screens are world
        -- screens (the owner: "the tv isnt working anymore in dj booth ... keep the performance low keep the res low"):
        -- the page drawn into each screen panel's own material, as VANTA//OS's consoles are, at 640 x 360 / 960 x 540, so
        -- the picture is part of the panel; each panel rides the studio, moved with it in the same frame (the owner: "it
        -- should be stuck frozen on the mesh frame"). A game that cannot draw one shows the studio model's still picture.
        -- The TV rooms' way (Open77.media) stays off: it is drawn over the frame from the camera's thread, and swam.
        -- r37.5 (the owner: "make the tvs play live like early"): the TV rooms' way again first -- live on the owner's
        -- games -- while the studio is up (its anchors stand at its up place; the screens come down while it moves)
        -- r37.6 (the owner: "the tv dont work underneath either fix"): down in its pit too, for players down there with
        -- it (the server moves the anchors with it; a world screen's panel is made at its height)
        media = true,                         -- r37.1: the TV rooms' way first (r37.5: on again)
        world = true,                         -- r37.1: the world screens (r37.4: on; the way when the TV rooms' way cannot)
        source = "page",                      -- r37.4: the world screens' source: "page" (web/dj_screen.html) or "ui" (NativeUI)
        anchorModel = "sign.arrow.left",      -- r37.1: the server's anchor props (an 8 x 10 cm sign, hidden)
        anchorBack = 0.059,                   -- ... this far behind the picture's plane (inside the screen's back box)
        anchorDrop = 0.05,                    -- ... and this far down (the sign's middle on the picture's)
        anchorStreaming = 90.0,               -- ... streamed to games this close
    },

    -- r36 (0.31.0): the base game's pieces each game turns off (client/vanilla.lua; false: off, true: the game's own):
    -- the quest tracker (the objective panel and its GPS route: "Welcome to ..."), the radioport (the pocket radio's wheel),
    -- the prompts of the city's NCART gates (the game's own metro and fast travel, past this server's NCART) and the base
    -- game's own trains on the city's NCART rails (its ambient public trains and its metro ride's train: they ran on the
    -- same rails as this server's NCART, through its trains). Every player's game applies it.
    vanilla = {
        questTracker = false,
        radioport = false,
        metroGates = false,
        metroTrains = false,
        trainWatch = true,                   -- r36.5: each game watches the rails near its player with rays across them and
                                             -- runs the vehicle scan (the engine's whole targeting search) only when a ray
                                             -- finds a vehicle there (and a check now and then); false: the timed looks
        trainScanMs = 2500,                  -- the timed looks (without the watch, or when its rays fail or cannot see the
                                             -- trains): how often each game looks round its player for the base game's
                                             -- trains, by the rails only (r36.4: 2500, one look a tick -- 60 m, then 150 m;
                                             -- r36.2/r36.3: 500, two looks)
        phone = false,                       -- r37.2: the base game's phone: its HUD row hidden (calls, texts), and a client
                                             -- mod that brings the missions back into a session (and the phone with them)
                                             -- told by its own switch to hand them back (client/vanilla.lua)
    },

    -- r28b (0.21.0): the palace's CCTV (server/cctv.lua). Security cameras round the palace (layout.cctv.cameras: one in
    -- each of sixteen areas, on a wall or under a ceiling), live on six screens in the middle of the monitoring office's
    -- video wall (CCTV 1..6), through Open77's open77_remote_camera service: a render camera at each lens, drawn by the
    -- watcher's own game (experimental in Open77). Only staff (permissions) in the dome (sectors) see them: they are
    -- granted every camera while there. The six cycle round all the cameras: while anyone watches, one screen moves on to
    -- the next camera not on the wall every cycleMs (each screen every 6 x cycleMs). Staff in the dome pin a camera to a
    -- screen at the desks: /cp_cctv pin <camera> [screen], /cp_cctv unpin [screen | all], /cp_cctv list. Operators
    -- (command.cp_cctv): /cp_cctv on | off | next | cycle <seconds> | status.
    cctv = {
        enabled = true,
        command = "cp_cctv",
        provider = "open77_remote_camera",
        permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" },
        -- the Head Admin Dome (its monitoring office, its server room); r36: the maintenance level (its security
        -- office's camera wall: CCTV 7..12)
        sectors = { "T2", "T2M", "T2S", "MT" },
        cycleMs = 10000,                   -- while anyone watches, a screen moves on this often (each one every minute)
        accessMs = 1000,                   -- how often the dome is looked at (grants given and taken back)
        retryMs = 15000,                   -- the service not running yet: try again this often
        logEveryMs = 60000,                -- while anyone watches: the wall and each watcher's screens in the log, this often
        screenRadius = 30.0,               -- the screens are drawn for a granted watcher within this distance (the dome is 18.6)
        range = 120.0,                     -- each camera's render range in metres
        model = "surface",                 -- the service's frameless display over each wall screen ...
        depthM = 0.02,                     -- ... this far in front of it
        -- r28b.1: the loop breaker. A game that cannot draw a remote camera (its renderer off) answers the camera
        -- service in a loop -- each screen presented, lost at once, presented again -- until the server drops it for
        -- flooding (network_event_rate_limit). More than loopMax answers from one game within loopWindowMs while it
        -- holds the CCTV's grants: they are taken back at once and that game gets no feeds until it rejoins (or
        -- /cp_cctv clear). A working game sends six when it walks in and one each time a screen moves on.
        breakLoops = true,
        loopWindowMs = 1000,
        loopMax = 24,
        -- r28b.2: the CCTV view (server/cctv_view.lua, client/cctv.lua). Any game -- one whose remote camera renderer is
        -- off too -- watches a camera full screen: the player's own view goes to the lens (Open77's scripted camera). Staff
        -- in the dome press E at the CCTV screens (or /cp_cctv watch [camera]; operators anywhere); the arrows switch,
        -- E or Backspace leaves. Open77 renders what is streamed round the player's body and refuses a scripted camera
        -- more than 250 m from it: a camera within localM of where the player stands is watched from there (the body
        -- held still); for a further one the body waits at the camera's spot (station.lua: cctv.cameras[n].body) --
        -- hidden, non-solid, held still and out of proximity voice -- and comes back when they leave.
        view = {
            enabled = true,
            localM = 150.0,            -- the Sky Port's four cameras from the dome
            moveTimeoutMs = 30000,     -- a move of the body that never answers: the body is let go where it is
            showTimeoutMs = 10000,     -- the game must say it shows the camera within this
            maxMs = 3600000,           -- the view ends by itself after an hour
            hideVoice = true,          -- the body away: out of proximity voice (radios keep working)
            asksPerSecond = 8,         -- requests from one game beyond this are dropped
        },
    },

    -- The Grand Hotel (server/hotel.lua): every room is a private copy. A room's owner and their guests share bucket
    -- roomBucketBase + room number; anyone else who walks into a room gets bucket privateBucketBase + their player id.
    hotel = {
        command = "room",              -- /room, /room leave, /room invite <id>, /room visit <id>, /room info
        roomBucketBase = 7700,         -- rooms 1..500 -> buckets 7701..8200
        privateBucketBase = 9000,      -- player n alone in a room -> bucket 9000 + n
        maxPlayerId = 4096,
        maxInvites = 8,
        sweepMs = 1000,                -- how often everyone's position is checked against the rooms
    },

    -- r36: the Holo Opera House's seats (server/opera.lua, client/opera.lua). The owner: "opera house room - collision on
    -- chairs" -- the rows are solid now, so a seat is taken with E: in the hall a card shows on the nearest seat, E sits the
    -- player down in the nearest free seat within reach (the chair posture on it, facing the stage; their own body waits on
    -- the row's top meanwhile), E again -- or the posture ending -- stands them up back where they were
    opera = {
        enabled = true,
        reach = 4.5,                   -- the seat's middle this close to the player (Open77's playAt reaches 5 m)
        forward = 0.15,                -- the chair posture's anchor this far in front of the seat's front edge
        sitMs = 600000,                -- a sitting lasts this long at most (then the player stands up in the aisle)
        rowTop = 1.15,                 -- the player's own (hidden) body waits this high over the row's floor meanwhile
        sitTries = 3,
        command = "cp_opera",          -- operators: who sits where
    },

    -- The station's eight lifts (server/lifts.lua, client/lifts.lua). In Cyberpunk a lift runs in each player's own
    -- game: one player calls it and only their game sees it come. The server ADOPTS each lift (Open77's network
    -- elevators): from then on it owns the lift's state in the station's bucket and every game near the lift shows the
    -- same cabin, trip and doors. A lift is adopted by its engine hash, which only a game can read: every game on the
    -- station reports the lifts it sees, the server checks the report (the player is in the station's bucket within
    -- 300 m of the lift, whose place and floor count are one of the lifts below), adopts the lift, and keeps the hash
    -- (Open77.kvp in this resource's data/ folder, carried over by deploy.sh) to adopt it as the resource starts next
    -- time. engine = "0x...": a hash used as it is (the server log prints every hash it learns).
    -- Open77 sends a lift's state to the games within 225 m of one point and keeps sending it up to 275 m: each lift
    -- is adopted at a point (anchors: its height) from which its landings are in reach -- logged at start. The Grand
    -- Lift's shaft is 518 m tall (r18: the maintenance level's stop under the Palace Cinema's), too tall for one point:
    -- it sits at the Resort Ring (the Casino Ring up to the Sky Deck in reach, the Palace Cinema and the Dome for
    -- riders) and moves 62 m down -- the maintenance level up to the Sky Garden in reach -- while players come back
    -- towards the cinema's or the maintenance level's landing and nobody is near its top two (want: who pulls a point
    -- there); it moves only while the lift stands still. A ride from the top end straight down to the maintenance
    -- level leaves Open77's 275 m for its last 9 m (the game finishes it on its own and gets the lift back once the
    -- riders pull the point down); a ride from the bottom end up to the Sky Port leaves it for the last 11 m (the same,
    -- the point goes back up). Positions, floors and speeds are the world's (crystal_palace.ncwe; tests/run_tests.py
    -- checks they match).
    -- (A game on the station looks at the lifts around it every 2 s and sends its view when it changed, or every 10 s:
    -- client/lifts.lua.)
    lifts = {
        enabled = true,
        matchM = 3.5,                  -- a reported lift is a station lift when it stands this close (across) to one
        everyMs = 1000,                -- server: how often each lift's point and the games waiting for it are checked
        holdMs = 8000,                 -- a lift's point moves at most this often
        restMs = 30000,                -- with nobody near either end, the Grand Lift goes back to its first point
        waitWarnMs = 10000,            -- a game within reach that still shows its own copy this long is logged
        toPlayer = true,               -- lift lines about a player's game also go to that game's log
        -- r36: NCART's entrance lifts -- one at every station, its platform up to the room over it (the world's: the
        -- layout's ncart.lifts) -- are adopted with these (false: each game runs its own copy of them)
        ncart = true,
        opera = true,                  -- r36: the Holo Opera House's two lifts (the layout's theaterLifts) likewise
        core = true,                   -- r36: the Palace Core's lift to its catwalks (the layout's coreLifts) likewise
        list = {
            { key = "grand", name = "Grand Lift", x = -14996.18, y = 10500.0, yaw = 0, speed = 20, start = 2,
              floors = { 14908.0, 14918.0, 15055.0, 15116.0, 15192.0, 15250.0, 15416.0, 15451.0 },   -- r29: the dome 25 m up
              names = { "Maintenance (staff only)", "Palace Cinema - Penthouses", "Casino Ring", "Galleria", "Resort Ring",
                        "Sky Garden", "Sky Port - Sky Deck", "Head Admin Dome" },
              anchors = {
                  { z = 15192.0, name = "the Sky Deck end", want = { zMin = 15380, zMax = 15470, nearM = 18 } },
                  -- r30: zMax 14940 (was 14965): the Opera bridge (14948, the North Lift's) starts 4 m off; a crowd
                  -- at the opera no longer holds this lift at the cinema end (the Sky Deck's players keep it)
                  { z = 15130.0, name = "the Palace Cinema end", want = { zMin = 14895, zMax = 14940, nearM = 80 } },
              } },
            -- r30: its new first stop is the Holo Opera House (14950: the Opera bridge north to the opera's door), so
            -- its shaft is 501 m tall -- too tall for one point. Its first point (where it rests: the Sky Deck end)
            -- reaches every landing but the opera's (278 m: a ride down to the opera leaves Open77's 275 m for its last
            -- 3 m -- the game finishes it on its own and gets the lift back once the riders pull the point down); a
            -- player on the Opera bridge or in the opera's foyer (95 m across, 14935..14990) pulls it 78 m down to the
            -- opera end, which reaches the opera's landing from 103 m across and keeps riders up to the Sky Deck (the
            -- Head Admin Dome, staff only, is out of reach from there); it moves only while the lift stands still
            { key = "north", name = "North Lift", x = -15003.82, y = 10500.5, yaw = 180, speed = 20, start = 4,
              floors = { 14950.0, 15055.0, 15192.0, 15395.0, 15416.0, 15451.0 },
              names = { "Holo Opera House", "Food Hall - Arms Market", "Grand Hotel", "Staff Residences (staff only)",
                        "Sky Port - Sky Deck", "Head Admin Dome" },
              anchors = {
                  { z = 15228.0, name = "the Sky Deck end", want = { zMin = 15380, zMax = 15470, nearM = 18 } },
                  { z = 15150.0, name = "the opera end", want = { zMin = 14935, zMax = 14990, nearM = 95 } },
              } },
            { key = "spoke", name = "Spoke lift", x = -14997.5, y = 10078.5, yaw = 180, speed = 6, start = 0,
              floors = { 15042.02, 15055.0 }, names = { "Casino ring", "Grand Lift walkway" },
              anchors = { { z = 15048.5 } } },
            { key = "ring", name = "Ring elevator", x = -14994.335, y = 10067.287, yaw = -179.25, speed = 14, start = 0,
              floors = { 15042.02, 15192.0 }, names = { "Casino ring", "Resort ring" },
              anchors = { { z = 15117.0 } } },
            { key = "north_spoke_1", name = "North spoke lift 1", x = -15005.99, y = 10922.0, yaw = 0, speed = 8, start = 1,
              floors = { 15042.02, 15055.0 }, names = { "Food Hall - Arms Market", "North Lift walkway" },
              anchors = { { z = 15048.5 } } },
            { key = "north_spoke_2", name = "North spoke lift 2", x = -14998.37, y = 10922.0, yaw = 0, speed = 8, start = 1,
              floors = { 15042.02, 15055.0 }, names = { "Food Hall - Arms Market", "North Lift walkway" },
              anchors = { { z = 15048.5 } } },
            { key = "north_ring", name = "North ring elevator", x = -14994.335, y = 10932.713, yaw = -0.75, speed = 14,
              start = 0, floors = { 15042.02, 15192.0 }, names = { "Food Hall - Arms Market", "Grand Hotel lobby" },
              anchors = { { z = 15117.0 } } },
            -- r28c: the third lift in the main core, against the North Lift's back, its doors east onto the south walkways:
            -- the Grand Lift's six public stops (the staff-only Maintenance level and Head Admin Dome stay the Grand
            -- Lift's); its shaft is 498 m tall, so it has the Grand Lift's two points; it waits at the Sky Deck
            { key = "west", name = "West Lift", x = -15005.01, y = 10494.59, yaw = 90, speed = 20, start = 5,
              floors = { 14918.0, 15055.0, 15116.0, 15192.0, 15250.0, 15416.0 },
              names = { "Palace Cinema - Penthouses", "Casino Ring", "Galleria", "Resort Ring", "Sky Garden", "Sky Port - Sky Deck" },
              anchors = {
                  { z = 15192.0, name = "the Sky Deck end", want = { zMin = 15380, zMax = 15445, nearM = 18 } },
                  { z = 15130.0, name = "the Palace Cinema end", want = { zMin = 14895, zMax = 14940, nearM = 80 } },   -- r30: as the Grand Lift's
              } },
        },
    },

    -- The palace's doors (server/doors.lua, client/doors.lua): one door for everyone. A player opens a door with the
    -- interact key; their game tells the server, which opens it in every game in the same bucket and closes it again
    -- closeAfterMs later once nobody stands within clearRadius of its middle. Staff doors (the guards above: the staff
    -- area, the casino's back office, the Staff Residences, the server room, the maintenance level's rooms) open only for
    -- a player the guard lets in.
    doors = {
        command = "cp_doors",          -- operators: /cp_doors [status | open <id or name> | close <id or name> | find <words>]
        closeAfterMs = 5000,           -- a door shuts again this long after it opened ...
        clearRadius = 1.4,             -- ... once nobody stands this close to the middle of its opening (within 2.5 m in height)
        reach = 4.0,                   -- a game's report counts when its player stands this close to the door
        carryRadius = 3.0,             -- a player who changes bucket this close to an open door takes it along (hotel rooms)
        reportsPerSecond = 6,          -- more reports than this from one game are refused
        settleMs = 0,                  -- (r26b) a game's report against the server's own change of a door within this is
                                       -- taken for the door still moving in that game and dropped: off for ordinary doors
                                       -- (a player may open one again the moment it shut); an airlock always has it (its
                                       -- measured opening or closing and airlock.settleMarginMs)
        tickMs = 250,
        logEveryMs = 60000,            -- a summary line at most this often, when anything happened
        -- Kinds of doorway whose doors open by themselves for a player who walks up (and stay open while they stand
        -- within autoRadius), e.g. autoOpen = { gate = true, passage = true }: the ring's big glass gates and the bridge
        -- mouths. Kinds: "hotel room", office, suite, "staff room", "server room", home, bedroom, sauna, cinema, gate,
        -- passage. None by default: every door opens with the interact key.
        autoOpen = {},
        autoRadius = 2.5,
        -- r27b (0.19.1): the slow doors -- the Sky Port's two Cynosure airlock doors (r27) take 5.4 s to slide in the game
        -- (measured in the owner's game, 2026-11-19), and there one stuck half way twice and the hatch was shut again 5 s
        -- after it opened, before it had finished. Each change of one has a revision; the games within resendRadius that
        -- have not shown it yet are told it again at resendMs; each game says whether its door came to rest that way
        -- (and if not, why), and the server logs per change in which games it was shown. They stay open slowHoldMs (or
        -- what the games measured and 4 s) once the doorway is clear, and a game's report against the server's change of
        -- one settles slowSettleMs (or what the games measured and 2.5 s).
        slow = { D028 = true, D712 = true, D713 = true, D714 = true, D715 = true, D716 = true },   -- r28: docks 2 and 3
        slowHoldMs = 12000,
        slowSettleMs = 8000,
        resendMs = { 3000, 7000, 12000 },
        resendRadius = 80.0,
        shownSummaryMs = 16000,
    },

    -- r26 (0.18.0): the Sky Deck's airlock. The door at the deck's gate does not simply open: F (or the game's
    -- interact) at it starts a cycle (server/airlock.lua) for everyone in the bucket -- steam fights at the door's seals
    -- (Phantom Liberty's Cynosure steam jets), the vent hisses and the announcer says "Pressure differential detected. Pressure stabilizing. Please wait."; then the door opens for
    -- everyone with a last burst and "Operation completed. Operation completed. Welcome to the Crystal Palace."
    -- (arrivals, from the gangway) or "... Have a safe flight." (departures); when it shuts again (holdOpenMs, the
    -- doorway clear) the lock bites with a puff. The sounds are the resource's own (audio/*.mp3: the announcer made with
    -- Windows' text-to-speech, the machine synthesized), started by the server and lined up with the door: the release
    -- as it starts to open, the seal's clunk as it shuts (the players' games time the door and tell the server:
    -- closeAnimMs is only the start). r26b: each game plays them itself on the server's cue (audio = "client"): the
    -- machine at the door, the announcer as the station's PA -- the same on both sides of the door, in the gangway as on
    -- the deck (the owner heard no announcer in the gangway with r26's server sounds). r27 (0.19.0): both Sky Port doors
    -- are Cynosure's own airlock doors (q305_airlock_doors: the chamber where V sees Songbird's memory), a rectangular
    -- leaf sliding sideways in a thick industrial bulkhead (world 1.0.25), and the steam comes out of that door's own
    -- crevices, measured in NCWE Studio.
    airlock = {
        enabled = true,
        command = "cp_airlock",        -- operators: /cp_airlock [status | cycle <door> [depart] | on | off] (ACL command.cp_airlock)
        -- the airlocks: station door id -> the side arrivals come from, "front" (the door's +forward side: r27, its
        -- chamber face, the gangway's) or "back". D028: the Sky Deck's gate, arrivals come up the gangway from the ship.
        -- The hatch by the ship (D712, the same door, its chamber face to the gangway too) can be one as well --
        -- D712 = { arrive = "back" } (arrivals come out of the ship on its back) -- arrivals then cycle twice.
        -- r28: each dock's gate on the round Sky Deck is an airlock: D028 (dock 1), D713 (dock 2), D715 (dock 3)
        doors = { D028 = { arrive = "front" }, D713 = { arrive = "front" }, D715 = { arrive = "front" } },
        voice = "heart",               -- (r43) the announcer: "heart" (a woman's voice) or "michael" (a man's); both ship
        audio = "client",              -- (r26b) "client": each game within hearRadius plays the sounds on the server's cue
                                       -- (client/airlock.lua, logged in the game); "server": r26's Play3DSound (one
                                       -- timeline on the server; a server without it falls back to the cues)
        paRadius = 12.0,               -- (r26b) the announcer is the station's PA: full volume within this of the door
                                       -- (either side), fading to silence at hearRadius
        reach = 4.0,                   -- an ask counts this close to the door (across), on its level
        asksPerSecond = 3,             -- more asks than this from one game are ignored
        busyNoteMs = 2500,             -- "the airlock is cycling" told to a player at most this often
        openBeatMs = 250,              -- the door opens this long after the pressure line's last word
        releaseDelayMs = 150,          -- the release sound starts this long after the open goes out (the games' doors start
                                       -- to move within ~0.2 s of it)
        voiceAfterOpenMs = 800,        -- the "operation completed" line starts this long after the door opens
        holdOpenMs = 14000,            -- an airlock shuts this long after it opened, once the doorway is clear (r26b: the
                                       -- door takes ~6.4 s to open in the game: it stands open ~7.5 s; the line ends ~6.9 s
                                       -- after the open; other doors: doors.closeAfterMs)
        closeAnimMs = 3000,            -- the door's closing in the game until its lock bites, before any game measured it
                                       -- (r27: Cynosure's sliding airlock door; r26b's round door took 6.3..6.6 s; the
                                       -- games time every cycle and the seal lines up with what they measured)
        openAnimMs = 3000,             -- (r26b) ...and its opening
        settleMarginMs = 2500,         -- (r26b) a game's report against the server's change of an airlock is dropped for
                                       -- the door's opening or closing and this
        hearRadius = 40.0,             -- the sounds reach this far (silent beyond) ...
        fullRadius = 4.0,              -- ... at full volume within this
        logEveryMs = 60000,
        -- the clips: their length (seconds, the server's timeline), where the words end, the volume; %s = the voice
        sounds = {
            vent      = { file = "audio/airlock_vent.mp3", seconds = 6.87, volume = 0.75 },
            release   = { file = "audio/airlock_release.mp3", seconds = 3.47, volume = 0.9 },
            seal      = { file = "audio/airlock_seal.mp3", seconds = 2.93, volume = 0.85, clunkAt = 0.84 },
            pressure  = { file = "audio/airlock_pressure_%s.mp3", seconds = { heart = 6.50, michael = 6.50 },
                          speechEnds = { heart = 5.43, michael = 5.43 }, volume = 1.0 },
            welcome   = { file = "audio/airlock_welcome_%s.mp3", seconds = { heart = 6.82, michael = 7.16 },
                          speechEnds = { heart = 5.76, michael = 6.09 }, volume = 1.0 },
            departure = { file = "audio/airlock_departure_%s.mp3", seconds = { heart = 6.16, michael = 6.43 },
                          speechEnds = { heart = 5.09, michael = 5.35 }, volume = 1.0 },
        },
        -- r27: the steam comes out of the door's own crevices. Cynosure's airlock door (q305_airlock_doors), measured with
        -- rays in NCWE Studio (world/crystal_palace.layout.json r27.airlock.door): a 6 cm groove up each side of its
        -- leaf and a recessed band over and under it, the same on both faces. Each jet sits in its groove (metres in the
        -- door's own frame: across from its middle, up from its floor, depth = how far the groove's bottom lies from the
        -- door's plane) and blows straight out of the face, a little towards the leaf (the sides: the jambs stand right
        -- beside the grooves), down (over the leaf: the header over it) or up (under it: the sill), so the steam rolls
        -- off the door instead of into its frame. The world checks hold these numbers to the measured ones.
        steam = {
            effect = "ep1\\fx\\quest\\q305\\cerberus\\q305_cerberus_steam_jet.effect",   -- Cynosure's (10 s of bursts)
            centreUp = 1.25,           -- the doorway's middle over the door's floor: the machine's sounds play there
            sides = { across = 0.715, depth = 0.073, from = 0.322, to = 2.322, jets = 4, toward = 0.15, rise = 0.10 },
            top = { up = 2.492, depth = 0.053, from = -0.33, to = 0.33, jets = 3, rise = -0.15 },
            bottom = { up = 0.162, depth = 0.053, from = -0.33, to = 0.33, jets = 3, rise = 0.20 },
            -- Cynosure's own vapour over the doorway (d_freezer_vapour_side: two over door A's outer face, 0.44..0.49 m out
            -- at the top of the opening), on both faces while the airlock cycles (pressure -> the release)
            vapour = { effect = "base\\fx\\devices\\freezer\\d_freezer_vapour_side.effect",
                       points = { { across = -0.348, depth = 0.485, up = 2.472, yaw = -85 },
                                  { across = 0.216, depth = 0.437, up = 2.472, yaw = -85 } } },
            groups = 6,                -- the jets start in six groups ...
            staggerMs = 125,           -- ... this far apart: they fight, they do not pulse together
            afterOpenMs = 900,         -- the pressure jets vent on this long after the door opens
            releaseMs = 3200,          -- the burst as the door opens: every jet again, this long
            sealMs = 1600,             -- the puff as the lock bites: the bands over and under the leaf, this long
            sealSeams = { "top", "bottom" },
            streamingRadius = 60.0,
        },
    },

    -- r25 (0.17.0): Brendan talks. The palace's Brendan vending machines (station.lua's brendans) answer: walk up and
    -- press E (client/brendan.lua) for his menu -- a joke, a free drink, a chat, or type anything -- or talk to him in
    -- the chat next to him. A drink is a can or a bottle in the hand with the drinking pose, one per drinkCooldownMs.
    brendan = {
        enabled = true,
        command = "brendan",           -- players: /brendan [joke | drink [name] | chat | <anything>] (the nearest within reach)
        adminCommand = "cp_brendan",   -- operators: /cp_brendan [status | on | off]
        talkRadius = 3.2,              -- the menu (E) works this close to a machine
        hearRadius = 5.0,              -- he hears chat said this close ...
        talkingMs = 90000,             -- ... and answers it when it names Brendan, when the speaker is alone with him, or
                                       -- within this long of talking with him
        tellRadius = 14.0,             -- his answers go to the chat of the players this close to him
        bubbleRadius = 30.0,           -- games this close show his speech bubble ...
        bubbleMs = 7000,               -- ... this long
        replyGapMs = 1200,             -- at most one chat answer per player per this
        asksPerSecond = 4,             -- more menu asks than this from one game are ignored
        drinkCooldownMs = 90000,       -- one free drink per player per this
        chat = true,                   -- false: no chat answers (the menu still works)
        author = "Brendan",
        color = { 255, 196, 64 },      -- his chat lines' colour (r, g, b)
        logEveryMs = 60000,
        -- r26c (0.18.2): he speaks every line (server/brendan_voice.lua: each line's clip in audio/brendan/). Each game
        -- that shows his bubble plays the line at the machine, so everyone there hears him.
        voice = true,                  -- false: bubbles and chat only, as in r25..r26b
        voiceRadius = 16.0,            -- the games this close to the machine play the line, fading to silence here ...
        voiceFull = 2.5,               -- ... from full volume this close
        voiceVolume = 1.0,
        voiceHeight = 1.45,            -- from his screen: this high over the machine's foot
    },

    -- r19 (0.12.0): Night City's doors that ask for a skill. Open77 starts every player as a fresh level-1 character
    -- (every attribute at its minimum: Body 3) and gives server resources no way to raise it; its client unlocks the
    -- city's doors, but a door that asks for a skill check (Force Open: Body 6 and up; Technical Ability) still offers
    -- only that check, so it stays shut for everyone. With this on, a player who presses the force key (the interact
    -- key, F, by default; rebindable under Pause > Settings > KEY BINDINGS) at a shut Night City door that the game
    -- leaves shut asks the server to force it (server/ncdoors.lua, client/ncdoors.lua). The server checks the request
    -- and opens the door in the game of every player in the same place (routing bucket) within shareRadius, the
    -- requester's included; a player who comes near within rememberMs gets it too. Never touched: the palace's own doors
    -- (they keep their rules, server/doors.lua: staff doors stay locked for guests), lift doors, sealed doors.
    -- r19b (0.12.1): each game forces the door step by step, reading it back after each step -- the game's own unlock and
    -- open (what open77_forcedoor's /forcedoor sends), a reset, the quest force-open, and last moving the door 3 m down
    -- into the floor -- and says what came of it; the player is told the outcome (not before), and the way that worked
    -- goes first in the other games.
    ncDoors = {
        enabled = true,
        command = "cp_ncdoors",        -- operators: /cp_ncdoors [status | list | on | off | clear]
        key = "F",                     -- the force key's default (each player can rebind it)
        reach = 3.0,                   -- the player stands this close (across) to the door, on its level (3 m up or down)
        shareRadius = 80.0,            -- the games of players within this of the door, in the same bucket, open it too
        rememberMs = 600000,           -- ... and those who come within it in the next 10 minutes
        perMinute = 20,                -- force requests one player may make a minute (and not two within half a second)
        locked = true,                 -- also doors the game still has locked (false: only shut, unlocked doors)
        staticDoors = true,            -- r19b: a scenery door (no door controller, named like a door: what /forcedoor drops
                                       -- into the floor) is moved 3 m down in the pressing player's game (false: left alone)
        permissions = nil,             -- nil: everyone; or a list (any one is enough), e.g. { "crystal_palace.staff" }
        -- Places and doors never forced: { x = , y = , z = , r = , name = "..." } spheres (world coordinates, metres)
        -- and door ids as the log prints them ("0x..."), e.g. exclude = { { x = -1430, y = 1257, z = 23, r = 15,
        -- name = "the club's back room" }, "0xFC85EAE29622BAC2" }.
        exclude = {},
        logEveryMs = 60000,            -- a summary line at most this often, when anything happened
    },

    -- r37.4: the Sky Studio rises out of the Sky Deck's floor and sinks back into its pit (server/studio.lua,
    -- client/studio.lua). Down, its white roof is the deck's floor; staff call it up and send it down -- E at the call
    -- point beside its door (within callRadius), or /cp_studio [up | down | state] (permissions below). Before it rises,
    -- anyone standing on its place is walked to the deck in front of its door; before it sinks, anyone inside is walked
    -- out and it waits clearMs. Each game draws it (one model, its lights, Cloud Nine's clouds, the DJ screens' panels) as
    -- its own props within `near` (and dz in height), every part moved together in the same frame on the server's clock.
    -- r37.6: its sector (STU) follows it -- up, its own place; down, its pit -- so its guard, its music (its own place to
    -- play music, full volume in it), its DJ booth's panel (E at the DJ's spot) and its screens work down there as up
    -- here. Proper collision: each game tries the game's glass meshes below for real collision where it stands (one
    -- test pane each, rays across it; the first solid one becomes its glass, logged with /cp_studio_client), and hides
    -- solid boxes in its counter, PA stacks, control post, media wall and chairs; while it rides they are drawn only. The
    -- r37.5 fence still keeps a player out of glass no mesh made solid. Its glass door slides open for anyone near it.
    -- Six chairs along its side walls (E sits down: server/seats.lua).
    studio = {
        enabled = true,
        permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" },
        riseMs = 9000,                 -- the ride up
        lowerMs = 9000,                -- the ride down
        clearMs = 2500,                -- before it sinks: everyone inside walked out, then this long
        callRadius = 2.2,              -- E at the call point works this close (across; within 2 m in height)
        startUp = false,               -- the resource starts with it down (true: up)
        near = 160.0,                  -- each game draws it this close (across) ...
        dz = 60.0,                     -- ... and within this much in height
        clouds = true,                 -- Cloud Nine's clouds under its ceiling
        barsNear = 40.0,               -- r37.5: the visualizer's bars dance this close (across)
        -- r37.6: optional -- glassMeshes = { { name = "...", mesh = "<.mesh>", mn = { x, y, z }, mx = { x, y, z },
        -- thin = "x" or "y" }, ... } (the mesh's own box, its thin axis) replaces the glass meshes tried for collision, in
        -- order; solidModel = "<a curated alias or a .mesh with collision>" is what the hidden solid boxes are made of
        command = "cp_studio",
    },

    -- r37.3: paying for things (server/money.lua): the Food Hall's vendors and the flights to the palace take the price from
    -- the player's account through the server's RP framework's exports. opx_infinity: add "crystal_palace" to its
    -- config/server.lua EXPORTS.WRITERS, or every purchase is refused (the log says so). provider = "none": all free.
    -- r39: the player picks the account in the food and flight menus (Eddies or Bank). opx_infinity answers every export
    -- with { ok = true, value = ... } or { ok = false, error = <code> }; its money types are EDDIES and BANK; its write
    -- exports need "crystal_palace" in its EXPORTS.WRITERS (config/server.lua) -- server/money.lua's payment check says
    -- at start whether it is ("money: opx_infinity: writes ADMITTED" / "writes REFUSED (export.callerDenied)").
    money = {
        provider = "opx_infinity",     -- the framework resource ("none": nothing is charged, no item is given)
        accounts = {                   -- what a player may pay with, in the menus' order (the first is the default)
            { id = "EDDIES", label = "Eddies", short = "eddies" },   -- opx_infinity's cash
            { id = "BANK", label = "Bank", short = "bank" },         -- opx_infinity's bank account
        },
        get = "GetMoney",              -- get(source, account) -> { ok, value = amount } (or a plain amount)
        remove = "RemoveMoney",        -- remove(source, account, amount, reason) -> { ok, value | error }
        add = "AddMoney",              -- add(source, account, amount, reason): a refund
        giveItem = "AddItem",          -- giveItem(source, item, count) -> { ok, value | error }: the food bought
        freeWithoutProvider = false,   -- true: while the framework is not running, serve for free (else nothing is sold)
        probeEveryMs = 15000,          -- the payment check at start: asked again this often until it has an answer
    },

    -- r37.3: the palace's benches and the Food Hall's stools, to sit on (server/seats.lua, client/seats.lua): E at one sits
    -- you down on the nearest free place (the posture on the floor under the seat), E again stands you up.
    seats = {
        enabled = true,
        command = "cp_seats",          -- operators: /cp_seats (who sits where)
        reach = 2.0,                   -- a place this close to the player (and reachDz up or down) is taken
        reachDz = 1.6,
        arrivalRadius = 1.0,           -- how close the body must come to the seat (its own collision stops it short)
        benchProfile = "chair",        -- the bench's posture (leaning back); "seated": upright
        stoolProfile = "barsit",       -- a stool at a counter
        sitMs = 600000,                -- the posture's length (stood up after)
        sitTries = 3,
    },

    -- r37.3: the Food Hall's six vendors (server/food.lua, client/food.lua, web/food.html). E at a venue's order point opens
    -- its menu; a dish costs its price (config.money) and gives the item; staff stock them up, set prices, open and close
    -- them. The stock and the prices are kept in the resource's store; the menus below are what each venue sells (a new
    -- dish starts with startStock). item: the RP framework's inventory item handed over (opx_infinity's: burrito, chips,
    -- coffee, nicola, water, kibble).
    food = {
        enabled = true,
        command = "cp_food",           -- operators: /cp_food [status | open <venue> | close <venue> | stock <venue> [n]]
        reach = 3.0,                   -- the menu opens this close to a venue's order point
        permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" },   -- the staff side
        startStock = 20, maxStock = 999, priceMax = 100000,
        defaultPrice = 25,             -- r39: what a dish without its own price costs
        currency = "eddies",
        gesture = "order",             -- the gesture a sale plays (an Open77 animation profile); nil: none
        menus = {
            sushi = {
                { id = "nigiri", label = "Salmon Nigiri", desc = "Six pieces, torched salmon, yuzu glaze.", price = 45, item = "burrito" },
                { id = "dragon", label = "Dragon Roll", desc = "Eel, avocado, tempura crunch.", price = 60, item = "burrito" },
                { id = "tuna", label = "Spicy Tuna Roll", desc = "Bluefin, chili mayo, scallion.", price = 52, item = "burrito" },
                { id = "miso", label = "Miso Soup", desc = "Tofu, wakame, dashi.", price = 15, item = "water" },
                { id = "tea", label = "Green Tea", desc = "Hot sencha.", price = 10, item = "water" },
            },
            ramen = {
                { id = "tonkotsu", label = "Tonkotsu Ramen", desc = "Pork bone broth, chashu, soft egg.", price = 55, item = "burrito" },
                { id = "miso", label = "Spicy Miso Ramen", desc = "Red miso, ground pork, chili oil.", price = 55, item = "burrito" },
                { id = "gyoza", label = "Gyoza", desc = "Six pan-fried dumplings.", price = 30, item = "chips" },
                { id = "edamame", label = "Edamame", desc = "Sea salt.", price = 15, item = "chips" },
                { id = "soda", label = "Nicola", desc = "Ice cold.", price = 12, item = "nicola" },
            },
            tacos = {
                { id = "asada", label = "Carne Asada Tacos", desc = "Three tacos, salsa verde, lime.", price = 35, item = "burrito" },
                { id = "pastor", label = "Al Pastor Tacos", desc = "Pork, pineapple, cilantro.", price = 35, item = "burrito" },
                { id = "burrito", label = "Burrito", desc = "Rice, beans, chicken, pico.", price = 40, item = "burrito" },
                { id = "nachos", label = "Nachos", desc = "Cheese, jalapenos, crema.", price = 25, item = "chips" },
                { id = "horchata", label = "Horchata", desc = "Cinnamon rice milk.", price = 12, item = "water" },
            },
            steakhouse = {
                { id = "ribeye", label = "Ribeye Steak", desc = "Dry-aged, garlic butter, fries.", price = 120, item = "burrito" },
                { id = "filet", label = "Filet Mignon", desc = "Red wine jus, mash.", price = 150, item = "burrito" },
                { id = "burger", label = "Palace Burger", desc = "Wagyu, cheddar, brioche.", price = 70, item = "burrito" },
                { id = "fries", label = "Truffle Fries", desc = "Parmesan, herbs.", price = 25, item = "chips" },
                { id = "soda", label = "Nicola", desc = "Ice cold.", price = 12, item = "nicola" },
            },
            noodles = {
                { id = "padthai", label = "Pad Thai", desc = "Rice noodles, shrimp, peanuts.", price = 45, item = "burrito" },
                { id = "lomein", label = "Lo Mein", desc = "Egg noodles, vegetables, soy.", price = 40, item = "burrito" },
                { id = "springroll", label = "Spring Rolls", desc = "Four, sweet chili.", price = 20, item = "chips" },
                { id = "dumplings", label = "Steamed Dumplings", desc = "Pork and chive.", price = 28, item = "chips" },
                { id = "bubbletea", label = "Bubble Tea", desc = "Taro, tapioca pearls.", price = 15, item = "water" },
            },
            cafe = {
                { id = "espresso", label = "Espresso", desc = "Double shot.", price = 12, item = "coffee" },
                { id = "cappuccino", label = "Cappuccino", desc = "Oat or whole milk.", price = 15, item = "coffee" },
                { id = "croissant", label = "Croissant", desc = "Butter, baked here.", price = 14, item = "chips" },
                { id = "bagel", label = "Bagel", desc = "Cream cheese, chives.", price = 16, item = "burrito" },
                { id = "smoothie", label = "Berry Smoothie", desc = "Strawberry, blueberry, yogurt.", price = 18, item = "water" },
            },
        },
    },

    -- r37.3: flights to the palace, booked at Orbital Air's desk in NCX Spaceport (server/flights.lua, client/flights.lua,
    -- web/flights.html): E at the desk opens the booking menu; pay for a class, scan your hand, watch the launch from the
    -- pad, and arrive seated in a shuttle cabin docked at the Sky Port -- stand up (E) and walk out through the airlock.
    flights = {
        enabled = true,
        command = "cp_flights",        -- operators: /cp_flights (bookings and the last flights)
        -- the desk: where the owner stood (2026-12-02), facing it
        desk = { name = "Orbital Air -- flights to the Crystal Palace", x = -3564.84, y = 384.03, z = 32.87, heading = 94.4 },
        reach = 2.6,                   -- the booking menu opens this close to the desk
        defaultPrice = 250,            -- r39: what a class without its own price costs
        classes = {
            { id = "economy", label = "Economy", price = 250, perks = "A seat aboard CP-7, the next departure." },
            { id = "business", label = "Business", price = 750, perks = "Priority boarding, a seat near the door." },
            { id = "first", label = "First Class", price = 2000, perks = "Board first; welcomed aboard by name." },
        },
        scanMs = 3000,                 -- the hand scan
        gesture = "raisehand",         -- the hand held up to the scanner (an Open77 animation profile); nil: none
        cooldownMs = 30000,            -- between one booked flight and the next (per player)
        -- (r42: the flight itself is the rocket ride: config rocket above)
        refundOnFail = true,           -- a flight that cannot board after it was paid for is refunded
    },

    -- r37.3: VANTA//OS on the monitoring office's operator desks and the maintenance security desk (server/vantaos.lua:
    -- the layout's vantaos stations placed through the open77_vantaos resource's exports; it must be started first)
    vantaos = {
        enabled = true,
        resource = "open77_vantaos",
        retryMs = 15000,               -- the resource not started yet: tried again this often (8 times)
        checkMs = 60000,                   -- r41: the consoles are counted this often; a missing one is put back
    },

    -- r41: the clothing stores (Atelier Crystal in the Galleria, Maison Orbitale in the Grand Hotel's lobby) and the
    -- palace's clothing spots (server/clothing.lua, client/clothing.lua; the layout's clothing.spots): the stores'
    -- fitting rooms, the Resort & Spa's changing room, the staff lockers, every penthouse's and staff residence's master
    -- wardrobe. provider "auto": opx_infinity running -> its own fitting room at ITS spots (deploy/opx/clothing_spots.lua
    -- lists ours for its config; /cp_clothing opx prints them); else open77_wardrobe_ui running -> a card at each spot,
    -- E opens Open77's wardrobe; else nothing. Or set "opx", "open77" or "none".
    clothing = {
        enabled = true,
        provider = "auto",
        command = "cp_clothing",       -- operators: /cp_clothing [status | spots | opx]
        reach = 2.5,                   -- the card shows (and the server opens) this close to a spot
        reachDz = 2.5,
        checkMs = 30000,               -- the provider is looked at again this often (and when either resource starts/stops)
        opxResource = "opx_infinity",
        wardrobeResource = "open77_wardrobe_ui",
        openEvent = "open77:wardrobe_ui:open",   -- what opens Open77's wardrobe in a player's game (its /wardrobe sends it)
        kinds = { store = true, changing = true, staff = true, home = true },     -- false: no card at that kind of spot
        staffPermissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" },   -- the staff lockers
    },

    log = {
        whereEveryMs = 60000,          -- one line per player on the station
        sectorChanges = true,          -- one line each time a player's game reports a new sector
    },

    -- 0.23.1: a player OFF the station in one of the palace's buckets -- the station's, a hotel room's, or their own
    -- private copy -- moved away by something that is not the palace (an admin's /send: opx_infinity respawns a player
    -- in the bucket they are in; a respawn after a death on the station, at a hospital in the bucket they died in;
    -- another resource's teleport) is put back in Night City's bucket where they stand, once `sightings` sweeps in a
    -- row (every everyMs) have seen them so, alive and not on one of the palace's own moves. Left in the station's
    -- bucket, nothing of Night City is theirs: on an RP server running opx_infinity the ripperdoc's chair (bucket 0)
    -- answered "Get closer to the chair." to a player sitting on it (2026-11-24). Every step is logged ("[crystal_palace] left behind: ..."), and
    -- mirrored to that player's game log; cp_status says how many were put back.
    leftBehind = {
        enabled = true,
        worldBucket = 0,               -- Night City's routing bucket (opx_infinity: ENTRY.BUCKET.WORLD, 0 as shipped)
        everyMs = 2000,                -- how often the server looks
        sightings = 2,                 -- how many looks in a row before they are put back (2: 2 to 4 s after the move)
    },
}

function CrystalPalace.distance(a, b)
    local dx, dy, dz = a.x - b.x, a.y - b.y, (a.z or 0) - (b.z or 0)
    return math.sqrt(dx * dx + dy * dy + dz * dz)
end

--- The NCX spot a position boards from (within ncx.boardRadius of the arrival or a board point): its name; or nil
--- and the distance to the arrival.
function CrystalPalace.ncxSpot(pos)
    local n = CrystalPalace.config.ncx
    if type(pos) ~= "table" or type(pos.x) ~= "number" then return nil, nil end
    local best, bestD = nil, math.huge
    for _, p in ipairs({ n.arrival, table.unpack(n.boardPoints or {}) }) do
        local d = CrystalPalace.distance(pos, p)
        if d <= n.boardRadius and d < bestD then best, bestD = p.name or n.name, d end
    end
    if best then return best end
    return nil, CrystalPalace.distance(pos, n.arrival)
end
