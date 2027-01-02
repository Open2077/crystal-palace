# open77_vantaos in the Crystal Palace

This is [Open2077/open77_vantaos](https://github.com/Open2077/open77_vantaos) 0.1.0 (MIT, its `LICENSE` beside this file)
as the palace's security consoles use it. Version 0.2.0 here: what the palace changed (r45):

- **The desktop opens over the whole screen.** 0.1.0 paints it on a screen prop in the world (`Open77.screens`), which
  shows nothing on game version 2.51: the consoles stayed dark. A station placed with `desk = true` has no props at all: its
  monitors are part of the palace's world (`generator/models/m_vanta.py`: three monitors, lit by their own pictures on
  every version), E sits the player down at them, the view goes up to the middle one, and the desktop opens as a page
  over the picture (`client/desk.lua`, `web/full.html`, `web/full.css`, `web/bridge.js`). E or Esc gets up again.
- **One page at a time.** The page exists only while somebody sits at a console; nothing is kept in graphics memory after.
- **The palace's own program** (`web/palace.js`): the station's 19 cameras with their pictures (`web/palace/camNN.jpg`, the
  palace as this project draws it), WATCH LIVE (`crystal_palace` shows that camera; E brings you back to the console), the
  sectors with who is in them, the checkpoints' last scans.
- `open77.lua`: `auto_start true` (the original says `false`), so the palace's consoles come up with the server.
- `shared/config.lua`: `desk` (the view), `model.raise`, `decor = {}`.

`crystal_palace`'s `server/vantaos.lua` places five consoles through the `place` export (the layout's `vantaos.stations`:
the monitoring office's four operator desks, the maintenance level's security desk). Load `open77_worldui` and
`open77_vantaos` in `server.jsonc`'s `resources.load` (the deploy kit does it: it lists `open77_worldui`, and its own
dependency `open77_interactions`, when the server has them unlisted, and leaves this copy out when the server has an
`open77_vantaos` of its own -- two resources of one name stop both).

Tests: `tests/vantaos_server_test.lua`, `tests/vantaos_e2e.py` (the real server, two players' games, the real page).
