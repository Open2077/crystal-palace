-- Crystal Palace table games (r21): blackjack, Texas hold'em, roulette, craps and baccarat at every table of the
-- Galleria Casino and ring L's casino halls, played with casino chips (the casino's own play chips: a wallet per
-- player, a daily top-up at the cashier's window -- never the server's money).
--
-- The server deals (server/*.lua); each player's game shows the prompt at a free seat, sits the player down, frames
-- the felt with a table camera, draws the cards, chips, wheel, ball and dice on the table (client/*.lua) and puts the
-- table's screen up (web/: buttons and keys for every bet and decision).
--
-- The models (cards, chips, dice, the ball, the dealer button, the pucks, the roulette layout and the baccarat felt)
-- come with the casino's packages (crystal_palace_casino and crystal_palace_world): nothing to preload here.
resource "crystal_palace_games"
version "1.3.0"
auto_start true

-- the tables (generated with the world build), the rules, the settings: both sides
shared_script "shared/tables.lua"
shared_script "shared/rules.lua"
shared_script "shared/config.lua"
-- r29: pool -- the table, the balls' physics and the 8-ball rack (the server simulates, the games replay)
shared_script "shared/pool.lua"
-- r36: the slot machines -- every machine (generated with the world build), then the four games, their reels, lines and
-- paytables (the server spins, the screen draws); shared/slots.lua makes the machines one-seat tables
shared_script "shared/slots_data.lua"
shared_script "shared/slots.lua"
server_script "server/main.lua"
server_script "server/wallet.lua"
server_script "server/blackjack.lua"
server_script "server/baccarat.lua"
server_script "server/roulette.lua"
server_script "server/craps.lua"
server_script "server/poker.lua"
server_script "server/pool.lua"
server_script "server/slots.lua"
client_script "client/main.lua"
client_script "client/camera.lua"
client_script "client/props.lua"

-- the table's screen: client/main.lua makes it itself (layer menu, kept visible: it hides its own content)
web_files { "web/index.html", "web/style.css", "web/app.js", "web/pool.js", "web/slots.js", "web/cards/*.webp" }
web_ui_auto_create false

-- network.events: the asks and the table's play (and Open77.notifications for command replies);
-- players.animations.control: the seat postures (chair, bar stool, standing at the ring L tables);
-- acl.read: staff and admin commands (/cp_tables, /cp_chips); camera.script: the table cameras; world.props: the
-- cards, chips, wheel, ball and dice on the felt; input.actions: the E key and holding a seated player still.
permissions { "network.events", "players.animations.control", "acl.read", "camera.script", "world.props", "input.actions" }
