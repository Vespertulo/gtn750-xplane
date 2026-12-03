# GTN750.xpl: the panel as a native X-Plane plugin

A C++ X-Plane 12 plugin that replaces `server.py`, `cockpit.py` and `GTNTraining.lua`. It reads and writes datarefs and commands directly, drives the GPS flight plan through the XPLM flight plan API (X-Plane 12.1+), reads the navigation, scenery and elevation data from the X-Plane folder, and serves the same pages (`/`, `/g5`, `/avionics`) and API on port 8750. The web panel files are unchanged.

## Install (Windows)

Download `GTN750-plugin-windows-<version>.zip` from the repository's Releases page (or `GTN750-plugin-windows` from the latest run of the **X-Plane plugin** workflow, Actions tab), unzip it and copy the `GTN750` folder into `X-Plane 12\Resources\plugins\`. Then follow `GTN750\README.txt`. In short: remove `GTNTraining.lua` from FlyWithLua's Scripts folder, don't run `server.py` at the same time, start X-Plane in the C172 G1000 and open **Plugins > GTN 750 Panel > Show tablet addresses**.

Optional `GTN750\settings.txt` (see `settings-example.txt`): `port=8750`, `require_key=1`.

## Layout

| Path | What |
|---|---|
| `src/navdata.cpp` | `navdata.py` + `navigation.py`: airports, procedures, waypoints, airways, flight plan edits |
| `src/mapdata.cpp` | `mapdata.py`: imagery, elevation (DSF, 7z), relief, airport layouts, water, roads |
| `src/sim.cpp` | `cockpit.py`: datarefs, commands, G5/radio/engine state, controls; runs XPLM calls on X-Plane's main thread |
| `src/fms.cpp` | `GTNTraining.lua`: GPS flight plan sync, Direct-To, procedures |
| `src/server.cpp` | `server.py`: HTTP routes, pairing key |
| `src/main.cpp` | Plugin entry points, menu and address window |
| `third_party/` | X-Plane SDK headers + `XPLM_64.lib`, cpp-httplib, nlohmann/json, stb, 7-Zip LZMA SDK |

## Build

Windows (Visual Studio 2022): `cmake -S plugin -B build -A x64 && cmake --build build --config Release`, then `plugin/package.sh build/Release/GTN750.xpl` (Git Bash) assembles `dist/GTN750`.

Tests (Linux/macOS): `cmake -S plugin -B build -DGTN750_TESTS=ON && cmake --build build --target gtn750_test_server`, then `python plugin/tests/compare_with_python.py build/gtn750_test_server`. This runs the plugin against a stub XPLM and checks that it answers like `server.py` on the demo database.

Demo mode (no X-Plane) still uses the Python bridge: `run-demo.bat`.
