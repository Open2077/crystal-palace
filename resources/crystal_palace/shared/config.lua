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

    -- NCX Spaceport at Morro Rock: Night City's end of the shuttle line.
    ncx = {
        name = "NCX Spaceport",
        arrival = { x = -2380.0, y = 365.0, z = 29.6, heading = 90.0 },   -- outside the gate at the end of the bridge
        pad = { x = -3847.16, y = 383.57, z = 27.29 },                    -- the launch pad (ep1 spaceport_landing_pad)
        boardRadius = 120.0,   -- /shuttle works this close to the arrival point or the pad
    },

    shuttle = {
        command = "shuttle",           -- open to every player
        boardSectors = { T1 = true, T3 = true, SH = true },   -- where /shuttle works on the station
        cooldownMs = 20000,            -- per player, between two flights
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
