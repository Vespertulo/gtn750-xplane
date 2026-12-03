# Garmin GTN 750, GFC 500 and G5 style panel for X-Plane 12, for Windows and Android tablets

A web panel for instrument practice at home: a GTN 750-style navigator on a tablet with a GFC 500-style autopilot controller and an engine monitor beside it, and two G5-style flight instruments on a phone. X-Plane 12 flies the airplane; the panel reads and controls it live through a native X-Plane plugin, or through a small Python bridge.

> **This fork runs on Windows and is used with an Android tablet.** It is based on [arturodz/gtn750-xplane](https://github.com/arturodz/gtn750-xplane) by Arturo Díaz, which was written for a **Mac** with an **iPad** and an iPhone. All the panel itself is his work; this fork adds a native Windows plugin for X-Plane, Windows support for the Python bridge, a demo mode, a radio stack page, and what it takes to use the panel from Chrome on an Android tablet or phone. The original still works on a Mac; see [On a Mac](#on-a-mac).

Overview with screenshots of the original: https://arturodiaz.com/gtn750/

**Unofficial.** A personal training aid for home simulator use, built for my own IFR training. It is not affiliated with, endorsed by or derived from the software of Garmin Ltd. or J.P. Instruments. GTN, GFC and G5 are Garmin trademarks and EDM is a J.P. Instruments trademark. Not for real-world navigation.

## Quick start (demo, no X-Plane)

Try the panel on your tablet in a minute, without X-Plane:

1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/) and tick **"Add python.exe to PATH"** in the installer.
2. Download or clone this repository, open its folder and double-click **`run-demo.bat`**. If Windows Firewall asks, allow Python on **private networks**.
3. The window prints the addresses to open, such as `http://192.168.1.20:8750/`. Open that address in Chrome on the Android tablet, on the same Wi-Fi as the PC.
4. Tap the **panel key** (right bezel of the GTN, between HOME and D➜) to switch between the GTN 750, the G5s and the Radios.

To fly with X-Plane instead, install the plugin as described below.

## What you need

- A **Windows** PC running **X-Plane 12.1 or later**. Any aircraft whose GPS X-Plane runs itself works: the default G1000 aircraft, the steam-gauge ones with a GNS 430/530, and FMS aircraft. Add-ons with their own avionics (a third-party GTN or G1000) may not take the flight plan. The Laminar Cessna 172 SP G1000 is the most tested.
- An **Android tablet** for the GTN, autopilot and engine monitor, and optionally a phone for the two G5s, on the same Wi-Fi as the PC. Chrome on Android works; so does any modern browser, including one on the PC itself, or an iPad and iPhone as in the original.
- Optional: current navigation data in X-Plane (for example a Navigraph subscription installed with their FMS Data Manager). Without it you get the older cycle that ships with X-Plane.

With the plugin, that is all. The Python bridge (the fallback, and demo mode) also needs **Python 3.10+** from python.org with "Add python.exe to PATH" ticked, and with X-Plane the **FlyWithLua** plugin.

## Install the plugin (no Python)

`GTN750.xpl` is a regular X-Plane plugin that serves the panel itself. It needs no Python, no FlyWithLua and no ImageMagick.

1. Close X-Plane.
2. Download **GTN750-plugin-windows-&lt;version&gt;.zip** from the latest [release](https://github.com/Vespertulo/gtn750-xplane-windows/releases). To try a newer build than the latest release, download **GTN750-plugin-windows** from a successful run of the [X-Plane plugin workflow](https://github.com/Vespertulo/gtn750-xplane-windows/actions/workflows/plugin.yml) instead (open the run, then Artifacts at the bottom; you need to be signed in to GitHub, and a download is kept for 90 days).
3. Unzip it and copy the **`GTN750`** folder into `X-Plane 12\Resources\plugins\`. You should end up with `X-Plane 12\Resources\plugins\GTN750\win_x64\GTN750.xpl`.
4. If you used the Python bridge before, delete `GTNTraining.lua` from `X-Plane 12\Resources\plugins\FlyWithLua\Scripts\`, and don't run `server.py` while X-Plane runs: both use port 8750.

## Run with the plugin

1. Start X-Plane and load a flight in any aircraft with a GPS (the **Cessna 172 SP G1000** is the most tested).
2. Open **Plugins → GTN 750 Panel → Show tablet addresses**. It lists the GTN 750, G5s and Radios addresses, such as `http://192.168.1.20:8750/`.
3. Open the GTN address in Chrome on the Android tablet, and the G5s address on the phone. If Windows asks whether X-Plane may use the network, allow **private networks**.
4. For a full screen, tap the full-screen key at the bottom of the GTN bezel (bottom right on the G5 page); tap it again to leave. Or in Chrome open the ⋮ menu → **Add to Home screen** and open the panel from that icon, which starts it full screen every time.

Any device on your local network can control the simulator. To require a key instead, copy `settings-example.txt` in the `GTN750` folder to `settings.txt` and set `require_key=1` (the port can be changed there too). Then open `http://localhost:8750/pair` in a browser on the PC and open the address it shows on each device. X-Plane's `Log.txt` has the plugin's messages, on lines starting with `GTN750`.

The bezel and screen keep the unit's native 600 × 708 pixels and scale as a whole. Landscape puts the autopilot and engine monitor in a column beside the GTN; portrait puts them underneath.

## Python bridge (fallback)

The original way to run the panel, and what demo mode uses. Use it if the plugin doesn't work for you, or on a Mac. The commands below are for **PowerShell**. Replace `C:\X-Plane 12` with your X-Plane folder if it is elsewhere.

1. Get the code, with [Git for Windows](https://git-scm.com/download/win):
   ```powershell
   git clone https://github.com/Vespertulo/gtn750-xplane-windows.git
   cd gtn750-xplane-windows
   ```
   Or download the ZIP from GitHub (Code → Download ZIP) and extract it.
2. Install FlyWithLua and the script. From the repository folder:
   ```powershell
   copy GTNTraining.lua "C:\X-Plane 12\Resources\plugins\FlyWithLua\Scripts\"
   mkdir "C:\X-Plane 12\Output\GTNTraining"
   ```
   X-Plane's built-in web API, which the bridge uses, is on by default and listens on port 8086 on the PC only. If you turned it off, turn it back on in X-Plane's Network settings.
3. Remove the `GTN750` plugin folder from `X-Plane 12\Resources\plugins\` if you installed it, since both use port 8750.
4. Start X-Plane and load a flight in any aircraft with a GPS. If X-Plane was already running when you copied the script, reload FlyWithLua's scripts from its menu.
5. Start the bridge from the repository folder, passing your X-Plane folder:
   ```powershell
   python -X utf8 server.py "C:\X-Plane 12"
   ```
   `-X utf8` makes Python read X-Plane's data files as UTF-8. The first time, allow Python through Windows Firewall on **private networks** when asked.
6. The window prints the addresses to open on the tablet and phone. You can also find the PC's IP address with `ipconfig`, under "IPv4 Address".

To require a key, add `--require-key` to the command, open `http://127.0.0.1:8750/pair` in a browser on the PC, and open the address it shows on each device, with the PC's IP address in place of the `.local` name. For the satellite map background, install [ImageMagick](https://imagemagick.org/script/download.php#windows) and tick "Add application directory to your system path" (the plugin doesn't need it).

### On a Mac

The plugin is Windows only, but the Python bridge still works on a Mac. Use `cp GTNTraining.lua ~/"X-Plane 12/Resources/plugins/FlyWithLua/Scripts/"` and `mkdir -p ~/"X-Plane 12/Output/GTNTraining"`, then `python3 server.py` (it looks in `~/X-Plane 12` unless you pass a folder) or `python3 server.py --demo`. Devices can use the Mac's `.local` name, from System Settings → General → Sharing → Local hostname.

## Demo mode (no X-Plane)

To try the panel without X-Plane, double-click `run-demo.bat` in the repository folder, or run:

```powershell
python server.py --demo
```

In a Git clone, `run-demo.bat` first pulls the latest changes of the current branch. Nothing else is needed: no X-Plane, no FlyWithLua, no navigation data.

The bridge then uses a small bundled sample database (David, Panama, a few nearby airports and the RNAV 04 approach into MPDA) and a simulated C172 instead of the simulator. The airplane starts 10 NM before ENLIX on autopilot, flies the approach, the missed approach and two laps of the hold at ESLEK, and then starts over (about 30 minutes a round). The window prints the addresses to open on the tablet (`http://<PC IP address>:8750/`) and phone (`/g5`); allow Python through the firewall on private networks if asked.

**Two G5s on your phone, in demo mode.** The G5 page runs from the same demo: start it as above, then on the phone open `http://<computer IP>:8750/g5` (the "G5s" address the terminal prints). Both instruments show the simulated airplane live: attitude, airspeed and altitude tapes, the HSI with the GPS course and glide path, and a bit of light chop so they move on straight legs. The status line at the bottom says "Demo". The knobs work too: heading bug, baro (the altitude tape follows it) and altitude, plus course when the GTN is on VLOC or GPS OBS. During the approach the demo pilot sets the selected altitude to each step-down altitude, so a change to the altitude knob there is overridden. The tablet (GTN) and the phone (G5s) can be open at the same time and show the same flight.

**The radio stack, in demo mode.** Open `http://<computer IP>:8750/avionics` (the "Radios" address the terminal prints) on the tablet. It shows an audio panel, COM 1 / NAV 1, COM 2 / NAV 2, a transponder, a DME and an ADF, and fills the screen without scrolling in either orientation (two columns in landscape). In the demo, NAV 1 and NAV 2 are on the DAVID VOR/DME (114.30), so the DME counts down the distance, ground speed and minutes to the station; tune a NAV to anything else and the DME shows dashes.

**Switching panels.** Each page has a small panel key: on the GTN it is on the right bezel between HOME and D➜, on the G5 and radio pages it is in the bottom-left corner. Tap it and pick GTN 750, G5 or Radios. If the page was in full screen, the next page shows "Tap to return to full screen", because browsers leave full screen when the page changes; one tap turns it back on. From a Home Screen icon the panel stays full screen with no extra tap.

The panel works as with X-Plane: autopilot keys and knobs, radios, transponder, Direct-To, flight plan edits and loading or activating the approach all act on the simulated airplane. With HDG selected it follows the heading bug; otherwise it keeps flying the GPS flight plan, even with the autopilot off. The sample data is approximate and partly made up, so use it for trying the panel, not for navigation. The map has no satellite or terrain background in demo mode.

## Using it

### GTN 750

- **Home** opens the pages: Map, Terrain, Flight Plan, PROC, Nearest, Waypoint Info, Utilities, System. The bezel **HOME** key returns here (hold it for the map) and **Direct-To** opens Direct-To from anywhere.
- **Map**: tap the north arrow for Track Up / North Up, **In/Out** to change range, the four corner fields to choose their data, and the leg strip to open the flight plan. **CDI** switches GPS / VLOC and **OBS** toggles OBS (or unsuspends).
- **Flight Plan**: tap a row for Waypoint Options (activate leg, insert before/after, move, along-track offset, load airway, hold at waypoint, Direct-To, remove). Origin, Destination and Add Waypoint are under the list.
- **PROC**: Departure, Arrival and Approach. Choose the airport, procedure, runway and transition from the list pages, check the sequence and the preview map, then **Load** (or **Load Approach & Activate**). Activate Vectors To Final and Activate Missed Approach are on the PROC page.
- **Direct-To**: pick the waypoint with the keypad, from the flight plan (FPL) or from the nearest airports (NRST APT), optionally set a **Course To**, then **Activate**. **Hold** opens Hold at Waypoint: course, inbound/outbound, turn direction and leg time, then **Load Hold**. A pilot-defined hold is flown as a racetrack of waypoints in the flight plan and shows as one "Hold at …" row; remove it from that row's options.
- **Nearest** lists airports, intersections, VORs and NDBs. Tapping one opens its **Waypoint Info** page (info, preview, procedures, runways, frequencies). Press Direct-To there to go to it.
- **COM / NAV**: tap the active frequency to swap it with standby. Tap the standby frequency to tune: type digits only (2-1-5 gives 121.500), **Enter** sets standby, **XFER** sets it and makes it active, **Find** lists recent, nearest, flight plan and saved frequencies.
- **XPDR**: tap the code to enter a squawk or change mode. **Audio Panel** and **Intercom** open their pages from the top strip.

### GFC 500

Tap a mode key to engage it; armed and active modes are lit. Drag the **HDG** and **ALT SEL** knobs to turn them (the airplane follows while you drag), tap a knob for a keypad, hold it to sync to the current heading or altitude. Drag the wheel toward UP or DN to change the VS or IAS reference.

### Engine monitor

RPM and manifold pressure dials, EGT and CHT bars per cylinder with the CHT limit, oil and fuel flow gauges, and fuel used, remaining and endurance. Tap a cylinder to select it. Limits come from the aircraft loaded in X-Plane. A TIT column appears on turbocharged engines.

### G5s (phone)

Attitude on one, HSI on the other. Turn a knob by dragging on it; tap it for the menu (heading, course, altitude, baro). On the HSI, **CTR** centres the needle, and holding the knob syncs the heading bug.

### Radio stack (`/avionics`)

An original, generic radio stack for X-Plane's standard radios, whichever aircraft is loaded:

- **Audio panel**: COM 1 MIC / COM 2 MIC choose the transmitter; COM 1, COM 2, NAV 1, NAV 2, ADF, DME and MKR toggle what you hear. The O, M and I lamps light over marker beacons.
- **COM / NAV**: the knobs tune the standby frequency. Tap or hold the outer ring for MHz and the center for kHz; the left half goes down, the right half up (a mouse wheel turns kHz, Shift+wheel MHz). Tap a standby frequency to type it. **⇄** swaps active and standby. Under NAV active is the station identifier when one is received.
- **Transponder**: OFF / SBY / ON / ALT, four digit keys for the code (CLR deletes a digit), VFR for 1200 and IDENT. In ALT the window shows the pressure altitude being reported.
- **DME**: N1 / N2 picks the receiver, FREQ / GS/T picks what the window shows next to the distance (the NAV frequency, or ground speed and minutes to the station).
- **ADF**: ON/OFF, ADF (antenna or ADF mode), BFO, FRQ ⇄ to swap, FLT/ET for the flight and elapsed timers and SET/RST to restart the elapsed timer. The knob tunes the standby in 10 kHz (ring) and 1 kHz (center) steps; tap the standby to type it.

Tap the status line at the bottom for these hints on the tablet.

## Navigation data

The panel reads the same data X-Plane uses: `Custom Data` in the X-Plane folder if you have installed a cycle there, otherwise X-Plane's default data. After installing a new cycle, restart X-Plane; the plugin or the bridge picks it up on its own.

## Troubleshooting

- **The tablet cannot open the page**: check that the tablet and the PC are on the same Wi-Fi, and that you typed the PC's current IP address (it can change after a restart; the plugin's Show tablet addresses window and the bridge always print the current one). Type `http://` in front, since Chrome may otherwise search for it.
- **The page works on the PC but not on the tablet**: Windows Firewall is blocking the panel. Open Windows Security → Firewall & network protection → Allow an app through firewall, and tick **Private** for **X-Plane** (plugin) or **Python** (bridge and demo). Also check that Windows treats your Wi-Fi as a **Private** network (Settings → Network & internet → Wi-Fi → your network).
- **No "GTN 750 Panel" in X-Plane's Plugins menu**: check the folder layout (`Resources\plugins\GTN750\win_x64\GTN750.xpl`, with the `web` folder next to `win_x64`) and that X-Plane is 12.1 or later. Look for `GTN750` lines in X-Plane's `Log.txt`.
- **The plugin window says "Port 8750 is busy"**: `server.py` or `run-demo.bat` is still running. Close it, then reload plugins or restart X-Plane.
- **"python is not recognized"** (bridge and demo): Python is not on the PATH. Run the python.org installer again, choose Modify, and tick "Add Python to environment variables", or use `py` instead of `python`.
- **Chrome's address bar stays on screen**: tap the full-screen key on the panel, or add the panel to the home screen (⋮ → Add to Home screen) and open it from that icon. If the bars come back after switching panels, tap "Tap to return to full screen".
- **"X-Plane offline" or dashes everywhere**: no flight is loaded. With the bridge, also check that X-Plane's web API is on in its Network settings.
- **Loading a procedure or flight plan change fails**: the aircraft has no GPS that X-Plane runs (some add-ons replace it with their own). With the bridge, also check that `GTNTraining.lua` is loaded (FlyWithLua's menu) and that `Output\GTNTraining` exists in the X-Plane folder.
- **A UnicodeDecodeError when the bridge reads X-Plane's data**: start it with `python -X utf8`, as above.
- **Keys do nothing and a "read only" banner shows**: pairing is on (`require_key=1` in the plugin's `settings.txt`, or `--require-key` for the bridge); pair the device as described above.

## Development

`plugin/` is the native plugin (C++): it replaces `server.py`, `cockpit.py` and `GTNTraining.lua` and serves the same pages and API. The [X-Plane plugin workflow](.github/workflows/plugin.yml) builds it on Windows and checks that it answers like `server.py` on the demo database; build and test steps are in [plugin/README.md](plugin/README.md).

`server.py` serves the pages and talks to X-Plane's web API (port 8086) and UDP data output (port 49000). `demo.py` stands in for both in demo mode: it writes the sample data in X-Plane's file formats and answers the same web API calls from a simulated airplane. `GTNTraining.lua` edits the GPS flight plan from inside the simulator. Front-end code is plain JavaScript and CSS with no build step.

Tests run against the local bridge and never write to the simulator. The commands below are for Git Bash; in PowerShell, set `$env:NODE_PATH = "<folder with playwright-core>"` first and drop the `NODE_PATH=` prefix:

```sh
python test_navigation.py
NODE_PATH=<folder with playwright-core> node test_panel.cjs
NODE_PATH=<folder with playwright-core> node automation/test_navigation_touch.cjs
NODE_PATH=<folder with playwright-core> node automation/test_g5.cjs
```

`automation/test_avionics.cjs` changes the radios, so it refuses to run unless the bridge was started with `--demo`.

`automation/test_switcher.cjs` checks the panel key on all three pages; it only reads, so it runs against the demo or X-Plane.

`automation/test_approach_touch.cjs` is different: it loads an approach into the running simulator on purpose.

To make a release, set the version in `project(GTN750Panel VERSION ...)` in `plugin/CMakeLists.txt`, merge it, then push a matching tag (for example `git tag v0.1.0 && git push origin v0.1.0`). The [Release workflow](.github/workflows/release.yml) builds the plugin and attaches the zip to a draft release; publish the draft on GitHub when it looks right. Third-party licenses are in [THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt), which ships in the plugin zip.

Working notes from the build are in [docs/NOTES.md](docs/NOTES.md).

## Limits

The panel works with any aircraft that uses X-Plane's own GPS; it was developed on the Laminar C172 G1000. On other aircraft the G5 shows speed arcs from the aircraft's Plane Maker limits but no Vr/Vx/Vy bugs, and buttons the aircraft lacks (for example VNAV on a GNS 430) report an error instead of acting. Traffic, weather, charts, obstacles and terrain alerting are not simulated. Pilot-defined holds are approximated with waypoints, and curved (RF) legs are drawn but were not flight-tested.
