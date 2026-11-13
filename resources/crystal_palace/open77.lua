resource "crystal_palace"
version "0.5.1"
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
client_script "client/main.lua"

permissions { "players.teleport", "players.life.read", "players.screenfx", "world.environment", "network.events", "acl.read" }
