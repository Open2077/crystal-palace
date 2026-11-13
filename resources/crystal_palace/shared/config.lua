-- Crystal Palace: configuration (server side; loaded after shared/station.lua, before server/*.lua).
-- Where things are on the station comes from shared/station.lua (generated with the world build); this file holds
-- the choices: the station's routing bucket and sky, Night City's end of the shuttle line, flight timing, who may
-- enter the staff areas, the hotel's buckets, and logging.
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
    spawn = {
        onJoin = true,
        point = { name = "here", label = "Here", x = -14997.08, y = 10479.86, z = 15416.00, heading = 359.3 },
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

    shuttle = {
        command = "shuttle",           -- open to every player
        aliases = { "cp_shuttle" },    -- the same command under another name (in case another resource owns /shuttle)
        boardSectors = { T1 = true, T3 = true, SH = true },   -- the Sky Port: where the shuttle hint is shown
        boardAnywhere = true,          -- /shuttle anywhere on the station flies down (false: only in boardSectors)
        cabinRadius = 12.0,            -- during a flight down, this close to the cabin still counts as aboard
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
    -- action "eject": moved back to the Sky Deck; "warn": a notice and a log line, nothing else.
    guards = {
        dome = { label = "The Head Admin Dome", action = "eject",
                 permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
        admin = { label = "Head Admin office", action = "eject", permissions = { "crystal_palace.admin", "command.cp_go" } },
        staff = { label = "Staff area", action = "warn",
                  permissions = { "crystal_palace.staff", "crystal_palace.admin", "command.cp_go" } },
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

    log = {
        whereEveryMs = 60000,          -- one line per player on the station
        sectorChanges = true,          -- one line each time a player's game reports a new sector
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
