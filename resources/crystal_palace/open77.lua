resource "crystal_palace"
version "0.16.0"
auto_start true

-- The station's geometry (shared/station.lua, generated with the world build) runs on both sides: the server logs and
-- guards by sector, the players' games hold the space sky and report their sector. It must keep NO dependency: the
-- client refuses a dependency that has no client scripts, and that refusal stops every join.
shared_script "shared/station.lua"
server_script "shared/config.lua"
server_script "server/main.lua"
server_script "server/spawn.lua"
server_script "server/shuttle.lua"
server_script "server/hotel.lua"
server_script "server/lifts.lua"
server_script "server/monitor.lua"
server_script "server/doors.lua"
server_script "server/ncdoors.lua"
server_script "server/medbay.lua"
server_script "server/terrarium.lua"
client_script "client/main.lua"
client_script "client/lifts.lua"
client_script "client/monitor.lua"
client_script "client/zones.lua"
client_script "client/doors.lua"
client_script "client/ncdoors.lua"
client_script "client/terrarium.lua"

-- the live staff monitor's panel (client/monitor.lua) and the area-name banner (client/zones.lua), drawn with NativeUI
files { "ui/monitor.rml", "ui/zone.rml" }

-- players.animations.control: the shuttle's seats (the chair posture); players.life.falldamage: no fall damage while a
-- landing is watched; perspective.policy: the seated player's game holds third person until they stand up.
-- world.elevators: the server adopts the station's lifts (one lift for everyone); elevators.read: each game lists the
-- lifts around it for the server (client/lifts.lua). ui.vanilla.hud: a game without NativeUI shows the area's name as
-- Cyberpunk's own side toast (client/zones.lua). world.doors: each game finds the palace's doors around its player, shows
-- them open or shut as the server says and locks the staff doors for a guest (client/doors.lua); r19: and forces a shut
-- Night City door that asks for a skill (client/ncdoors.lua). input.actions: the force key (F, rebindable).
-- r20: players.stats.apply and players.damage.apply: the Medbay fills a player's health (server/medbay.lua).
-- r23: world.props: each game makes the Terrarium's snakes and iguanas as its own local props (client/terrarium.lua).
permissions { "players.teleport", "players.life.read", "players.life.falldamage", "players.animations.control",
              "players.screenfx", "world.environment", "network.events", "acl.read", "perspective.policy",
              "world.elevators", "elevators.read", "ui.vanilla.hud", "world.doors", "input.actions",
              "players.stats.apply", "players.damage.apply", "world.props" }
