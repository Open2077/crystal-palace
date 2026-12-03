# open77_vantaos in the Crystal Palace

This is [Open2077/open77_vantaos](https://github.com/Open2077/open77_vantaos) 0.1.0 (MIT, its `LICENSE` beside this file),
copied as it is, with two changes:

- `shared/config.lua`: the console's screen props stand 0.81 m up (`model.raise`) and it brings no desk of its own
  (`decor = {}`) -- the palace's consoles stand on the palace's own desks;
- `open77.lua`: `auto_start true` (the original says `false`: started only by `ensure open77_vantaos`), so it starts with
  the server once it is in `resources.load` and the palace's consoles come up on their own.

`crystal_palace`'s `server/vantaos.lua` places five consoles through its `place` export (the layout's `vantaos.stations`:
the monitoring office's four operator desks, the maintenance level's security desk). Load `open77_worldui` and
`open77_vantaos` in `server.jsonc`'s `resources.load` (the deploy kit does it: it lists `open77_worldui`, and its own
dependency `open77_interactions`, when the server has them unlisted, and leaves this copy out when the server has an
`open77_vantaos` of its own -- two resources of one name stop both). The screen needs game build 2.5 (Open77's
world screens); on 2.31 the console's body shows and its screen stays dark.
