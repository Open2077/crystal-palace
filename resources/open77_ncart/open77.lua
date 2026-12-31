-- open77_ncart: NCART in Night City -- the game's own metro made one networked system that every player shares.
--
-- Six lines on the city's own rails, 19 stations, one train a line on the server's clock: every game draws the same
-- trains in the same places, the server plans each journey (changes included), keeps a seat for every rider and carries
-- them in the train; the base game's own NCART gates and trains are switched off so they do not run beside it.
-- No game mod of its own: the trains and the car's interior are the game's own models. The departure boards in the stations'
-- halls are the world package open77_ncart_city's (optional: without it on the server everything else works as it is).
resource "open77_ncart"
version "1.2.1"
auto_start true

-- the settings, the network and its timetable: both sides
shared_script "shared/config.lua"
shared_script "shared/network.lua"
shared_script "shared/timetable.lua"
shared_script "shared/boards.lua"
-- the server: the log, notifications and guarded moves; the clock the games ask for; the journeys
server_script "server/core.lua"
server_script "server/clock.lua"
server_script "server/journeys.lua"
-- the players' games: the clock; where a rider's views stand; the trains, the station cards, the stop list and the ride; the
-- departure boards' times; the base game's NCART off; a set-down's landing in the game's log
client_script "client/clock.lua"
client_script "client/rig.lua"
client_script "client/trains.lua"
client_script "client/boards.lua"
client_script "client/basegame.lua"
client_script "client/landing.lua"

-- the stop list and the ride's strip (NativeUI)
files { "ui/ncart.rml", "ui/banner.png" }

-- What the scripts call, and the permission each needs:
--   server/core.lua, server/journeys.lua: players.teleport (moving the rider, setting them down), players.life.read (the
--     landing watch: a player who died is not put back), players.life.falldamage (no fall damage while riding and
--     landing), players.life.visibility, players.life.ghost and players.life.freeze (the rider's body in the car:
--     non-solid, held still, and hidden from the other games where it cannot be seen seated), players.animations.control
--     (the rider seated in their seat on every game: a framed placement in their car's frame), network.events (the
--     journeys' and the clock's events);
--   client/trains.lua: world.props (the trains and the car's interior, this game's own props; each car's frame for the
--     seated riders needs none), camera.script (the view in the car), players.local.visibility (the rider's own avatar off
--     their screen in the seat's view), player.travel (the body moved with the car every frame), players.controls (the mouse
--     kept from turning the body meanwhile), screen.effects (the
--     fades at the doors), input.actions (E, V and G, rebindable), audio.play and world.effects (the game's own NCART
--     sounds: Open77.sfx is behind world.effects -- 1.1.1's rides logged permission_denied:world.effects);
--   client/boards.lua: world.props (the boards' strips of numerals, this game's own props);
--   client/basegame.lua: world.devices (the base game's NCART gates' prompts), vehicles.read and vehicles.adopt (its own
--     trains found round the player and handed back to the population system), world.query (a 5 m look round the player:
--     Open77's vehicle scan runs only once a world query has proven its reading of the engine, and a census of what is
--     round the player every 30 s).
-- The station cards (native anchors), the stop list (NativeUI) and the notifications need none of their own.
permissions { "players.teleport", "players.life.read", "players.life.falldamage", "players.life.visibility",
              "players.life.ghost", "players.life.freeze", "players.animations.control", "network.events",
              "world.props", "camera.script", "players.local.visibility", "player.travel", "players.controls",
              "screen.effects", "input.actions", "audio.play", "world.effects", "world.devices", "vehicles.read",
              "vehicles.adopt", "world.query" }
