#!/usr/bin/env bash
# Build the deploy kit from this repository: dist/cp-kit.tgz + dist/cp-kit.tgz.sha256
#
#   bash deploy/build-kit.sh            (from the repository root, or from anywhere: paths are resolved)
#
# The kit is what deploy/windows/Deploy-CrystalPalace.ps1 uploads and what deploy.sh installs:
#   deploy.sh  rollback.sh  tools/  resources/crystal_palace  resources/crystal_palace_world
#   resources/crystal_palace_casino  resources/crystal_palace_lights  resources/crystal_palace_skyport (r28)
#   resources/crystal_palace_ncart  resources/crystal_palace_xmas (r29)  resources/crystal_palace_theater (r30)
#   resources/crystal_palace_games  resources/open77_vantaos (r37.3: VANTA//OS, Open2077's, MIT)
#   resources/open77_ncart_city  resources/open77_ncart (r42: NCART in Night City, Open2077's)  SHA256SUMS
# deploy.sh refuses a kit whose files do not match SHA256SUMS. After building, copy dist/cp-kit.tgz and
# dist/cp-kit.tgz.sha256 next to the Windows runners (deploy/windows/) and run the .bat you want.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$ROOT/dist"
STAGE="$(mktemp -d)"
trap 'rm -rf "${STAGE:?}"' EXIT

say() { printf '[build-kit] %s\n' "$*"; }

for need in "$ROOT/deploy/deploy.sh" "$ROOT/deploy/rollback.sh" "$ROOT/deploy/tools" \
            "$ROOT/resources/crystal_palace/open77.lua" "$ROOT/resources/crystal_palace/web/brendan.html" \
            "$ROOT/resources/crystal_palace/audio/airlock_pressure_heart.mp3" "$ROOT/resources/crystal_palace/server/airlock.lua" \
            "$ROOT/resources/crystal_palace/client/airlock.lua" "$ROOT/resources/crystal_palace/client/audio.lua" \
            "$ROOT/resources/crystal_palace/web/audio.js" "$ROOT/resources/crystal_palace/web/audio.html" \
            "$ROOT/resources/crystal_palace/server/brendan_voice.lua" "$ROOT/resources/crystal_palace/audio/brendan/greet_01.mp3" \
            "$ROOT/resources/crystal_palace_world/open77.lua" \
            "$ROOT/resources/crystal_palace_world/dist/crystal-palace-world.zip" \
            "$ROOT/resources/crystal_palace_casino/open77.lua" "$ROOT/resources/crystal_palace_casino/dist/crystal-palace-casino.zip" \
            "$ROOT/resources/crystal_palace_lights/open77.lua" "$ROOT/resources/crystal_palace_lights/dist/crystal-palace-lights.zip" \
            "$ROOT/resources/crystal_palace_skyport/open77.lua" "$ROOT/resources/crystal_palace_skyport/dist/crystal-palace-skyport.zip" \
            "$ROOT/resources/crystal_palace/server/scanners.lua" "$ROOT/resources/crystal_palace/audio/checkpoint_scan.mp3" \
            "$ROOT/resources/crystal_palace/server/cctv.lua" \
            "$ROOT/resources/crystal_palace/server/cctv_view.lua" "$ROOT/resources/crystal_palace/client/cctv.lua" \
            "$ROOT/resources/crystal_palace/ui/cctv.rml" \
            "$ROOT/resources/crystal_palace_games/open77.lua" "$ROOT/resources/crystal_palace_games/shared/tables.lua" \
            "$ROOT/resources/crystal_palace_games/client/felt.lua" "$ROOT/resources/crystal_palace_games/shared/rails.lua" "$ROOT/resources/crystal_palace_games/ui/table.rml" \
            "$ROOT/resources/open77_vantaos/open77.lua" "$ROOT/resources/open77_vantaos/LICENSE" \
            "$ROOT/resources/crystal_palace/server/vantaos.lua" \
            "$ROOT/resources/crystal_palace/shared/rocket.lua" "$ROOT/resources/crystal_palace/server/rocket.lua" \
            "$ROOT/resources/crystal_palace/client/rocket.lua" "$ROOT/resources/crystal_palace/client/ship.lua" "$ROOT/resources/crystal_palace/client/launchpad.lua" "$ROOT/resources/crystal_palace/client/ncart_board.lua" \
            "$ROOT/resources/crystal_palace/shared/walkways.lua" "$ROOT/resources/crystal_palace/client/walkways.lua" \
            "$ROOT/resources/open77_ncart/open77.lua" "$ROOT/resources/open77_ncart/client/boards.lua"; do
  [ -e "$need" ] || { say "missing: $need"; exit 1; }
done

# the world package must be the one its export manifest describes (a stale zip would ship the wrong world)
want="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$ROOT/resources/crystal_palace_world/ncwe-export.json")"
have="$(sha256sum "$ROOT/resources/crystal_palace_world/dist/crystal-palace-world.zip" | cut -d' ' -f1)"
[ "$want" = "$have" ] || { say "crystal-palace-world.zip is not the exported package (sha256 $have, ncwe-export.json says $want)"; exit 1; }
want="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$ROOT/resources/crystal_palace_casino/ncwe-export.json")"
have="$(sha256sum "$ROOT/resources/crystal_palace_casino/dist/crystal-palace-casino.zip" | cut -d' ' -f1)"
[ "$want" = "$have" ] || { say "crystal-palace-casino.zip is not the exported package (sha256 $have, ncwe-export.json says $want)"; exit 1; }
want="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$ROOT/resources/crystal_palace_lights/ncwe-export.json")"
have="$(sha256sum "$ROOT/resources/crystal_palace_lights/dist/crystal-palace-lights.zip" | cut -d' ' -f1)"
[ "$want" = "$have" ] || { say "crystal-palace-lights.zip is not the exported package (sha256 $have, ncwe-export.json says $want)"; exit 1; }
want="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$ROOT/resources/crystal_palace_skyport/ncwe-export.json")"
have="$(sha256sum "$ROOT/resources/crystal_palace_skyport/dist/crystal-palace-skyport.zip" | cut -d' ' -f1)"
[ "$want" = "$have" ] || { say "crystal-palace-skyport.zip is not the exported package (sha256 $have, ncwe-export.json says $want)"; exit 1; }
# r29: NCART's and the Christmas set's packages (each its own NCWE world project): required -- the station list draws
# their trains with their meshes; r30: the Holo Opera House's (the North Lift's first stop opens onto it)
# r42: and the departure boards' of the city's NCART stations (open77_ncart_city, beside open77_ncart)
PKGS29=(crystal_palace_ncart crystal_palace_xmas crystal_palace_theater open77_ncart_city)
for r in "${PKGS29[@]}"; do
  [ -f "$ROOT/resources/$r/open77.lua" ] || { say "missing: resources/$r (export it from NCWE Studio)"; exit 1; }
  z="$(sed -n 's/^preload_mod "\(.*\)"$/\1/p' "$ROOT/resources/$r/open77.lua" | head -n 1)"
  want="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["sha256"])' "$ROOT/resources/$r/ncwe-export.json")"
  have="$(sha256sum "$ROOT/resources/$r/$z" | cut -d' ' -f1)"
  [ "$want" = "$have" ] || { say "$z is not the exported package (sha256 $have, ncwe-export.json says $want)"; exit 1; }
done
# r42: NCART in Night City is open77_ncart, copied from its own repository with the palace's settings
# (deploy/tools/vendor_ncart.py): its command must not be the palace's own (/ncart)
grep -q '^    command = "citycart",' "$ROOT/resources/open77_ncart/shared/config.lua" ||
  { say "resources/open77_ncart has not the palace's settings: run deploy/tools/vendor_ncart.py <open77-ncart checkout>"; exit 1; }
(cd "$ROOT/resources" && grep -v '/data/' "$ROOT/deploy/tools/open77_ncart.sha256" | sha256sum --quiet -c -) ||
  { say "resources/open77_ncart or open77_ncart_city was changed here: change it in open77-ncart and run deploy/tools/vendor_ncart.py"; exit 1; }

# Lua syntax check when a Lua compiler is around (luac5.4 / luac), skipped otherwise. Not the manifests: open77.lua
# is Open77's manifest language (auto_start true ...), which is not plain Lua.
LUAC="$(command -v luac5.4 || command -v luac || true)"
if [ -n "$LUAC" ]; then
  while IFS= read -r -d '' f; do "$LUAC" -p "$f" || { say "Lua syntax error: $f"; exit 1; }; done \
    < <(find "$ROOT/resources" -name '*.lua' ! -name 'open77.lua' -print0)
  say "Lua syntax ok ($LUAC)"
else
  say "no luac found: Lua syntax not checked (the tests in tests/ load every file)"
fi
bash -n "$ROOT/deploy/deploy.sh" && bash -n "$ROOT/deploy/rollback.sh"

cp "$ROOT/deploy/deploy.sh" "$ROOT/deploy/rollback.sh" "$STAGE/"
mkdir -p "$STAGE/tools" "$STAGE/resources"
cp "$ROOT"/deploy/tools/*.py "$ROOT"/deploy/tools/*.sh "$STAGE/tools/"
rm -f "$STAGE/tools/vendor_ncart.py"          # (this repository's own tool)
cp -R "$ROOT/resources/crystal_palace" "$ROOT/resources/crystal_palace_world" "$ROOT/resources/crystal_palace_casino" \
      "$ROOT/resources/crystal_palace_lights" "$ROOT/resources/crystal_palace_skyport" "$ROOT/resources/crystal_palace_ncart" \
      "$ROOT/resources/crystal_palace_xmas" "$ROOT/resources/crystal_palace_theater" "$ROOT/resources/crystal_palace_games" \
      "$ROOT/resources/open77_vantaos" "$ROOT/resources/open77_ncart_city" "$ROOT/resources/open77_ncart" "$STAGE/resources/"
find "$STAGE" -name '__pycache__' -prune -exec rm -rf {} +
# a resource's data/ (its Open77.kvp store, e.g. from a local server) is the server's own: never shipped
rm -rf "${STAGE:?}/resources/crystal_palace/data" "${STAGE:?}/resources/crystal_palace_world/data" "${STAGE:?}/resources/crystal_palace_casino/data" \
       "${STAGE:?}/resources/crystal_palace_lights/data" "${STAGE:?}/resources/crystal_palace_skyport/data" "${STAGE:?}/resources/crystal_palace_games/data" \
       "${STAGE:?}/resources/crystal_palace_ncart/data" "${STAGE:?}/resources/crystal_palace_xmas/data" \
       "${STAGE:?}/resources/crystal_palace_theater/data" "${STAGE:?}/resources/open77_vantaos/data" \
       "${STAGE:?}/resources/open77_ncart_city/data" "${STAGE:?}/resources/open77_ncart/data"
chmod 755 "$STAGE/deploy.sh" "$STAGE/rollback.sh"
(cd "$STAGE" && find . -type f ! -name SHA256SUMS -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS)

mkdir -p "$OUT"
tar --owner=0 --group=0 -czf "$OUT/cp-kit.tgz" -C "$STAGE" .
(cd "$OUT" && sha256sum cp-kit.tgz > cp-kit.tgz.sha256)
version="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace/open77.lua")"
world="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace_world/open77.lua")"
casino="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace_casino/open77.lua")"
lights="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace_lights/open77.lua")"
skyport="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace_skyport/open77.lua")"
games="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace_games/open77.lua")"
ncart="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace_ncart/open77.lua")"
xmas="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace_xmas/open77.lua")"
theater="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/crystal_palace_theater/open77.lua")"
vantaos="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/open77_vantaos/open77.lua")"
city="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/open77_ncart/open77.lua")"
citypkg="$(sed -n 's/^version "\(.*\)"/\1/p' "$ROOT/resources/open77_ncart_city/open77.lua")"
say "crystal_palace $version + crystal_palace_world $world + crystal_palace_casino $casino + crystal_palace_lights $lights + crystal_palace_skyport $skyport + crystal_palace_ncart $ncart + crystal_palace_xmas $xmas + crystal_palace_theater $theater + crystal_palace_games $games + open77_vantaos $vantaos + open77_ncart $city + open77_ncart_city $citypkg: $(wc -l < "$STAGE/SHA256SUMS") files"
say "$OUT/cp-kit.tgz  sha256 $(cut -d' ' -f1 "$OUT/cp-kit.tgz.sha256")"
