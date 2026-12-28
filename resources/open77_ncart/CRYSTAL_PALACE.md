# open77_ncart in the Crystal Palace

This is open77_ncart 1.2.0, copied from its own repository (open77-ncart, commit 48c7658) by `deploy/tools/vendor_ncart.py`:
NCART in Night City as a resource of its own, with its stations' departure boards beside it (`open77_ncart_city`, an NCWE
world package). Three of its settings (`shared/config.lua`) differ here, where the palace runs too:

- `command = "citycart"`: the palace's own lines have `/ncart`;
- `baseGame.disableGates = false` and `baseGame.removeTrains = false`: the palace's `client/vanilla.lua` turns the game's own
  NCART gates off and takes its trains off the rails.

Nothing else is changed, and nothing is edited here: change it in open77-ncart and run the tool again (`tests/run_tests.py`
checks the copy against `deploy/tools/open77_ncart.sha256`). While it runs, `crystal_palace`'s own copy of the city's trains
(`server/citycart.lua`, `client/citycart.lua`) stands back, and its `/citycart` is handed on to this resource.
