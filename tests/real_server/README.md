# The kit and the rides on a real Open77 server

The Lua suites (`tests/run_tests.py`) test each side against a stand-in of the other. This goes the whole way, without a
game: Open77's own server with the deploy kit's resources on it, headless players on real connections (Open77's own bot
client), and in each of them **every client script** of `crystal_palace` and `open77_ncart` running in a stand-in of the
game that draws a frame as Cyberpunk 2.51 does (`game.lua`).

| File | What it is |
|---|---|
| `real_server.py` | a server folder with an earlier palace installed; `deploy.sh` and `rollback.sh` of a kit run on it as root, through a `systemctl` that really starts and stops the server; its console |
| `ride_bots/` | the players: Open77's bot client, its body and its events moved over stdin/stdout (C#, built from an Open77 checkout) |
| `e2e.py`, `game.lua` | a player: the connection, a Lua state for each client resource, one body, one screen |
| `rides_test.py` | six players: the rocket up (two together) and down, both NCARTs, a change of lines, views, standing up, a resource restarted and a player gone under way |

```bash
export OPEN77_SRC=/path/to/open77            # its server built: dotnet build server/Open77.Server.slnx -c Release
export OPEN77_DOTNET=/path/to/dotnet         # the .NET 10 runtime
export REAL_SERVER_DIR=/tmp/cp-real-server   # the server folder and the logs

dotnet build ride_bots/RideBots.csproj -c Release -p:Open77Src=$OPEN77_SRC -o $REAL_SERVER_DIR/ride_bots
bash ../../deploy/build-kit.sh
sudo -E python3 real_server.py setup 89336b8               # r41's palace on it (any commit)
sudo -E python3 real_server.py deploy ../../dist/cp-kit.tgz
sudo -E python3 rides_test.py                              # about eight minutes; --frames: an Open77 with framed placements
sudo -E python3 real_server.py rollback
sudo -E python3 real_server.py stop
```

`deploy.log`, `deploy-server.log`, `rollback.log`, `rides-client.log` and the server's own log are in `REAL_SERVER_DIR`.
`tests/fixtures/deploy_r42_start.log`, which `tests/deploy_rehearsal.py` plays, was taken from such a run.

What it does not show: the picture, the sounds, the engine's own streaming and frame rate. Those are for the game.
